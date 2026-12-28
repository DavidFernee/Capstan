import Lean
import CapstanVerification.Source.Fuel
import CapstanVerification.Compiler.Assembly

/-!
The emitter's small functions: labels, slots and lines. Each is proved to write the text of the lines of
`Compiler/Assembly.lean`.

`text_eq` decides that two strings built from literals and the same variable parts are equal.
-/

namespace CapstanVerification.Source

open Evaluator Compiler

open Lean Meta Simp in
/-- Two literals side by side become one. -/
simproc_decl mergeText ((_ : String) ++ ((_ : String) ++ (_ : String))) := fun e => do
  let_expr HAppend.hAppend _ _ _ _ a r ← e | return .continue
  let_expr HAppend.hAppend _ _ _ _ b x ← r | return .continue
  let some s := (← String.fromExpr? a) | return .continue
  let some t := (← String.fromExpr? b) | return .continue
  let new ← mkAppM ``HAppend.hAppend #[toExpr (s ++ t), x]
  let proof ← mkEqSymm (← mkAppM ``String.append_assoc #[a, b, x])
  return .visit { expr := new, proof? := ← mkExpectedTypeHint proof (← mkEq e new) }

theorem natText (n : Nat) : toString ((n : Nat) : Int) = toString n := rfl
theorem zeroText : toString (BitVec.toInt (0 : BitVec 64)) = "0" := rfl
theorem negOneText : toString (BitVec.toInt (BitVec.ofInt 64 (-1))) = "-1" := rfl
theorem minText : toString (BitVec.toInt (BitVec.ofInt 64 (-9223372036854775808))) = "-9223372036854775808" := rfl
theorem oneText : toString (BitVec.toInt (1 : BitVec 64)) = "1" := rfl

syntax "text_simp" "[" Lean.Parser.Tactic.simpLemma,* "]" : tactic
macro_rules
  | `(tactic| text_simp [$ls,*]) => `(tactic| simp only [String.append_assoc, mergeText, String.reduceAppend, natText, zeroText, oneText, negOneText, minText,
      valSlot, valDisp, flagSlot, flagDisp, rax,
      Line.text, codeText, operandText, regText, globText, aluText, condText, Lab.text, $ls,*])

/-! ### The list of lines -/

/-- The heap `H` with the lines `L` in the list at `o`. -/
def W (H : Heap) (o : Nat) (L : List String) : Heap := H.set o (.list (L.map .str))

theorem W_of {h : Heap} {o : Nat} {L : List String} (e : h[o]? = some (.list (L.map .str))) : h = W h o L :=
  (set_same e).symm

theorem W_length (H : Heap) (o : Nat) (L : List String) : (W H o L).length = H.length := by simp [W]

theorem W_at {H : Heap} {o : Nat} (ho : o < H.length) (L : List String) :
    (W H o L)[o]? = some (.list (L.map .str)) := by simp [W, ho]

theorem W_ne {H : Heap} {o a : Nat} (ho : o ≠ a) (L : List String) : (W H o L)[a]? = H[a]? := by
  rw [W, List.getElem?_set_ne ho]

theorem W_grows {h H : Heap} {o : Nat} (G : Grows h H) (ho : h.length ≤ o) (L : List String) : Grows h (W H o L) :=
  G.set ho _

section
variable {n : Nat} {H : Heap} {o : Nat} (ho : o < H.length)

include ho in
theorem line_run (hn : 1 ≤ n) (s : String) (L : List String) :
    callN program n "ccam_x64_line" [.ref o, .str s] (W H o L) = .ok (.unit, W H o (L ++ [s ++ "\n"])) := by
  obtain ⟨n, rfl⟩ : ∃ m, n = m + 1 := ⟨n - 1, by omega⟩
  rw [callN_eq program n "ccam_x64_line" ccam_x64_line _ _ rfl rfl]
  simp only [ccam_x64_line]
  run_source [W_at ho, binop]
  simp [W]

theorem fits {x : Int} (h0 : 0 ≤ x) (h1 : x ≤ 10000000) : fit x = .ok (.int x) :=
  fit_ok (by simp only [intMin]; omega) (by simp only [intMax]; omega)

theorem slot_run (hn : 1 ≤ n) {r : Nat} (hr : r < 4096) (h : Heap) :
    callN program n "ccam_x64_slot" [.int r] h = .ok (.str (operandText (valSlot r)), h) := by
  obtain ⟨n, rfl⟩ : ∃ m, n = m + 1 := ⟨n - 1, by omega⟩
  rw [callN_eq program n "ccam_x64_slot" ccam_x64_slot _ _ rfl rfl]
  simp only [ccam_x64_slot]
  run_source [fits (x := r + 1) (by omega) (by omega), fits (x := (r + 1) * 8) (by omega) (by omega), prim, binop]
  rw [show ((r : Int) + 1) * 8 = ((8 * (r + 1) : Nat) : Int) by omega]
  text_simp []

theorem init_slot_run (hn : 1 ≤ n) {r m : Nat} (hr : r < 4096) (hm : m ≤ 4096) (h : Heap) :
    callN program n "ccam_x64_init_slot" [.int r, .int m] h = .ok (.str (operandText (flagSlot m r)), h) := by
  obtain ⟨n, rfl⟩ : ∃ m, n = m + 1 := ⟨n - 1, by omega⟩
  rw [callN_eq program n "ccam_x64_init_slot" ccam_x64_init_slot _ _ rfl rfl]
  simp only [ccam_x64_init_slot]
  run_source [fits (x := m + r) (by omega) (by omega), fits (x := m + r + 1) (by omega) (by omega),
    fits (x := (m + r + 1) * 8) (by omega) (by omega), prim, binop]
  rw [show ((m : Int) + r + 1) * 8 = ((8 * (m + r + 1) : Nat) : Int) by omega]
  text_simp []

include ho in
theorem check_run (hn : 2 ≤ n) {r m : Nat} (hr : r < 4096) (hm : m ≤ 4096) (L : List String) :
    callN program n "ccam_x64_check_initialized" [.ref o, .int r, .int m] (W H o L) =
      .ok (.unit, W H o (L ++ (checkL m r).map Line.text)) := by
  obtain ⟨n, rfl⟩ : ∃ m, n = m + 1 := ⟨n - 1, by omega⟩
  rw [callN_eq program n "ccam_x64_check_initialized" ccam_x64_check_initialized _ _ rfl rfl]
  simp only [ccam_x64_check_initialized]
  run_source [init_slot_run (by omega : 1 ≤ n) hr hm, line_run ho (by omega : 1 ≤ n), binop]
  simp only [checkL, List.append_assoc, List.map_cons, List.map_nil, List.cons_append, List.nil_append]
  text_simp []

include ho in
theorem mark_run (hn : 2 ≤ n) {r m : Nat} (hr : r < 4096) (hm : m ≤ 4096) (L : List String) :
    callN program n "ccam_x64_mark_initialized" [.ref o, .int r, .int m] (W H o L) =
      .ok (.unit, W H o (L ++ [Line.text (.code (.mov (flagSlot m r) (.imm 1)))])) := by
  obtain ⟨n, rfl⟩ : ∃ m, n = m + 1 := ⟨n - 1, by omega⟩
  rw [callN_eq program n "ccam_x64_mark_initialized" ccam_x64_mark_initialized _ _ rfl rfl]
  simp only [ccam_x64_mark_initialized]
  run_source [init_slot_run (by omega : 1 ≤ n) hr hm, line_run ho (by omega : 1 ≤ n), binop]
  text_simp []

theorem func_label_run (hn : 1 ≤ n) (k : Nat) (h : Heap) :
    callN program n "ccam_x64_function_label" [.int k] h = .ok (.str (Lab.text (.func k)), h) := by
  obtain ⟨n, rfl⟩ : ∃ m, n = m + 1 := ⟨n - 1, by omega⟩
  rw [callN_eq program n "ccam_x64_function_label" ccam_x64_function_label _ _ rfl rfl]
  simp only [ccam_x64_function_label]
  run_source [prim, binop]
  text_simp []

theorem instr_label_run (hn : 1 ≤ n) (k pc : Nat) (h : Heap) :
    callN program n "ccam_x64_instruction_label" [.int k, .int pc] h = .ok (.str (Lab.text (.instr k pc)), h) := by
  obtain ⟨n, rfl⟩ : ∃ m, n = m + 1 := ⟨n - 1, by omega⟩
  rw [callN_eq program n "ccam_x64_instruction_label" ccam_x64_instruction_label _ _ rfl rfl]
  simp only [ccam_x64_instruction_label]
  run_source [prim, binop]
  text_simp []
end

end CapstanVerification.Source
