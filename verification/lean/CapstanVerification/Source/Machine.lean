import CapstanVerification.Source.Frames

/-!
The state of the call machine: what it means for the evaluator's `CCAMCallMachine` to stand for a
state of the model, and how a step of `ccam_call_machine_step` begins and how it ends in a trap.
-/

namespace CapstanVerification.Source

open Evaluator Compiler.Ccam

/-- The frames of a state, oldest first, as the evaluator keeps them. -/
def stackOf (s : State) : List Frame := s.rest.reverse ++ [s.top]

theorem stackOf_length (s : State) : (stackOf s).length = s.rest.length + 1 := by simp [stackOf]

theorem stackOf_top (s : State) : (stackOf s)[s.rest.length]? = some s.top := by simp [stackOf]

/-- Every frame returns what the frame below it expects. -/
def Linked (P : Compiler.Ccam.Program) (L : List Frame) : Prop :=
  ∀ (k : Nat) (caller fr : Frame), L[k]? = some caller → L[k + 1]? = some fr → ∃ g f,
    P.funcs[caller.fn]? = some g ∧ P.funcs[fr.fn]? = some f ∧ DstOk g fr.dst f.retType

/-- The machine at `m` stands for the state `s` of the model. -/
structure Rep (h : Heap) (m : Nat) (M : MachineRec) (P : Compiler.Ccam.Program) (lim : Limits)
    (s : State) (A : List Nat) (as : Nat → List Nat) (rl : Nat) (next maxR maxC : Int) : Prop where
  machine : h[m]? = some M.obj
  prog : ProgAt h M.frames M.functions M.lookup P
  list : h[M.frames]? = some (.list (A.map .ref))
  len : (stackOf s).length ≤ A.length
  stack : Stack h M.frames P A as (stackOf s)
  linked : Linked P (stackOf s)
  depth : M.depth = (stackOf s).length
  ids : 0 < M.nextId ∧ M.nextId ≤ s.steps + 2
  steps : M.steps = s.steps
  maxSteps : M.maxSteps = lim.maxSteps
  maxDepth : M.maxDepth = lim.maxDepth
  bounds : (lim.maxSteps : Int) + 2 ≤ intMax ∧ (lim.maxDepth : Int) ≤ intMax ∧
    (stackOf s).length ≤ lim.maxDepth
  fresh : M.halted = false ∧ M.code = "" ∧ M.value = 0 ∧ M.boolValue = false
  mem : MemAt h M.mem rl next maxR maxC
  apart : rl ≠ M.frames

/-- The machine at `m` has halted with the model's outcome. -/
def Ends (h : Heap) (m : Nat) (P : Compiler.Ccam.Program) (o : Outcome) : Prop :=
  ∃ M : MachineRec, h[m]? = some M.obj ∧ M.halted = true ∧ match o with
    | .halt (.int x) => M.hasValue = true ∧ M.value = x ∧ M.boolValue = false ∧ M.code = ""
    | .halt (.bool b) => M.hasValue = true ∧ M.value = 0 ∧ M.boolValue = b ∧ M.code = ""
    | .haltVoid => M.hasValue = false ∧ M.code = ""
    | .trap t fn pc => M.hasValue = false ∧ M.code = trapText t ∧ M.detail = trapDetail t ∧
        M.trapPc = pc ∧ ∃ f, P.funcs[fn]? = some f ∧ M.fn = f.name

/-- What `ccam_call_machine_step` finds: the active frame at `aa` and its function at `fa`. -/
structure Active (h : Heap) (M : MachineRec) (P : Compiler.Ccam.Program) (s : State)
    (A : List Nat) (as : Nat → List Nat) (aa id r dd fa lk rt ci cs pcn lks ss)
    (f : Compiler.Ccam.Func) : Prop where
  addr : A[s.rest.length]? = some aa
  frame : FrameAt h M.frames P aa (as s.rest.length) s.top f id r dd
  func : FuncAt h M.frames fa lk rt ci cs pcn lks ss f
  func_at : getIndex h (.ref M.functions) (.int s.top.fn) = .ok (.ref fa)
  row_at : getIndex h (.ref M.lookup) (.int s.top.fn) = .ok (.ref lk)

theorem ProgAt.func {h fl fs lk P} (H : ProgAt h fl fs lk P) {i : Nat} {f}
    (hf : P.funcs[i]? = some f) : ∃ a l rt ci cs pcn lks ss, FuncAt h fl a l rt ci cs pcn lks ss f ∧
      getIndex h (.ref fs) (.int i) = .ok (.ref a) ∧ getIndex h (.ref lk) (.int i) = .ok (.ref l) := by
  obtain ⟨⟨fas, las, h1, h2, h3⟩, -⟩ := H
  obtain ⟨a, l, rt, ci, cs, pc, lks, ss, e1, e2, e3⟩ := h3 i f hf
  exact ⟨a, l, rt, ci, cs, pc, lks, ss, e3, index_at h1 (by simp [e1]), index_at h2 (by simp [e2])⟩

theorem Rep.active {h m M P lim s A as rl next maxR maxC} (R : Rep h m M P lim s A as rl next maxR maxC) :
    ∃ aa id r dd fa lk rt ci cs pcn lks ss f,
      Active h M P s A as aa id r dd fa lk rt ci cs pcn lks ss f := by
  have hs := R.stack
  obtain ⟨aa, f, id, r, dd, ha, F⟩ := hs.frames _ _ (stackOf_top s)
  obtain ⟨fa, l, rt, ci, cs, pcn, lks, ss, e1, e2, e3⟩ := R.prog.func F.func
  exact ⟨aa, id, r, dd, fa, l, rt, ci, cs, pcn, lks, ss, f, ha, F, e1, e2, e3⟩

/-- Ending with the trap `t` at the active frame's instruction. The machine may have counted the
step, and the heap may have grown or changed elsewhere, before the trap. -/
theorem trap_ends {h : Heap} {m : Nat} {M : MachineRec} {P : Compiler.Ccam.Program} {s : State}
    {rl : Nat} {next maxR maxC : Int} {f : Compiler.Ccam.Func} (hM : h[m]? = some M.obj)
    (hd : M.depth = (stackOf s).length) (hb : ((stackOf s).length : Int) ≤ intMax)
    (hi : FrameIds h M.frames (stackOf s).length) (hm : MemAt h M.mem rl next maxR maxC)
    (hf : P.funcs[s.top.fn]? = some f) (t : TrapCode) (F : Nat) (hF : s.rest.length + 5 ≤ F) :
    ∃ h', callN program F "ccam_call_machine_trap" [.ref m, .str (trapText t), .str f.name,
        .int s.top.pc, .str (trapDetail t)] h = .ok (.ref m, h') ∧
      Ends h' m P (.trap t s.top.fn s.top.pc) := by
  have hl := stackOf_length s
  obtain ⟨F, rfl⟩ : ∃ G, F = G + 1 := ⟨F - 1, by omega⟩
  refine ⟨_, call_trap_run hM hd hb hi hm _ _ _ _ F (by omega), _, holds_set (holds_append hM _) _, ?_⟩
  simp [MachineRec.trap, hf]

/-- The part of `ccam_call_machine_step` after the instruction is fetched. -/
def callDispatch : List Stmt := ccam_call_machine_step.body.drop 8

/-- How that part runs. -/
def Runs' (F m aa fa ia : Nat) (pc : Int) (h h' : Heap) : Prop :=
  result (execs (globVal program F) (callN program F) F callDispatch
    [("executing_pc", .int pc), ("instruction", .ref ia), ("fn", .ref fa), ("active", .ref aa),
     ("machine", .ref m)] h) = .ok (.unit, h')

theorem Rep.trap {h m M P lim s A as rl next maxR maxC} (R : Rep h m M P lim s A as rl next maxR maxC)
    {f} (hf : P.funcs[s.top.fn]? = some f) (t : TrapCode) (F : Nat) (hF : s.rest.length + 5 ≤ F) :
    ∃ h', callN program F "ccam_call_machine_trap" [.ref m, .str (trapText t), .str f.name,
        .int s.top.pc, .str (trapDetail t)] h = .ok (.ref m, h') ∧
      Ends h' m P (.trap t s.top.fn s.top.pc) :=
  trap_ends R.machine R.depth (by have := R.bounds; omega) (R.stack.ids R.list R.len) R.mem hf t F hF

/-- The start of a step: the step limit, an invalid program counter, or the instruction. -/
theorem call_fetch {h m M P lim s A as rl next maxR maxC} (R : Rep h m M P lim s A as rl next maxR maxC)
    {aa id r dd fa lk rt ci cs pcn lks ss f}
    (T : Active h M P s A as aa id r dd fa lk rt ci cs pcn lks ss f) (F : Nat)
    (hF : s.rest.length + 5 ≤ F) :
    (∃ h' t, callN program (F + 1) "ccam_call_machine_step" [.ref m] h = .ok (.unit, h') ∧
      Ends h' m P (.trap t s.top.fn s.top.pc) ∧
      step P lim s = .done (.trap t s.top.fn s.top.pc)) ∨
    ∃ i ia fs, s.steps < lim.maxSteps ∧ f.code[s.top.pc]? = some i ∧
      h[ia]? = some (.struct "CCAMInstruction" fs) ∧ InstrFields fs i ∧
      ∀ h', Runs' F m aa fa ia s.top.pc h h' →
        callN program (F + 1) "ccam_call_machine_step" [.ref m] h = .ok (.unit, h') := by
  rw [callN_eq program F "ccam_call_machine_step" ccam_call_machine_step _ _ rfl rfl]
  have hM := R.machine
  have hl := R.list
  have hlen := R.len
  have hfr := T.frame.obj
  have hfo := T.func.obj
  obtain ⟨is, hc, hcl, hci⟩ := T.func.code
  have sl := stackOf_length s
  have hdep := R.depth
  have hst := R.steps
  have hms := R.maxSteps
  have b := R.bounds
  have b1 := T.func.small.1
  have h0 := R.fresh.1
  have e1 : ¬M.depth ≤ 0 := by omega
  have e2 : ¬(A.length : Int) < M.depth := by omega
  have e3 : fit (M.depth - 1) = .ok (.int ((s.rest.length : Nat) : Int)) := by
    rw [fit_ok (by unfold intMin; omega) (by omega)]; congr 2; omega
  have g1 := index_at hl (v := .ref aa) (k := s.rest.length) (by simp [T.addr])
  have g2 := T.func_at
  have e4 : ¬(s.top.pc : Int) < 0 := by omega
  by_cases c1 : s.steps < lim.maxSteps
  · have e5 : ¬M.maxSteps ≤ M.steps := by omega
    by_cases c2 : s.top.pc < f.code.length
    · right
      have c2' : s.top.pc < is.length := by omega
      obtain ⟨fs, ha, hf⟩ := hci _ _ _ (List.getElem?_eq_getElem c2') (List.getElem?_eq_getElem c2)
      refine ⟨_, is[s.top.pc], fs, c1, List.getElem?_eq_getElem c2, ha, hf, fun h' H => ?_⟩
      have g3 := index_at hc (v := .ref is[s.top.pc]) (k := s.top.pc) (by simp [c2'])
      have e6 : ¬((is.length : Nat) : Int) ≤ s.top.pc := by omega
      simp only [Runs', callDispatch, ccam_call_machine_step, List.drop_succ_cons, List.drop_zero,
        MachineRec.obj, frameObj] at *
      generalize hd : (Stmt.ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_CALL"))
        _ _ :: _) = rest at H ⊢
      run_source [hM, hl, h0, List.length_map, e1, e2, e3, e4, e5, e6, g1, g2, g3, hfr, hfo, hc, H]
    · left
      have e6 : ((is.length : Nat) : Int) ≤ s.top.pc := by omega
      obtain ⟨h', hr, H⟩ := R.trap T.frame.func .invalidProgramCounter F hF
      refine ⟨h', _, ?_, H, by simp [step, c1, T.frame.func, List.getElem?_eq_none (Nat.le_of_not_lt c2)]⟩
      simp only [trapText, trapDetail] at hr
      simp only [ccam_call_machine_step, MachineRec.obj, frameObj] at *
      run_source [hM, hl, h0, List.length_map, e1, e2, e3, e4, e5, e6, g1, g2, hfr, hfo, hc, hr]
  · left
    have e5 : M.maxSteps ≤ M.steps := by omega
    obtain ⟨h', hr, H⟩ := R.trap T.frame.func .stepLimitExceeded F hF
    refine ⟨h', _, ?_, H, by simp [step, c1]⟩
    simp only [trapText, trapDetail] at hr
    simp only [ccam_call_machine_step, MachineRec.obj, frameObj] at *
    run_source [hM, hl, h0, List.length_map, e1, e2, e3, e4, e5, g1, g2, hfr, hfo, hc, hr]

end CapstanVerification.Source
