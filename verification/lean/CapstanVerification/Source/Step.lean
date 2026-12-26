import CapstanVerification.Source.Registers

/-!
One step inside a function: `ccam_machine_step` refines the model for every instruction except calls
and returns, which `ccam_call_machine_step` carries out itself (requirements R03.08 and R05.01).
-/

namespace CapstanVerification.Source

open Evaluator Compiler.Ccam

local macro "constant " t:ident x:str v:num " by " c:ident : command =>
  `(theorem $t (n : Nat) : globVal program (n + 1) $x = .ok (.int $v) := by
      simp [globVal, program, const, $c:ident, orStuck, evalE, bind, Except.bind])

constant op_call "CCAM_OP_CALL" 17 by const_CCAM_OP_CALL
constant op_ret "CCAM_OP_RET" 13 by const_CCAM_OP_RET
constant op_ret_void "CCAM_OP_RET_VOID" 14 by const_CCAM_OP_RET_VOID
constant op_emit_bytes "CCAM_OP_EMIT_BYTES" 18 by const_CCAM_OP_EMIT_BYTES
constant op_move "CCAM_OP_MOVE" 16 by const_CCAM_OP_MOVE
constant op_const_i "CCAM_OP_CONST_I" 1 by const_CCAM_OP_CONST_I
constant op_const_b "CCAM_OP_CONST_B" 2 by const_CCAM_OP_CONST_B
constant op_add_i "CCAM_OP_ADD_I" 3 by const_CCAM_OP_ADD_I
constant op_sub_i "CCAM_OP_SUB_I" 4 by const_CCAM_OP_SUB_I
constant op_mul_i "CCAM_OP_MUL_I" 5 by const_CCAM_OP_MUL_I
constant op_div_i "CCAM_OP_DIV_I" 6 by const_CCAM_OP_DIV_I
constant op_rem_i "CCAM_OP_REM_I" 7 by const_CCAM_OP_REM_I
constant op_eq_i "CCAM_OP_EQ_I" 8 by const_CCAM_OP_EQ_I
constant op_lt_i "CCAM_OP_LT_I" 9 by const_CCAM_OP_LT_I
constant op_not_b "CCAM_OP_NOT_B" 10 by const_CCAM_OP_NOT_B
constant op_jump "CCAM_OP_JUMP" 11 by const_CCAM_OP_JUMP
constant op_branch "CCAM_OP_BRANCH" 12 by const_CCAM_OP_BRANCH
constant op_trap "CCAM_OP_TRAP" 15 by const_CCAM_OP_TRAP

/-- The evaluator's `CCAMMachineState`. -/
structure StateRec where
  regs : Nat
  instrs : Nat
  pc : Int
  steps : Int
  maxSteps : Int
  halted : Bool
  hasValue : Bool
  value : Int
  boolValue : Bool
  code : String
  detail : String
  out : Nat
  maxOut : Int

def StateRec.obj (s : StateRec) : Obj := .struct "CCAMMachineState"
  [("registers", .ref s.regs), ("instructions", .ref s.instrs), ("pc", .int s.pc),
   ("steps", .int s.steps), ("max_steps", .int s.maxSteps), ("halted", .bool s.halted),
   ("halt_has_value", .bool s.hasValue), ("halt_value", .int s.value),
   ("halt_bool_value", .bool s.boolValue), ("trap_code", .str s.code), ("trap_detail", .str s.detail),
   ("output_bytes", .ref s.out), ("max_output_bytes", .int s.maxOut)]

/-- The fields of a `CCAMInstruction` that its operation uses. A call's operands are in its call
site. -/
def InstrFields (fs : List (String × Val)) : Instr → Prop
  | .constI d x => get fs "op" = some (.int 1) ∧ get fs "dst" = some (.int d) ∧
      get fs "int_value" = some (.int x)
  | .constB d b => get fs "op" = some (.int 2) ∧ get fs "dst" = some (.int d) ∧
      get fs "bool_value" = some (.bool b)
  | .move d r => get fs "op" = some (.int 16) ∧ get fs "dst" = some (.int d) ∧
      get fs "src" = some (.int r)
  | .arith op d l r => get fs "op" = some (.int (match op with
        | .add => 3 | .sub => 4 | .mul => 5 | .div => 6 | .rem => 7)) ∧
      get fs "dst" = some (.int d) ∧ get fs "lhs" = some (.int l) ∧ get fs "rhs" = some (.int r)
  | .cmp op d l r => get fs "op" = some (.int (match op with | .eq => 8 | .lt => 9)) ∧
      get fs "dst" = some (.int d) ∧ get fs "lhs" = some (.int l) ∧ get fs "rhs" = some (.int r)
  | .notB d r => get fs "op" = some (.int 10) ∧ get fs "dst" = some (.int d) ∧
      get fs "lhs" = some (.int r)
  | .jump t => get fs "op" = some (.int 11) ∧ get fs "target" = some (.int t)
  | .branch c t e => get fs "op" = some (.int 12) ∧ get fs "lhs" = some (.int c) ∧
      get fs "if_true" = some (.int t) ∧ get fs "if_false" = some (.int e)
  | .call .. => get fs "op" = some (.int 17)
  | .ret r => get fs "op" = some (.int 13) ∧ get fs "lhs" = some (.int r)
  | .retVoid => get fs "op" = some (.int 14)
  | .trap reason => get fs "op" = some (.int 15) ∧ get fs "reason" = some (.str reason)

/-- The list at `p` holds the instructions `code`. -/
def CodeAt (h : Heap) (p : Nat) (code : List Instr) : Prop :=
  ∃ is : List Nat, h[p]? = some (.list (is.map .ref)) ∧ is.length = code.length ∧
    ∀ (k a : Nat) (i : Instr), is[k]? = some a → code[k]? = some i →
      ∃ fs, h[a]? = some (.struct "CCAMInstruction" fs) ∧ InstrFields fs i

theorem machine_trap_run (s : StateRec) (code : String) (a n : Nat) (h : Heap)
    (ha : h[a]? = some s.obj) : callN program (n + 1) "ccam_machine_trap" [.ref a, .str code] h =
      .ok (.unit, h.set a { s with halted := true, hasValue := false, code, detail := "" }.obj) := by
  rw [callN_eq program n "ccam_machine_trap" ccam_machine_trap _ _ rfl rfl]
  simp only [ccam_machine_trap, StateRec.obj] at *
  run_source [ha, holds_set ha]

theorem machine_advance_run (s : StateRec) (a n : Nat) (h : Heap) (ha : h[a]? = some s.obj)
    (h0 : 0 ≤ s.pc) (h1 : s.pc < intMax) : callN program (n + 1) "ccam_machine_advance" [.ref a] h =
      .ok (.unit, h.set a { s with pc := s.pc + 1 }.obj) := by
  rw [callN_eq program n "ccam_machine_advance" ccam_machine_advance _ _ rfl rfl]
  simp only [ccam_machine_advance, StateRec.obj] at *
  run_source [ha, holds_set ha, fit_ok (x := s.pc + 1) (by unfold intMin; omega) (by omega)]

/-- `h'` is `h` with new objects, and with changes only where `M` allows. -/
def Later (h h' : Heap) (M : Nat → Prop) : Prop :=
  h.length ≤ h'.length ∧ ∀ a, a < h.length → ¬M a → h'[a]? = h[a]?

theorem Later.trans {h h' h'' M} (H : Later h h' M) (H' : Later h' h'' M) : Later h h'' M :=
  ⟨by have := H.1; have := H'.1; omega, fun a ha hm =>
    (H'.2 a (by have := H.1; omega) hm).trans (H.2 a ha hm)⟩

theorem Later.mono {h h' M M'} (H : Later h h' M) (i : ∀ a, M a → M' a) : Later h h' M' :=
  ⟨H.1, fun a ha hm => H.2 a ha fun h => hm (i a h)⟩

theorem later_append (h l : Heap) (M) : Later h (h ++ l) M :=
  ⟨by simp, fun _ ha _ => List.getElem?_append_left ha⟩

theorem later_set (h : Heap) {a : Nat} (o : Obj) {M : Nat → Prop} (ha : M a) : Later h (h.set a o) M :=
  ⟨by simp, fun b _ hb => List.getElem?_set_ne (by rintro rfl; exact hb ha)⟩

theorem later_write (h : Heap) (as : List Nat) (f regs i v) {M : Nat → Prop} (hM : ∀ a ∈ as, M a) :
    Later h (writeHeap h as f regs i v) M := by
  unfold writeHeap
  split
  · rename_i ha _; exact later_set h _ (hM _ (List.mem_of_getElem? ha))
  · exact ⟨Nat.le_refl _, fun _ _ _ => rfl⟩

/-- What the evaluator is given: a running state at instruction `i`. -/
structure Ready (h : Heap) (st : Nat) (s : StateRec) (as : List Nat) (f : Compiler.Ccam.Func)
    (regs : RegFile) (pc : Nat) (i : Instr) : Prop where
  state : h[st]? = some s.obj
  code : CodeAt h s.instrs f.code
  file : RegsAt h s.regs as f.regTypes regs
  running : s.halted = false
  steps : 0 ≤ s.steps ∧ s.steps < s.maxSteps ∧ s.maxSteps ≤ intMax
  pc_eq : s.pc = pc
  fetch : f.code[pc]? = some i
  small : (f.code.length : Int) ≤ intMax

theorem Ready.instr {h st s as f regs pc i} (R : Ready h st s as f regs pc i) :
    ∃ a fs, getIndex h (.ref s.instrs) (.int s.pc) = .ok (.ref a) ∧
      h[a]? = some (.struct "CCAMInstruction" fs) ∧ InstrFields fs i ∧ a ≠ st ∧
      ∃ xs, h[s.instrs]? = some (.list xs) ∧ xs.length = f.code.length := by
  obtain ⟨is, hl, hlen, hc⟩ := R.code
  have hp := (List.getElem?_eq_some_iff.1 R.fetch).1
  have hp' : pc < is.length := by omega
  obtain ⟨fs, ha, hf⟩ := hc pc is[pc] i (by simp [hp']) R.fetch
  refine ⟨is[pc], fs, ?_, ha, hf, ?_, _, hl, by simpa using hlen⟩
  · rw [R.pc_eq]
    simp only [getIndex, getList_ref, hl, listOf_list, ok_bind, position, List.length_map]
    rw [if_pos ⟨by omega, by omega⟩]
    simp [ok_bind, orStuck, hp', bind, Except.bind]
  · rintro e
    have := R.state
    rw [← e, ha] at this
    simp [StateRec.obj] at this

/-- The part of `ccam_machine_step` after the instruction is fetched and counted. -/
def dispatch : List Stmt := ccam_machine_step.body.drop 5

/-- The state in which `dispatch` starts: `s` already counts this step. -/
structure Fetched (h : Heap) (st : Nat) (s : StateRec) (as : List Nat) (f : Compiler.Ccam.Func)
    (regs : RegFile) (pc a : Nat) (fs : List (String × Val)) : Prop where
  state : h[st]? = some s.obj
  file : RegsAt h s.regs as f.regTypes regs
  instr : h[a]? = some (.struct "CCAMInstruction" fs)
  pc_eq : s.pc = pc
  small : (pc : Int) < intMax
  other : st ≠ s.regs ∧ st ∉ as

theorem step_fetch {h st s as f regs pc i} (R : Ready h st s as f regs pc i) (n : Nat) :
    ∃ a fs, InstrFields fs i ∧
      Fetched (h.set st { s with steps := s.steps + 1 }.obj) st { s with steps := s.steps + 1 } as f
        regs pc a fs ∧
      callN program (n + 4) "ccam_machine_step" [.ref st] h =
        result (execs (globVal program (n + 3)) (callN program (n + 3)) (n + 3) dispatch
          [("instruction", .ref a), ("state", .ref st)]
          (h.set st { s with steps := s.steps + 1 }.obj)) := by
  obtain ⟨a, fs, hg, ha, hf, hne, xs, hl, hlen⟩ := R.instr
  obtain ⟨h1, h2, h3⟩ := R.steps
  have hp := (List.getElem?_eq_some_iff.1 R.fetch).1
  have hsm := R.small
  have hs := R.state
  have hn := R.file.ne_of_struct hs (by decide)
  refine ⟨a, fs, hf, ⟨holds_set hs _, R.file.set _ hn.1 hn.2, holds_set_ne ha hne.symm, R.pc_eq,
    by omega, hn⟩, ?_⟩
  have e0 := R.running
  have e1 : ¬s.maxSteps ≤ s.steps := by omega
  have e2 : ¬s.pc < 0 := by rw [R.pc_eq]; omega
  have e3 : ¬(f.code.length : Int) ≤ s.pc := by rw [R.pc_eq]; omega
  have e4 : fit (s.steps + 1) = .ok (.int (s.steps + 1)) :=
    fit_ok (by unfold intMin; omega) (by omega)
  rw [callN_eq program (n + 3) "ccam_machine_step" ccam_machine_step _ _ rfl rfl]
  simp only [dispatch, ccam_machine_step, StateRec.obj, List.drop_succ_cons, List.drop_zero] at *
  generalize hd : (Stmt.ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_EMIT_BYTES"))
    _ _ :: _) = d
  run_source [hs, holds_set hs, e0, hl, hlen, hg, e1, e2, e3, e4]

/-- Constants, and the calls and facts every instruction needs. -/
local macro "run_step" "[" ls:Lean.Parser.Tactic.simpLemma,* "]" : tactic =>
  `(tactic| run_source [op_call, op_ret, op_ret_void, op_emit_bytes, op_move, op_const_i, op_const_b, op_add_i, op_sub_i, op_mul_i, op_div_i, op_rem_i, op_eq_i, op_lt_i, op_not_b, op_jump, op_branch, op_trap, $ls,*])

/-- What the model calls a trap's detail: the reason an explicit trap gives. -/
def trapDetail : TrapCode → String
  | .explicitTrap reason => reason
  | _ => ""

def trapped (s : StateRec) (t : TrapCode) : StateRec :=
  { s with halted := true, hasValue := false, code := trapText t, detail := trapDetail t }

/-- `h'` holds what the model's transition `r` leaves, for a frame state at `st` whose registers are
the objects `as`. Nothing else in `h` has changed. -/
def Agrees (h h' : Heap) (st : Nat) (s : StateRec) (as : List Nat) (f : Compiler.Ccam.Func)
    (r : Except TrapCode Next) : Prop :=
  Later h h' (fun a => a = st ∨ a ∈ as) ∧
  match r with
  | .ok (.cont c) => h'[st]? = some { s with pc := c.top.pc }.obj ∧
      RegsAt h' s.regs as f.regTypes c.top.regs
  | .ok (.done _) => False
  | .error t => h'[st]? = some (trapped s t).obj

/-- How `dispatch` runs. -/
def Dispatches (n : Nat) (st a : Nat) (h h' : Heap) : Prop :=
  result (execs (globVal program (n + 3)) (callN program (n + 3)) (n + 3) dispatch
    [("instruction", .ref a), ("state", .ref st)] h) = .ok (.unit, h')

theorem writeReg_ok {f : Compiler.Ccam.Func} {regs : RegFile} {d : Nat} {v : CapstanVerification.Val}
    {t : Ty} (ht : f.regTypes[d]? = some t) (hv : ValOk v t) :
    writeReg f regs d v = .ok (setReg regs d v) := by simp [writeReg, ht, hv]

section
variable {h : Heap} {st : Nat} {s : StateRec} {as : List Nat} {f : Compiler.Ccam.Func}
  {regs : RegFile} {pc a : Nat} {fs : List (String × Val)}

/-- Writing a register and moving on, after `l` was added to the heap. -/
theorem Fetched.write (R : Fetched h st s as f regs pc a fs) (l : Heap) {d : Nat}
    {v : CapstanVerification.Val} {t : Ty} (ht : f.regTypes[d]? = some t) (hv : ValOk v t)
    {c : State} (hc : c.top.pc = pc) (hr : c.top.regs = regs) (n : Nat) :
    ∃ h', callN program (n + 1) "ccam_machine_advance" [.ref st]
        (writeHeap (h ++ l) as f regs d v) = .ok (.unit, h') ∧
      Agrees h h' st s as f (writeNext f c d v) := by
  have hs := holds_append R.state l
  have hf := R.file.append l
  have hw := writeReg_ok (regs := regs) ht hv
  have hf' := hf.write hw
  have hst : (writeHeap (h ++ l) as f regs d v)[st]? = some s.obj := by
    rw [(later_write (h ++ l) as f regs d v (M := (· ∈ as)) fun _ h => h).2 st (lt_of_holds hs)
      R.other.2, hs]
  refine ⟨_, machine_advance_run s st n _ hst (by rw [R.pc_eq]; omega) (by rw [R.pc_eq]; exact R.small),
    ?_, ?_⟩
  · exact (later_append h l _).trans ((later_write _ _ _ _ _ _ fun _ h => .inr h).trans
      (later_set _ _ (.inl rfl)))
  · simp only [writeNext, hr, hw]
    refine ⟨?_, hf'.set _ R.other.1 R.other.2⟩
    rw [holds_set hst, hc, R.pc_eq]; rfl

/-- A trap, after `l` was added to the heap. -/
theorem Fetched.trap (R : Fetched h st s as f regs pc a fs) (l : Heap) (t : TrapCode)
    (ht : trapDetail t = "") (n : Nat) :
    ∃ h', callN program (n + 1) "ccam_machine_trap" [.ref st, .str (trapText t)] (h ++ l) =
        .ok (.unit, h') ∧ Agrees h h' st s as f (.error t) := by
  have hs := holds_append R.state l
  refine ⟨_, machine_trap_run s _ st n _ hs, (later_append h l _).trans (later_set _ _ (.inl rfl)), ?_⟩
  simp only [holds_set hs, trapped, ht]

variable {P : Compiler.Ccam.Program} {lim : Limits} {c : State}

theorem jump_run {t} (R : Fetched h st s as f regs pc a fs) (hr : c.top.regs = regs)
    (hf : InstrFields fs (.jump t)) (n : Nat) :
    ∃ h', Dispatches n st a h h' ∧ Agrees h h' st s as f (Compiler.Ccam.exec P lim f c (.jump t)) := by
  obtain ⟨f1, f2⟩ := hf
  have hs := R.state
  have ha := R.instr
  refine ⟨h.set st { s with pc := t }.obj, ?_, later_set _ _ (.inl rfl), holds_set hs _,
    hr ▸ R.file.set _ R.other.1 R.other.2⟩
  simp only [Dispatches, dispatch, ccam_machine_step, StateRec.obj, List.drop_succ_cons, List.drop_zero] at *
  run_step [hs, ha, f1, f2]

theorem trap_run {t} (R : Fetched h st s as f regs pc a fs)
    (hf : InstrFields fs (.trap t)) (n : Nat) :
    ∃ h', Dispatches n st a h h' ∧ Agrees h h' st s as f (Compiler.Ccam.exec P lim f c (.trap t)) := by
  obtain ⟨f1, f2⟩ := hf
  have hs := R.state
  have ha := R.instr
  refine ⟨h.set st (trapped s (.explicitTrap t)).obj, ?_, later_set _ _ (.inl rfl), holds_set hs _⟩
  have hne : st ≠ a := by rintro rfl; rw [hs] at ha; simp [StateRec.obj] at ha
  simp only [Dispatches, dispatch, ccam_machine_step, StateRec.obj, List.drop_succ_cons, List.drop_zero] at *
  run_step [hs, holds_set hs, holds_set_ne ha hne, ha, f1, f2, trapped, trapText, trapDetail]

theorem constI_run {d x} (R : Fetched h st s as f regs pc a fs) (hc : c.top.pc = pc)
    (hr : c.top.regs = regs) (hf : InstrFields fs (.constI d x)) (ok : InstrOk P f (.constI d x))
    (n : Nat) : ∃ h', Dispatches n st a h h' ∧
      Agrees h h' st s as f (Compiler.Ccam.exec P lim f c (.constI d x)) := by
  obtain ⟨f1, f2, f3⟩ := hf
  obtain ⟨ht, hx⟩ := ok
  have hs := R.state
  have ha := R.instr
  have hw := write_int_run f R.file d (n + 1) x hx
  obtain ⟨h', hm, H⟩ := R.write [] (v := .int x) ht hx hc hr (n + 2)
  refine ⟨h', ?_, H⟩
  simp only [writeReg_ok (v := .int x) ht hx, writeText, List.append_nil] at hw hm
  simp only [Dispatches, dispatch, ccam_machine_step, List.drop_succ_cons, List.drop_zero] at *
  run_step [hs, ha, f1, f2, f3, hw, hm, StateRec.obj]

theorem constB_run {d b} (R : Fetched h st s as f regs pc a fs) (hc : c.top.pc = pc)
    (hr : c.top.regs = regs) (hf : InstrFields fs (.constB d b)) (ok : InstrOk P f (.constB d b))
    (n : Nat) : ∃ h', Dispatches n st a h h' ∧
      Agrees h h' st s as f (Compiler.Ccam.exec P lim f c (.constB d b)) := by
  obtain ⟨f1, f2, f3⟩ := hf
  have ht : f.regTypes[d]? = some .bool := ok
  have hs := R.state
  have ha := R.instr
  have hw := write_bool_run f R.file d (n + 1) b
  obtain ⟨h', hm, H⟩ := R.write [] (v := .bool b) ht trivial hc hr (n + 2)
  refine ⟨h', ?_, H⟩
  simp only [writeReg_ok (v := .bool b) ht trivial, writeText, List.append_nil] at hw hm
  simp only [Dispatches, dispatch, ccam_machine_step, List.drop_succ_cons, List.drop_zero] at *
  run_step [hs, ha, f1, f2, f3, hw, hm, StateRec.obj]

theorem notB_run {d r} (R : Fetched h st s as f regs pc a fs) (hc : c.top.pc = pc)
    (hr : c.top.regs = regs) (hf : InstrFields fs (.notB d r)) (ok : InstrOk P f (.notB d r))
    (n : Nat) : ∃ h', Dispatches n st a h h' ∧
      Agrees h h' st s as f (Compiler.Ccam.exec P lim f c (.notB d r)) := by
  obtain ⟨f1, f2, f3⟩ := hf
  obtain ⟨ht, htr⟩ := ok
  have hs := R.state
  have ha := R.instr
  have hl : r < f.regTypes.length := (List.getElem?_eq_some_iff.1 htr).1
  have rd := read_bool_run f R.file r (n + 1)
  rcases R.file.cases_at htr with hv | ⟨h0, -⟩ | ⟨-, b, hv⟩
  · have e : Compiler.Ccam.readBool f regs r = .error .uninitialisedRegister := by
      simp [Compiler.Ccam.readBool, readReg, hl, hv]
    rw [e] at rd
    obtain ⟨h', hm, H⟩ := R.trap [readBoolResult (.error .uninitialisedRegister)] .uninitialisedRegister rfl (n + 2)
    refine ⟨h', ?_, by simpa [Compiler.Ccam.exec, hr, e] using H⟩
    have g := holds_new h (readBoolResult (.error .uninitialisedRegister)) []
    simp only [Dispatches, dispatch, ccam_machine_step, List.drop_succ_cons, List.drop_zero] at *
    simp only [readBoolResult] at *
    run_step [hs, ha, f1, f2, f3, rd, g, hm, StateRec.obj]
  · cases h0
  · have e : Compiler.Ccam.readBool f regs r = .ok b := by
      simp [Compiler.Ccam.readBool, readReg, hl, hv]
    rw [e] at rd
    obtain ⟨h', hm, H⟩ := R.write [readBoolResult (.ok b)] (v := .bool !b) ht trivial hc hr (n + 2)
    refine ⟨h', ?_, by simpa [Compiler.Ccam.exec, hr, e] using H⟩
    have g := holds_new h (readBoolResult (.ok b)) []
    have hs1 := holds_append hs [readBoolResult (.ok b)]
    have ha1 := holds_append ha [readBoolResult (.ok b)]
    have hw := write_bool_run f (R.file.append [readBoolResult (.ok b)]) d (n + 1) !b
    simp only [writeReg_ok (v := .bool !b) ht trivial, writeText] at hw
    simp only [Dispatches, dispatch, ccam_machine_step, List.drop_succ_cons, List.drop_zero] at *
    simp only [readBoolResult] at *
    run_step [hs, ha, f1, f2, f3, rd, g, hs1, ha1, hw, hm, StateRec.obj]

theorem branch_run {r t e} (R : Fetched h st s as f regs pc a fs)
    (hr : c.top.regs = regs) (hf : InstrFields fs (.branch r t e)) (ok : InstrOk P f (.branch r t e))
    (n : Nat) : ∃ h', Dispatches n st a h h' ∧
      Agrees h h' st s as f (Compiler.Ccam.exec P lim f c (.branch r t e)) := by
  obtain ⟨f1, f2, f3, f4⟩ := hf
  obtain ⟨htr, -, -⟩ := ok
  have hs := R.state
  have ha := R.instr
  have hl : r < f.regTypes.length := (List.getElem?_eq_some_iff.1 htr).1
  have rd := read_bool_run f R.file r (n + 1)
  rcases R.file.cases_at htr with hv | ⟨h0, -⟩ | ⟨-, b, hv⟩
  · have e : Compiler.Ccam.readBool f regs r = .error .uninitialisedRegister := by
      simp [Compiler.Ccam.readBool, readReg, hl, hv]
    rw [e] at rd
    obtain ⟨h', hm, H⟩ := R.trap [readBoolResult (.error .uninitialisedRegister)] .uninitialisedRegister rfl (n + 2)
    refine ⟨h', ?_, by simpa [Compiler.Ccam.exec, hr, e] using H⟩
    have g := holds_new h (readBoolResult (.error .uninitialisedRegister)) []
    simp only [Dispatches, dispatch, ccam_machine_step, List.drop_succ_cons, List.drop_zero] at *
    simp only [readBoolResult] at *
    run_step [hs, ha, f1, f2, f3, f4, rd, g, hm, StateRec.obj]
  · cases h0
  · have e' : Compiler.Ccam.readBool f regs r = .ok b := by
      simp [Compiler.Ccam.readBool, readReg, hl, hv]
    rw [e'] at rd
    have g := holds_new h (readBoolResult (.ok b)) []
    have hs1 := holds_append hs [readBoolResult (.ok b)]
    have ha1 := holds_append ha [readBoolResult (.ok b)]
    refine ⟨(h ++ [readBoolResult (.ok b)]).set st { s with pc := ((if b then t else e : Nat) : Int) }.obj,
      ?_, ?_⟩
    · simp only [Dispatches, dispatch, ccam_machine_step, List.drop_succ_cons, List.drop_zero] at *
      simp only [readBoolResult, StateRec.obj] at *
      cases b <;> run_step [hs, ha, f1, f2, f3, f4, rd, g, hs1, ha1, Bool.false_eq_true]
    · simp only [Compiler.Ccam.exec, hr, e', goto]
      exact ⟨(later_append h _ _).trans (later_set _ _ (.inl rfl)), holds_set hs1 _,
        (R.file.append _).set _ R.other.1 R.other.2⟩

theorem move_run {d r} (R : Fetched h st s as f regs pc a fs) (hc : c.top.pc = pc)
    (hr : c.top.regs = regs) (hf : InstrFields fs (.move d r)) (ok : InstrOk P f (.move d r))
    (n : Nat) : ∃ h', Dispatches n st a h h' ∧
      Agrees h h' st s as f (Compiler.Ccam.exec P lim f c (.move d r)) := by
  obtain ⟨f1, f2, f3⟩ := hf
  obtain ⟨t, ht, htr⟩ := ok
  have hs := R.state
  have ha := R.instr
  have hl : r < f.regTypes.length := (List.getElem?_eq_some_iff.1 htr).1
  have hld : d < f.regTypes.length := (List.getElem?_eq_some_iff.1 ht).1
  have hlen := R.file.length
  have hls := R.file.list
  obtain ⟨ar, t', -, htr', hh, hg⟩ := R.file.at hl
  obtain ⟨ad, t'', -, ht', hh', hg'⟩ := R.file.at hld
  obtain rfl : t = t' := by simpa [htr] using htr'
  obtain rfl : t = t'' := by simpa [ht] using ht'
  have e1 : ¬(r : Int) < 0 := by omega
  have e2 : ¬(as.length : Int) ≤ r := by omega
  have e3 : ¬(d : Int) < 0 := by omega
  have e4 : ¬(as.length : Int) ≤ d := by omega
  rcases R.file.cases_at htr with hv | ⟨rfl, x, hx, hv⟩ | ⟨rfl, b, hv⟩
  · have e : readReg f regs r = .error .uninitialisedRegister := by simp [readReg, hl, hv]
    obtain ⟨h', hm, H⟩ := R.trap [] .uninitialisedRegister rfl (n + 2)
    refine ⟨h', ?_, by simpa [Compiler.Ccam.exec, hr, e] using H⟩
    rw [List.append_nil] at hm
    simp only [Dispatches, dispatch, ccam_machine_step, List.drop_succ_cons, List.drop_zero] at *
    simp only [regObj, hv, Option.isSome_none, trapText] at *
    run_step [hs, ha, f1, f2, f3, hls, List.length_map, e1, e2, e3, e4, hg, hg', hh, hh', hm, StateRec.obj]
  · have e : readReg f regs r = .ok (.int x) := by simp [readReg, hl, hv]
    obtain ⟨h', hm, H⟩ := R.write [] (v := .int x) ht hx hc hr (n + 2)
    refine ⟨h', ?_, by simpa [Compiler.Ccam.exec, hr, e] using H⟩
    have hw := write_int_run f R.file d (n + 1) x hx
    simp only [writeReg_ok (v := .int x) ht hx, writeText, List.append_nil] at hw hm
    simp only [Dispatches, dispatch, ccam_machine_step, List.drop_succ_cons, List.drop_zero] at *
    simp only [regObj, hv, Option.isSome_some, tyCode] at *
    run_step [hs, ha, f1, f2, f3, hls, List.length_map, e1, e2, e3, e4, hg, hg', hh, hh', hw, hm,
      type_int, StateRec.obj]
  · have e : readReg f regs r = .ok (.bool b) := by simp [readReg, hl, hv]
    obtain ⟨h', hm, H⟩ := R.write [] (v := .bool b) ht trivial hc hr (n + 2)
    refine ⟨h', ?_, by simpa [Compiler.Ccam.exec, hr, e] using H⟩
    have hw := write_bool_run f R.file d (n + 1) b
    simp only [writeReg_ok (v := .bool b) ht trivial, writeText, List.append_nil] at hw hm
    simp only [Dispatches, dispatch, ccam_machine_step, List.drop_succ_cons, List.drop_zero] at *
    simp only [regObj, hv, Option.isSome_some, tyCode] at *
    run_step [hs, ha, f1, f2, f3, hls, List.length_map, e1, e2, e3, e4, hg, hg', hh, hh', hw, hm,
      type_int, type_bool, StateRec.obj]

theorem Fetched.append (R : Fetched h st s as f regs pc a fs) (l : Heap) :
    Fetched (h ++ l) st s as f regs pc a fs :=
  ⟨holds_append R.state l, R.file.append l, holds_append R.instr l, R.pc_eq, R.small, R.other⟩

theorem Agrees.after {h1 h' : Heap} {r} (H : Agrees h1 h' st s as f r)
    (L : ∀ M, Later h h1 M) : Agrees h h' st s as f r := ⟨(L _).trans H.1, H.2⟩

/-- Reading an integer register gives its value, or the trap for one that was never written. -/
theorem Fetched.read_int (R : Fetched h st s as f regs pc a fs) {r : Nat}
    (ht : f.regTypes[r]? = some .int) :
    Compiler.Ccam.readInt f regs r = .error .uninitialisedRegister ∨
      ∃ x, InRange x ∧ Compiler.Ccam.readInt f regs r = .ok x := by
  have hl : r < f.regTypes.length := (List.getElem?_eq_some_iff.1 ht).1
  rcases R.file.cases_at ht with hv | ⟨-, x, hx, hv⟩ | ⟨h0, -⟩
  · exact .inl (by simp [Compiler.Ccam.readInt, readReg, hl, hv])
  · exact .inr ⟨x, hx, by simp [Compiler.Ccam.readInt, readReg, hl, hv]⟩
  · cases h0

theorem evalArith_range {op a b x} (hb : InRange b) (h : evalArith op a b = .ok x) : InRange x := by
  cases op <;> simp only [evalArith, checked] at h <;> repeat' split at h
  all_goals first
    | (simp at h; done)
    | (obtain rfl := Except.ok.inj h; assumption)
    | (rename_i h0; obtain rfl := Except.ok.inj h; exact tmod_range hb h0)

theorem evalArith_detail {op a b t} (h : evalArith op a b = .error t) : trapDetail t = "" := by
  cases op <;> simp only [evalArith, checked] at h <;> repeat' split at h
  all_goals first | (simp at h; done) | (obtain rfl := Except.error.inj h; rfl)

set_option maxHeartbeats 800000 in
theorem arith_step_run {op d l r} (R : Fetched h st s as f regs pc a fs) (hc : c.top.pc = pc)
    (hr : c.top.regs = regs) (hf : InstrFields fs (.arith op d l r))
    (ok : InstrOk P f (.arith op d l r)) (n : Nat) : ∃ h', Dispatches n st a h h' ∧
      Agrees h h' st s as f (Compiler.Ccam.exec P lim f c (.arith op d l r)) := by
  obtain ⟨f1, f2, f3, f4⟩ := hf
  obtain ⟨ht, htl, htr⟩ := ok
  have hs := R.state
  have ha := R.instr
  have rd := read_int_run f R.file l (n + 1)
  rcases R.read_int htl with e | ⟨x, hx, e⟩
  · rw [e] at rd
    obtain ⟨h', hm, H⟩ := (R.append [readIntResult (.error .uninitialisedRegister)]).trap []
      .uninitialisedRegister rfl (n + 2)
    refine ⟨h', ?_, by simpa [Compiler.Ccam.exec, hr, e] using H.after (later_append h _)⟩
    have g := holds_new h (readIntResult (.error .uninitialisedRegister)) []
    rw [List.append_nil] at hm
    simp only [Dispatches, dispatch, ccam_machine_step, List.drop_succ_cons, List.drop_zero] at *
    simp only [readIntResult] at *
    cases op <;> run_step [hs, ha, f1, f2, f3, f4, rd, g, hm, StateRec.obj]
  rw [e] at rd
  have R1 := R.append [readIntResult (.ok x)]
  have g := holds_new h (readIntResult (.ok x)) []
  have L1 := later_append h [readIntResult (.ok x)]
  generalize h ++ [readIntResult (.ok x)] = h1 at *
  have hs1 := R1.state
  have ha1 := R1.instr
  have rd' := read_int_run f R1.file r (n + 1)
  rcases R1.read_int htr with e' | ⟨y, hy, e'⟩
  · rw [e'] at rd'
    obtain ⟨h', hm, H⟩ := (R1.append [readIntResult (.error .uninitialisedRegister)]).trap []
      .uninitialisedRegister rfl (n + 2)
    refine ⟨h', ?_, by simpa [Compiler.Ccam.exec, hr, e, e'] using (H.after (later_append h1 _)).after L1⟩
    have g' := holds_new h1 (readIntResult (.error .uninitialisedRegister)) []
    rw [List.append_nil] at hm
    simp only [Dispatches, dispatch, ccam_machine_step, List.drop_succ_cons, List.drop_zero] at *
    simp only [readIntResult] at *
    cases op <;> run_step [hs, ha, f1, f2, f3, f4, rd, g, hs1, ha1, rd', g', hm, StateRec.obj]
  rw [e'] at rd'
  have R2 := R1.append [readIntResult (.ok y)]
  have g2 := holds_append g [readIntResult (.ok y)]
  have g2' := holds_new h1 (readIntResult (.ok y)) []
  have L2 := fun M => (L1 M).trans (later_append h1 [readIntResult (.ok y)] M)
  generalize h1 ++ [readIntResult (.ok y)] = h2 at *
  have hs2 := R2.state
  have ha2 := R2.instr
  have rz := add_run 0 0 (by decide) (by decide) (n + 1) h2
  have R3 := R2.append [intResult (evalArith .add 0 0)]
  have g3 := holds_append g2 [intResult (evalArith .add 0 0)]
  have g3' := holds_append g2' [intResult (evalArith .add 0 0)]
  have L3 := fun M => (L2 M).trans (later_append h2 [intResult (evalArith .add 0 0)] M)
  generalize h2 ++ [intResult (evalArith .add 0 0)] = h3 at *
  have hs3 := R3.state
  have ha3 := R3.instr
  have rr := arith_run op x y hx hy (n + 1) h3
  have R4 := R3.append [intResult (evalArith op x y)]
  have g4 := holds_new h3 (intResult (evalArith op x y)) []
  have L4 := fun M => (L3 M).trans (later_append h3 [intResult (evalArith op x y)] M)
  generalize h3 ++ [intResult (evalArith op x y)] = h4 at *
  have hs4 := R4.state
  have ha4 := R4.instr
  cases ev : evalArith op x y with
  | error t =>
    obtain ⟨h', hm, H⟩ := R4.trap [] t (evalArith_detail ev) (n + 2)
    refine ⟨h', ?_, by simpa [Compiler.Ccam.exec, hr, e, e', ev] using H.after L4⟩
    rw [ev] at g4
    rw [List.append_nil] at hm
    simp only [Dispatches, dispatch, ccam_machine_step, List.drop_succ_cons, List.drop_zero] at *
    simp only [readIntResult, intResult] at *
    cases op <;> simp only [arithName] at rr <;>
      run_step [hs, ha, f1, f2, f3, f4, rd, g, hs1, ha1, rd', g2, g2', hs2, ha2, rz, g3, g3', hs3, ha3, rr,
        g4, hs4, ha4, hm, StateRec.obj]
  | ok z =>
    have hz := evalArith_range hy ev
    have hw := write_int_run f R4.file d (n + 1) z hz
    obtain ⟨h', hm, H⟩ := R4.write [] (v := .int z) ht hz hc hr (n + 2)
    refine ⟨h', ?_, by simpa [Compiler.Ccam.exec, hr, e, e', ev] using H.after L4⟩
    rw [ev] at g4
    simp only [writeReg_ok (v := .int z) ht hz, writeText, List.append_nil] at hw hm
    simp only [Dispatches, dispatch, ccam_machine_step, List.drop_succ_cons, List.drop_zero] at *
    simp only [readIntResult, intResult] at *
    cases op <;> simp only [arithName] at rr <;>
      run_step [hs, ha, f1, f2, f3, f4, rd, g, hs1, ha1, rd', g2, g2', hs2, ha2, rz, g3, g3', hs3, ha3, rr,
        g4, hs4, ha4, hw, hm, StateRec.obj]

theorem cmp_run {op d l r} (R : Fetched h st s as f regs pc a fs) (hc : c.top.pc = pc)
    (hr : c.top.regs = regs) (hf : InstrFields fs (.cmp op d l r))
    (ok : InstrOk P f (.cmp op d l r)) (n : Nat) : ∃ h', Dispatches n st a h h' ∧
      Agrees h h' st s as f (Compiler.Ccam.exec P lim f c (.cmp op d l r)) := by
  obtain ⟨f1, f2, f3, f4⟩ := hf
  obtain ⟨ht, htl, htr⟩ := ok
  have hs := R.state
  have ha := R.instr
  have rd := read_int_run f R.file l (n + 1)
  rcases R.read_int htl with e | ⟨x, hx, e⟩
  · rw [e] at rd
    obtain ⟨h', hm, H⟩ := (R.append [readIntResult (.error .uninitialisedRegister)]).trap []
      .uninitialisedRegister rfl (n + 2)
    refine ⟨h', ?_, by simpa [Compiler.Ccam.exec, hr, e] using H.after (later_append h _)⟩
    have g := holds_new h (readIntResult (.error .uninitialisedRegister)) []
    rw [List.append_nil] at hm
    simp only [Dispatches, dispatch, ccam_machine_step, List.drop_succ_cons, List.drop_zero] at *
    simp only [readIntResult] at *
    cases op <;> run_step [hs, ha, f1, f2, f3, f4, rd, g, hm, StateRec.obj]
  rw [e] at rd
  have R1 := R.append [readIntResult (.ok x)]
  have g := holds_new h (readIntResult (.ok x)) []
  have L1 := later_append h [readIntResult (.ok x)]
  generalize h ++ [readIntResult (.ok x)] = h1 at *
  have hs1 := R1.state
  have ha1 := R1.instr
  have rd' := read_int_run f R1.file r (n + 1)
  rcases R1.read_int htr with e' | ⟨y, hy, e'⟩
  · rw [e'] at rd'
    obtain ⟨h', hm, H⟩ := (R1.append [readIntResult (.error .uninitialisedRegister)]).trap []
      .uninitialisedRegister rfl (n + 2)
    refine ⟨h', ?_, by simpa [Compiler.Ccam.exec, hr, e, e'] using (H.after (later_append h1 _)).after L1⟩
    have g' := holds_new h1 (readIntResult (.error .uninitialisedRegister)) []
    rw [List.append_nil] at hm
    simp only [Dispatches, dispatch, ccam_machine_step, List.drop_succ_cons, List.drop_zero] at *
    simp only [readIntResult] at *
    cases op <;> run_step [hs, ha, f1, f2, f3, f4, rd, g, hs1, ha1, rd', g', hm, StateRec.obj]
  rw [e'] at rd'
  have R2 := R1.append [readIntResult (.ok y)]
  have g2 := holds_append g [readIntResult (.ok y)]
  have g2' := holds_new h1 (readIntResult (.ok y)) []
  have L2 := fun M => (L1 M).trans (later_append h1 [readIntResult (.ok y)] M)
  generalize h1 ++ [readIntResult (.ok y)] = h2 at *
  have hs2 := R2.state
  have ha2 := R2.instr
  have hw := write_bool_run f R2.file d (n + 1) (evalCmp op x y)
  obtain ⟨h', hm, H⟩ := R2.write [] (v := .bool (evalCmp op x y)) ht trivial hc hr (n + 2)
  refine ⟨h', ?_, by simpa [Compiler.Ccam.exec, hr, e, e'] using H.after L2⟩
  simp only [writeReg_ok (v := .bool (evalCmp op x y)) ht trivial, writeText, List.append_nil] at hw hm
  simp only [Dispatches, dispatch, ccam_machine_step, List.drop_succ_cons, List.drop_zero] at *
  simp only [readIntResult] at *
  cases op <;> simp only [evalCmp] at hw hm <;>
    run_step [hs, ha, f1, f2, f3, f4, rd, g, hs1, ha1, rd', g2, g2', hs2, ha2, hw, hm, StateRec.obj]

/-- The instructions that `ccam_machine_step` carries out: all but calls and returns. -/
def Local : Instr → Prop
  | .call .. | .ret _ | .retVoid => False
  | _ => True

/-- Requirements R03.08 and R05.01, inside one function. From a running state at instruction `i` of
a valid function, `ccam_machine_step` returns, and leaves what the model's transition says: the next
instruction and the registers, or the trap and its detail. The step is counted, and nothing else in
the heap has changed. -/
theorem machine_step_refines {i : Instr} (R : Ready h st s as f regs pc i) (hc : c.top.pc = pc)
    (hr : c.top.regs = regs) (ok : InstrOk P f i) (hl : Local i) (n : Nat) :
    ∃ h', callN program (n + 4) "ccam_machine_step" [.ref st] h = .ok (.unit, h') ∧
      Agrees h h' st { s with steps := s.steps + 1 } as f (Compiler.Ccam.exec P lim f c i) := by
  obtain ⟨a, fs, hf, F, e⟩ := step_fetch R n
  rw [e]
  have L : ∀ {h'}, _ → Later h h' (fun a => a = st ∨ a ∈ as) := fun H =>
    (later_set h { s with steps := s.steps + 1 }.obj (.inl rfl)).trans H
  suffices ∃ h', Dispatches n st a (h.set st { s with steps := s.steps + 1 }.obj) h' ∧
      Agrees (h.set st { s with steps := s.steps + 1 }.obj) h' st { s with steps := s.steps + 1 } as f
        (Compiler.Ccam.exec P lim f c i) from
    let ⟨h', h1, h2⟩ := this; ⟨h', h1, L h2.1, h2.2⟩
  cases i with
  | constI => exact constI_run F hc hr hf ok n
  | constB => exact constB_run F hc hr hf ok n
  | move => exact move_run F hc hr hf ok n
  | arith => exact arith_step_run F hc hr hf ok n
  | cmp => exact cmp_run F hc hr hf ok n
  | notB => exact notB_run F hc hr hf ok n
  | jump => exact jump_run F hr hf n
  | branch => exact branch_run F hr hf ok n
  | trap => exact trap_run F hf n
  | call => exact hl.elim
  | ret => exact hl.elim
  | retVoid => exact hl.elim
end

end CapstanVerification.Source
