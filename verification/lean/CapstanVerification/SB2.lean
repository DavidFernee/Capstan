import CapstanVerification.SB1

namespace CapstanVerification.SeverityBound.SB2

open SB1 (Triple maximum)

/-- The six impact levels are independently restricted to None or Low. -/
def bounded (t : Triple) : Prop :=
  t.val / 9 < 2 ∧ (t.val / 3) % 3 < 2 ∧ t.val % 3 < 2

def envelope (v s : Triple) : Prop := bounded v ∧ bounded s

instance (t : Triple) : Decidable (bounded t) := by
  unfold bounded
  infer_instance

instance (v s : Triple) : Decidable (envelope v s) := by
  unfold envelope
  infer_instance

/- Exact for the pinned maxima, without restrictions on exploitability.
    A maximum outside the envelope need not be the score of a given case. -/
set_option maxRecDepth 4096 in
set_option maxHeartbeats 4000000 in
theorem exact_table : ∀ v s : Triple,
    (envelope v s ↔ maximum v s < 70) ∧
    (envelope v s → SB1.within v s = true) ∧
    (envelope v s → maximum v s = (if v.val = 0 ∧ s.val = 0 then 0 else 69)) ∧
    (¬ envelope v s → 77 ≤ maximum v s) := by
  decide +kernel

theorem tight : envelope 13 13 ∧ maximum 13 13 = 69 := by decide

theorem strictly_stronger :
    SB1.within 0 2 = true ∧ ¬ envelope 0 2 ∧ maximum 0 2 = 77 := by decide

variable {C P : Type}

def BelowHigh (m : Model C P) : Prop :=
  ∀ c, m.scope c → m.possible c →
    (∃ score, m.rating c score) ∧ ∀ score, m.rating c score → score.val < 70

theorem sb2 (m : Model C P) (v s : C → Triple)
    (rated : ∀ c, m.scope c → m.possible c → ∃ score, m.rating c score)
    (faithful : ∀ c score, m.scope c → m.possible c → m.rating c score →
      score.val ≤ maximum (v c) (s c))
    (primary : ∀ c, m.scope c → m.possible c → bounded (v c))
    (subsequent : ∀ c, m.scope c → m.possible c → bounded (s c)) :
    BelowHigh m := by
  intro c hs hp
  refine ⟨rated c hs hp, ?_⟩
  intro score hr
  exact Nat.lt_of_le_of_lt (faithful c score hs hp hr)
    ((exact_table (v c) (s c)).1.mp ⟨primary c hs hp, subsequent c hs hp⟩)

theorem implies_sb1 (m : Model C P) (h : BelowHigh m) : SB1.BelowCritical m := by
  intro c hs hp
  obtain ⟨rated, bound⟩ := h c hs hp
  exact ⟨rated, fun score hr => Nat.lt_trans (bound score hr) (by decide)⟩

/-- The converse requires attainability in the model, not just a table entry. -/
theorem necessary_if_attained (m : Model C P) (v s : C → Triple)
    (attained : ∀ c, m.scope c → m.possible c →
      ∃ score, m.rating c score ∧ score.val = maximum (v c) (s c))
    (h : BelowHigh m) (c : C) (hs : m.scope c) (hp : m.possible c) :
    envelope (v c) (s c) := by
  obtain ⟨score, hr, eq⟩ := attained c hs hp
  apply (exact_table (v c) (s c)).1.mpr
  rw [← eq]
  exact (h c hs hp).2 score hr

end CapstanVerification.SeverityBound.SB2
