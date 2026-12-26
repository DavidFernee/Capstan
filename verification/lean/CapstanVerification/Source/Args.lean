import CapstanVerification.Source.Inside

/-!
The two loops of a call: reading the arguments from the caller's registers, and writing them to the
callee's.
-/

namespace CapstanVerification.Source

open Evaluator Compiler.Ccam

/-! ### The two loops, taken from the source -/

def thenOf : List Stmt → List Stmt
  | .ite _ a _ :: _ => a
  | _ => []

def loopOf : List Stmt → Expr × List Stmt × List Stmt
  | .block [_, .loop c b s] :: _ => (c, b, s)
  | _ => (.newList, [], [])

/-- What `ccam_call_machine_step` does for a call. -/
def callBody : List Stmt := thenOf callDispatch

def readLoop : Expr × List Stmt × List Stmt := loopOf (callBody.drop 6)
def writeLoop : Expr × List Stmt × List Stmt := loopOf (callBody.drop 11)

/-! ### The model's reading of arguments -/

theorem readArgs_ok {f : Compiler.Ccam.Func} {regs : RegFile} : ∀ (args : List Nat) (ts : List Ty),
    args.length = ts.length →
    (∀ (i a : Nat) (t : Ty), args[i]? = some a → ts[i]? = some t → a < f.regTypes.length ∧
      ∃ v, regs a = some v ∧ ValOk v t) →
    ∃ vs : List CapstanVerification.Val, readArgs f regs args ts = .ok vs ∧ vs.length = args.length ∧ ∀ i : Nat, vs[i]? = args[i]?.bind regs
  | [], [], _, _ => ⟨[], rfl, rfl, by simp⟩
  | a :: as, t :: ts, hl, H => by
    obtain ⟨h1, v, h2, h3⟩ := H 0 a t rfl rfl
    obtain ⟨vs, e, h5, h4⟩ := readArgs_ok as ts (by simpa using hl) fun i b u hb hu => H (i + 1) b u hb hu
    refine ⟨v :: vs, by simp [readArgs, readReg, h1, h2, h3, e], by simp [h5], fun i => ?_⟩
    cases i with
    | zero => simp [h2]
    | succ i => simpa using h4 i
  | [], _ :: _, hl, _ => by simp at hl
  | _ :: _, [], hl, _ => by simp at hl

theorem readArgs_unset {f : Compiler.Ccam.Func} {regs : RegFile} : ∀ (args : List Nat) (ts : List Ty)
    (k : Nat), args.length = ts.length → (∀ (i a : Nat) (t : Ty), i < k → args[i]? = some a → ts[i]? = some t →
      a < f.regTypes.length ∧ ∃ v, regs a = some v ∧ ValOk v t) →
    (∃ a, args[k]? = some a ∧ a < f.regTypes.length ∧ regs a = none) →
    readArgs f regs args ts = .error .uninitialisedRegister
  | [], _, k, _, _, H => by obtain ⟨a, h, -⟩ := H; simp at h
  | _ :: _, [], _, hl, _, _ => by simp at hl
  | a :: as, t :: ts, 0, _, _, H => by
    obtain ⟨b, h1, h2, h3⟩ := H
    obtain rfl : a = b := by simpa using h1
    simp [readArgs, readReg, h2, h3]
  | a :: as, t :: ts, k + 1, hl, H, H' => by
    obtain ⟨h1, v, h2, h3⟩ := H 0 a t (by omega) rfl rfl
    have := readArgs_unset as ts k (by simpa using hl)
      (fun i b u hi hb hu => H (i + 1) b u (by omega) hb hu) (by simpa using H')
    simp [readArgs, readReg, h1, h2, h3, this]

/-- Either every one of the first `n` holds, or there is a first that does not. -/
theorem first_failure (p : Nat → Prop) (n : Nat) :
    (∀ i, i < n → p i) ∨ ∃ k, k < n ∧ (∀ i, i < k → p i) ∧ ¬p k := by
  induction n with
  | zero => exact .inl fun i h => by omega
  | succ n ih =>
    rcases ih with h | ⟨k, h1, h2, h3⟩
    · by_cases hp : p n
      · exact .inl fun i hi => by
          by_cases e : i = n
          · exact e ▸ hp
          · exact h i (by omega)
      · exact .inr ⟨n, by omega, h, hp⟩
    · exact .inr ⟨k, by omega, h2, h3⟩

/-! ### Reading -/

/-- The variables while the arguments are read. -/
def callEnv (i : Int) (av ga sa : Nat) (k : Int) (env : Env) : Env :=
  ("i", .int i) :: ("argument_values", .ref av) :: ("callee", .ref ga) :: ("site", .ref sa) ::
    ("call_site_index", .int k) :: env

/-- The variables that `call_fetch` leaves. -/
def fetchEnv (pc : Int) (ia fa aa m : Nat) : Env :=
  [("executing_pc", .int pc), ("instruction", .ref ia), ("fn", .ref fa), ("active", .ref aa),
   ("machine", .ref m)]

/-- What the first loop reads. -/
structure CallSite (h : Heap) (m aa fa ga sa ar rt r : Nat) (as : List Nat) (f g : Compiler.Ccam.Func)
    (regs : RegFile) (args : List Nat) : Prop where
  frame : ∃ fs, h[aa]? = some (.struct "CCAMFrame" fs) ∧ get fs "registers" = some (.ref r)
  site : ∃ fs, h[sa]? = some (.struct "CCAMCallSite" fs) ∧ get fs "argument_registers" = some (.ref ar)
  regs_list : h[ar]? = some (.list (args.map fun a : Nat => .int a))
  callee : ∃ fs, h[ga]? = some (.struct "CCAMFunction" fs) ∧ get fs "register_types" = some (.ref rt)
  types : h[rt]? = some (.list (g.regTypes.map fun t => .int (tyCode t)))
  file : RegsAt h r as f.regTypes regs
  arg_types : ∀ (i a : Nat), args[i]? = some a → ∃ t : Ty, g.regTypes[i]? = some t ∧ f.regTypes[a]? = some t
  small : (args.length : Int) ≤ intMax

/-- `h'` keeps everything in `h`, and has the values of the first `i` arguments in the list at `av`,
which is new. -/
structure ArgsRead (h h' : Heap) (g : Compiler.Ccam.Func) (regs : RegFile) (args : List Nat)
    (i : Nat) : Prop where
  keep : ∀ (b : Nat) (o : Obj), h[b]? = some o → h'[b]? = some o
  values : ∃ ls : List Nat, h'[h.length]? = some (.list (ls.map .ref)) ∧ ls.length = i ∧
    ∀ (j a b : Nat), args[j]? = some a → ls[j]? = some b → h.length < b ∧ ∃ t v,
      g.regTypes[j]? = some t ∧ regs a = some v ∧ ValOk v t ∧ h'[b]? = some (regObj t (some v))

/-- Everything in `h` is still there. -/
def Grows (h h' : Heap) : Prop := ∀ (b : Nat) (o : Obj), h[b]? = some o → h'[b]? = some o

theorem RegsAt.grow {h h' r as ts regs} (H : RegsAt h r as ts regs) (G : Grows h h') :
    RegsAt h' r as ts regs :=
  ⟨G _ _ H.list, H.length, fun i a t ha ht => G _ _ (H.holds i a t ha ht), H.typed, H.distinct⟩

theorem read_step {h h' : Heap} {m aa fa ga sa ar rt r : Nat} {as f g regs args}
    (C : CallSite h m aa fa ga sa ar rt r as f g regs args) {i a : Nat} (ha : args[i]? = some a)
    {v : CapstanVerification.Val} (hv : regs a = some v) (I : ArgsRead h h' g regs args i) (F : Nat)
    (hF : 4 ≤ F) (k pc : Int) (ia : Nat) : ∃ h'', ArgsRead h h'' g regs args (i + 1) ∧ ∀ n,
      loopN (globVal program F) (callN program F) F readLoop.1 readLoop.2.1 readLoop.2.2 (n + 1)
        (callEnv i h.length ga sa k (fetchEnv pc ia fa aa m)) h' =
      loopN (globVal program F) (callN program F) F readLoop.1 readLoop.2.1 readLoop.2.2 n
        (callEnv (i + 1 : Nat) h.length ga sa k (fetchEnv pc ia fa aa m)) h'' := by
  obtain ⟨⟨fs1, p1, p2⟩, ⟨fs2, p3, p4⟩, p5, ⟨fs3, p6, p7⟩, p8, p9, p10, p11⟩ := C
  obtain ⟨K, ls, hav, hll, hvs⟩ := I
  obtain ⟨t, ht, hta⟩ := p10 i a ha
  have hi := (List.getElem?_eq_some_iff.1 ha).1
  have q1 := index_at (K _ _ p5) (v := .int a) (k := i) (by simp [ha])
  have q2 := types_at (K _ _ p8) ht
  have hil : (i : Int) < args.length := by omega
  obtain ⟨n0, rfl⟩ : ∃ n, F = n + 3 + 1 := ⟨F - 4, by omega⟩
  -- the first result is thrown away
  have hr1 := register_error_run "register_type_mismatch" (n0 + 3) h'
  have g1 : Grows h' (h' ++ [Obj.struct "CCAMRegisterResult" [("ok", .bool false),
    ("int_value", .int 0), ("bool_value", .bool false), ("trap", .str "register_type_mismatch")]]) :=
    fun _ _ hb => holds_append hb _
  obtain ⟨h1, hh1⟩ := name_heap (h' ++ [Obj.struct "CCAMRegisterResult" [("ok", .bool false),
    ("int_value", .int 0), ("bool_value", .bool false), ("trap", .str "register_type_mismatch")]])
  rw [hh1] at hr1 g1
  have H1 : RegsAt h1 r as f.regTypes regs := p9.grow fun b o hb => g1 _ _ (K b o hb)
  have hal : a < f.regTypes.length := (List.getElem?_eq_some_iff.1 hta).1
  have hvt := p9.typed a t v hta hv
  -- the second is the argument
  obtain ⟨res, h2, g2, hv2, hrun⟩ : ∃ res h2, Grows h1 h2 ∧
      h2[res]? = some (.struct "CCAMRegisterResult" [("ok", .bool true),
        ("int_value", .int (match (some v : Option CapstanVerification.Val) with | some (.int x) => x | _ => 0)),
        ("bool_value", .bool (match (some v : Option CapstanVerification.Val) with | some (.bool b) => b | _ => false)),
        ("trap", .str "")]) ∧
      (match t with
        | .int => callN program (n0 + 3 + 1) "ccam_register_read_int" [.ref r, .int a] h1 = .ok (.ref res, h2)
        | .bool => callN program (n0 + 3 + 1) "ccam_register_read_bool" [.ref r, .int a] h1 =
            .ok (.ref res, h2)) := by
    cases v with
    | int x =>
      cases t with
      | bool => exact hvt.elim
      | int =>
        have rd := read_int_run f H1 a (n0 + 2)
        rw [show Compiler.Ccam.readInt f regs a = .ok x by simp [Compiler.Ccam.readInt, readReg, hal, hv]] at rd
        exact ⟨_, _, fun _ _ hb => holds_append hb _, holds_new _ _ [], rd⟩
    | bool x =>
      cases t with
      | int => exact hvt.elim
      | bool =>
        have rd := read_bool_run f H1 a (n0 + 2)
        rw [show Compiler.Ccam.readBool f regs a = .ok x by simp [Compiler.Ccam.readBool, readReg, hal, hv]] at rd
        exact ⟨_, _, fun _ _ hb => holds_append hb _, holds_new _ _ [], rd⟩
  have g02 : Grows h' h2 := fun b o hb => g2 _ _ (g1 _ _ hb)
  have g3 : Grows h2 (h2 ++ [regObj t (some v)]) := fun _ _ hb => holds_append hb _
  have hnew := holds_new h2 (regObj t (some v)) []
  have hav2 := g02 _ _ hav
  have hav3 := g3 _ _ hav2
  have hlt : h.length < h2.length := lt_of_holds hav2
  refine ⟨(h2 ++ [regObj t (some v)]).set h.length (.list (ls.map .ref ++ [.ref h2.length])),
    ⟨fun b o hb => ?_, ls ++ [h2.length], ?_, by simp [hll], fun j a' b hj hb => ?_⟩, fun n => ?_⟩
  · exact holds_set_ne (g3 _ _ (g02 _ _ (K b o hb))) (by have := lt_of_holds hb; omega)
  · rw [holds_set hav3]; simp
  · by_cases hjl : j < ls.length
    · rw [List.getElem?_append_left hjl] at hb
      obtain ⟨c1, t', v', c2, c3, c4, c5⟩ := hvs j a' b hj hb
      exact ⟨c1, t', v', c2, c3, c4, holds_set_ne (g3 _ _ (g02 _ _ c5)) (by omega)⟩
    · have hj' : j = ls.length := by
        have := (List.getElem?_eq_some_iff.1 hb).1; simp at this; omega
      subst hj'
      obtain rfl : h2.length = b := by simpa using hb
      rw [hll, ha] at hj
      obtain rfl := Option.some.inj hj
      exact ⟨hlt, t, v, by rw [hll]; exact ht, hv, hvt, holds_set_ne hnew (by omega)⟩
  · have hsm := fit_succ hi p11
    have s1 := K _ _ p1
    have s3 := K _ _ p3
    have s6 := K _ _ p6
    have s1' := g1 _ _ s1
    simp only [callEnv, fetchEnv]
    refine loop_once (h' := h') (h1 := (h2 ++ [regObj t (some v)]).set h.length (.list (ls.map .ref ++ [.ref h2.length])))
      (e1 := callEnv i h.length ga sa k (fetchEnv pc ia fa aa m)) ?_ ?_ ?_ n
    · simp only [readLoop, loopOf, callBody, thenOf, callDispatch, ccam_call_machine_step,
        List.drop_succ_cons, List.drop_zero]
      run_source [s3, p4, K _ _ p5, List.length_map, hil, decide_true]
    · simp only [readLoop, loopOf, callBody, thenOf, callDispatch, ccam_call_machine_step,
        List.drop_succ_cons, List.drop_zero, callEnv, fetchEnv]
      have hav4 : ∀ o : Obj, (h2 ++ [o])[h.length]? = some (.list (ls.map .ref)) :=
        fun o => holds_append hav2 [o]
      cases t <;> simp only [tyCode] at q2 hrun <;> simp only [regObj, tyCode, Option.isSome_some] <;>
        run_source [s1, s3, s6, p2, p4, p7, q1, q2, hr1, s1', type_int, type_bool, hrun, hv2, hav4] <;> rfl
    · simp only [readLoop, loopOf, callBody, thenOf, callDispatch, ccam_call_machine_step,
        List.drop_succ_cons, List.drop_zero, callEnv, fetchEnv]
      run_source [hsm]

/-- The first argument that was never written ends the step with a trap. -/
theorem read_fail {h h' : Heap} {m aa fa ga sa ar rt r : Nat} {as f g regs args}
    (C : CallSite h m aa fa ga sa ar rt r as f g regs args) {i a : Nat} (ha : args[i]? = some a)
    (hv : regs a = none) (I : ArgsRead h h' g regs args i) (F : Nat)
    (hF : 4 ≤ F) (k pc : Int) (ia : Nat) (hfo : ∃ fs, h[fa]? = some (.struct "CCAMFunction" fs) ∧
      get fs "name" = some (.str f.name)) {Q : Heap → Prop}
    (trap : ∀ h2, Grows h h2 → ∃ h3, callN program F "ccam_call_machine_trap" [.ref m,
      .str "uninitialised_register", .str f.name, .int pc, .str ""] h2 = .ok (.ref m, h3) ∧ Q h3) :
    ∃ h3 env, Q h3 ∧ ∀ n,
      loopN (globVal program F) (callN program F) F readLoop.1 readLoop.2.1 readLoop.2.2 (n + 1)
        (callEnv i h.length ga sa k (fetchEnv pc ia fa aa m)) h' = .ok (.ret .unit, env, h3) := by
  obtain ⟨⟨fs1, p1, p2⟩, ⟨fs2, p3, p4⟩, p5, ⟨fs3, p6, p7⟩, p8, p9, p10, p11⟩ := C
  obtain ⟨K, -⟩ := I
  obtain ⟨fs4, p12, p13⟩ := hfo
  obtain ⟨t, ht, hta⟩ := p10 i a ha
  have hi := (List.getElem?_eq_some_iff.1 ha).1
  have q1 := index_at (K _ _ p5) (v := .int a) (k := i) (by simp [ha])
  have q2 := types_at (K _ _ p8) ht
  have hil : (i : Int) < args.length := by omega
  obtain ⟨n0, rfl⟩ : ∃ n, F = n + 3 + 1 := ⟨F - 4, by omega⟩
  have hr1 := register_error_run "register_type_mismatch" (n0 + 3) h'
  have g1 : Grows h' (h' ++ [Obj.struct "CCAMRegisterResult" [("ok", .bool false),
    ("int_value", .int 0), ("bool_value", .bool false), ("trap", .str "register_type_mismatch")]]) :=
    fun _ _ hb => holds_append hb _
  obtain ⟨h1, hh1⟩ := name_heap (h' ++ [Obj.struct "CCAMRegisterResult" [("ok", .bool false),
    ("int_value", .int 0), ("bool_value", .bool false), ("trap", .str "register_type_mismatch")]])
  rw [hh1] at hr1 g1
  have H1 : RegsAt h1 r as f.regTypes regs := p9.grow fun b o hb => g1 _ _ (K b o hb)
  have hal : a < f.regTypes.length := (List.getElem?_eq_some_iff.1 hta).1
  obtain ⟨res, h2, g2, hv2, hrun⟩ : ∃ res h2, Grows h1 h2 ∧
      h2[res]? = some (.struct "CCAMRegisterResult" [("ok", .bool false), ("int_value", .int 0),
        ("bool_value", .bool false), ("trap", .str "uninitialised_register")]) ∧
      (match t with
        | .int => callN program (n0 + 3 + 1) "ccam_register_read_int" [.ref r, .int a] h1 = .ok (.ref res, h2)
        | .bool => callN program (n0 + 3 + 1) "ccam_register_read_bool" [.ref r, .int a] h1 =
            .ok (.ref res, h2)) := by
    cases t with
    | int =>
      have rd := read_int_run f H1 a (n0 + 2)
      rw [show Compiler.Ccam.readInt f regs a = .error .uninitialisedRegister by
        simp [Compiler.Ccam.readInt, readReg, hal, hv]] at rd
      exact ⟨_, _, fun _ _ hb => holds_append hb _, holds_new _ _ [], rd⟩
    | bool =>
      have rd := read_bool_run f H1 a (n0 + 2)
      rw [show Compiler.Ccam.readBool f regs a = .error .uninitialisedRegister by
        simp [Compiler.Ccam.readBool, readReg, hal, hv]] at rd
      exact ⟨_, _, fun _ _ hb => holds_append hb _, holds_new _ _ [], rd⟩
  have g02 : Grows h h2 := fun b o hb => g2 _ _ (g1 _ _ (K _ _ hb))
  obtain ⟨h3, hr, hQ⟩ := trap h2 g02
  have s1' := g1 _ _ (K _ _ p1)
  have s4 := g02 _ _ p12
  have s3 := K _ _ p3
  have s6 := K _ _ p6
  refine ⟨h3, callEnv i h.length ga sa k (fetchEnv pc ia fa aa m), hQ, fun n => ?_⟩
  refine loop_ret (h' := h') ?_ ?_ n
  · simp only [readLoop, loopOf, callBody, thenOf, callDispatch, ccam_call_machine_step,
      List.drop_succ_cons, List.drop_zero, callEnv, fetchEnv]
    run_source [s3, p4, K _ _ p5, List.length_map, hil, decide_true]
  · simp only [readLoop, loopOf, callBody, thenOf, callDispatch, ccam_call_machine_step,
      List.drop_succ_cons, List.drop_zero, callEnv, fetchEnv]
    cases t <;> simp only [tyCode] at q2 hrun <;>
      run_source [s3, s6, p2, p4, p7, q1, q2, hr1, s1', type_int, type_bool, hrun, hv2, s4, p13, hr]

/-! ### Writing -/

/-- The callee's registers once the first `i` arguments are written. -/
def argRegs (vs : List CapstanVerification.Val) (i : Nat) : RegFile :=
  fun r => if r < i then vs[r]? else none

theorem setReg_argRegs {vs : List CapstanVerification.Val} {i : Nat} {v} (hv : vs[i]? = some v) :
    setReg (argRegs vs i) i v = argRegs vs (i + 1) := by
  funext r
  simp only [setReg, argRegs]
  by_cases h : r = i
  · subst h; simp [hv]
  · simp only [h, if_false]
    by_cases h' : r < i
    · rw [if_pos h', if_pos (by omega)]
    · rw [if_neg h', if_neg (by omega)]

theorem argRegs_all {vs : List CapstanVerification.Val} : argRegs vs vs.length = fun r => vs[r]? := by
  funext r
  simp only [argRegs]
  split
  · rfl
  · rename_i h; simp at h; simp [h]

/-- The variables while the arguments are written. -/
def writeEnv (i : Int) (nr cr : Nat) (env : Env) : Env :=
  ("i", .int i) :: ("new_registers", .ref nr) :: ("callee_registers", .ref cr) :: env

theorem write_step {h h' : Heap} {av nr : Nat} {ls as : List Nat} {g : Compiler.Ccam.Func}
    {vs : List CapstanVerification.Val} (hav : h[av]? = some (.list (ls.map .ref)))
    (hsm : (ls.length : Int) ≤ intMax)
    (hvs : ∀ (j b : Nat), ls[j]? = some b → ∃ t v, g.regTypes[j]? = some t ∧ vs[j]? = some v ∧
      ValOk v t ∧ h[b]? = some (regObj t (some v)))
    (hnew : ∀ x ∈ as, h.length ≤ x) {i : Nat} (hi : i < ls.length) (G : Grows h h')
    (H : RegsAt h' nr as g.regTypes (argRegs vs i)) (F : Nat) (hF : 4 ≤ F) (cr : Nat)
    (env : Env) : ∃ h'', (Grows h h'' ∧ RegsAt h'' nr as g.regTypes (argRegs vs (i + 1)) ∧
        Later h' h'' (· ∈ as)) ∧ ∀ n,
      loopN (globVal program F) (callN program F) F writeLoop.1 writeLoop.2.1 writeLoop.2.2 (n + 1)
        (writeEnv i nr cr (("argument_values", .ref av) :: env)) h' =
      loopN (globVal program F) (callN program F) F writeLoop.1 writeLoop.2.1 writeLoop.2.2 n
        (writeEnv (i + 1 : Nat) nr cr (("argument_values", .ref av) :: env)) h'' := by
  obtain ⟨b, hb⟩ : ∃ b, ls[i]? = some b := ⟨ls[i], by simp [hi]⟩
  obtain ⟨t, v, ht, hv, hok, hbo⟩ := hvs i b hb
  have q1 := index_at (G _ _ hav) (v := .ref b) (k := i) (by simp [hb])
  have q2 := G _ _ hbo
  have q3 := G _ _ hav
  have hil : (i : Int) < ls.length := by omega
  have hsu := fit_succ hi hsm
  obtain ⟨n0, rfl⟩ : ∃ n, F = n + 2 := ⟨F - 2, by omega⟩
  have hw := writeReg_ok (regs := argRegs vs i) ht hok
  have H2 := H.write hw
  rw [setReg_argRegs hv] at H2
  have L := later_write h' as g (argRegs vs i) i v (M := (· ∈ as)) fun _ h => h
  refine ⟨writeHeap h' as g (argRegs vs i) i v, ⟨fun b o hb => ?_, H2, L⟩, fun n => ?_⟩
  · rw [L.2 b (lt_of_holds (G _ _ hb)) (fun hm => by
      have := hnew _ hm; have := lt_of_holds hb; omega)]
    exact G _ _ hb
  · refine loop_once (h' := h') (h1 := writeHeap h' as g (argRegs vs i) i v)
      (e1 := writeEnv i nr cr (("argument_values", .ref av) :: env)) ?_ ?_ ?_ n
    · simp only [writeLoop, loopOf, callBody, thenOf, callDispatch, ccam_call_machine_step,
        List.drop_succ_cons, List.drop_zero, writeEnv]
      run_source [q3, List.length_map, hil, decide_true]
    · simp only [writeLoop, loopOf, callBody, thenOf, callDispatch, ccam_call_machine_step,
        List.drop_succ_cons, List.drop_zero, writeEnv]
      cases v with
      | int x =>
        cases t with
        | bool => exact hok.elim
        | int =>
          have hr := write_int_run g H i n0 x hok
          rw [hw] at hr
          simp only [regObj, tyCode, writeText] at q2 hr
          run_source [q1, q2, type_int, hr]
          rw [show env.length + 1 + 1 + 1 + 1 + 1 + 1 - (env.length + 1 + 1 + 1 + 1) = 2 by omega]
          rfl
      | bool x =>
        cases t with
        | int => exact hok.elim
        | bool =>
          have hr := write_bool_run g H i n0 x
          rw [hw] at hr
          simp only [regObj, tyCode, writeText] at q2 hr
          run_source [q1, q2, type_int, hr]
          rw [show env.length + 1 + 1 + 1 + 1 + 1 + 1 - (env.length + 1 + 1 + 1 + 1) = 2 by omega]
          rfl
    · simp only [writeLoop, loopOf, callBody, thenOf, callDispatch, ccam_call_machine_step,
        List.drop_succ_cons, List.drop_zero, writeEnv]
      run_source [hsu]

end CapstanVerification.Source
