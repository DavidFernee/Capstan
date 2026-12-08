import Std

namespace CapstanVerification

/-!
# Injection provenance: control dependencies (implicit flows)

Models the control-dependency rules added to the laundering analysis in
compiler/checker.cap (`refine_equality`, `content_derived`, `flow_walk_steered`
and the `f.ctl > 0` writes in `flow_walk`):

* a variable compared with a value derived from input bytes is derived;
* a condition steers only when it depends on input bytes; a length alone does
  not (the bytes-only pass, `flow_fix (content = true)`);
* every write, and every returned value, under a steered branch or loop is
  derived.

As with `InjectionChecker.lean`, this is a model of the source, kept in step by
the fixture guard in `check_injection_checker_source.py`; Lean does not parse
checker.cap. LIMIT: text rebuilt from literals chosen by steered branches is
not refused by the checker and is not claimed here.
-/

/-- Expressions as the bytes-only pass sees them. -/
inductive ControlExpr where
  | literal
  | inputByte
  | length (value : ControlExpr)
  | var (slot : Nat)
  | arithmetic (left right : ControlExpr)
  | comparison (left right : ControlExpr)
  deriving Repr

/-- `derived` in the bytes-only pass: lengths are not derived. -/
def contentDerived (cmarks : List Nat) : ControlExpr → Bool
  | .literal => false
  | .inputByte => true
  | .length _ => false
  | .var slot => slot ∈ cmarks
  | .arithmetic left right => contentDerived cmarks left || contentDerived cmarks right
  | .comparison left right => contentDerived cmarks left || contentDerived cmarks right

/-- Whether a branch or loop condition steers (`content_derived` on the condition). -/
def steers (cmarks : List Nat) (condition : ControlExpr) : Bool :=
  contentDerived cmarks condition

/-- `refine_equality`: comparing a variable with a derived value marks the variable. -/
def refineComparison (cmarks marks : List Nat) (lhs rhs : ControlExpr) : List Nat :=
  match lhs with
  | .var slot => if contentDerived cmarks rhs then slot :: marks else marks
  | _ => marks

/-- A write under the current control context (`f.ctl > 0` when steered). -/
def controlWrite (marks : List Nat) (steered : Bool) (slot : Nat) (valueDerived : Bool) :
    List Nat :=
  if steered || valueDerived then slot :: marks else marks

/-- A `return` under the current control context makes the result derived. -/
def controlReturn (steered valueDerived : Bool) : Bool :=
  steered || valueDerived

/-- `if (b == c)` with `b` an input byte: the counter `c` becomes derived. -/
theorem comparison_with_byte_marks_counter
    (cmarks marks : List Nat) (slot : Nat) (rhs : ControlExpr)
    (h : contentDerived cmarks rhs = true) :
    slot ∈ refineComparison cmarks marks (.var slot) rhs := by
  simp [refineComparison, h]

/-- Comparing with a literal marks nothing, so lexing against a vocabulary is unaffected. -/
theorem comparison_with_literal_marks_nothing
    (cmarks marks : List Nat) (lhs : ControlExpr) :
    refineComparison cmarks marks lhs .literal = marks := by
  cases lhs <;> simp [refineComparison, contentDerived]

/-- `i < t.len()` does not steer while `i` itself is not derived. -/
theorem length_bound_does_not_steer
    (cmarks : List Nat) (i : Nat) (input : ControlExpr) (hi : i ∉ cmarks) :
    steers cmarks (.comparison (.var i) (.length input)) = false := by
  simp [steers, contentDerived, hi]

/-- A condition on an input byte steers. -/
theorem byte_condition_steers
    (cmarks : List Nat) (other : ControlExpr) :
    steers cmarks (.comparison .inputByte other) = true := by
  simp [steers, contentDerived]

/-- Counting up to a byte, or setting bits under bit tests: a steered write marks. -/
theorem steered_write_marks
    (marks : List Nat) (slot : Nat) (valueDerived : Bool) :
    slot ∈ controlWrite marks true slot valueDerived := by
  simp [controlWrite]

/-- Outside steered control, a clean write marks nothing. -/
theorem unsteered_clean_write_marks_nothing
    (marks : List Nat) (slot : Nat) :
    controlWrite marks false slot false = marks := by
  simp [controlWrite]

/-- Control writes never remove marks. -/
theorem controlWrite_monotone
    (marks : List Nat) (steered : Bool) (slot : Nat) (valueDerived : Bool) :
    ∀ x, x ∈ marks → x ∈ controlWrite marks steered slot valueDerived := by
  intro x hx
  unfold controlWrite
  split
  · exact List.mem_cons_of_mem slot hx
  · exact hx

/-- A helper returning under a steered branch has a derived result. -/
theorem steered_return_is_derived (valueDerived : Bool) :
    controlReturn true valueDerived = true := by
  simp [controlReturn]

end CapstanVerification
