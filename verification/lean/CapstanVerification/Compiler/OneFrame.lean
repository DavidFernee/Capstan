import CapstanVerification.Machine
import CapstanVerification.Compiler.Ccam

/-!
The model of whole programs (`Ccam.lean`) and the older model of one function (`../Machine.lean`) are the
same machine, on the programs that both can express: those whose entry function makes no call.

`Machine.lean` has instructions that carry their own proofs of typing, registers and targets that are in
range by their type, and a step budget. `Ccam.lean` has plain numbers and checks as it runs. `step_same`
says that one step of either is one step of the other, with the same registers, step count and outcome,
and the same place of a trap; `runs_same` says it of whole runs. `ofValid` gives, for a valid program, the
program of `Machine.lean` that it is about, and `toCcam` goes the other way.

One thing is lost: an explicit trap has one of a closed list of reasons in `Machine.lean` and a string in
`Ccam.lean`, so the theorems hold for any reading `e` of strings as reasons.
-/

namespace CapstanVerification.Compiler.OneFrame

open CapstanVerification
open Ccam (Program Func Limits TrapCode Instr RegFile InRange ValOk State Next Outcome)

/-! ### Values and arithmetic -/

theorem inI64B_iff {x : Int} : inI64B x = true ↔ InRange x := by
  unfold InRange
  cases x with
  | ofNat n =>
      simp only [inI64B, maxI64Nat, two63, decide_eq_true_eq, Int.ofNat_eq_coe]
      omega
  | negSucc n =>
      simp only [inI64B, two63, decide_eq_true_eq, Int.negSucc_eq]
      omega

theorem hasTypeB_iff {v : Val} {t : Ty} : hasTypeB v t = true ↔ ValOk v t := by
  cases v <;> cases t <;> simp [hasTypeB, ValOk, inI64B_iff]

theorem minI64_eq : minI64 = -9223372036854775808 := by decide

theorem truncDiv_eq (a b : Int) : truncDiv a b = a.tdiv b := by
  unfold truncDiv
  rcases Int.natAbs_eq a with ha | ha <;> rcases Int.natAbs_eq b with hb | hb <;>
    generalize a.natAbs = x at ha ⊢ <;> generalize b.natAbs = y at hb ⊢ <;> subst ha hb <;>
    simp only [Int.neg_tdiv, Int.tdiv_neg, Int.neg_neg, ← Int.ofNat_tdiv, Int.ofNat_eq_coe]
  · rw [if_neg (by omega)]
  · split
    · rfl
    · have : x = 0 ∨ y = 0 := by omega
      rcases this with rfl | rfl <;> simp
  · split
    · rfl
    · have : x = 0 ∨ y = 0 := by omega
      rcases this with rfl | rfl <;> simp
  · rw [if_neg (by omega)]

/-- How a trap of the whole-program model is named in `Machine.lean`. -/
def trapAs (e : String → Trap) : TrapCode → Trap
  | .integerOverflow => .integerOverflow
  | .divisionByZero => .divisionByZero
  | .uninitialisedRegister => .uninitialisedRegister
  | .invalidRegister => .invalidRegister
  | .registerTypeMismatch => .typeMismatch
  | .stepLimitExceeded => .instructionLimit
  | .callDepthExceeded => .callDepthLimit
  | .explicitTrap s => e s
  | .invalidProgramCounter => .invalidControlFlow

/-- The two results are the same trap, or successes that `R` relates. -/
def Same {α β : Type} (e : String → Trap) (R : α → β → Prop) : Except Trap α → Except TrapCode β → Prop
  | .error t, .error c => trapAs e c = t
  | .ok a, .ok b => R a b
  | _, _ => False

theorem checked_same (e x) : Same e Eq (checkedI64 x) (Ccam.checked x) := by
  unfold checkedI64 Ccam.checked
  by_cases h : InRange x
  · simp [inI64B_iff.2 h, h, Same]
  · simp [mt inI64B_iff.1 h, h, Same, trapAs]

/-- The operation of `Machine.lean` for each arithmetic operator. -/
def opOf : Ccam.ArithOp → Int → Int → Except Trap Int
  | .add => checkedAdd
  | .sub => checkedSub
  | .mul => checkedMul
  | .div => checkedDiv
  | .rem => checkedRem

theorem arith_same (e) (op : Ccam.ArithOp) {a b : Int} (ha : InRange a) :
    Same e Eq (opOf op a b) (Ccam.evalArith op a b) := by
  cases op with
  | add => exact checked_same e _
  | sub => exact checked_same e _
  | mul => exact checked_same e _
  | div =>
      simp only [opOf, checkedDiv, Ccam.evalArith, truncDiv_eq]
      by_cases hb : b = 0
      · simp [hb, Same, trapAs]
      · by_cases hm : a = minI64 ∧ b = -1
        · obtain ⟨rfl, rfl⟩ := hm
          have h1 : minI64.tdiv (-1) = 9223372036854775808 := by rw [minI64_eq]; decide
          have h2 : Ccam.checked 9223372036854775808 = .error .integerOverflow := rfl
          rw [if_neg hb, if_neg hb, if_pos ⟨rfl, rfl⟩, h1, h2]; rfl
        · simp only [hb, hm, if_false]; exact checked_same e _
  | rem =>
      simp only [opOf, checkedRem, Ccam.evalArith, truncDiv_eq]
      by_cases hb : b = 0
      · simp [hb, Same, trapAs]
      · by_cases hm : a = minI64 ∧ b = -1
        · obtain ⟨rfl, rfl⟩ := hm
          have : minI64.tmod (-1) = 0 := by rw [minI64_eq]; decide
          simp [this, Same]
        · have h1 : a - a.tdiv b * b = a.tmod b := by
            have := Int.tmod_add_tdiv a b; rw [Int.mul_comm] at this; omega
          have h2 : InRange (a.tmod b) := by
            have h3 : (a.tmod b).natAbs ≤ a.natAbs := by
              rw [Int.natAbs_tmod]; exact Nat.mod_le _ _
            unfold InRange at ha ⊢
            by_cases h0 : 0 ≤ a
            · have := Int.tmod_nonneg b h0; omega
            · have := Int.tmod_nonneg b (a := -a) (by omega)
              rw [Int.neg_tmod] at this; omega
          simp [hb, hm, h1, checkedI64, inI64B_iff.2 h2, Same]

/-! ### Registers -/

section

variable {n : Nat} {types : RegTypes n} {f : Func} {r : Registers n} {g : RegFile} (e : String → Trap)

/-- The function declares these registers. -/
def Declares (f : Func) (types : RegTypes n) : Prop := f.regTypes = List.ofFn types

/-- The two register files hold the same. -/
def Agree (r : Registers n) (g : RegFile) : Prop := ∀ i : Fin n, r i = g i

theorem Declares.get (D : Declares f types) (i : Fin n) : f.regTypes[i.val]? = some (types i) := by
  rw [D, List.getElem?_ofFn]; simp

theorem Declares.lt (D : Declares f types) (i : Fin n) : i.val < f.regTypes.length := by
  rw [D, List.length_ofFn]; exact i.isLt

theorem read_same (D : Declares f types) (A : Agree r g) (i : Fin n) :
    Same e Eq (readValue r i) (Ccam.readReg f g i) := by
  unfold readValue Ccam.readReg
  rw [if_pos (D.lt i), ← A i]
  cases r i <;> simp [Same, trapAs]

theorem readInt_same (D : Declares f types) (A : Agree r g) (i : Fin n) :
    Same e Eq (readInt r i) (Ccam.readInt f g i) := by
  unfold readInt Ccam.readInt Ccam.readReg
  rw [if_pos (D.lt i), ← A i]
  rcases r i with _ | _ | _ <;> simp [Same, trapAs]

theorem readBool_same (D : Declares f types) (A : Agree r g) (i : Fin n) :
    Same e Eq (readBool r i) (Ccam.readBool f g i) := by
  unfold readBool Ccam.readBool Ccam.readReg
  rw [if_pos (D.lt i), ← A i]
  rcases r i with _ | _ | _ <;> simp [Same, trapAs]

theorem write_same (D : Declares f types) (A : Agree r g) (i : Fin n) {v : Val} (hv : hasTypeB v (types i) = true) :
    ∃ g', Ccam.writeReg f g i v = .ok g' ∧ Agree (write r i v) g' := by
  refine ⟨Ccam.setReg g i v, by simp [Ccam.writeReg, D.get i, hasTypeB_iff.1 hv], fun j => ?_⟩
  simp only [write, Ccam.setReg, Fin.ext_iff, A j]

/-- Two results are the same trap, or agreeing registers after one more instruction. -/
def Wrote (s : State) (a : Except Trap (Registers n)) (b : Except TrapCode Next) : Prop :=
  Same e (fun r' x => ∃ g', x = .cont { s with top := { s.top with pc := s.top.pc + 1, regs := g' } } ∧ Agree r' g') a b

theorem writeNext_same {s : State} (D : Declares f types) (A : Agree r s.top.regs) (i : Fin n) {v : Val}
    (hv : hasTypeB v (types i) = true) : Wrote e s (.ok (write r i v)) (Ccam.writeNext f s i v) := by
  obtain ⟨g', h1, h2⟩ := write_same D A i hv
  simp only [Ccam.writeNext, h1]
  exact ⟨g', rfl, h2⟩

/-! ### Instructions -/

/-- The two instructions are the same. -/
inductive InstrAs {m : Nat} (e : String → Trap) : Instr → MachineInstr n m types → Prop where
  | constI (d : Fin n) (x h1 h2) : InstrAs e (.constI d x) (.constInt d x h1 h2)
  | constB (d : Fin n) (b h) : InstrAs e (.constB d b) (.constBool d b h)
  | move (i) : InstrAs e (.move i.dst i.src) (.move i)
  | add (i) : InstrAs e (.arith .add i.dst i.lhs i.rhs) (.add i)
  | sub (i) : InstrAs e (.arith .sub i.dst i.lhs i.rhs) (.sub i)
  | mul (i) : InstrAs e (.arith .mul i.dst i.lhs i.rhs) (.mul i)
  | div (i) : InstrAs e (.arith .div i.dst i.lhs i.rhs) (.div i)
  | rem (i) : InstrAs e (.arith .rem i.dst i.lhs i.rhs) (.rem i)
  | lt (i) : InstrAs e (.cmp .lt i.dst i.lhs i.rhs) (.lessThan i)
  | eq (i) : InstrAs e (.cmp .eq i.dst i.lhs i.rhs) (.equal i)
  | notB (i) : InstrAs e (.notB i.dst i.src) (.booleanNot i)
  | jump (t : Fin m) : InstrAs e (.jump t) (.jump t)
  | branch (i) : InstrAs e (.branch i.cond i.if_true i.if_false) (.branch i)
  | retInt (r : Fin n) (h) : InstrAs e (.ret r) (.retInt r h)
  | retBool (r : Fin n) (h) : InstrAs e (.ret r) (.retBool r h)
  | retVoid : InstrAs e .retVoid .retVoid
  | trap (s : String) : InstrAs e (.trap s) (.explicitTrap (e s))

/-- The two programs are the same function. -/
structure FuncAs {m : Nat} (e : String → Trap) (f : Func) (F : FiniteProgram n m types) : Prop where
  regs : Declares f types
  length : f.code.length = m + 1
  code : ∀ pc : Fin (m + 1), ∃ i, f.code[pc.val]? = some i ∧ InstrAs e i (F.code pc)

theorem binary_same {s : State} (D : Declares f types) (W : WellTyped types r) (A : Agree r s.top.regs)
    (op : Ccam.ArithOp) (O : CheckedIntOp) (hO : O.run = opOf op) (i : CheckedIntInstr n types) (P lim) :
    Wrote e s (executeCheckedIntOp O r i) (Ccam.exec P lim f s (.arith op i.dst i.lhs i.rhs)) := by
  have h1 := readInt_same e D A i.lhs
  have h2 := readInt_same e D A i.rhs
  simp only [executeCheckedIntOp, Ccam.exec]
  cases ha : readInt r i.lhs <;> cases ha' : Ccam.readInt f s.top.regs i.lhs <;> rw [ha, ha'] at h1 <;>
    first | exact h1.elim | skip
  · cases hb : readInt r i.rhs <;> exact h1
  · cases h1
    cases hb : readInt r i.rhs <;> cases hb' : Ccam.readInt f s.top.regs i.rhs <;> rw [hb, hb'] at h2 <;>
      first | exact h2.elim | skip
    · exact h2
    · cases h2
      rename_i a b
      have h3 := arith_same e op (a := a) (b := b) (inI64B_iff.1 (readInt_success_in_range W _ i.lhs_is_int _ ha))
      dsimp only
      rw [hO]
      cases hc : opOf op a b <;> cases hc' : Ccam.evalArith op a b <;> rw [hc, hc'] at h3 <;>
        first | exact h3.elim | skip
      · exact h3
      · cases h3
        refine writeNext_same e D A i.dst ?_
        have := O.result_in_range a b _ (by rw [hO]; exact hc)
        rw [i.dst_is_int]; exact this

theorem executeAdd_eq (r : Registers n) (i : AddInstr n types) :
    executeAdd r i = executeCheckedIntOp ⟨checkedAdd, checkedAdd_sound⟩ r
      ⟨i.dst, i.lhs, i.rhs, i.dst_is_int, i.lhs_is_int, i.rhs_is_int⟩ := rfl

theorem lt_same {s : State} (D : Declares f types) (A : Agree r s.top.regs) (i : LtInstr n types) (P lim) :
    Wrote e s (executeLt r i) (Ccam.exec P lim f s (.cmp .lt i.dst i.lhs i.rhs)) := by
  have h1 := readInt_same e D A i.lhs
  have h2 := readInt_same e D A i.rhs
  simp only [executeLt, Ccam.exec]
  cases ha : readInt r i.lhs <;> cases ha' : Ccam.readInt f s.top.regs i.lhs <;> rw [ha, ha'] at h1 <;>
    first | exact h1.elim | skip
  · exact h1
  · cases h1
    cases hb : readInt r i.rhs <;> cases hb' : Ccam.readInt f s.top.regs i.rhs <;> rw [hb, hb'] at h2 <;>
      first | exact h2.elim | skip
    · exact h2
    · cases h2
      exact writeNext_same e D A i.dst (by rw [i.dst_is_bool]; rfl)

theorem eq_same {s : State} (D : Declares f types) (A : Agree r s.top.regs) (i : EqInstr n types) (P lim) :
    Wrote e s (executeEq r i) (Ccam.exec P lim f s (.cmp .eq i.dst i.lhs i.rhs)) := by
  have h1 := readInt_same e D A i.lhs
  have h2 := readInt_same e D A i.rhs
  simp only [executeEq, Ccam.exec]
  cases ha : readInt r i.lhs <;> cases ha' : Ccam.readInt f s.top.regs i.lhs <;> rw [ha, ha'] at h1 <;>
    first | exact h1.elim | skip
  · exact h1
  · cases h1
    cases hb : readInt r i.rhs <;> cases hb' : Ccam.readInt f s.top.regs i.rhs <;> rw [hb, hb'] at h2 <;>
      first | exact h2.elim | skip
    · exact h2
    · cases h2
      exact writeNext_same e D A i.dst (by rw [i.dst_is_bool]; rfl)

theorem not_same {s : State} (D : Declares f types) (A : Agree r s.top.regs) (i : NotInstr n types) (P lim) :
    Wrote e s (executeNot r i) (Ccam.exec P lim f s (.notB i.dst i.src)) := by
  have h1 := readBool_same e D A i.src
  simp only [executeNot, Ccam.exec]
  cases ha : readBool r i.src <;> cases ha' : Ccam.readBool f s.top.regs i.src <;> rw [ha, ha'] at h1 <;>
    first | exact h1.elim | skip
  · exact h1
  · cases h1
    exact writeNext_same e D A i.dst (by rw [i.dst_is_bool]; rfl)

theorem move_same {s : State} (D : Declares f types) (W : WellTyped types r) (A : Agree r s.top.regs)
    (i : MoveInstr n types) (P lim) :
    Wrote e s (executeMove r i) (Ccam.exec P lim f s (.move i.dst i.src)) := by
  have h1 := read_same e D A i.src
  simp only [executeMove, Ccam.exec]
  cases ha : readValue r i.src <;> cases ha' : Ccam.readReg f s.top.regs i.src <;> rw [ha, ha'] at h1 <;>
    first | exact h1.elim | skip
  · exact h1
  · cases h1
    have hv := readValue_success_well_typed W _ _ ha
    rw [← i.same_type] at hv
    dsimp only
    rw [if_pos (show hasTypeB _ _ = true from hv)]
    exact writeNext_same e D A i.dst hv

/-! ### One step -/

/-- The two states are the same, `f` being the entry function. -/
structure StateAs {m : Nat} (P : Program) (lim : Limits) (f : Func) (S : BudgetedMachineState n m types) (s : State) :
    Prop where
  fn : P.funcs[s.top.fn]? = some f
  rest : s.rest = []
  pc : s.top.pc = S.machine.pc
  regs : Agree S.machine.registers s.top.regs
  steps : s.steps = S.budget.used
  limit : lim.maxSteps = S.budget.limit

/-- What one step gives is the same. A trap is at the instruction `pc`. -/
def NextAs {m : Nat} (P : Program) (lim : Limits) (f : Func) (fn pc : Nat) : BudgetedMachineOutcome n m types → Next → Prop
  | .nextState S, .cont s => StateAs P lim f S s
  | .halt v _, .done o => o = .halt v
  | .haltVoid _, .done o => o = .haltVoid
  | .trap t _, .done o => ∃ c, o = .trap c fn pc ∧ trapAs e c = t
  | _, _ => False

/-- What an instruction does is the same, before the step is counted. -/
def ExecAs {m : Nat} (s : State) : MachineOutcome n m types → Except TrapCode Next → Prop
  | .nextState S, x => ∃ g, x = .ok (.cont { s with top := { s.top with pc := S.pc, regs := g } }) ∧ Agree S.registers g
  | .halt v, x => x = .ok (.done (.halt v))
  | .haltVoid, x => x = .ok (.done .haltVoid)
  | .trap t, x => ∃ c, x = .error c ∧ trapAs e c = t

theorem Wrote.error {s : State} {t : Trap} {x : Except TrapCode Next} (h : Wrote (n := n) e s (.error t) x) :
    ∃ c, x = .error c ∧ trapAs e c = t := by
  cases x with
  | error c => exact ⟨c, rfl, h⟩
  | ok => exact h.elim

theorem Wrote.ok {s : State} {r' : Registers n} {x : Except TrapCode Next} {q : Nat} (h : Wrote e s (.ok r') x)
    (hq : s.top.pc + 1 = q) :
    ∃ g, x = .ok (.cont { s with top := { s.top with pc := q, regs := g } }) ∧ Agree r' g := by
  subst hq
  cases x with
  | error c => exact h.elim
  | ok y => obtain ⟨g, rfl, A⟩ := h; exact ⟨g, rfl, A⟩

theorem exec_same {m : Nat} {P : Program} {lim : Limits} {F : FiniteProgram n m types} (H : FuncAs e f F)
    {S : MachineState n m types} {s : State} (hr : s.rest = []) (hp : s.top.pc = S.pc)
    (A : Agree S.registers s.top.regs) {i : Instr} (hi : InstrAs e i (F.code S.pc)) :
    ExecAs e s (machineStep F S) (Ccam.exec P lim f s i) := by
  have D := H.regs
  have W := S.registers_well_typed
  have seq : machineInstrIsTerminal (F.code S.pc) = false → s.top.pc + 1 = (sequentialPC S.pc).val := fun h => by
    have : S.pc.val < m := by
      have h1 := S.pc.isLt
      rcases Nat.lt_or_ge S.pc.val m with h2 | h2
      · exact h2
      · have : S.pc = Fin.last m := Fin.ext (by simp; omega)
        rw [this, F.last_is_terminal] at h; cases h
    rw [sequentialPC_increments_before_last _ this, hp]
  unfold machineStep
  generalize F.code S.pc = mi at hi seq
  cases hi with
  | constI d x h1 h2 =>
      exact (writeNext_same e D A d (by rw [h1]; exact h2)).ok e (seq rfl)
  | constB d b h =>
      exact (writeNext_same e D A d (by rw [h]; rfl)).ok e (seq rfl)
  | move i =>
      have h := move_same e D W A i P lim
      dsimp only; split <;> rename_i he <;> rw [he] at h
      · exact h.error
      · exact h.ok e (seq rfl)
  | add i =>
      have h := binary_same e D W A .add ⟨checkedAdd, checkedAdd_sound⟩ rfl
        ⟨i.dst, i.lhs, i.rhs, i.dst_is_int, i.lhs_is_int, i.rhs_is_int⟩ P lim
      rw [← executeAdd_eq] at h
      dsimp only; split <;> rename_i he <;> rw [he] at h
      · exact h.error
      · exact h.ok e (seq rfl)
  | sub i =>
      have h := binary_same e D W A .sub subIntOp rfl i P lim
      dsimp only; split <;> rename_i he <;> rw [he] at h
      · exact h.error
      · exact h.ok e (seq rfl)
  | mul i =>
      have h := binary_same e D W A .mul mulIntOp rfl i P lim
      dsimp only; split <;> rename_i he <;> rw [he] at h
      · exact h.error
      · exact h.ok e (seq rfl)
  | div i =>
      have h := binary_same e D W A .div divIntOp rfl i P lim
      dsimp only; split <;> rename_i he <;> rw [he] at h
      · exact h.error
      · exact h.ok e (seq rfl)
  | rem i =>
      have h := binary_same e D W A .rem remIntOp rfl i P lim
      dsimp only; split <;> rename_i he <;> rw [he] at h
      · exact h.error
      · exact h.ok e (seq rfl)
  | lt i =>
      have h := lt_same e D A i P lim
      dsimp only; split <;> rename_i he <;> rw [he] at h
      · exact h.error
      · exact h.ok e (seq rfl)
  | eq i =>
      have h := eq_same e D A i P lim
      dsimp only; split <;> rename_i he <;> rw [he] at h
      · exact h.error
      · exact h.ok e (seq rfl)
  | notB i =>
      have h := not_same e D A i P lim
      dsimp only; split <;> rename_i he <;> rw [he] at h
      · exact h.error
      · exact h.ok e (seq rfl)
  | jump t => exact ⟨s.top.regs, rfl, A⟩
  | branch i =>
      have h1 := readBool_same e D A i.cond
      simp only [executeBranch, Ccam.exec]
      cases ha : readBool S.registers i.cond <;> cases ha' : Ccam.readBool f s.top.regs i.cond <;> rw [ha, ha'] at h1 <;>
        first | exact h1.elim | skip
      · exact ⟨_, rfl, h1⟩
      · cases h1
        rename_i b
        cases b <;> exact ⟨s.top.regs, rfl, A⟩
  | retInt x h =>
      have h1 := read_same e D A x
      simp only [readInt, Ccam.exec, Ccam.doReturn, hr]
      simp only [readValue] at h1
      have h2 := W x
      cases hx : S.registers x with
      | none =>
          rw [hx] at h1
          cases ha' : Ccam.readReg f s.top.regs x <;> rw [ha'] at h1
          · exact ⟨_, rfl, h1⟩
          · exact h1.elim
      | some v =>
          rw [hx] at h1
          cases ha' : Ccam.readReg f s.top.regs x <;> rw [ha'] at h1
          · exact h1.elim
          · cases h1
            have := h2 v hx
            rw [h] at this
            cases v with
            | int y => rfl
            | bool y => cases this
  | retBool x h =>
      have h1 := read_same e D A x
      simp only [readBool, Ccam.exec, Ccam.doReturn, hr]
      simp only [readValue] at h1
      have h2 := W x
      cases hx : S.registers x with
      | none =>
          rw [hx] at h1
          cases ha' : Ccam.readReg f s.top.regs x <;> rw [ha'] at h1
          · exact ⟨_, rfl, h1⟩
          · exact h1.elim
      | some v =>
          rw [hx] at h1
          cases ha' : Ccam.readReg f s.top.regs x <;> rw [ha'] at h1
          · exact h1.elim
          · cases h1
            have := h2 v hx
            rw [h] at this
            cases v with
            | bool y => rfl
            | int y => cases this
  | retVoid => simp only [Ccam.exec, Ccam.doReturn, hr]; rfl
  | trap c => exact ⟨_, rfl, rfl⟩

/-- **One step is the same in both models**: the same next state, the same value, or the same trap at the
same instruction, under the same step limit. -/
theorem step_same {m : Nat} {P : Program} {lim : Limits} {F : FiniteProgram n m types} (H : FuncAs e f F)
    {S : BudgetedMachineState n m types} {s : State} (R : StateAs P lim f S s) :
    NextAs e P lim f s.top.fn s.top.pc (budgetedMachineStep F S) (Ccam.step P lim s) := by
  obtain ⟨i, hc, hi⟩ := H.code S.machine.pc
  unfold budgetedMachineStep consumeStep Ccam.step
  by_cases hl : S.budget.used < S.budget.limit
  · rw [dif_pos hl, if_pos (by rw [R.steps, R.limit]; exact hl)]
    simp only [R.fn, R.pc, hc]
    have h := exec_same e (P := P) (lim := lim) H (s := { s with steps := s.steps + 1 }) R.rest R.pc R.regs hi
    cases hm : machineStep F S.machine with
    | nextState S' =>
        rw [hm] at h; obtain ⟨g, h1, h2⟩ := h
        rw [h1]
        exact ⟨R.fn, R.rest, rfl, h2, by simp [R.steps], R.limit⟩
    | halt v => rw [hm] at h; rw [show Ccam.exec P lim f _ i = _ from h]; rfl
    | haltVoid => rw [hm] at h; rw [show Ccam.exec P lim f _ i = _ from h]; rfl
    | trap t =>
        rw [hm] at h; obtain ⟨c, h1, h2⟩ := h
        rw [h1]; exact ⟨c, rfl, h2⟩
  · rw [dif_neg hl, if_neg (by rw [R.steps, R.limit]; exact hl)]
    exact ⟨_, rfl, rfl⟩

/-! ### Whole runs -/

/-- What a run of `Machine.lean` ends with. -/
inductive End where
  | halt (value : Val)
  | haltVoid
  | trap (reason : Trap) (pc : Nat)
  deriving DecidableEq, Repr

/-- Repeat `budgetedMachineStep` at most `fuel` times. -/
def runBudgeted {m : Nat} (F : FiniteProgram n m types) : Nat → BudgetedMachineState n m types → Option End
  | 0, _ => none
  | fuel + 1, S =>
      match budgetedMachineStep F S with
      | .nextState S' => runBudgeted F fuel S'
      | .halt v _ => some (.halt v)
      | .haltVoid _ => some .haltVoid
      | .trap t _ => some (.trap t S.machine.pc)

/-- An outcome of the whole-program model, as `Machine.lean` names it. -/
def endAs : Outcome → End
  | .halt v => .halt v
  | .haltVoid => .haltVoid
  | .trap c _ pc => .trap (trapAs e c) pc

theorem run_same {m : Nat} {P : Program} {lim : Limits} {F : FiniteProgram n m types} (H : FuncAs e f F) :
    ∀ (k : Nat) {S : BudgetedMachineState n m types} {s : State}, StateAs P lim f S s →
      runBudgeted F k S = (Ccam.run P lim k s).map (endAs e)
  | 0, _, _, _ => rfl
  | k + 1, S, s, R => by
      have h := step_same e H R
      unfold runBudgeted Ccam.run
      cases hm : budgetedMachineStep F S <;> cases hs : Ccam.step P lim s <;> rw [hm, hs] at h <;>
        first | exact h.elim | skip
      · exact run_same H k h
      · cases h; rfl
      · cases h; rfl
      · obtain ⟨c, rfl, rfl⟩ := h
        simp [endAs, R.pc]

/-- The first state: the entry instruction, no register initialised, no step counted. -/
def start {m : Nat} (F : FiniteProgram n m types) (limit : Nat) : BudgetedMachineState n m types :=
  { machine := initialMachineState F (fun _ => none) (fun _ _ h => by cases h)
    budget := { limit := limit, used := 0, within_limit := Nat.zero_le _ } }

/-- **Whole runs are the same in both models.** Every program ends in one way in the whole-program model
(`runs_total`, `runs_deterministic`), and the function ends in that way in `Machine.lean`. -/
theorem runs_same {m : Nat} {P : Program} {lim : Limits} {F : FiniteProgram n m types} (H : FuncAs e f F)
    (hf : P.funcs[P.entry]? = some f) (h0 : F.entry.val = 0) {o : Outcome} (h : Ccam.Runs P lim o) :
    ∃ k, runBudgeted F k (start F lim.maxSteps) = some (endAs e o) := by
  obtain ⟨k, hk⟩ := h
  have R : StateAs P lim f (start F lim.maxSteps) (Ccam.init P) := ⟨hf, rfl, h0.symm, fun _ => rfl, rfl, rfl⟩
  exact ⟨k, by rw [run_same e H k R, hk]; rfl⟩

end

/-! ### Which programs these are -/

/-- The instruction is not a call. -/
def NoCall : Instr → Prop
  | .call .. => False
  | _ => True

/-- Control does not go on to the instruction after this one. -/
def Final : Instr → Prop
  | .jump _ | .branch .. | .ret _ | .retVoid | .trap _ => True
  | _ => False

/-- The registers that the function declares. -/
def typesOf (f : Func) : RegTypes f.regTypes.length := fun i => f.regTypes[i]

theorem typesOf_get {f : Func} {r : Nat} {t : Ty} (h : f.regTypes[r]? = some t) :
    ∃ i : Fin f.regTypes.length, i.val = r ∧ typesOf f i = t := by
  obtain ⟨h1, h2⟩ := List.getElem?_eq_some_iff.1 h
  exact ⟨⟨r, h1⟩, rfl, h2⟩

theorem instr_exists (e : String → Trap) {P : Program} {f : Func} {m : Nat} (hm : f.code.length = m) {i : Instr}
    (H : Ccam.InstrOk P f i) (hn : NoCall i) :
    ∃ mi : MachineInstr f.regTypes.length m (typesOf f), InstrAs e i mi ∧ (Final i → machineInstrIsTerminal mi = true) := by
  subst hm
  cases i with
  | constI d x => obtain ⟨d, rfl, hd⟩ := typesOf_get H.1; exact ⟨_, .constI d x hd (inI64B_iff.2 H.2), False.elim⟩
  | constB d b => obtain ⟨d, rfl, hd⟩ := typesOf_get H; exact ⟨_, .constB d b hd, False.elim⟩
  | move d r =>
      obtain ⟨t, h1, h2⟩ := H
      obtain ⟨d, rfl, hd⟩ := typesOf_get h1; obtain ⟨r, rfl, hr⟩ := typesOf_get h2
      exact ⟨_, .move ⟨d, r, hd.trans hr.symm⟩, False.elim⟩
  | arith op d l r =>
      obtain ⟨h1, h2, h3⟩ := H
      obtain ⟨d, rfl, hd⟩ := typesOf_get h1; obtain ⟨l, rfl, hl⟩ := typesOf_get h2
      obtain ⟨r, rfl, hr⟩ := typesOf_get h3
      cases op with
      | add => exact ⟨_, .add ⟨d, l, r, hd, hl, hr⟩, False.elim⟩
      | sub => exact ⟨_, .sub ⟨d, l, r, hd, hl, hr⟩, False.elim⟩
      | mul => exact ⟨_, .mul ⟨d, l, r, hd, hl, hr⟩, False.elim⟩
      | div => exact ⟨_, .div ⟨d, l, r, hd, hl, hr⟩, False.elim⟩
      | rem => exact ⟨_, .rem ⟨d, l, r, hd, hl, hr⟩, False.elim⟩
  | cmp op d l r =>
      obtain ⟨h1, h2, h3⟩ := H
      obtain ⟨d, rfl, hd⟩ := typesOf_get h1; obtain ⟨l, rfl, hl⟩ := typesOf_get h2
      obtain ⟨r, rfl, hr⟩ := typesOf_get h3
      cases op with
      | eq => exact ⟨_, .eq ⟨d, l, r, hd, hl, hr⟩, False.elim⟩
      | lt => exact ⟨_, .lt ⟨d, l, r, hd, hl, hr⟩, False.elim⟩
  | notB d r =>
      obtain ⟨d, rfl, hd⟩ := typesOf_get H.1; obtain ⟨r, rfl, hr⟩ := typesOf_get H.2
      exact ⟨_, .notB ⟨d, r, hd, hr⟩, False.elim⟩
  | jump t => exact ⟨_, .jump ⟨t, H⟩, fun _ => rfl⟩
  | branch c t u =>
      obtain ⟨c, rfl, hc⟩ := typesOf_get H.1
      exact ⟨_, .branch ⟨c, hc, ⟨t, H.2.1⟩, ⟨u, H.2.2⟩⟩, fun _ => rfl⟩
  | call => exact hn.elim
  | ret r =>
      obtain ⟨t, -, h2⟩ := H
      obtain ⟨r, rfl, hr⟩ := typesOf_get h2
      cases t with
      | int => exact ⟨_, .retInt r hr, fun _ => rfl⟩
      | bool => exact ⟨_, .retBool r hr, fun _ => rfl⟩
  | retVoid => exact ⟨_, .retVoid, fun _ => rfl⟩
  | trap s => exact ⟨_, .trap s, fun _ => rfl⟩

/-- **Every valid program whose entry function makes no call is a program of `Machine.lean`.** That model
asks that the last instruction does not go on to the next one, also if it cannot be reached; `Valid` asks
it only of those that can be, so it is a condition here. -/
theorem ofValid (e : String → Trap) {P : Program} (V : Ccam.Valid P) {f : Func} (hf : P.funcs[P.entry]? = some f)
    (hn : ∀ i ∈ f.code, NoCall i) (hl : ∀ i, f.code.getLast? = some i → Final i) :
    ∃ (m : Nat) (F : FiniteProgram f.regTypes.length m (typesOf f)), FuncAs e f F ∧ F.entry.val = 0 := by
  have K := V.funcs f (List.mem_of_getElem? hf)
  obtain ⟨m, hm⟩ : ∃ m, f.code.length = m + 1 := ⟨f.code.length - 1, by have := K.flow 0 .entry; omega⟩
  have H : ∀ pc : Fin (m + 1), ∃ mi : MachineInstr f.regTypes.length (m + 1) (typesOf f),
      InstrAs e (f.code[pc.val]'(by omega)) mi ∧
        (Final (f.code[pc.val]'(by omega)) → machineInstrIsTerminal mi = true) := fun pc =>
    instr_exists e hm (K.instrs pc _ (List.getElem?_eq_getElem (by omega))) (hn _ (List.getElem_mem _))
  refine ⟨m, ⟨fun pc => (H pc).choose, 0, (H (Fin.last m)).choose_spec.2 (hl _ ?_)⟩,
    ⟨?_, hm, fun pc => ⟨_, List.getElem?_eq_getElem (by omega), (H pc).choose_spec.1⟩⟩, rfl⟩
  · have : f.code.length - 1 = (Fin.last m).val := by simp [hm]
    rw [List.getLast?_eq_getElem?, this]; exact List.getElem?_eq_getElem (by simp [hm])
  · exact List.ext_getElem (by simp) fun i h1 h2 => by simp [typesOf]

/-- The instruction as `Ccam.lean` writes it, with a string for each reason. -/
def instrOf {n m : Nat} {types : RegTypes n} (name : Trap → String) : MachineInstr n m types → Instr
  | .constInt d x _ _ => .constI d x
  | .constBool d b _ => .constB d b
  | .move i => .move i.dst i.src
  | .add i => .arith .add i.dst i.lhs i.rhs
  | .sub i => .arith .sub i.dst i.lhs i.rhs
  | .mul i => .arith .mul i.dst i.lhs i.rhs
  | .div i => .arith .div i.dst i.lhs i.rhs
  | .rem i => .arith .rem i.dst i.lhs i.rhs
  | .lessThan i => .cmp .lt i.dst i.lhs i.rhs
  | .equal i => .cmp .eq i.dst i.lhs i.rhs
  | .booleanNot i => .notB i.dst i.src
  | .jump t => .jump t
  | .branch i => .branch i.cond i.if_true i.if_false
  | .retInt r _ => .ret r
  | .retBool r _ => .ret r
  | .retVoid => .retVoid
  | .explicitTrap t => .trap (name t)

/-- One choice of strings for the reasons, and how to read them back. -/
def nameOf : Trap → String
  | .integerOverflow => "integer_overflow"
  | .divisionByZero => "division_by_zero"
  | .uninitialisedRegister => "uninitialised_register"
  | .invalidRegister => "invalid_register"
  | .typeMismatch => "type_mismatch"
  | .invalidControlFlow => "invalid_control_flow"
  | .callDepthLimit => "call_depth_limit"
  | .instructionLimit => "instruction_limit"

def readName (s : String) : Trap :=
  ([.integerOverflow, .divisionByZero, .uninitialisedRegister, .invalidRegister, .typeMismatch,
    .callDepthLimit, .instructionLimit].find? fun t => nameOf t == s).getD .invalidControlFlow

theorem readName_nameOf (t : Trap) : readName (nameOf t) = t := by cases t <;> rfl

/-- **Every program of `Machine.lean` is a function of `Ccam.lean`.** `nameOf` and `readName` will do for
`name` and `e`. -/
theorem toCcam {n m : Nat} {types : RegTypes n} (e : String → Trap) (name : Trap → String) (he : ∀ t, e (name t) = t)
    (F : FiniteProgram n m types) (fname : String) (ret : Option Ty) :
    FuncAs e { name := fname, regTypes := List.ofFn types, paramCount := 0, retType := ret,
               code := List.ofFn fun pc => instrOf name (F.code pc) } F where
  regs := rfl
  length := by simp
  code := fun pc => by
    refine ⟨instrOf name (F.code pc), by rw [List.getElem?_ofFn, dif_pos pc.isLt], ?_⟩
    cases F.code pc with
    | explicitTrap t => have := InstrAs.trap (n := n) (types := types) (m := m + 1) (e := e) (name t); rwa [he] at this
    | _ => constructor

end CapstanVerification.Compiler.OneFrame
