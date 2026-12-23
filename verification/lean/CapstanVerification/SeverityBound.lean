import CapstanVerification.TransactionTypestate

namespace CapstanVerification.SeverityBound

-- One unit is a tenth. The rating is supplied externally, not computed here.
abbrev Score := Fin 101

def lowOrNone (s : Score) : Prop := s.val < 40

theorem boundary : lowOrNone 39 ∧ ¬ lowOrNone 40 ∧
    ¬ lowOrNone 70 ∧ ¬ lowOrNone 90 ∧ ¬ lowOrNone 100 := by
  unfold lowOrNone
  decide

-- Case includes the program, environment and candidate finding. Multiple
-- ratings per case are permitted. No rating is different from a zero rating.
structure Model (Case Property : Type) where
  scope : Case → Prop
  possible : Case → Prop
  rating : Case → Score → Prop
  violated : Case → Property → Prop

variable {Case Property : Type}

def Ceiling (m : Model Case Property) : Prop :=
  ∀ c, m.scope c → m.possible c →
    (∃ s, m.rating c s) ∧ (∀ s, m.rating c s → lowOrNone s)

theorem transfer (m : Model Case Property)
    (rated : ∀ c, m.scope c → m.possible c → ∃ s, m.rating c s)
    (cover : ∀ c s, m.scope c → m.rating c s → 40 ≤ s.val →
      ∃ p, m.violated c p)
    (preserved : ∀ c p, m.scope c → m.possible c → ¬ m.violated c p) :
    Ceiling m := by
  intro c inScope possible
  refine ⟨rated c inScope possible, ?_⟩
  intro s rating
  unfold lowOrNone
  apply Nat.lt_of_not_ge
  intro high
  obtain ⟨p, bad⟩ := cover c s inScope rating high
  exact preserved c p inScope possible bad

-- The transfer theorem is close to modus ponens (review finding M4). The two
-- instantiations below show that it can hold for reasons that say nothing
-- about Capstan. An empty scope makes the ceiling vacuous. A property set that
-- restates the threshold makes impact coverage trivial, so `preserved` is then
-- the ceiling itself. A claim built on `transfer` is only as strong as the
-- independent justification of the universe and of the property set.
theorem transfer_vacuous_scope (m : Model Case Property)
    (empty : ∀ c, ¬ m.scope c) : Ceiling m := by
  intro c inScope _
  exact absurd inScope (empty c)

def restated (m : Model Case Property) : Model Case Unit where
  scope := m.scope
  possible := m.possible
  rating := m.rating
  violated := fun c _ => ∃ s, m.rating c s ∧ 40 ≤ s.val

theorem restated_cover_trivial (m : Model Case Property) :
    ∀ c s, (restated m).scope c → (restated m).rating c s → 40 ≤ s.val →
      ∃ p, (restated m).violated c p :=
  fun _ s _ r h => ⟨(), s, r, h⟩

-- Removing coverage breaks the implication even with a nonempty observed
-- subset and a total, single-valued rating. These are abstract data only.
def sample : Model Bool Unit where
  scope := fun _ => True
  possible := fun _ => True
  rating := fun c s => s = (if c then 40 else 39)
  violated := fun _ _ => False

theorem observed_subset_insufficient :
    (∀ s, sample.rating false s → lowOrNone s) ∧
    (∀ c, ∃ s, sample.rating c s) ∧
    (∀ c p, ¬ sample.violated c p) ∧ ¬ Ceiling sample := by
  refine ⟨?_, ?_, ?_, ?_⟩
  · intro s h
    have eq : s = 39 := h
    exact eq.symm ▸ boundary.1
  · intro c
    exact ⟨if c then 40 else 39, rfl⟩
  · intro _ _ h
    exact h
  · intro h
    exact boundary.2.1 ((h true True.intro True.intro).2 40 rfl)

-- Concrete #325 pilot. Successful operations only, one transaction.
def run : TxPhase → List TxOperation → Option TxPhase
  | phase, [] => some phase
  | phase, op :: rest => (txTransition phase op).bind (fun next => run next rest)

theorem commit_requires_decision (phase : TxPhase) (rest : List TxOperation)
    (finalPhase : TxPhase) (ok : run phase (.commit :: rest) = some finalPhase) :
    phase = .commitDecided := by
  cases phase <;> first | rfl | simp [run, txTransition] at ok

theorem abort_after_decision_impossible (ops : List TxOperation)
    (hasAbort : TxOperation.abort ∈ ops) : run .commitDecided ops = none := by
  have aux : ∀ (xs : List TxOperation) (p : TxPhase),
      (p = .commitDecided ∨ p = .committed ∨ p = .released) →
      TxOperation.abort ∈ xs → run p xs = none := by
    intro xs
    induction xs with
    | nil => simp
    | cons op rest ih =>
      intro p hp ha
      rcases hp with rfl | rfl | rfl <;> cases op <;>
        simp [run, txTransition] at ha ⊢
      · exact ih .committed (Or.inr (Or.inl rfl)) ha
      · exact ih .released (Or.inr (Or.inr rfl)) ha
  exact aux ops .commitDecided (Or.inl rfl) hasAbort

theorem successful_path :
    run .open [.prepare, .decideCommit, .commit, .release] = some .released := by
  rfl

end CapstanVerification.SeverityBound
