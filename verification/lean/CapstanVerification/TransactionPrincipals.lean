import CapstanVerification.TransactionRevocation

namespace CapstanVerification.TransactionPrincipals
open TransactionObservations TransactionOutput TransactionAdmission TransactionSeries
open TransactionRevocation

-- One fixed owner per cell. Caller identity is trusted and fixed within a batch.
structure Context where
  owner : Nat
  caller : Nat → Nat
  grant : Nat → Nat → Policy

def effective (a : Context) : Schedule := fun i op =>
  decide (a.caller i = a.owner) && a.grant i (a.caller i) op

theorem permission (a : Context) (i : Nat) (op : TxOperation) :
    effective a i op = true ↔ a.caller i = a.owner ∧ a.grant i a.owner op = true := by
  by_cases h : a.caller i = a.owner <;> simp [effective, h]

theorem outsider_batch (a : Context) (i : Nat) (c : Cell) (o : OutputMachineState)
    (rs : List Request) (h : a.caller i ≠ a.owner) :
    (batch (effective a i) c o rs).1 = c := by
  induction rs generalizing o with
  | nil => rfl
  | cons r rs ih =>
    have no : effective a i r.1 = false := by simp [effective, h]
    simp only [batch, denied _ _ _ _ no]
    cases stepEmitBytes o [0] with
    | trapped => rfl
    | advanced t => exact ih t

theorem outsider_gate (a : Context) (i : Nat) (c : Cell) (o : OutputMachineState)
    (rs : List Request) (h : a.caller i ≠ a.owner) :
    (executeAdmittedBatch (effective a i) c o rs).1 = c := by
  unfold executeAdmittedBatch
  split
  · split
    · exact outsider_batch a i c o rs h
    · rfl
  · rfl

theorem outsiders (a : Context) (i : Nat) (c : Cell) (o : OutputMachineState)
    (xs : Script) (h : ∀ j, i ≤ j → j < i + xs.length → a.caller j ≠ a.owner) :
    (execute (effective a) i c o xs).1 = c := by
  induction xs generalizing i o with
  | nil => rfl
  | cons x xs ih =>
    simp only [List.length_cons] at h
    have keep := outsider_gate a i c o x (h i (by omega) (by omega))
    simp only [execute, keep]
    cases (executeAdmittedBatch (effective a i) c o x).2 with
    | trapped => rfl
    | advanced t => exact ih (i+1) t (fun j _ _ => h j (by omega) (by omega))

-- Locate an actually processed, admitted batch that changed the committed value.
theorem commit_witness (a : Context) (i : Nat) (c : Cell) (o : OutputMachineState)
    (xs : Script) (h : (execute (effective a) i c o xs).1.committed ≠ c.committed) :
    ∃ j, i ≤ j ∧ j < i + xs.length ∧ a.caller j = a.owner ∧
      a.grant j a.owner .commit = true ∧
      (execute (effective a) i c o (xs.take (j-i+1))).1.committed ≠
      (execute (effective a) i c o (xs.take (j-i))).1.committed := by
  induction xs generalizing i c o with
  | nil => exact False.elim (h rfl)
  | cons x xs ih =>
    by_cases change : (executeAdmittedBatch (effective a i) c o x).1.committed ≠ c.committed
    · have yes : effective a i .commit = true := by
        cases he : effective a i .commit with
        | false => exact False.elim (change (gate_preserves _ _ _ _ he))
        | true => rfl
      obtain ⟨owner, grant⟩ := (permission a i .commit).mp yes
      refine ⟨i, Nat.le_refl i, by simp, owner, grant, ?_⟩
      simp only [Nat.sub_self, List.take_zero, List.take_succ_cons, execute]
      cases (executeAdmittedBatch (effective a i) c o x).2 <;> exact change
    · have same := Classical.not_not.mp change
      simp only [execute] at h
      cases he : (executeAdmittedBatch (effective a i) c o x).2 with
      | trapped => rw [he] at h; exact False.elim (h same)
      | advanced t =>
        rw [he, ← same] at h
        obtain ⟨j, lo, hi, who, auth, diff⟩ := ih (i+1) _ t h
        refine ⟨j, by omega, by simp only [List.length_cons]; omega, who, auth, ?_⟩
        rw [show j-i = j-(i+1)+1 by omega]
        simp only [List.take_succ_cons, execute, he]
        exact diff

-- Preserving the cell does not imply preserving the shared budget.
theorem denied_cost (a : Context) (i : Nat) (c : Cell) (o : OutputMachineState)
    (rs : List Request) (other : a.caller i ≠ a.owner) (fits : enough o rs.length = true) :
    ∃ t, executeAdmittedBatch (effective a i) c o rs = (c, .advanced t) ∧
      t.steps = o.steps + rs.length + 1 ∧
      t.trace.bytes.length = o.trace.bytes.length + rs.length := by
  obtain ⟨t, eq, steps, _, bytes, _⟩ := admitted_trace (effective a i) c o rs fits
  rw [outsider_batch a i c o rs other] at eq
  exact ⟨t, eq, steps, by rw [bytes, List.length_append, reply_count, TransactionReturn.lower_length, List.length_map]⟩

end CapstanVerification.TransactionPrincipals
