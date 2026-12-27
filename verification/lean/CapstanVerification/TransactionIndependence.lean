import CapstanVerification.TransactionTypestate

namespace CapstanVerification.TransactionIndependence

theorem lookup_other (c : TxContext) (a b : Nat) (q : TxPhase) (ne : a ≠ b) :
    (updateTxPhase c a q).find? (fun x => x.1 == b) =
    c.find? (fun x => x.1 == b) := by
  induction c with
  | nil => rfl
  | cons x xs ih =>
    unfold updateTxPhase at *
    simp only [List.map_cons, List.find?, ih]
    by_cases h : x.1 = a
    · simp [h, show (a == b) = false by simp [ne]]
    · simp [h]

theorem updates_commute (c : TxContext) (a b : Nat) (q r : TxPhase) (ne : a ≠ b) :
    updateTxPhase (updateTxPhase c a q) b r = updateTxPhase (updateTxPhase c b r) a q := by
  simp only [updateTxPhase, List.map_map]
  apply List.map_congr_left
  intro x _
  by_cases h : x.1 = a
  · simp [Function.comp, h, ne]
  · by_cases k : x.1 = b <;> simp [Function.comp, h, k, Ne.symm ne]

-- A change to a distinct resource preserves both rejection and success.
theorem advance_other (c : TxContext) (a b : Nat) (q : TxPhase) (op : TxOperation)
    (ne : a ≠ b) :
    advanceTxContext (updateTxPhase c a q) b op =
      (advanceTxContext c b op).map (fun d => updateTxPhase d a q) := by
  classical
  have lin : LinearTxContext (updateTxPhase c a q) ↔ LinearTxContext c := by
    unfold LinearTxContext
    rw [txOwnerIds_update_preserved]
  simp only [advanceTxContext, lin, lookup_other c a b q ne]
  split
  · cases c.find? (fun x => x.1 == b) with
    | none => rfl
    | some owner =>
      simp only
      cases txTransition owner.2 op with
      | none => rfl
      | some r => exact congrArg some (updates_commute c a b q r ne)
  · rfl

theorem accepted_update (c d : TxContext) (a : Nat) (op : TxOperation)
    (h : advanceTxContext c a op = some d) : ∃ q, d = updateTxPhase c a q := by
  unfold advanceTxContext at h
  split at h
  · split at h
    · contradiction
    · split at h
      · contradiction
      · cases h
        exact ⟨_, rfl⟩
  · contradiction

theorem distinct_steps (c : TxContext) (a b : Nat) (x y : TxOperation) (ne : a ≠ b) :
    (advanceTxContext c a x).bind (fun d => advanceTxContext d b y) =
    (advanceTxContext c b y).bind (fun d => advanceTxContext d a x) := by
  cases ha : advanceTxContext c a x with
  | none =>
    cases hb : advanceTxContext c b y with
    | none => rfl
    | some d =>
      obtain ⟨r, rfl⟩ := accepted_update _ _ _ _ hb
      simp [advance_other c b a r x ne.symm, ha]
  | some d =>
    obtain ⟨q, rfl⟩ := accepted_update _ _ _ _ ha
    cases hb : advanceTxContext c b y with
    | none => simp [advance_other c a b q y ne, hb]
    | some e =>
      obtain ⟨r, rfl⟩ := accepted_update _ _ _ _ hb
      simp [advance_other c a b q y ne, advance_other c b a r x ne.symm, ha, hb,
        updates_commute c a b q r ne]

abbrev Action := Nat × TxOperation

noncomputable def check (c : TxContext) : List Action → Option TxContext
  | [] => some c
  | (a,x) :: rest => (advanceTxContext c a x).bind (fun d => check d rest)

theorem adjacent_swap (c : TxContext) (pre post : List Action)
    (a b : Nat) (x y : TxOperation) (ne : a ≠ b) :
    check c (pre ++ (a,x) :: (b,y) :: post) =
    check c (pre ++ (b,y) :: (a,x) :: post) := by
  induction pre generalizing c with
  | nil =>
    have e := congrArg (fun z : Option TxContext => z.bind (fun d => check d post))
      (distinct_steps c a b x y ne)
    simpa only [List.nil_append, check, Option.bind_assoc] using e
  | cons act rest ih =>
    obtain ⟨i,op⟩ := act
    simp only [List.cons_append, check, ih]

theorem accepted_trace (c d : TxContext) (xs : List Action)
    (lin : LinearTxContext c) (h : check c xs = some d) :
    LinearTxContext d ∧ txOwnerIds d = txOwnerIds c := by
  induction xs generalizing c with
  | nil =>
    simp [check] at h
    subst d
    exact ⟨lin,rfl⟩
  | cons act rest ih =>
    obtain ⟨i,op⟩ := act
    cases he : advanceTxContext c i op with
    | none => simp [check, he] at h
    | some t =>
      simp only [check, he, Option.bind_some] at h
      have ids := advance_preserves_owner_ids c t i op he
      have lt : LinearTxContext t := by unfold LinearTxContext; rw [ids]; exact lin
      obtain ⟨ld, eq⟩ := ih t lt h
      exact ⟨ld, eq.trans ids⟩

end CapstanVerification.TransactionIndependence
