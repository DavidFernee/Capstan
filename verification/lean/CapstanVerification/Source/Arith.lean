import CapstanVerification.Source.EvaluatorSource
import CapstanVerification.Source.Rules
import CapstanVerification.Compiler.Ccam

/-!
The evaluator's arithmetic refines the model, for every pair of 64-bit operands.

`ccam_add`, `ccam_sub`, `ccam_mul`, `ccam_div` and `ccam_rem`, as written in
`verification/ccam_core.cap`, return exactly the model's result: its value, or its trap. They do so
without an overflow, a division by zero or any other stop of their own.
-/

namespace CapstanVerification.Source

open Evaluator Compiler.Ccam

/-- The evaluator's name for a trap. -/
def trapText : TrapCode → String
  | .integerOverflow => "integer_overflow"
  | .divisionByZero => "division_by_zero"
  | .uninitialisedRegister => "uninitialised_register"
  | .invalidRegister => "invalid_register"
  | .registerTypeMismatch => "register_type_mismatch"
  | .stepLimitExceeded => "step_limit_exceeded"
  | .callDepthExceeded => "call_depth_exceeded"
  | .explicitTrap _ => "explicit_trap"
  | .invalidProgramCounter => "invalid_program_counter"

/-- The `CCAMIntResult` that stands for a result of the model. -/
def intResult : Except TrapCode Int → Obj
  | .ok x => .struct "CCAMIntResult" [("ok", .bool true), ("value", .int x), ("trap", .str "")]
  | .error t => .struct "CCAMIntResult"
      [("ok", .bool false), ("value", .int 0), ("trap", .str (trapText t))]

theorem max_val (n : Nat) : globVal program (n + 1) "CCAM_I64_MAX" = .ok (.int intMax) := by
  simp [globVal, program, const, const_CCAM_I64_MAX, orStuck, evalE, bind, Except.bind, intMax]

theorem min_val (n : Nat) : globVal program (n + 1) "CCAM_I64_MIN" = .ok (.int intMin) := by
  simp [globVal, program, const, const_CCAM_I64_MIN, orStuck, evalE, bind, Except.bind, binop, fit,
    intMin, intMax]

/-- The model's result as a condition on the exact value. -/
theorem checked_result (x : Int) : intResult (checked x) =
    if intMin ≤ x ∧ x ≤ intMax then intResult (.ok x) else intResult (.error .integerOverflow) := by
  unfold checked InRange intMin intMax; split <;> rfl

/-! ### The range tests that `ccam_mul` makes by division -/

theorem max_tdiv_lt {a c : Int} (hc : 0 < c) : intMax.tdiv c < a ↔ intMax < a * c := by
  rw [Int.tdiv_eq_ediv_of_nonneg (by decide), Int.ediv_lt_iff_lt_mul hc]

theorem lt_min_tdiv {a c : Int} (hc : 0 < c) : a < intMin.tdiv c ↔ a * c < intMin := by
  have h : intMin.tdiv c = -((-intMin).tdiv c) := by rw [Int.neg_tdiv, Int.neg_neg]
  have h2 : (-intMin).tdiv c < -a ↔ -intMin < -a * c := by
    rw [Int.tdiv_eq_ediv_of_nonneg (by decide), Int.ediv_lt_iff_lt_mul hc]
  rw [Int.neg_mul] at h2
  omega

theorem lt_max_tdiv {a c : Int} (hc : c < 0) : a < intMax.tdiv c ↔ intMax < a * c := by
  have h : intMax.tdiv c = -(intMax.tdiv (-c)) := by rw [Int.tdiv_neg, Int.neg_neg]
  have h2 := max_tdiv_lt (a := -a) (c := -c) (by omega)
  rw [Int.neg_mul_neg] at h2
  omega

theorem tdiv_range {x c : Int} (h1 : intMin ≤ x) (h2 : x ≤ intMax) (h : ¬(x = intMin ∧ c = -1)) :
    intMin ≤ x.tdiv c ∧ x.tdiv c ≤ intMax := by
  have hle := Int.natAbs_tdiv_le_natAbs x c
  unfold intMin intMax at *
  by_cases hx : x = -9223372036854775808
  · subst hx
    have hc : c ≠ -1 := fun hc => h ⟨rfl, hc⟩
    refine ⟨by omega, ?_⟩
    by_cases h0 : c = 0
    · subst h0; decide
    by_cases h1 : 0 < c
    · have := Int.tdiv_nonneg (a := 9223372036854775808) (b := c) (by decide) (by omega)
      have := Int.neg_tdiv 9223372036854775808 c
      omega
    · have e : (-9223372036854775808 : Int).tdiv c = (9223372036854775808 : Int).tdiv (-c) := by
        rw [Int.tdiv_neg, ← Int.neg_tdiv]
      have := (Int.ediv_lt_iff_lt_mul (a := 9223372036854775808) (b := 9223372036854775808)
        (c := -c) (by omega)).2 (by omega)
      rw [e, Int.tdiv_eq_ediv_of_nonneg (by decide)]
      omega
  · omega

theorem tmod_range {a b : Int} (hb : InRange b) (h0 : b ≠ 0) :
    intMin ≤ a.tmod b ∧ a.tmod b ≤ intMax := by
  have h1 := Int.natAbs_tmod a b
  have h2 := Nat.mod_lt a.natAbs (show 0 < b.natAbs by omega)
  unfold InRange at hb; unfold intMin intMax
  omega

/-! ### The five operations -/

/-- After `run_source`: only range tests are left. -/
local macro "finish_ranges" : tactic => `(tactic| (
  unfold InRange intMin intMax at *
  simp only [intResult, trapText]
  repeat' split
  all_goals first | with_reducible rfl | (exfalso; omega)))

theorem add_run (a b : Int) (ha : InRange a) (hb : InRange b) (n : Nat) (h : Heap) :
    callN program (n + 2) "ccam_add" [.int a, .int b] h = .ok (.ref h.length,
      h ++ [intResult (evalArith .add a b)]) := by
  rw [callN_eq program (n + 1) "ccam_add" ccam_add _ _ rfl rfl]
  simp only [ccam_add, evalArith, checked_result]
  run_source [max_val, min_val, fit]
  finish_ranges

theorem sub_run (a b : Int) (ha : InRange a) (hb : InRange b) (n : Nat) (h : Heap) :
    callN program (n + 2) "ccam_sub" [.int a, .int b] h = .ok (.ref h.length,
      h ++ [intResult (evalArith .sub a b)]) := by
  rw [callN_eq program (n + 1) "ccam_sub" ccam_sub _ _ rfl rfl]
  simp only [ccam_sub, evalArith, checked_result]
  run_source [max_val, min_val, fit]
  finish_ranges

theorem div_run (a b : Int) (ha : InRange a) (hb : InRange b) (n : Nat) (h : Heap) :
    callN program (n + 2) "ccam_div" [.int a, .int b] h = .ok (.ref h.length,
      h ++ [intResult (evalArith .div a b)]) := by
  rw [callN_eq program (n + 1) "ccam_div" ccam_div _ _ rfl rfl]
  by_cases h0 : b = 0
  · subst h0
    simp only [ccam_div, evalArith]
    run_source [min_val, fit]
    rfl
  by_cases hm : a = intMin ∧ b = -1
  · obtain ⟨rfl, rfl⟩ := hm
    simp only [ccam_div, evalArith, checked_result]
    run_source [min_val, fit]
    rfl
  · have hr := tdiv_range (c := b) ha.1 ha.2 hm
    simp only [ccam_div, evalArith, checked_result]
    run_source [min_val, fit, h0, if_pos hr, checked_result]
    finish_ranges

theorem rem_run (a b : Int) (ha : InRange a) (hb : InRange b) (n : Nat) (h : Heap) :
    callN program (n + 2) "ccam_rem" [.int a, .int b] h = .ok (.ref h.length,
      h ++ [intResult (evalArith .rem a b)]) := by
  rw [callN_eq program (n + 1) "ccam_rem" ccam_rem _ _ rfl rfl]
  by_cases h0 : b = 0
  · subst h0
    simp only [ccam_rem, evalArith]
    run_source [min_val, fit]
    rfl
  by_cases hm : a = intMin ∧ b = -1
  · obtain ⟨rfl, rfl⟩ := hm
    simp only [ccam_rem, evalArith]
    run_source [min_val, fit]
    rfl
  · have hr := tmod_range (a := a) hb h0
    simp only [ccam_rem, evalArith]
    run_source [min_val, fit, h0, if_pos hr, checked_result]
    finish_ranges

/-- The value `ccam_mul` returns; the cases below cover the signs of the operands. -/
def MulRun (a b : Int) : Prop := ∀ (n : Nat) (h : Heap),
    callN program (n + 2) "ccam_mul" [.int a, .int b] h = .ok (.ref h.length,
      h ++ [intResult (evalArith .mul a b)])

private theorem mul_neg_neg {a b : Int} (a1 : a < 0) (b1 : b < 0)
    (h1 : ¬(a = intMin ∧ b = -1)) (h2 : ¬(b = intMin ∧ a = -1)) : MulRun a b := by
  intro n h
  rw [callN_eq program (n + 1) "ccam_mul" ccam_mul _ _ rfl rfl]
  simp only [ccam_mul, evalArith, checked_result]
  have a0 : a ≠ 0 := by omega
  have b0 : b ≠ 0 := by omega
  have rb := tdiv_range (x := intMax) (c := b) (by decide) (by decide) (by simp [intMin, intMax])
  have hp := Int.mul_pos_of_neg_of_neg a1 b1
  have a2 : ¬0 < a := by omega
  have b2 : ¬0 < b := by omega
  run_source [max_val, min_val, fit, a0, b0, a1, b1, a2, b2, if_pos rb, lt_max_tdiv b1]
  finish_ranges

private theorem mul_neg_pos {a b : Int} (hb : InRange b) (a1 : a < 0) (b1 : 0 < b) :
    MulRun a b := by
  intro n h
  rw [callN_eq program (n + 1) "ccam_mul" ccam_mul _ _ rfl rfl]
  simp only [ccam_mul, evalArith, checked_result]
  have a0 : a ≠ 0 := by omega
  have b0 : b ≠ 0 := by omega
  have hp := Int.mul_neg_of_neg_of_pos a1 b1
  have a2 : ¬0 < a := by omega
  have b2 : ¬b < 0 := by omega
  have r := tdiv_range (x := intMin) (c := b) (by decide) (by decide) (by omega)
  run_source [max_val, min_val, fit, a0, b0, a1, b1, a2, b2, if_pos r, lt_min_tdiv b1]
  finish_ranges

private theorem mul_pos_neg {a b : Int} (ha : InRange a) (a1 : 0 < a) (b1 : b < 0) :
    MulRun a b := by
  intro n h
  rw [callN_eq program (n + 1) "ccam_mul" ccam_mul _ _ rfl rfl]
  simp only [ccam_mul, evalArith, checked_result]
  have a0 : a ≠ 0 := by omega
  have b0 : b ≠ 0 := by omega
  have hp := Int.mul_neg_of_pos_of_neg a1 b1
  have a2 : ¬a < 0 := by omega
  have b2 : ¬0 < b := by omega
  have r := tdiv_range (x := intMin) (c := a) (by decide) (by decide) (by omega)
  run_source [max_val, min_val, fit, a0, b0, a1, b1, a2, b2, if_pos r, lt_min_tdiv a1,
    Int.mul_comm b a]
  finish_ranges

private theorem mul_pos_pos {a b : Int} (ha : InRange a) (hb : InRange b) (a1 : 0 < a) (b1 : 0 < b) :
    MulRun a b := by
  intro n h
  rw [callN_eq program (n + 1) "ccam_mul" ccam_mul _ _ rfl rfl]
  simp only [ccam_mul, evalArith, checked_result]
  have a0 : a ≠ 0 := by omega
  have b0 : b ≠ 0 := by omega
  have rb := tdiv_range (x := intMax) (c := b) (by decide) (by decide) (by simp [intMin, intMax])
  have hp := Int.mul_pos a1 b1
  have a2 : ¬a < 0 := by omega
  have b2 : ¬b < 0 := by omega
  run_source [max_val, min_val, fit, a0, b0, a1, b1, a2, b2, if_pos rb, max_tdiv_lt b1]
  finish_ranges

theorem mul_run (a b : Int) (ha : InRange a) (hb : InRange b) (n : Nat) (h : Heap) :
    callN program (n + 2) "ccam_mul" [.int a, .int b] h = .ok (.ref h.length,
      h ++ [intResult (evalArith .mul a b)]) := by
  by_cases a0 : a = 0
  · subst a0
    rw [callN_eq program (n + 1) "ccam_mul" ccam_mul _ _ rfl rfl]
    simp only [ccam_mul, evalArith, checked_result]
    run_source [fit]
    simp [intMin, intMax, intResult]
  by_cases b0 : b = 0
  · subst b0
    rw [callN_eq program (n + 1) "ccam_mul" ccam_mul _ _ rfl rfl]
    simp only [ccam_mul, evalArith, checked_result]
    run_source [fit, a0]
    simp [intMin, intMax, intResult]
  by_cases h1 : a = intMin ∧ b = -1
  · obtain ⟨rfl, rfl⟩ := h1
    rw [callN_eq program (n + 1) "ccam_mul" ccam_mul _ _ rfl rfl]
    simp only [ccam_mul, evalArith, checked_result]
    run_source [min_val, fit]
    rfl
  by_cases h2 : b = intMin ∧ a = -1
  · obtain ⟨rfl, rfl⟩ := h2
    rw [callN_eq program (n + 1) "ccam_mul" ccam_mul _ _ rfl rfl]
    simp only [ccam_mul, evalArith, checked_result]
    run_source [min_val, fit]
    rfl
  have goal : MulRun a b := by
    rcases Int.lt_or_gt_of_ne a0 with a1 | a1 <;> rcases Int.lt_or_gt_of_ne b0 with b1 | b1
    · exact mul_neg_neg a1 b1 h1 h2
    · exact mul_neg_pos hb a1 b1
    · exact mul_pos_neg ha a1 b1
    · exact mul_pos_pos ha hb a1 b1
  exact goal n h

/-- The function that carries out each arithmetic instruction. -/
def arithName : ArithOp → String
  | .add => "ccam_add"
  | .sub => "ccam_sub"
  | .mul => "ccam_mul"
  | .div => "ccam_div"
  | .rem => "ccam_rem"

theorem arith_run (op : ArithOp) (a b : Int) (ha : InRange a) (hb : InRange b) (n : Nat) (h : Heap) :
    callN program (n + 2) (arithName op) [.int a, .int b] h = .ok (.ref h.length,
      h ++ [intResult (evalArith op a b)]) := by
  cases op
  · exact add_run a b ha hb n h
  · exact sub_run a b ha hb n h
  · exact mul_run a b ha hb n h
  · exact div_run a b ha hb n h
  · exact rem_run a b ha hb n h

/-- Requirements R03.01 to R03.05. For all 64-bit `a` and `b`, the evaluator's function returns one
new object, the model's result, changes nothing else in the heap, and never stops by itself. -/
theorem arith_refines (op : ArithOp) (a b : Int) (ha : InRange a) (hb : InRange b) (h : Heap) :
    Returns program (arithName op) [.int a, .int b] h (.ref h.length)
      (h ++ [intResult (evalArith op a b)]) :=
  .of_add 2 fun n => arith_run op a b ha hb n h

end CapstanVerification.Source
