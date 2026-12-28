import CapstanVerification.Source.DirectJumps

/-!
The direct backend's own source, fourth part: the body of its loop over the instructions of a function. For each
instruction it writes the step charge and then the code that `Direct.body` says.
-/

set_option maxHeartbeats 1600000

namespace CapstanVerification.Source

open Evaluator Compiler
open Compiler.Direct (Byte bytes le16 le32 le64 n32 le64n)
open Compiler.Ccam (InRange)

/-! ### The parts of the function -/

/-- The statements inside a statement. -/
def Stmt.inside : Stmt → List Stmt
  | .block a => a
  | .loop _ b _ => b
  | _ => []

def nthInside (l : List Stmt) (i : Nat) : List Stmt := (l.getD i .cont).inside

/-- The body of the loop over the functions. -/
def funcStmts : List Stmt := nthInside (nthInside ccam_direct_elf_with_record.body 23) 1

/-- The body of the loop over the instructions. -/
def instrStmts : List Stmt := nthInside (nthInside funcStmts 6) 1

/-! ### Label numbers -/

/-- The number of the first label of function `k`. -/
def base (fs : List RawFunc) (k : Nat) : Nat := ((fs.take k).map fun f => f.code.length + 4).sum

theorem base_succ {fs : List RawFunc} {k : Nat} {f : RawFunc} (h : fs[k]? = some f) :
    base fs (k + 1) = base fs k + (f.code.length + 4) := by
  simp only [base, List.take_succ, h, Option.toList_some, List.map_append, List.map_cons, List.map_nil, Compiler.sum_append,
    List.sum_cons, List.sum_nil, Nat.add_zero]

theorem base_le (fs : List RawFunc) {j k : Nat} (h : j ≤ k) : base fs j ≤ base fs k := by
  induction k with
  | zero => rw [Nat.le_zero.1 h]; exact Nat.le_refl _
  | succ k ih =>
    rcases Nat.lt_or_eq_of_le h with h1 | rfl
    · refine Nat.le_trans (ih (by omega)) ?_
      cases hf : fs[k]? with
      | none => simp [base, List.take_succ, hf]
      | some f => rw [base_succ hf]; omega
    · exact Nat.le_refl _

theorem base_ge (fs : List RawFunc) : ∀ k, k ≤ fs.length → 4 * k ≤ base fs k
  | 0, _ => Nat.zero_le _
  | k + 1, h => by
    have := base_ge fs k (by omega)
    rw [base_succ (List.getElem?_eq_getElem (show k < fs.length by omega))]; omega

/-- The number of a label. -/
def labId (fs : List RawFunc) : Direct.Lab → Nat
  | .instr k pc => base fs k + pc
  | .trap k t => base fs k + (match fs[k]? with | some f => f.code.length | none => 0) + t

/-! ### The state between instructions -/

/-- What stays the same while the functions are translated. -/
structure Setting where
  C : Cells
  fl : Nat
  ef : Nat
  bl : Nat
  vl : Nat
  as : List Nat
  fs : List RawFunc
  entry : Nat
  o : Direct.Options
  b1 : Bool
  b2 : Bool

abbrev Setting.P (S : Setting) : Ccam.Program := decode S.fs S.entry

structure Setting.Good (S : Setting) : Prop where
  prog : ProgIs S.C.h0 S.fl S.as S.fs
  ok : ProgOk S.fs S.entry
  plain : Plain S.fs
  bases : listOf S.C.h0[S.bl]? = .ok (((List.range S.fs.length).map (base S.fs)).map fun k => .int (k : Nat))
  total : base S.fs S.fs.length ≤ 256
  budget : S.o.budget < 2 ^ 31
  regs : ∀ f ∈ S.fs, f.types.length ≤ Direct.slots S.P
  slots : Direct.slots S.P ≤ 256
  name : ∀ f ∈ S.fs, Latin f.name ∧ f.name.length ≤ 2 ^ 30

/-- The variables outside the loop over the functions. -/
def Setting.env (S : Setting) : Env :=
  [("slot_offset", .int (Direct.off S.P : Nat)), ("symbols", .ref S.C.s), ("code", .ref S.C.c), ("fixups", .ref S.C.x),
   ("valid", .ref S.vl), ("frame_slots", .int (Direct.slots S.P : Nat)), ("labels", .int (base S.fs S.fs.length : Nat)),
   ("bases", .ref S.bl), ("calls", .bool (Direct.calls S.P)), ("void_record_entry", .bool S.b2), ("integer_entry", .bool S.b1),
   ("entry_function", .ref S.ef), ("functions", .ref S.fl), ("entry", .int S.entry), ("max_steps", .int S.o.budget),
   ("record", .bool S.o.record)]

/-- The variables inside it, for function `k`, whose record is at `a`. -/
def Setting.funcEnv (S : Setting) (k a : Nat) (f : RawFunc) : Env :=
  [("depth", .int (base S.fs k + f.code.length + 3 : Nat)), ("fuel", .int (base S.fs k + f.code.length + 2 : Nat)),
   ("divzero", .int (base S.fs k + f.code.length + 1 : Nat)), ("overflow", .int (base S.fs k + f.code.length : Nat)),
   ("base", .int (base S.fs k : Nat)), ("fn", .ref a), ("function_index", .int k)] ++ S.env

theorem goes_cont (k Q) (env : Env) (h : Heap) : Goes k Q (.cont, env, h) = Q (.cont, env, h) := id rfl

section
variable {glob : String → R Val} {call : String → List Val → Heap → R (Val × Heap)} {n : Nat}
variable {env : Env} {h : Heap} {rest : List Stmt} {Q : Flow × Env × Heap → Prop}

theorem step_skip {e : Expr} {a : List Stmt} (he : evalE glob call env e h = .ok (.bool false, h))
    (H : Ok (execs glob call n rest env h) Q) : Ok (execs glob call n (.ite e a [] :: rest) env h) Q := by
  refine step_ite he ?_
  simp only [Bool.false_eq_true, if_false, execs_nil, ok_ok, left_eq, Nat.sub_self, List.drop_zero, goes_next]; exact H

theorem step_then {e : Expr} {a b : List Stmt} (he : evalE glob call env e h = .ok (.bool true, h))
    (H : Ok (execs glob call n a env h) (Left env.length (Goes (execs glob call n rest) Q))) :
    Ok (execs glob call n (.ite e a b :: rest) env h) Q := step_ite he (by simpa only [if_true] using H)

theorem step_else {e : Expr} {a b : List Stmt} (he : evalE glob call env e h = .ok (.bool false, h))
    (H : Ok (execs glob call n b env h) (Left env.length (Goes (execs glob call n rest) Q))) :
    Ok (execs glob call n (.ite e a b :: rest) env h) Q := step_ite he (by simpa only [if_false, Bool.false_eq_true] using H)

/-- A choice after which both branches go on in the same way. -/
theorem step_join {e : Expr} {a b : List Stmt} {t : Bool} (M : Heap → Prop) (he : evalE glob call env e h = .ok (.bool t, h))
    (A : Ok (execs glob call n (if t then a else b) env h)
      fun y => y.1 = .next ∧ y.2.1.drop (y.2.1.length - env.length) = env ∧ M y.2.2)
    (H : ∀ h', M h' → Ok (execs glob call n rest env h') Q) : Ok (execs glob call n (.ite e a b :: rest) env h) Q := by
  refine step_ite he (A.mono ?_)
  rintro ⟨_, e', h'⟩ ⟨rfl, h2, h3⟩
  simp only at h2 h3
  rw [left_eq, goes_next, h2]; exact H _ h3

theorem step_cont (H : Q (.cont, env, h)) : Ok (execs glob call n (.cont :: rest) env h) Q := by
  rw [execs_cons]
  simp only [exec, ok_andThen, ok_ok, goes_cont]; exact H

variable {C : Cells} {T : List Tok} {Y : List (Nat × Nat)}

theorem em_lit {k : Nat} (hk : k < 256) (hx : get env "code" = some (.ref C.c)) (E : Em C T Y h)
    (H : ∀ h', Em C (T ++ toks (bytes [k])) Y h' → Ok (execs glob call n rest env h') Q) :
    Ok (execs glob call n (.expr (.push (.var "code") (.int k)) :: rest) env h) Q :=
  E.sink'.lit hk hx E.start fun _ E => H _ E

theorem em_call {f : String} {args : List Expr} {vs : List Val} {l : List Byte} (hf : Writes f C.c vs l)
    (E : Em C T Y h) (ha : evalArgs (globVal program n) (callN program n) env args h = .ok (.ref C.c :: vs, h))
    (H : ∀ h', Em C (T ++ toks l) Y h' → Ok (execs (globVal program n) (callN program n) n rest env h') Q) :
    Ok (execs (globVal program n) (callN program n) n (.expr (.call f args) :: rest) env h) Q :=
  E.sink'.call l hf E.start ha fun _ E => H _ E

theorem em_f4 {e : Expr} (k : Nat) (hx : get env "code" = some (.ref C.c))
    (he : evalE (globVal program n) (callN program n) env e h = .ok (.int k, h)) (hk : k < 4294967296) (E : Em C T Y h)
    (H : ∀ h', Em C (T ++ toks (n32 k)) Y h' → Ok (execs (globVal program n) (callN program n) n rest env h') Q) :
    Ok (execs (globVal program n) (callN program n) n
      (.expr (.call "native_elf_field" [(.var "code"), e, (.int 4)]) :: rest) env h) Q :=
  E.sink'.f4 k hx he hk E.start fun _ E => H _ E
end

macro "epush" : tactic => `(tactic| refine em_lit (by decide) rfl (by assumption) fun _ _ => ?_)

theorem add_fit {a b : Nat} (h : a + b ≤ 10000000) : fit ((a : Int) + b) = .ok (.int ((a + b : Nat) : Int)) := by
  rw [fits (by omega) (by omega)]; rfl

/-- A symbol: the place of a label. -/
theorem step_sym {n : Nat} {env : Env} {h : Heap} {rest : List Stmt} {Q : Flow × Env × Heap → Prop} {C : Cells} {T : List Tok}
    {Y : List (Nat × Nat)} {e : Expr} (i : Nat) (E : Em C T Y h) (h1 : get env "code" = some (.ref C.c))
    (h2 : get env "symbols" = some (.ref C.s)) (he : evalE (globVal program n) (callN program n) env e h = .ok (.int i, h))
    (H : ∀ h', Em C T (Y ++ [(i, (zeroed T).length)]) h' → Ok (execs (globVal program n) (callN program n) n rest env h') Q) :
    Ok (execs (globVal program n) (callN program n) n
      (.expr (.push (.var "symbols") (.new "NativeSymbol" [("id", e), ("offset", (.len (.var "code")))])) :: rest) env h) Q := by
  obtain ⟨xs, e1, H1⟩ := E.sym.push (o := symObj (i, (zeroed T).length)) (sym_structs _)
  run_source [h1, h2, he, E.code, List.length_map, holds_append e1]
  have G : Grows h _ := grows_append h [symObj (i, (zeroed T).length)]
  refine H _ ⟨(E.grows.trans G).set C.new.2.2 _, holds_set_ne (G _ _ E.code) (Ne.symm C.ne.2.1), ?_, ?_⟩
  · refine E.fix.keep (fun o e => holds_set_ne (G _ _ e) (Ne.symm C.ne.2.2)) fun a o e ho => ?_
    obtain ⟨m, fs, rfl⟩ := fix_structs _ o ho
    refine holds_set_ne (G _ _ e) fun hxa => ?_
    rw [← hxa, e1] at e; cases e
  · rw [List.map_append]; exact H1

attribute [local irreducible] execs exec Ok callN

/-! ### The call site of an instruction -/

theorem direct_site_ok {h : Heap} {a pc : Nat} {q : Places} {f : RawFunc} {s : RawSite} (I : FuncIs h a q f)
    (hs : f.sites.find? (fun s : RawSite => decide (s.pc = (pc : Int))) = some s) (n : Nat) :
    Ok (callN program n "ccam_direct_call_site" [.ref a, .int pc] h) fun x =>
      x.2 = h ∧ ∃ b, x.1 = .ref b ∧ ∀ h', FuncIs h' a q f → SiteIs h' b s := by
  refine ok_call (g := ccam_direct_call_site) rfl rfl (fun n => ?_) n
  simp only [ccam_direct_call_site]
  run_ok []
  refine ok_loop (fun e h' => h' = h ∧ ∃ i : Nat, e = [("i", .int i), ("fn", .ref a), ("pc", .int pc)] ∧
    ∀ (j : Nat) s, j < i → f.sites[j]? = some s → s.pc ≠ pc) ?_ _ _ _ ⟨rfl, 0, rfl, by omega⟩
  rintro _ h' ⟨e, i, rfl, hi⟩
  cases e
  run_ok [I.sl, I.sites, List.length_map, Val.bool.injEq, decide_eq_false_iff_not, decide_eq_true_eq]
  refine ⟨fun h1 => ?_, fun h1 => ?_⟩
  · exfalso
    obtain ⟨j, hj⟩ := List.getElem?_of_mem (List.mem_of_find?_eq_some hs)
    have hp := List.find?_some hs
    have := (List.getElem?_eq_some_iff.1 hj).1
    have := I.count
    exact hi j s (by omega) hj (by simpa using hp)
  · have h2 : i < q.ss.length := by omega
    obtain ⟨t, ht, S⟩ := I.siteAt h2
    have hx := index_map .ref 0 I.sites i
    rw [if_pos (by omega), Int.toNat_ofNat] at hx
    run_ok [I.sl, hx, S.pc]
    refine ⟨fun h3 => ?_, fun h3 => ?_⟩
    · refine ⟨_, rfl, ?_⟩
      have : f.sites.find? (fun s : RawSite => decide (s.pc = (pc : Int))) = some t := by
        obtain ⟨hl, he⟩ := List.getElem?_eq_some_iff.1 ht
        rw [List.find?_eq_some_iff_getElem]
        refine ⟨by simpa using h3, i, hl, he, fun j hj => ?_⟩
        simpa using hi j _ hj (List.getElem?_eq_getElem (by omega))
      rw [this] at hs; cases hs
      exact fun h' I' => I'.site i _ _ (by simp [h2]) ht
    · refine fun _ => ⟨i + 1, rfl, fun j s' hj hs' => ?_⟩
      rcases Nat.lt_succ_iff_lt_or_eq.1 hj with h4 | rfl
      · exact hi j s' h4 hs'
      · rw [ht] at hs'; cases hs'; exact h3

theorem passArgs_snoc (P : Ccam.Program) (a : Nat) : ∀ (as : List Nat) (i : Nat), Direct.passArgs P i (as ++ [a]) =
    Direct.passArgs P i as ++ (Direct.slot true 0 (Direct.slots P + Direct.off P + a) ++ Direct.slot false 0 (i + as.length))
  | [], i => by simp [Direct.passArgs]
  | b :: as, i => by
    simp only [List.cons_append, Direct.passArgs, passArgs_snoc P a as (i + 1), List.append_assoc, List.length_cons,
      show i + 1 + as.length = i + (as.length + 1) by omega]

/-! ### The step charge -/

/-- The statements of the loop's body after the step charge. -/
def opStmts : List Stmt := instrStmts.drop 11

/-- The instruction at `pc` of function `k`, whose translation starts at the code `T`. -/
structure At (S : Setting) (k a pc : Nat) (q : Places) (f : RawFunc) (r : RawInstr) : Prop where
  good : S.Good
  here : S.fs[k]? = some f
  func : FuncIs S.C.h0 a q f
  code : f.code[pc]? = some r

/-- What the loop's body does: it writes the code `t`, and ends with `next` or `continue`. -/
def Wrote (S : Setting) (env : Env) (T : List Tok) (Y : List (Nat × Nat)) (y : Flow × Env × Heap) : Prop :=
  (y.1 = .next ∨ y.1 = .cont) ∧ y.2.1 = env ∧ Em S.C T Y y.2.2

section
variable {S : Setting} {k a pc : Nat} {q : Places} {f : RawFunc} {r : RawInstr} {T : List Tok} {Y : List (Nat × Nat)}

theorem At.ins (I : At S k a pc q f r) {h : Heap} (G : Grows S.C.h0 h) : InstrIs h (q.as.getD pc 0) r := by
  have C := (I.func.grow G).code
  have h1 := (List.getElem?_eq_some_iff.1 I.code).1
  have h2 := C.length
  obtain ⟨r', hr', I'⟩ := C.at (i := pc) (by omega)
  rw [Int.toNat_ofNat] at hr' I'
  rw [I.code] at hr'; cases hr'; exact I'

theorem At.index (I : At S k a pc q f r) {h : Heap} (G : Grows S.C.h0 h) :
    getIndex h (.ref q.il) (.int pc) = .ok (.ref (q.as.getD pc 0)) := by
  have h1 := (List.getElem?_eq_some_iff.1 I.code).1
  have h2 := (I.func.grow G).code.length
  rw [index_map .ref 0 (I.func.grow G).code.list, if_pos (by omega), Int.toNat_ofNat]

theorem At.label (I : At S k a pc q f r) : base S.fs k + f.code.length + 4 ≤ 256 ∧ pc < f.code.length := by
  refine ⟨?_, (List.getElem?_eq_some_iff.1 I.code).1⟩
  have h1 := base_succ I.here
  have h2 := base_le S.fs (Nat.succ_le_of_lt (List.getElem?_eq_some_iff.1 I.here).1)
  have := I.good.total
  rw [Nat.succ_eq_add_one] at h2
  omega

theorem At.trap (I : At S k a pc q f r) (t : Fin 4) : labId S.fs (.trap k t) = base S.fs k + f.code.length + t := by
  simp only [labId, I.here]

theorem charge_ok (I : At S k a pc q f r) {n : Nat} {h : Heap} (E : Em S.C T Y h) {T' Y'}
    (H : ∀ h', Em S.C (T ++ flat (labId S.fs) (Direct.charge S.o k pc)) (Y ++ [(labId S.fs (.instr k pc), (zeroed T).length)]) h' →
      Ok (execs (globVal program n) (callN program n) n opStmts
        (("op", .int r.op) :: ("ins", .ref (q.as.getD pc 0)) :: ("pc", .int pc) :: S.funcEnv k a f) h')
        (Left (("pc", .int pc) :: S.funcEnv k a f).length (Wrote S (("pc", .int pc) :: S.funcEnv k a f) T' Y'))) :
    Ok (execs (globVal program n) (callN program n) n instrStmts (("pc", .int pc) :: S.funcEnv k a f) h)
      (Left (("pc", .int pc) :: S.funcEnv k a f).length (Wrote S (("pc", .int pc) :: S.funcEnv k a f) T' Y')) := by
  have hl := I.label
  simp only [opStmts] at H
  simp only [instrStmts, funcStmts, nthInside, Stmt.inside, ccam_direct_elf_with_record, List.getD_cons_succ, List.getD_cons_zero,
    List.drop_succ_cons, List.drop_zero, Setting.funcEnv, Setting.env, List.cons_append, List.nil_append] at H ⊢
  refine step_decl (by ev [(I.func.grow E.grows).il, I.index E.grows]) ?_
  refine step_decl (by ev [(I.ins E.grows).op]) ?_
  refine step_sym (labId S.fs (.instr k pc)) E rfl rfl (by ev [add_fit (a := base S.fs k) (b := pc) (by omega)]) fun _ E => ?_
  refine step_join (Em S.C (T ++ toks (if S.o.record then bytes [65, 186] ++ n32 pc else []))
      (Y ++ [(labId S.fs (.instr k pc), (zeroed T).length)])) (t := S.o.record) (by ev []) ?_ fun _ E => ?_
  · cases hr : S.o.record
    all_goals simp only [if_true, if_false, Bool.false_eq_true]
    · fin
      exact ⟨trivial, trivial, E.start⟩
    · epush; epush
      refine em_f4 pc rfl (by ev []) (by omega) (by assumption) fun _ _ => ?_
      fin
      exact ⟨trivial, trivial, Em.eq (by assumption) (by simp [toks, bytes])⟩
  epush; epush; epush
  refine step_code (fixup_ok 132 (labId S.fs (.trap k Direct.codeFuel)) (by decide)) (by assumption) (by rw [I.trap]; ev []) fun _ E => ?_
  epush; epush; epush
  refine H _ (Em.eq (by assumption) ?_)
  simp [Direct.charge, Direct.jcc, flat, toks, bytes]
end

/-! ### The instructions -/

/-- The statements after the step charge write the code of the instruction `c`. -/
def Steps (S : Setting) (k a pc : Nat) (q : Places) (f : RawFunc) (r : RawInstr) (c : Direct.CInstr) : Prop :=
  ∀ n, 1 ≤ n → ∀ h T Y, Em S.C T Y h → Ok (execs (globVal program n) (callN program n) n opStmts
      (("op", .int r.op) :: ("ins", .ref (q.as.getD pc 0)) :: ("pc", .int pc) :: S.funcEnv k a f) h)
    (Left (("pc", .int pc) :: S.funcEnv k a f).length (Wrote S (("pc", .int pc) :: S.funcEnv k a f)
      (T ++ flat (labId S.fs) (Direct.body S.P S.o k (decodeFunc f) c)) Y))

syntax "op_start" : tactic
set_option hygiene false in
macro_rules
  | `(tactic| op_start) => `(tactic| (
      intro n hn h T Y E
      have hl := I.label
      have hr1 := I.good.regs f (List.mem_of_getElem? I.here)
      have hr2 := I.good.slots
      have hof : Direct.off S.P ≤ 1 := by unfold Direct.off; split <;> omega
      have hbud := I.good.budget
      have hn0 : 0 < n := hn
      simp only [opStmts, instrStmts, funcStmts, nthInside, Stmt.inside, ccam_direct_elf_with_record, List.getD_cons_succ,
        List.getD_cons_zero, List.drop_succ_cons, List.drop_zero, Setting.funcEnv, Setting.env, List.cons_append, List.nil_append]))

macro "fin'" : tactic => `(tactic| simp only [execs_nil, ok_ok, left_eq, goes_next, goes_ret, goes_cont,
  List.length_cons, List.length_nil, List.zip_cons_cons, List.zip_nil_right, Nat.sub_self, Nat.add_sub_cancel_left,
  List.drop_zero, List.drop_succ_cons, Nat.reduceAdd, Nat.reduceSub])

/-- A condition that compares the instruction's number. -/
syntax "op_is" : tactic
set_option hygiene false in
macro_rules
  | `(tactic| op_is) => `(tactic| ev [op, g_op_jump hn0, g_op_trap hn0, g_op_call hn0, g_op_ret_void hn0, g_op_const_i hn0,
      g_op_const_b hn0, g_op_move hn0, g_op_ret hn0, g_op_branch hn0, g_op_not_b hn0])

syntax "op_done" : tactic
macro_rules
  | `(tactic| op_done) => `(tactic| (
      refine ⟨by first | exact .inl rfl | exact .inr rfl, rfl, Em.eq (by assumption) ?_⟩
      simp [Direct.body, Direct.jcc, Direct.jmp, Direct.call, flat, toks, bytes, flat_append]))

section
variable {S : Setting} {k a pc : Nat} {q : Places} {f : RawFunc} {r : RawInstr}

/-- `ccam_direct_slot(code, load, reg, slot_offset + e);` -/
syntax "op_slot" term:max term:max term:max "[" Lean.Parser.Tactic.simpLemma,* "]" : tactic
set_option hygiene false in
macro_rules
  | `(tactic| op_slot $load $reg $x [$ls,*]) => `(tactic| (
      refine em_call (slot_ok S.C.c $load $reg (Direct.off S.P + $x) (by omega) (by omega)) (by assumption)
        (by ev [$ls,*, add_fit (a := Direct.off S.P) (b := $x) (by omega)]) fun _ E => ?_))

theorem instr_constI (I : At S k a pc q f r) (op : r.op = 1) {d : Nat} (hd : r.dst = d) (bd : d < f.types.length) :
    Steps S k a pc q f r (.constI d r.value) := by
  op_start
  iterate 4 refine step_skip (by op_is) ?_
  refine step_then (by op_is) ?_
  refine em_call (movabs_ok S.C.c 0 r.value (by omega)) E (by ev [(I.ins E.grows).value]) fun _ E => ?_
  fin'
  op_slot false 0 d [(I.ins E.grows).dst, hd]
  fin'
  op_done

theorem instr_constB (I : At S k a pc q f r) (op : r.op = 2) {d : Nat} (hd : r.dst = d) (bd : d < f.types.length) :
    Steps S k a pc q f r (.constB d r.bool) := by
  op_start
  iterate 4 refine step_skip (by op_is) ?_
  refine step_else (by op_is) ?_
  refine step_then (by op_is) ?_
  refine step_decl (by ev []) ?_
  refine step_ite (t := r.bool) (by ev [(I.ins E.grows).bool]) ?_
  cases hb : r.bool
  case' true =>
    simp only [if_true]
    refine step_assign (by ev []) rfl ?_
    fin'
    refine em_call (movabs_ok S.C.c 0 1 (by omega)) E (by ev []) fun _ E => ?_
  case' false =>
    simp only [if_false, Bool.false_eq_true]
    fin'
    refine em_call (movabs_ok S.C.c 0 0 (by omega)) E (by ev []) fun _ E => ?_
  all_goals
    fin'
    op_slot false 0 d [(I.ins E.grows).dst, hd]
    fin'
    op_done

theorem instr_move (I : At S k a pc q f r) (op : r.op = 16) {d : Nat} (hd : r.dst = d) (bd : d < f.types.length)
    {l : Nat} (hl' : r.src = l) (bl : l < f.types.length) : Steps S k a pc q f r (.move d l) := by
  op_start
  iterate 4 refine step_skip (by op_is) ?_
  refine step_else (by op_is) ?_
  refine step_else (by op_is) ?_
  refine step_decl (by ev [(I.ins E.grows).lhs]) ?_
  refine step_then (by op_is) ?_
  refine step_assign (by ev [(I.ins E.grows).src]) rfl ?_
  fin'
  op_slot true 0 l [hl']
  iterate 2 refine step_skip (by op_is) ?_
  refine step_else (by op_is) ?_
  refine step_skip (by op_is) ?_
  fin'
  op_slot false 0 d [(I.ins E.grows).dst, hd]
  fin'
  op_done

theorem instr_not (I : At S k a pc q f r) (op : r.op = 10) {d : Nat} (hd : r.dst = d) (bd : d < f.types.length)
    {l : Nat} (hl' : r.lhs = l) (bl : l < f.types.length) : Steps S k a pc q f r (.notB d l) := by
  op_start
  iterate 4 refine step_skip (by op_is) ?_
  refine step_else (by op_is) ?_
  refine step_else (by op_is) ?_
  refine step_decl (by ev [(I.ins E.grows).lhs]) ?_
  refine step_skip (by op_is) ?_
  op_slot true 0 l [hl']
  iterate 2 refine step_skip (by op_is) ?_
  refine step_then (by op_is) ?_
  epush; epush; epush
  fin'
  op_slot false 0 d [(I.ins (Em.grows (by assumption))).dst, hd]
  fin'
  op_done

theorem instr_arith (I : At S k a pc q f r) (g : Ccam.ArithOp) (op : r.op = arithCode g) {d : Nat} (hd : r.dst = d)
    (bd : d < f.types.length) {l u : Nat} (hl' : r.lhs = l) (bl : l < f.types.length) (hu : r.rhs = u) (bu : u < f.types.length) :
    Steps S k a pc q f r (.arith g d l u) := by
  have ha := arith_ok (labId S.fs) k g
  rw [I.trap, I.trap, ← op] at ha
  op_start
  cases g
  all_goals
    simp only [arithCode] at op
    iterate 4 refine step_skip (by op_is) ?_
    refine step_else (by op_is) ?_
    refine step_else (by op_is) ?_
    refine step_decl (by ev [(I.ins E.grows).lhs]) ?_
    refine step_skip (by op_is) ?_
    op_slot true 0 l [hl']
    iterate 2 refine step_skip (by op_is) ?_
    refine step_else (by op_is) ?_
    refine step_then (by op_is) ?_
    op_slot true 1 u [(I.ins E.grows).rhs, hu]
    refine step_code ha E (by ev []) fun _ E => ?_
    fin'
    op_slot false 0 d [(I.ins E.grows).dst, hd]
    fin'
    op_done

theorem instr_cmp (I : At S k a pc q f r) (g : Ccam.CmpOp) (op : r.op = cmpCode g) {d : Nat} (hd : r.dst = d)
    (bd : d < f.types.length) {l u : Nat} (hl' : r.lhs = l) (bl : l < f.types.length) (hu : r.rhs = u) (bu : u < f.types.length) :
    Steps S k a pc q f r (.cmp g d l u) := by
  have ha := compare_ok g (base S.fs k + f.code.length) (base S.fs k + f.code.length + 1)
  rw [← op] at ha
  op_start
  cases g
  all_goals
    simp only [cmpCode] at op
    iterate 4 refine step_skip (by op_is) ?_
    refine step_else (by op_is) ?_
    refine step_else (by op_is) ?_
    refine step_decl (by ev [(I.ins E.grows).lhs]) ?_
    refine step_skip (by op_is) ?_
    op_slot true 0 l [hl']
    iterate 2 refine step_skip (by op_is) ?_
    refine step_else (by op_is) ?_
    refine step_then (by op_is) ?_
    op_slot true 1 u [(I.ins E.grows).rhs, hu]
    refine step_code ha E (by ev []) fun _ E => ?_
    fin'
    op_slot false 0 d [(I.ins E.grows).dst, hd]
    fin'
    op_done

theorem instr_jump (I : At S k a pc q f r) (op : r.op = 11) {t : Nat} (ht : r.target = t) (bt : t < f.code.length) :
    Steps S k a pc q f r (.jump t) := by
  op_start
  refine step_then (by op_is) ?_
  refine step_code (jump_ok (labId S.fs (.instr k t))) E
    (by ev [(I.ins E.grows).target, ht, add_fit (a := base S.fs k) (b := t) (by omega)]) fun _ E => ?_
  refine step_cont ?_
  fin'
  op_done

theorem instr_branch (I : At S k a pc q f r) (op : r.op = 12) {l : Nat} (hl' : r.lhs = l) (bl : l < f.types.length)
    {t e : Nat} (ht : r.ifTrue = t) (bt : t < f.code.length) (he : r.ifFalse = e) (be : e < f.code.length) :
    Steps S k a pc q f r (.branch l t e) := by
  op_start
  iterate 4 refine step_skip (by op_is) ?_
  refine step_else (by op_is) ?_
  refine step_else (by op_is) ?_
  refine step_decl (by ev [(I.ins E.grows).lhs]) ?_
  refine step_skip (by op_is) ?_
  op_slot true 0 l [hl']
  refine step_skip (by op_is) ?_
  refine step_then (by op_is) ?_
  epush; epush
  refine em_lit (by decide) rfl (by assumption) fun _ E => ?_
  refine step_code (fixup_ok 133 (labId S.fs (.instr k t)) (by decide)) E
    (by ev [(I.ins E.grows).ifTrue, ht, add_fit (a := base S.fs k) (b := t) (by omega)]) fun _ E => ?_
  refine step_code (jump_ok (labId S.fs (.instr k e))) E
    (by ev [(I.ins E.grows).ifFalse, he, add_fit (a := base S.fs k) (b := e) (by omega)]) fun _ E => ?_
  refine step_cont ?_
  fin'
  op_done

theorem reason_latin {s : String} (H : Ccam.reasonOk s = true) : Latin s ∧ s.length ≤ 64 := by
  unfold Ccam.reasonOk at H
  have le : ∀ {a b : Char}, a ≤ b → a.toNat ≤ b.toNat := fun h => h
  split at H
  · cases H
  · rename_i c cs e
    simp only [Bool.and_eq_true, decide_eq_true_eq, List.all_eq_true, Bool.or_eq_true, beq_iff_eq] at H
    obtain ⟨⟨⟨-, h2⟩, h3⟩, h4⟩ := H
    constructor
    · intro x hx
      rw [e] at hx
      rcases List.mem_cons.1 hx with rfl | hx
      · exact Nat.lt_of_le_of_lt (le h2) (by decide)
      · rcases h4 x hx with (⟨-, h⟩ | ⟨-, h⟩) | rfl
        · exact Nat.lt_of_le_of_lt (le h) (by decide)
        · exact Nat.lt_of_le_of_lt (le h) (by decide)
        · decide
    · show s.toList.length ≤ 64
      rw [e, List.length_cons]; omega

theorem instr_trap (I : At S k a pc q f r) (op : r.op = 15) : Steps S k a pc q f r (.trap r.reason) := by
  have hk : KindOk (.trap 8 k f.name r.reason) := by
    have h1 := (List.getElem?_eq_some_iff.1 I.here).1
    have h2 := base_ge S.fs _ (Nat.le_refl _)
    have h3 := I.good.total
    have h4 := I.good.name f (List.mem_of_getElem? I.here)
    have h5 : Latin r.reason ∧ r.reason.length ≤ 2 ^ 30 := by
      have h6 := (I.good.ok.bodies f (List.mem_of_getElem? I.here)).single.instrs r.static
        (List.mem_map.2 ⟨r, List.mem_of_getElem? I.code, rfl⟩)
      rw [RawInstr.static, if_neg (by omega)] at h6
      have h7 : Ccam.reasonOk r.reason = true := by
        unfold InstrGood at h6; simp only [op] at h6; simpa using h6
      exact ⟨(reason_latin h7).1, by have := (reason_latin h7).2; omega⟩
    exact ⟨by decide, by omega, h4.1, h5.1, h4.2, h5.2⟩
  op_start
  refine step_skip (by op_is) ?_
  refine step_then (by op_is) ?_
  refine step_ite (t := S.o.record) (by ev []) ?_
  cases hr : S.o.record
  all_goals simp only [if_true, if_false, Bool.false_eq_true]
  · refine em_call (exit_ok S.C.c 72 (by decide)) E (by ev []) fun _ E => ?_
    fin'
    refine step_cont ?_
    fin'
    refine ⟨.inr rfl, rfl, Em.eq (by assumption) ?_⟩
    simp [Direct.body, Direct.trapEnd, hr, flat]
  · refine em_call (write_record_ok (budget := S.o.budget) (by omega) hk) E
      (by ev [(I.ins E.grows).reason, (I.func.grow E.grows).name, kindArgs]) fun _ E => ?_
    fin'
    refine step_cont ?_
    fin'
    refine ⟨.inr rfl, rfl, Em.eq (by assumption) ?_⟩
    simp [Direct.body, Direct.trapEnd, hr, flat, decodeFunc]

theorem instr_retVoid (I : At S k a pc q f r) (op : r.op = 14) : Steps S k a pc q f r .retVoid := by
  op_start
  iterate 3 refine step_skip (by op_is) ?_
  refine step_then (by op_is) ?_
  refine step_ite (t := !decide (k = S.entry)) (by ev []; simp [Int.ofNat_inj]) ?_
  have hp : S.P.entry = S.entry := by simp [Setting.P, decode]
  by_cases hk : k = S.entry
  · simp only [decide_eq_true hk, Bool.not_true, if_false, Bool.false_eq_true]
    refine em_call (write_record_ok (budget := S.o.budget) (k := .void) (by omega) trivial) E (by ev [kindArgs]) fun _ E => ?_
    fin'
    refine step_cont ?_
    fin'
    refine ⟨.inr rfl, rfl, Em.eq (by assumption) ?_⟩
    simp [Direct.body, hp, hk, flat]
  · simp only [decide_eq_false hk, Bool.not_false, if_true]
    epush
    fin'
    refine step_cont ?_
    fin'
    refine ⟨.inr rfl, rfl, Em.eq (by assumption) ?_⟩
    simp [Direct.body, hp, hk, flat]

theorem instr_ret (I : At S k a pc q f r) (op : r.op = 13) {l : Nat} (hl' : r.lhs = l) (bl : l < f.types.length) :
    Steps S k a pc q f r (.ret l) := by
  op_start
  iterate 4 refine step_skip (by op_is) ?_
  refine step_else (by op_is) ?_
  refine step_else (by op_is) ?_
  refine step_decl (by ev [(I.ins E.grows).lhs]) ?_
  refine step_skip (by op_is) ?_
  op_slot true 0 l [hl']
  refine step_then (by op_is) ?_
  refine step_ite (t := !decide (k = S.entry)) (by ev []; simp [Int.ofNat_inj]) ?_
  have hp : S.P.entry = S.entry := by simp [Setting.P, decode]
  by_cases hk : k = S.entry
  · simp only [decide_eq_true hk, Bool.not_true, if_false, Bool.false_eq_true]
    refine step_ite (t := S.o.record) (by ev []) ?_
    cases hr : S.o.record
    all_goals simp only [if_true, if_false, Bool.false_eq_true]
    · epush
      refine em_call (write_result_ok S.C.c 8 77 (by decide) (by decide)) (by assumption) (by ev []) fun _ E => ?_
      fin'
      refine step_cont ?_
      fin'
      refine ⟨.inr rfl, rfl, Em.eq (by assumption) ?_⟩
      simp [Direct.body, hp, hk, hr, flat, toks]
    · refine em_call (write_record_ok (budget := S.o.budget) (k := .value) (by omega) trivial) E (by ev [kindArgs]) fun _ E => ?_
      fin'
      refine step_cont ?_
      fin'
      refine ⟨.inr rfl, rfl, Em.eq (by assumption) ?_⟩
      simp [Direct.body, hp, hk, hr, flat, toks]
  · simp only [decide_eq_false hk, Bool.not_false, if_true]
    epush
    fin'
    refine step_cont ?_
    fin'
    refine ⟨.inr rfl, rfl, Em.eq (by assumption) ?_⟩
    simp [Direct.body, hp, hk, flat, toks]

end

end CapstanVerification.Source
