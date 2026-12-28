import CapstanVerification.Source.Machine

/-! Returning from a frame: `ret` and `ret_void` refine the model. -/

namespace CapstanVerification.Source

open Evaluator Compiler.Ccam

local macro "constant " t:ident x:str v:num " by " c:ident : command =>
  `(theorem $t (n : Nat) : globVal program (n + 1) $x = .ok (.int $v) := by
      simp [globVal, program, const, $c:ident, orStuck, evalE, bind, Except.bind])

constant ret_int_const "CCAM_RETURN_INT" 1 by const_CCAM_RETURN_INT
constant ret_bool_const "CCAM_RETURN_BOOL" 2 by const_CCAM_RETURN_BOOL
constant ret_void_const "CCAM_RETURN_VOID" 3 by const_CCAM_RETURN_VOID

theorem keeps_touched {h h' : Heap} {m fl t : Nat} {ts : List Nat} {M : MachineRec} {id fr r dd}
    (hm : h[m]? = some M.obj) (ht : h[t]? = some (frameObj id fr r dd))
    (hts : ∀ x ∈ ts, ∃ fs, h[x]? = some (.struct "CCAMRegister" fs))
    (hfl : ∃ xs, h[fl]? = some (.list xs))
    (L : Later h h' (Touched m fl t ts)) : Keeps fl h h' := L.keeps fun a o hM ho hf => by
  rcases hM with rfl | rfl | rfl | hx
  · rw [hm] at ho; obtain rfl := Option.some.inj ho; simp [Fixed, MachineRec.obj] at hf
  · obtain ⟨xs, e⟩ := hfl; rw [e] at ho; obtain rfl := Option.some.inj ho; exact hf rfl
  · rw [ht] at ho; obtain rfl := Option.some.inj ho; simp [Fixed, frameObj] at hf
  · obtain ⟨fs, e⟩ := hts a hx; rw [e] at ho; obtain rfl := Option.some.inj ho; simp [Fixed] at hf

/-- Changing the top frame in place. -/
theorem Stack.replace {h h' : Heap} {fl P A as L} {m t : Nat} {M : MachineRec} {fr fr' : Frame}
    {f' id' r' dd'} (H : Stack h fl P A as (L ++ [fr])) (hm : h[m]? = some M.obj)
    (hfl : ∃ xs, h[fl]? = some (.list xs)) (ht : A[L.length]? = some t)
    (K : Later h h' (Touched m fl t (as L.length)))
    (F : FrameAt h' fl P t (as L.length) fr' f' id' r' dd') : Stack h' fl P A as (L ++ [fr']) := by
  obtain ⟨a, f, id, r, dd, ha, F0⟩ := H.last
  obtain rfl : t = a := by simpa [ht] using ha
  obtain ⟨xs, hfl⟩ := hfl
  have ap := H.last_apart ht
  exact (H.init.keep hm hfl F0.obj (fun x hx => F0.regs.kind hx) K ap).snoc (fun _ _ => rfl)
    (fun _ _ => rfl) ht F ap

/-- The state after a step, from what the step did to the heap. -/
theorem Rep.next {h h' m M P lim s A as rl next maxR maxC} (R : Rep h m M P lim s A as rl next maxR maxC)
    (K : Keeps M.frames h h') {s' : State} {A' as'} {depth nextId steps : Int}
    (hM : h'[m]? = some { M with depth, nextId, steps }.obj)
    (list : h'[M.frames]? = some (.list (A'.map .ref))) (len : (stackOf s').length ≤ A'.length)
    (stack : Stack h' M.frames P A' as' (stackOf s')) (linked : Linked P (stackOf s'))
    (hd : depth = (stackOf s').length) (ids : 0 < nextId ∧ nextId ≤ s'.steps + 2)
    (hs : steps = s'.steps) (hb : (stackOf s').length ≤ lim.maxDepth) :
    Rep h' m { M with depth, nextId, steps } P lim s' A' as' rl next maxR maxC where
  machine := hM
  prog := R.prog.keep K
  list := list
  len := len
  stack := stack
  linked := linked
  depth := hd
  ids := ids
  steps := hs
  maxSteps := R.maxSteps
  maxDepth := R.maxDepth
  bounds := ⟨R.bounds.1, R.bounds.2.1, hb⟩
  fresh := R.fresh
  mem := R.mem.keep K R.apart
  apart := R.apart

theorem Linked.init {P L x} (H : Linked P (L ++ [x])) : Linked P L := fun k c fr hc hf =>
  H k c fr (by rw [List.getElem?_append_left (List.getElem?_eq_some_iff.1 hc).1]; exact hc)
    (by rw [List.getElem?_append_left (List.getElem?_eq_some_iff.1 hf).1]; exact hf)

/-- What a step of the call machine leaves. -/
def Leaves (h' : Heap) (m : Nat) (P : Compiler.Ccam.Program) (lim : Limits) : Next → Prop
  | .cont s' => ∃ M' A' as' rl next maxR maxC, Rep h' m M' P lim s' A' as' rl next maxR maxC
  | .done o => Ends h' m P o

/-- The machine with this step counted. -/
def MachineRec.count (M : MachineRec) : MachineRec := { M with steps := M.steps + 1 }

/-- The machine halted with a value, or with none. -/
def MachineRec.stop (M : MachineRec) (hasValue : Bool) (value : Int) (boolValue : Bool) : MachineRec :=
  { M with depth := 0, halted := true, hasValue, value, boolValue }

/-- The state after the step is counted: `h1` differs from `h` only in the machine. -/
structure Counted (h h1 : Heap) (m aa fa ia : Nat) (M : MachineRec) (s : State)
    (f : Compiler.Ccam.Func) (id : Int) (r : Nat) (dd : Int) (rt ci cs : Nat) (pcn : Int)
    (fs : List (String × Val)) (rl : Nat) (next maxR maxC : Int) : Prop where
  set : h.set m M.count.obj = h1
  later : Later h h1 (· = m)
  keeps : Keeps M.frames h h1
  fit : fit (M.steps + 1) = .ok (.int (M.steps + 1))
  machine : h1[m]? = some M.count.obj
  frame : h1[aa]? = some (frameObj id s.top r dd)
  func : h1[fa]? = some (.struct "CCAMFunction"
    [("name", .str f.name), ("register_types", .ref rt), ("parameter_count", .int pcn),
     ("return_type", .int (retCode f.retType)), ("instructions", .ref ci), ("call_sites", .ref cs)])
  instr : h1[ia]? = some (.struct "CCAMInstruction" fs)
  mem : MemAt h1 M.mem rl next maxR maxC
  ne : m ≠ aa

theorem count_step {h m M P lim s A as rl next maxR maxC} (R : Rep h m M P lim s A as rl next maxR maxC)
    {aa id r dd fa lk rt ci cs pcn lks ss f}
    (T : Active h M P s A as aa id r dd fa lk rt ci cs pcn lks ss f) {ia fs}
    (hia : h[ia]? = some (.struct "CCAMInstruction" fs)) (hst : s.steps < lim.maxSteps) :
    ∃ h1, Counted h h1 m aa fa ia M s f id r dd rt ci cs pcn fs rl next maxR maxC := by
  have hM := R.machine
  have hfr := T.frame.obj
  have L : Later h (h.set m M.count.obj) (· = m) := later_set _ _ rfl
  have K : Keeps M.frames h (h.set m M.count.obj) := L.keeps fun a o e ho => by
    subst e; rw [hM] at ho; obtain rfl := Option.some.inj ho; simp [Fixed, MachineRec.obj]
  have hne : m ≠ aa := by rintro rfl; simp [hM, MachineRec.obj, frameObj] at hfr
  have b := R.bounds
  have e := R.steps
  exact ⟨_, rfl, L, K, fit_ok (by unfold intMin; omega) (by omega), holds_set hM _,
    holds_set_ne hfr hne, K _ _ T.func.obj (by simp [Fixed]), K _ _ hia (by simp [Fixed]),
    R.mem.keep K R.apart, hne⟩

/-- Name the heap `x`, so that a long proof does not repeat it. -/
theorem name_heap (x : Heap) : ∃ y, x = y := ⟨x, rfl⟩

theorem last_at {l : List Frame} {n : Nat} (hn : n = l.length) (x : Frame) : (l ++ [x])[n]? = some x := by
  subst hn; simp

/-- The state after a frame has gone and its caller, at `ca`, has the registers `regs`. -/
theorem Rep.pop {h h' m M P lim s A as rl next maxR maxC}
    (R : Rep h m M P lim s A as rl next maxR maxC) {caller : Frame} {rest : List Frame}
    (hrest : s.rest = caller :: rest) {ca g cid cr cdd} {regs : RegFile}
    (hca : A[rest.length]? = some ca)
    (K : Later h h' (Touched m M.frames ca (as rest.length)))
    (hl : h'[M.frames]? = h[M.frames]?)
    (F : FrameAt h' M.frames P ca (as rest.length) { caller with regs } g cid cr cdd)
    (hM : h'[m]? = some { M with depth := M.depth - 1, nextId := M.nextId, steps := M.steps + 1 }.obj) :
    Rep h' m { M with depth := M.depth - 1, nextId := M.nextId, steps := M.steps + 1 } P lim
      { s with top := { caller with regs }, rest := rest, steps := s.steps + 1 } A as rl next maxR maxC := by
  have hst2 : stackOf s = (rest.reverse ++ [caller]) ++ [s.top] := by simp [stackOf, hrest]
  have hS := R.stack
  have hL := R.linked
  rw [hst2] at hS hL
  obtain ⟨a, f, id, r, dd, ha, F0⟩ := hS.init.last
  simp only [List.length_reverse] at ha F0
  obtain rfl : ca = a := by simpa [hca] using ha
  have hl' : (stackOf s).length = rest.length + 2 := by simp [stackOf, hrest]
  have hd := R.depth
  have hlen := R.len
  have hb := R.bounds
  have hi := R.ids
  have hs := R.steps
  refine R.next (keeps_touched R.machine F0.obj (fun x hx => F0.regs.kind hx) ⟨_, R.list⟩ K) hM
    (hl.trans R.list) (by simp [stackOf]; omega) ?_ ?_ (by simp [stackOf]; omega)
    (by simp; omega) (by simp; omega) (by simp [stackOf]; omega)
  · exact hS.init.replace R.machine ⟨_, R.list⟩ (by simpa using hca) (by simpa using K)
      (by simpa using F)
  · -- the caller's function and destination are what they were
    intro k c fr hc hf
    have key : ∀ (j : Nat) (x : Frame), (rest.reverse ++ [{ caller with regs }])[j]? = some x →
        ∃ y, (rest.reverse ++ [caller])[j]? = some y ∧ y.fn = x.fn ∧ y.dst = x.dst := by
      intro j x hx
      by_cases hj : j < rest.reverse.length
      · rw [List.getElem?_append_left hj] at hx ⊢; exact ⟨x, hx, rfl, rfl⟩
      · have : j = rest.reverse.length := by
          have := (List.getElem?_eq_some_iff.1 hx).1; simp at this hj ⊢; omega
        subst this
        simp at hx ⊢; subst hx; exact ⟨rfl, rfl⟩
    obtain ⟨c', h1, h2, -⟩ := key k c hc
    obtain ⟨fr', h3, h4, h5⟩ := key (k + 1) fr hf
    have := hL.init k c' fr' h1 h3
    rwa [h2, h4, h5] at this

theorem retVoid_run {h m M P lim s A as rl next maxR maxC} (R : Rep h m M P lim s A as rl next maxR maxC)
    {aa id r dd fa lk rt ci cs pcn lks ss f}
    (T : Active h M P s A as aa id r dd fa lk rt ci cs pcn lks ss f) {ia fs}
    (hia : h[ia]? = some (.struct "CCAMInstruction" fs)) (hf : InstrFields fs .retVoid)
    (hi : f.code[s.top.pc]? = some .retVoid)
    (ok : InstrOk P f .retVoid) (hst : s.steps < lim.maxSteps) (F : Nat) (hF : s.rest.length + 5 ≤ F) :
    ∃ h', Runs' F m aa fa ia s.top.pc h h' ∧ Leaves h' m P lim (step P lim s) := by
  obtain ⟨h1, C⟩ := count_step R T hia hst
  have f1 : get fs "op" = some (.int 14) := hf
  have ok : f.retType = none := ok
  have b := R.bounds
  have sl := stackOf_length s
  have hdep := R.depth
  have hM := R.machine
  have hfr := T.frame.obj
  have C0 := C
  obtain ⟨h1s, -, -, h1f, hM1, hfr1, hfo1, hia1, hmem, hne⟩ := C0
  obtain ⟨n, rfl⟩ : ∃ n, F = n + 1 + 2 := ⟨F - 3, by omega⟩
  have hu := unwind_run hmem id T.frame.pos n
  have hn := holds_new h1 (unwindOk M.mem) []
  have hM2 := holds_append hM1 [unwindOk M.mem]
  have hfr2 := holds_append hfr1 [unwindOk M.mem]
  have L2 : Later h (h1 ++ [unwindOk M.mem]) (· = m) := C.later.trans (later_append _ _ _)
  have K2 := C.keeps.trans (keeps_append _ h1 [unwindOk M.mem])
  obtain ⟨h2, hh2⟩ := name_heap (h1 ++ [unwindOk M.mem])
  rw [hh2] at hu hn hM2 hfr2 L2 K2
  cases hrest : s.rest with
  | nil =>
    have e2 : (M.depth = 1) = True := eq_true (by simp [hrest] at sl; omega)
    refine ⟨h2.set m (M.count.stop false 0 false).obj, ?_, ?_⟩
    · simp only [Runs', callDispatch, ccam_call_machine_step, List.drop_succ_cons, List.drop_zero,
        MachineRec.obj, frameObj, MachineRec.count, MachineRec.stop, unwindOk] at *
      run_source [op_call, op_ret, op_ret_void, hM, hfr, hia, f1, h1f, h1s, hM1, hfr1, hia1, hfo1, hu, hn, hM2,
        hfr2, holds_set hM2, set_same hM2, type_int, ret_void_const, decide_false, ok, retCode, e2]
    · have : step P lim s = .done .haltVoid := by
        simp [step, hst, T.frame.func, hi, Compiler.Ccam.exec, doReturn, hrest]
      rw [this]
      exact ⟨_, holds_set hM2 _, rfl, rfl, R.fresh.2.1⟩
  | cons caller rest =>
    have e2 : (M.depth = 1) = False := eq_false (by simp [hrest] at sl; omega)
    have hst2 : stackOf s = (rest.reverse ++ [caller]) ++ [s.top] := by simp [stackOf, hrest]
    have hS := R.stack
    have hL := R.linked
    rw [hst2] at hS hL
    obtain ⟨g, f', hg, hf', hdst⟩ := hL rest.length caller s.top (by simp)
      (last_at (by simp) _)
    obtain rfl : f = f' := by simpa [T.frame.func] using hf'
    have hnone : s.top.dst = none := by
      rw [ok] at hdst
      match s.top.dst, hdst with
      | none, _ => rfl
    obtain ⟨ca, cf, cid, cr, cdd, hca, CF⟩ := hS.init.last
    simp only [List.length_reverse] at hca CF
    have e3 : fit (M.depth - 2) = .ok (.int ((rest.length : Nat) : Int)) := by
      simp [hrest] at sl
      rw [fit_ok (by unfold intMin; omega) (by omega)]; congr 2; omega
    have e4 : fit (M.depth - 1) = .ok (.int (M.depth - 1)) :=
      fit_ok (by unfold intMin; omega) (by omega)
    have hl2 : h2[M.frames]? = some (.list (A.map .ref)) := by
      rw [L2.2 _ (lt_of_holds R.list) (by rintro rfl; have := R.list; simp [hM, MachineRec.obj] at this)]
      exact R.list
    have g1 := index_at hl2 (v := .ref ca) (k := rest.length) (by simp [hca])
    let M' : MachineRec := { M with depth := M.depth - 1, nextId := M.nextId, steps := M.steps + 1 }
    refine ⟨h2.set m M'.obj, ?_, ?_⟩
    · simp only [Runs', callDispatch, ccam_call_machine_step, List.drop_succ_cons, List.drop_zero,
        MachineRec.obj, frameObj, MachineRec.count, unwindOk, M'] at *
      run_source [op_call, op_ret, op_ret_void, hM, hfr, hia, f1, h1f, h1s, hM1, hfr1, hia1, hfo1, hu, hn, hM2,
        hfr2, holds_set hM2, set_same hM2, type_int, ret_void_const, decide_false, ok, retCode, e2, e3, e4, g1, hnone,
        Option.isSome_none]
    · have hs' : step P lim s = .cont { s with top := caller, rest := rest, steps := s.steps + 1 } := by
        simp [step, hst, T.frame.func, hi, Compiler.Ccam.exec, doReturn, hrest, hnone]
      rw [hs']
      have K3 : Later h (h2.set m M'.obj) (· = m) := L2.trans (later_set _ _ rfl)
      have nm : ∀ {b : Nat} {o : Obj}, h[b]? = some o → (∀ fs, o ≠ .struct "CCAMCallMachine" fs) → b ≠ m := by
        rintro b o hb hn rfl; rw [hM] at hb; exact hn _ (Option.some.inj hb).symm
      refine ⟨M', A, as, _, _, _, _, R.pop (caller := caller) (regs := caller.regs)
        (g := cf) (cid := cid) (cr := cr) (cdd := cdd) hrest hca
        (K3.mono fun _ e => .inl e) ?_ ?_ (holds_set hM2 _)⟩
      · exact K3.2 _ (lt_of_holds R.list) (nm R.list (by simp))
      · exact CF.keep K3 (nm CF.obj (by simp [frameObj])) (nm CF.regs.list (by simp)) fun x hx => by
          obtain ⟨fs, e⟩ := CF.regs.kind hx; exact nm e (by simp)

/-! ### Returning a value -/

theorem RegsAt.case_int {h r as ts regs} (H : RegsAt h r as ts regs) {i : Nat}
    (ht : ts[i]? = some .int) : regs i = none ∨ ∃ x, InRange x ∧ regs i = some (.int x) := by
  rcases H.cases_at ht with h | ⟨-, h⟩ | ⟨h, -⟩
  · exact .inl h
  · exact .inr h
  · cases h

theorem RegsAt.case_bool {h r as ts regs} (H : RegsAt h r as ts regs) {i : Nat}
    (ht : ts[i]? = some .bool) : regs i = none ∨ ∃ b, regs i = some (.bool b) := by
  rcases H.cases_at ht with h | ⟨h, -⟩ | ⟨-, h⟩
  · exact .inl h
  · cases h
  · exact .inr h

theorem FrameIds.keep {h h' : Heap} {fl d m : Nat} {M : MachineRec} (H : FrameIds h fl d)
    (hM : h[m]? = some M.obj) (L : Later h h' (· = m)) : FrameIds h' fl d := by
  have key : ∀ {b : Nat} {o : Obj}, h[b]? = some o → (∀ fs, o ≠ .struct "CCAMCallMachine" fs) → h'[b]? = some o := by
    intro b o hb hn
    rw [L.2 b (lt_of_holds hb) (by rintro rfl; rw [hM] at hb; exact hn _ (Option.some.inj hb).symm), hb]
  obtain ⟨xs, h1, h2, h3⟩ := H
  refine ⟨xs, key h1 (by simp), h2, fun k hk => ?_⟩
  obtain ⟨a, fs, id, e1, e2, e3⟩ := h3 k hk
  exact ⟨a, fs, id, e1, key e2 (by simp), e3⟩

theorem RegsAt.keep {h h' : Heap} {m r as ts regs} {M : MachineRec} (H : RegsAt h r as ts regs)
    (hM : h[m]? = some M.obj) (L : Later h h' (· = m)) : RegsAt h' r as ts regs := by
  have key : ∀ {b : Nat} {o : Obj}, h[b]? = some o → (∀ fs, o ≠ .struct "CCAMCallMachine" fs) → h'[b]? = some o := by
    intro b o hb hn
    rw [L.2 b (lt_of_holds hb) (by rintro rfl; rw [hM] at hb; exact hn _ (Option.some.inj hb).symm), hb]
  exact ⟨key H.list (by simp), H.length, fun i a t ha ht => key (H.holds i a t ha ht) (by simp [regObj]),
    H.typed, H.distinct⟩

theorem retInt_run {h m M P lim s A as rl next maxR maxC} (R : Rep h m M P lim s A as rl next maxR maxC)
    {aa id r dd fa lk rt ci cs pcn lks ss f}
    (T : Active h M P s A as aa id r dd fa lk rt ci cs pcn lks ss f) {ia fs q}
    (hia : h[ia]? = some (.struct "CCAMInstruction" fs)) (hf : InstrFields fs (.ret q))
    (hi : f.code[s.top.pc]? = some (.ret q)) (ht : f.retType = some .int)
    (hq : f.regTypes[q]? = some .int) (hst : s.steps < lim.maxSteps) (F : Nat)
    (hF : s.rest.length + 5 ≤ F) :
    ∃ h', Runs' F m aa fa ia s.top.pc h h' ∧ Leaves h' m P lim (step P lim s) := by
  obtain ⟨h1, C⟩ := count_step R T hia hst
  obtain ⟨f1, f2⟩ := hf
  have b := R.bounds
  have sl := stackOf_length s
  have hdep := R.depth
  have hM := R.machine
  have hfr := T.frame.obj
  have C0 := C
  obtain ⟨h1s, -, -, h1f, hM1, hfr1, hfo1, hia1, hmem, hne⟩ := C0
  have hG := T.frame.regs.keep hM C.later
  have hql : q < f.regTypes.length := (List.getElem?_eq_some_iff.1 hq).1
  obtain ⟨n, rfl⟩ : ∃ n, F = n + 1 + 2 := ⟨F - 3, by omega⟩
  have rd := read_int_run f hG q (n + 1)
  rcases T.frame.regs.case_int hq with hv | ⟨x, hx, hv⟩
  · -- the register was never written
    have e : Compiler.Ccam.readInt f s.top.regs q = .error .uninitialisedRegister := by
      simp [Compiler.Ccam.readInt, readReg, hql, hv]
    rw [e] at rd
    have L2 : Later h (h1 ++ [readIntResult (.error .uninitialisedRegister)]) (· = m) :=
      C.later.trans (later_append _ _ _)
    have hn := holds_new h1 (readIntResult (.error .uninitialisedRegister)) []
    have hM2 := holds_append hM1 [readIntResult (.error .uninitialisedRegister)]
    have hfo2 := holds_append hfo1 [readIntResult (.error .uninitialisedRegister)]
    obtain ⟨h', hr, H⟩ := trap_ends (P := P) hM2 (by exact hdep) (by omega)
      ((R.stack.ids R.list R.len).keep hM L2) (hmem.append _) T.frame.func .uninitialisedRegister
      (n + 1 + 2) hF
    refine ⟨h', ?_, ?_⟩
    · simp only [trapDetail] at hr
      simp only [Runs', callDispatch, ccam_call_machine_step, List.drop_succ_cons, List.drop_zero,
        MachineRec.obj, frameObj, MachineRec.count, readIntResult] at *
      run_source [op_call, op_ret, op_ret_void, hM, hfr, hia, f1, f2, h1f, h1s, hM1, hfr1, hia1, hfo1, hM2,
        hfo2, type_int, type_bool, ret_int_const, ret_bool_const, decide_true, ht, retCode, rd, hn, hr]
    · have : step P lim s = .done (.trap .uninitialisedRegister s.top.fn s.top.pc) := by
        simp [step, hst, T.frame.func, hi, Compiler.Ccam.exec, readReg, hql, hv]
      rw [this]; exact H
  have e : Compiler.Ccam.readInt f s.top.regs q = .ok x := by
    simp [Compiler.Ccam.readInt, readReg, hql, hv]
  have e' : readReg f s.top.regs q = .ok (.int x) := by simp [readReg, hql, hv]
  rw [e] at rd
  have g1 := holds_new h1 (readIntResult (.ok x)) []
  have hM2 := holds_append hM1 [readIntResult (.ok x)]
  have hfr2 := holds_append hfr1 [readIntResult (.ok x)]
  have hmem2 := hmem.append [readIntResult (.ok x)]
  have L2 : Later h (h1 ++ [readIntResult (.ok x)]) (· = m) := C.later.trans (later_append _ _ _)
  obtain ⟨h2, hh2⟩ := name_heap (h1 ++ [readIntResult (.ok x)])
  rw [hh2] at rd g1 hM2 hfr2 hmem2 L2
  have hu := unwind_run hmem2 id T.frame.pos n
  have hn := holds_new h2 (unwindOk M.mem) []
  have hM3 := holds_append hM2 [unwindOk M.mem]
  have hfr3 := holds_append hfr2 [unwindOk M.mem]
  have L3 : Later h (h2 ++ [unwindOk M.mem]) (· = m) := L2.trans (later_append _ _ _)
  obtain ⟨h3, hh3⟩ := name_heap (h2 ++ [unwindOk M.mem])
  rw [hh3] at hu hn hM3 hfr3 L3
  cases hrest : s.rest with
  | nil =>
    have e2 : (M.depth = 1) = True := eq_true (by simp [hrest] at sl; omega)
    refine ⟨h3.set m (M.count.stop true x false).obj, ?_, ?_⟩
    · simp only [Runs', callDispatch, ccam_call_machine_step, List.drop_succ_cons, List.drop_zero,
        MachineRec.obj, frameObj, MachineRec.count, MachineRec.stop, unwindOk, readIntResult] at *
      run_source [op_call, op_ret, op_ret_void, hM, hfr, hia, f1, f2, h1f, h1s, hM1, hfr1, hia1, hfo1, hu, hn,
        hM2, hfr2, hM3, hfr3, holds_set hM3, set_same hM3, type_int, type_bool, ret_int_const, ret_bool_const,
        decide_true, ht, retCode, e2, rd, g1]
    · have : step P lim s = .done (.halt (.int x)) := by
        simp [step, hst, T.frame.func, hi, Compiler.Ccam.exec, doReturn, hrest, e']
      rw [this]
      exact ⟨_, holds_set hM3 _, rfl, rfl, rfl, rfl, R.fresh.2.1⟩
  | cons caller rest =>
    have e2 : (M.depth = 1) = False := eq_false (by simp [hrest] at sl; omega)
    have hst2 : stackOf s = (rest.reverse ++ [caller]) ++ [s.top] := by simp [stackOf, hrest]
    have hS := R.stack
    have hL := R.linked
    rw [hst2] at hS hL
    obtain ⟨g, f', hg, hf', hdst⟩ := hL rest.length caller s.top (by simp)
      (last_at (by simp) _)
    obtain rfl : f = f' := by simpa [T.frame.func] using hf'
    obtain ⟨d, hd, hdt⟩ : ∃ d, s.top.dst = some d ∧ g.regTypes[d]? = some .int := by
      rw [ht] at hdst
      match s.top.dst, hdst with
      | some d, h => exact ⟨d, rfl, h⟩
    obtain rfl : dd = d := T.frame.dest d hd
    obtain ⟨ca, g', cid, cr, cdd, hca, CF⟩ := hS.init.last
    simp only [List.length_reverse] at hca CF
    obtain rfl : g = g' := by simpa [hg] using CF.func
    have e3 : fit (M.depth - 2) = .ok (.int ((rest.length : Nat) : Int)) := by
      simp [hrest] at sl
      rw [fit_ok (by unfold intMin; omega) (by omega)]; congr 2; omega
    have e4 : fit (M.depth - 1) = .ok (.int (M.depth - 1)) :=
      fit_ok (by unfold intMin; omega) (by omega)
    have nm : ∀ {b : Nat} {o : Obj}, h[b]? = some o → (∀ fs, o ≠ .struct "CCAMCallMachine" fs) → b ≠ m := by
      rintro b o hb hn rfl; rw [hM] at hb; exact hn _ (Option.some.inj hb).symm
    have hl3 : h3[M.frames]? = some (.list (A.map .ref)) := by
      rw [L3.2 _ (lt_of_holds R.list) (nm R.list (by simp)), R.list]
    have k1 := index_at hl3 (v := .ref ca) (k := rest.length) (by simp [hca])
    have CF3 := CF.keep L3 (nm CF.obj (by simp [frameObj])) (nm CF.regs.list (by simp)) fun x hx => by
      obtain ⟨fs, e⟩ := CF.regs.kind hx; exact nm e (by simp)
    have hco := CF3.obj
    have hcl := CF3.regs.list
    have hdl : d < g.regTypes.length := (List.getElem?_eq_some_iff.1 hdt).1
    obtain ⟨ra, t', -, ht', hro, hrg⟩ := CF3.regs.at hdl
    obtain rfl : t' = .int := by simpa [hdt] using ht'.symm
    have c1 : ¬(d : Int) < 0 := by omega
    have c2 : ¬((as rest.length).length : Int) ≤ d := by have := CF3.regs.length; omega
    have hok : ValOk (.int x) .int := hx
    have hw := write_int_run g CF3.regs d (n + 1) x hx
    have hwr := writeReg_ok (regs := caller.regs) hdt hok
    rw [hwr] at hw
    have L4 : Later h3 (writeHeap h3 (as rest.length) g caller.regs d (.int x)) (· ∈ as rest.length) :=
      later_write _ _ _ _ _ _ fun _ h => h
    have CR4 := CF3.regs.write hwr
    obtain ⟨h4, hh4⟩ := name_heap (writeHeap h3 (as rest.length) g caller.regs d (.int x))
    rw [hh4] at hw L4 CR4
    have old : ∀ {b : Nat} {o : Obj}, h3[b]? = some o → (∀ fs, o ≠ .struct "CCAMRegister" fs) → h4[b]? = some o := by
      intro b o hb hn
      rw [L4.2 b (lt_of_holds hb) fun hm => by
        obtain ⟨fs, e⟩ := CF3.regs.kind hm; rw [e] at hb; exact hn _ (Option.some.inj hb).symm, hb]
    have hM4 := old hM3 (by simp [MachineRec.obj])
    have hl4 := old hl3 (by simp)
    have k4 : setIndex h4 (.ref M.frames) (.int ((rest.length : Nat) : Int)) (.ref ca) = .ok h4 := by
      have hk : rest.length < A.length := (List.getElem?_eq_some_iff.1 hca).1
      simp only [setIndex, getList_ref, setList_ref, hl4, listOf_list, ok_bind, position, List.length_map]
      rw [if_pos ⟨by omega, by omega⟩]
      have : (A.map Val.ref).set rest.length (.ref ca) = A.map .ref := by
        rw [← List.map_set]; congr 1
        apply List.ext_getElem? fun i => ?_
        by_cases hi : rest.length = i
        · subst hi; simp [hk]; exact (by simpa [hk] using hca.symm)
        · rw [List.getElem?_set_ne hi]
      simp only [ok_bind, Int.toNat_ofNat, this, set_same hl4]
    let M' : MachineRec := { M with depth := M.depth - 1, nextId := M.nextId, steps := M.steps + 1 }
    refine ⟨h4.set m M'.obj, ?_, ?_⟩
    · simp only [Runs', callDispatch, ccam_call_machine_step, List.drop_succ_cons, List.drop_zero,
        MachineRec.obj, frameObj, MachineRec.count, unwindOk, readIntResult, M', writeText, regObj, tyCode] at *
      run_source [op_call, op_ret, op_ret_void, hM, hfr, hia, f1, f2, h1f, h1s, hM1, hfr1, hia1, hfo1, hu, hn,
        hM2, hfr2, hM3, hfr3, holds_set hM3, set_same hM3, type_int, type_bool, ret_int_const, ret_bool_const,
        decide_true, ht, retCode, e2, rd, g1, e3, e4, k1, hd, Option.isSome_some, hco, hcl, List.length_map,
        c1, c2, hro, hrg, hw, hl3, k4, hM4]
    · have hs' : step P lim s = .cont { s with top := { caller with regs := setReg caller.regs d (.int x) }, rest := rest, steps := s.steps + 1 } := by
        simp [step, hst, T.frame.func, hi, Compiler.Ccam.exec, doReturn, hrest, e', hd, hg, hwr]
      rw [hs']
      have K5 : Later h (h4.set m M'.obj) (Touched m M.frames ca (as rest.length)) :=
        ((L3.mono fun _ e => .inl e).trans (L4.mono fun _ e => .inr (.inr (.inr e)))).trans
          (later_set _ _ (.inl rfl))
      have sm : ∀ {b : Nat} {o : Obj}, h4[b]? = some o → (∀ fs, o ≠ .struct "CCAMCallMachine" fs) → m ≠ b := by
        rintro b o hb hn rfl; rw [hM4] at hb; exact hn _ (Option.some.inj hb).symm
      refine ⟨M', A, as, _, _, _, _, R.pop (caller := caller) (regs := setReg caller.regs d (.int x))
        (g := g) (cid := cid) (cr := cr) (cdd := cdd) hrest hca K5 ?_ ?_ (holds_set hM4 _)⟩
      · rw [holds_set_ne hl4 (sm hl4 (by simp)), R.list]
      · have ho4 := old hco (by simp [frameObj])
        exact ⟨CF.func, holds_set_ne ho4 (sm ho4 (by simp [frameObj])),
          CR4.set _ (sm CR4.list (by simp)) (fun hm => by
            obtain ⟨fs, e⟩ := CR4.kind hm; exact sm e (by simp) rfl), CF.dest, CF.other, CF.pos⟩

theorem retBool_run {h m M P lim s A as rl next maxR maxC} (R : Rep h m M P lim s A as rl next maxR maxC)
    {aa id r dd fa lk rt ci cs pcn lks ss f}
    (T : Active h M P s A as aa id r dd fa lk rt ci cs pcn lks ss f) {ia fs q}
    (hia : h[ia]? = some (.struct "CCAMInstruction" fs)) (hf : InstrFields fs (.ret q))
    (hi : f.code[s.top.pc]? = some (.ret q)) (ht : f.retType = some .bool)
    (hq : f.regTypes[q]? = some .bool) (hst : s.steps < lim.maxSteps) (F : Nat)
    (hF : s.rest.length + 5 ≤ F) :
    ∃ h', Runs' F m aa fa ia s.top.pc h h' ∧ Leaves h' m P lim (step P lim s) := by
  obtain ⟨h1, C⟩ := count_step R T hia hst
  obtain ⟨f1, f2⟩ := hf
  have b := R.bounds
  have sl := stackOf_length s
  have hdep := R.depth
  have hM := R.machine
  have hfr := T.frame.obj
  have C0 := C
  obtain ⟨h1s, -, -, h1f, hM1, hfr1, hfo1, hia1, hmem, hne⟩ := C0
  have hG := T.frame.regs.keep hM C.later
  have hql : q < f.regTypes.length := (List.getElem?_eq_some_iff.1 hq).1
  obtain ⟨n, rfl⟩ : ∃ n, F = n + 1 + 2 := ⟨F - 3, by omega⟩
  have rd := read_bool_run f hG q (n + 1)
  rcases T.frame.regs.case_bool hq with hv | ⟨x, hv⟩
  · -- the register was never written
    have e : Compiler.Ccam.readBool f s.top.regs q = .error .uninitialisedRegister := by
      simp [Compiler.Ccam.readBool, readReg, hql, hv]
    rw [e] at rd
    have L2 : Later h (h1 ++ [readBoolResult (.error .uninitialisedRegister)]) (· = m) :=
      C.later.trans (later_append _ _ _)
    have hn := holds_new h1 (readBoolResult (.error .uninitialisedRegister)) []
    have hM2 := holds_append hM1 [readBoolResult (.error .uninitialisedRegister)]
    have hfo2 := holds_append hfo1 [readBoolResult (.error .uninitialisedRegister)]
    obtain ⟨h', hr, H⟩ := trap_ends (P := P) hM2 (by exact hdep) (by omega)
      ((R.stack.ids R.list R.len).keep hM L2) (hmem.append _) T.frame.func .uninitialisedRegister
      (n + 1 + 2) hF
    refine ⟨h', ?_, ?_⟩
    · simp only [trapDetail] at hr
      simp only [Runs', callDispatch, ccam_call_machine_step, List.drop_succ_cons, List.drop_zero,
        MachineRec.obj, frameObj, MachineRec.count, readBoolResult] at *
      run_source [op_call, op_ret, op_ret_void, hM, hfr, hia, f1, f2, h1f, h1s, hM1, hfr1, hia1, hfo1, hM2,
        hfo2, type_int, type_bool, ret_int_const, ret_bool_const, decide_true, ht, retCode, rd, hn, hr]
    · have : step P lim s = .done (.trap .uninitialisedRegister s.top.fn s.top.pc) := by
        simp [step, hst, T.frame.func, hi, Compiler.Ccam.exec, readReg, hql, hv]
      rw [this]; exact H
  have e : Compiler.Ccam.readBool f s.top.regs q = .ok x := by
    simp [Compiler.Ccam.readBool, readReg, hql, hv]
  have e' : readReg f s.top.regs q = .ok (.bool x) := by simp [readReg, hql, hv]
  rw [e] at rd
  have g1 := holds_new h1 (readBoolResult (.ok x)) []
  have hM2 := holds_append hM1 [readBoolResult (.ok x)]
  have hfr2 := holds_append hfr1 [readBoolResult (.ok x)]
  have hmem2 := hmem.append [readBoolResult (.ok x)]
  have L2 : Later h (h1 ++ [readBoolResult (.ok x)]) (· = m) := C.later.trans (later_append _ _ _)
  obtain ⟨h2, hh2⟩ := name_heap (h1 ++ [readBoolResult (.ok x)])
  rw [hh2] at rd g1 hM2 hfr2 hmem2 L2
  have hu := unwind_run hmem2 id T.frame.pos n
  have hn := holds_new h2 (unwindOk M.mem) []
  have hM3 := holds_append hM2 [unwindOk M.mem]
  have hfr3 := holds_append hfr2 [unwindOk M.mem]
  have L3 : Later h (h2 ++ [unwindOk M.mem]) (· = m) := L2.trans (later_append _ _ _)
  obtain ⟨h3, hh3⟩ := name_heap (h2 ++ [unwindOk M.mem])
  rw [hh3] at hu hn hM3 hfr3 L3
  cases hrest : s.rest with
  | nil =>
    have e2 : (M.depth = 1) = True := eq_true (by simp [hrest] at sl; omega)
    refine ⟨h3.set m (M.count.stop true 0 x).obj, ?_, ?_⟩
    · simp only [Runs', callDispatch, ccam_call_machine_step, List.drop_succ_cons, List.drop_zero,
        MachineRec.obj, frameObj, MachineRec.count, MachineRec.stop, unwindOk, readBoolResult] at *
      run_source [op_call, op_ret, op_ret_void, hM, hfr, hia, f1, f2, h1f, h1s, hM1, hfr1, hia1, hfo1, hu, hn,
        hM2, hfr2, hM3, hfr3, holds_set hM3, set_same hM3, type_int, type_bool, ret_int_const, ret_bool_const,
        decide_true, ht, retCode, e2, rd, g1]
    · have : step P lim s = .done (.halt (.bool x)) := by
        simp [step, hst, T.frame.func, hi, Compiler.Ccam.exec, doReturn, hrest, e']
      rw [this]
      exact ⟨_, holds_set hM3 _, rfl, rfl, rfl, rfl, R.fresh.2.1⟩
  | cons caller rest =>
    have e2 : (M.depth = 1) = False := eq_false (by simp [hrest] at sl; omega)
    have hst2 : stackOf s = (rest.reverse ++ [caller]) ++ [s.top] := by simp [stackOf, hrest]
    have hS := R.stack
    have hL := R.linked
    rw [hst2] at hS hL
    obtain ⟨g, f', hg, hf', hdst⟩ := hL rest.length caller s.top (by simp)
      (last_at (by simp) _)
    obtain rfl : f = f' := by simpa [T.frame.func] using hf'
    obtain ⟨d, hd, hdt⟩ : ∃ d, s.top.dst = some d ∧ g.regTypes[d]? = some .bool := by
      rw [ht] at hdst
      match s.top.dst, hdst with
      | some d, h => exact ⟨d, rfl, h⟩
    obtain rfl : dd = d := T.frame.dest d hd
    obtain ⟨ca, g', cid, cr, cdd, hca, CF⟩ := hS.init.last
    simp only [List.length_reverse] at hca CF
    obtain rfl : g = g' := by simpa [hg] using CF.func
    have e3 : fit (M.depth - 2) = .ok (.int ((rest.length : Nat) : Int)) := by
      simp [hrest] at sl
      rw [fit_ok (by unfold intMin; omega) (by omega)]; congr 2; omega
    have e4 : fit (M.depth - 1) = .ok (.int (M.depth - 1)) :=
      fit_ok (by unfold intMin; omega) (by omega)
    have nm : ∀ {b : Nat} {o : Obj}, h[b]? = some o → (∀ fs, o ≠ .struct "CCAMCallMachine" fs) → b ≠ m := by
      rintro b o hb hn rfl; rw [hM] at hb; exact hn _ (Option.some.inj hb).symm
    have hl3 : h3[M.frames]? = some (.list (A.map .ref)) := by
      rw [L3.2 _ (lt_of_holds R.list) (nm R.list (by simp)), R.list]
    have k1 := index_at hl3 (v := .ref ca) (k := rest.length) (by simp [hca])
    have CF3 := CF.keep L3 (nm CF.obj (by simp [frameObj])) (nm CF.regs.list (by simp)) fun x hx => by
      obtain ⟨fs, e⟩ := CF.regs.kind hx; exact nm e (by simp)
    have hco := CF3.obj
    have hcl := CF3.regs.list
    have hdl : d < g.regTypes.length := (List.getElem?_eq_some_iff.1 hdt).1
    obtain ⟨ra, t', -, ht', hro, hrg⟩ := CF3.regs.at hdl
    obtain rfl : t' = .bool := by simpa [hdt] using ht'.symm
    have c1 : ¬(d : Int) < 0 := by omega
    have c2 : ¬((as rest.length).length : Int) ≤ d := by have := CF3.regs.length; omega
    have hok : ValOk (.bool x) .bool := trivial
    have hw := write_bool_run g CF3.regs d (n + 1) x
    have hwr := writeReg_ok (regs := caller.regs) hdt hok
    rw [hwr] at hw
    have L4 : Later h3 (writeHeap h3 (as rest.length) g caller.regs d (.bool x)) (· ∈ as rest.length) :=
      later_write _ _ _ _ _ _ fun _ h => h
    have CR4 := CF3.regs.write hwr
    obtain ⟨h4, hh4⟩ := name_heap (writeHeap h3 (as rest.length) g caller.regs d (.bool x))
    rw [hh4] at hw L4 CR4
    have old : ∀ {b : Nat} {o : Obj}, h3[b]? = some o → (∀ fs, o ≠ .struct "CCAMRegister" fs) → h4[b]? = some o := by
      intro b o hb hn
      rw [L4.2 b (lt_of_holds hb) fun hm => by
        obtain ⟨fs, e⟩ := CF3.regs.kind hm; rw [e] at hb; exact hn _ (Option.some.inj hb).symm, hb]
    have hM4 := old hM3 (by simp [MachineRec.obj])
    have hl4 := old hl3 (by simp)
    have k4 : setIndex h4 (.ref M.frames) (.int ((rest.length : Nat) : Int)) (.ref ca) = .ok h4 := by
      have hk : rest.length < A.length := (List.getElem?_eq_some_iff.1 hca).1
      simp only [setIndex, getList_ref, setList_ref, hl4, listOf_list, ok_bind, position, List.length_map]
      rw [if_pos ⟨by omega, by omega⟩]
      have : (A.map Val.ref).set rest.length (.ref ca) = A.map .ref := by
        rw [← List.map_set]; congr 1
        apply List.ext_getElem? fun i => ?_
        by_cases hi : rest.length = i
        · subst hi; simp [hk]; exact (by simpa [hk] using hca.symm)
        · rw [List.getElem?_set_ne hi]
      simp only [ok_bind, Int.toNat_ofNat, this, set_same hl4]
    let M' : MachineRec := { M with depth := M.depth - 1, nextId := M.nextId, steps := M.steps + 1 }
    refine ⟨h4.set m M'.obj, ?_, ?_⟩
    · simp only [Runs', callDispatch, ccam_call_machine_step, List.drop_succ_cons, List.drop_zero,
        MachineRec.obj, frameObj, MachineRec.count, unwindOk, readBoolResult, M', writeText, regObj, tyCode] at *
      run_source [op_call, op_ret, op_ret_void, hM, hfr, hia, f1, f2, h1f, h1s, hM1, hfr1, hia1, hfo1, hu, hn,
        hM2, hfr2, hM3, hfr3, holds_set hM3, set_same hM3, type_int, type_bool, ret_int_const, ret_bool_const,
        decide_true, ht, retCode, e2, rd, g1, e3, e4, k1, hd, Option.isSome_some, hco, hcl, List.length_map,
        c1, c2, hro, hrg, hw, hl3, k4, hM4]
    · have hs' : step P lim s = .cont { s with top := { caller with regs := setReg caller.regs d (.bool x) }, rest := rest, steps := s.steps + 1 } := by
        simp [step, hst, T.frame.func, hi, Compiler.Ccam.exec, doReturn, hrest, e', hd, hg, hwr]
      rw [hs']
      have K5 : Later h (h4.set m M'.obj) (Touched m M.frames ca (as rest.length)) :=
        ((L3.mono fun _ e => .inl e).trans (L4.mono fun _ e => .inr (.inr (.inr e)))).trans
          (later_set _ _ (.inl rfl))
      have sm : ∀ {b : Nat} {o : Obj}, h4[b]? = some o → (∀ fs, o ≠ .struct "CCAMCallMachine" fs) → m ≠ b := by
        rintro b o hb hn rfl; rw [hM4] at hb; exact hn _ (Option.some.inj hb).symm
      refine ⟨M', A, as, _, _, _, _, R.pop (caller := caller) (regs := setReg caller.regs d (.bool x))
        (g := g) (cid := cid) (cr := cr) (cdd := cdd) hrest hca K5 ?_ ?_ (holds_set hM4 _)⟩
      · rw [holds_set_ne hl4 (sm hl4 (by simp)), R.list]
      · have ho4 := old hco (by simp [frameObj])
        exact ⟨CF.func, holds_set_ne ho4 (sm ho4 (by simp [frameObj])),
          CR4.set _ (sm CR4.list (by simp)) (fun hm => by
            obtain ⟨fs, e⟩ := CR4.kind hm; exact sm e (by simp) rfl), CF.dest, CF.other, CF.pos⟩

end CapstanVerification.Source
