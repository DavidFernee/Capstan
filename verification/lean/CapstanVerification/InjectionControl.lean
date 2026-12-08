import Std

namespace CapstanVerification

/-!
# Injection provenance: comparisons with input bytes

Models the comparison rule of the laundering analysis in compiler/checker.cap
(`refine_equality`, decided by `content_derived` from the bytes-only pass
`flow_fix (content = true)`):

* a variable compared with a value derived from input bytes is derived;
* a value derived only from the input's length is not, so `i < t.len()` marks
  nothing;
* a comparison with a literal marks nothing.

As with `InjectionChecker.lean`, this is a model of the source, kept in step by
the fixture guard in `check_injection_checker_source.py`; Lean does not parse
checker.cap. LIMIT: values the program chooses under branches on input bytes
(literals, bit weights, classification codes) are not derived, by design, and
nothing is claimed about them here.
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

/-- `refine_equality`: comparing a variable with a derived value marks the variable. -/
def refineComparison (cmarks marks : List Nat) (lhs rhs : ControlExpr) : List Nat :=
  match lhs with
  | .var slot => if contentDerived cmarks rhs then slot :: marks else marks
  | _ => marks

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

/-- `i < t.len()` marks nothing: a length is not an input byte. -/
theorem length_comparison_marks_nothing
    (cmarks marks : List Nat) (i : Nat) (input : ControlExpr) :
    refineComparison cmarks marks (.var i) (.length input) = marks := by
  simp [refineComparison, contentDerived]

/-- Refinement never removes marks. -/
theorem refineComparison_monotone
    (cmarks marks : List Nat) (lhs rhs : ControlExpr) :
    ∀ x, x ∈ marks → x ∈ refineComparison cmarks marks lhs rhs := by
  intro x hx
  unfold refineComparison
  split
  · split
    · exact List.mem_cons_of_mem _ hx
    · exact hx
  · exact hx

end CapstanVerification
