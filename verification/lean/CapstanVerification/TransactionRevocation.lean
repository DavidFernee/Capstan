import CapstanVerification.TransactionSeries

namespace CapstanVerification.TransactionRevocation
open TransactionObservations TransactionOutput TransactionAdmission TransactionSeries

-- Public, externally supplied policy indexed by batch, for the same owner and cell.
abbrev Schedule := Nat → Policy

def execute (p : Schedule) (i : Nat) (c : Cell) (o : OutputMachineState) :
    Script → Cell × List Event
  | [] => (c, [])
  | x :: xs =>
    let z := executeAdmittedBatch (p i) c o x
    match z.2 with
    | .trapped _ _ => (z.1, [observe z])
    | .advanced t =>
      let tail := execute p (i+1) z.1 t xs
      (tail.1, observe z :: tail.2)

theorem fixed (p : Policy) (i : Nat) (c : Cell) (o : OutputMachineState) (xs : Script) :
    execute (fun _ => p) i c o xs = series p c o xs := by
  induction xs generalizing i c o with
  | nil => rfl
  | cons x xs ih =>
    simp only [execute, series, ih]
    cases (executeAdmittedBatch p c o x).2 <;> rfl

theorem schedule_public (p : Schedule) (i : Nat) (a b : Cell) (o : OutputMachineState)
    (xs ys : Script) (phase : a.phase = b.phase) (ops : shape xs = shape ys) :
    (execute p i a o xs).2 = (execute p i b o ys).2 := by
  induction xs generalizing i a b o ys with
  | nil => cases ys <;> simp_all [execute, shape]
  | cons x xs ih =>
    cases ys with
    | nil => simp [shape] at ops
    | cons y ys =>
      simp only [shape, List.map_cons, List.cons.injEq] at ops
      have eq := gate_public (p i) a b o x y phase ops.1
      have hp := congrArg Prod.fst eq
      have ho := congrArg Prod.snd eq
      simp only [observe] at hp ho
      simp only [execute, eq, ho]
      cases (executeAdmittedBatch (p i) b o y).2 with
      | trapped => rfl
      | advanced t => exact congrArg (List.cons _) (ih (i+1) _ _ t ys hp ops.2)

theorem denied_interval (p : Schedule) (i : Nat) (c : Cell) (o : OutputMachineState)
    (xs : Script) (deny : ∀ j, i ≤ j → j < i + xs.length → p j .commit = false) :
    (execute p i c o xs).1.committed = c.committed := by
  induction xs generalizing i c o with
  | nil => rfl
  | cons x xs ih =>
    simp only [List.length_cons] at deny
    have keep := gate_preserves (p i) c o x (deny i (by omega) (by omega))
    simp only [execute]
    cases (executeAdmittedBatch (p i) c o x).2 with
    | trapped => exact keep
    | advanced t =>
      exact (ih (i+1) _ t (fun j _ _ => deny j (by omega) (by omega))).trans keep

-- The prefix may commit, exhaust its budget, or leave an outstanding decision.
theorem revoke_after (p : Schedule) (i : Nat) (c : Cell) (o : OutputMachineState)
    (pre post : Script)
    (deny : ∀ j, i + pre.length ≤ j → j < i + pre.length + post.length →
      p j .commit = false) :
    (execute p i c o (pre ++ post)).1.committed = (execute p i c o pre).1.committed := by
  induction pre generalizing i c o with
  | nil => exact denied_interval p i c o post (by simpa using deny)
  | cons x xs ih =>
    simp only [List.length_cons] at deny
    simp only [List.cons_append, execute]
    cases (executeAdmittedBatch (p i) c o x).2 with
    | trapped => rfl
    | advanced t => exact ih (i+1) _ t (fun j _ _ => deny j (by omega) (by omega))

def pauseCommit (i : Nat) : Policy := fun op => !(i == 1 && op == .commit)

def stagedScript (y : Nat) : Script :=
  [[(.write,y),(.prepare,0),(.decideCommit,0)],[(.commit,0)]]

def initial : OutputMachineState := ⟨emptyByteTrace 5,0,8⟩

theorem pending_decision (x y : Nat) :
    let z := execute pauseCommit 0 ⟨.open,0,x⟩ initial (stagedScript y)
    z.1 = ⟨.commitDecided,y,x⟩ ∧ ∃ a b t, z.2 = [a,(b,.advanced t)] ∧
      t.trace.bytes = [1,1,1,0] := by
  exact ⟨rfl, _, _, _, rfl, rfl⟩

theorem restored_permission (x y : Nat) :
    let z := execute pauseCommit 0 ⟨.open,0,x⟩ initial (stagedScript y ++ [[(.commit,0)]])
    z.1 = ⟨.committed,y,y⟩ ∧ ∃ a b q t, z.2 = [a,b,(q,.advanced t)] ∧
      t.trace.bytes = [1,1,1,0,1] := by
  exact ⟨rfl, _, _, _, _, rfl, rfl⟩

theorem pending_batch (p : Policy) (x y : Nat) (o : OutputMachineState)
    (rs : List Request) (deny : p .commit = false) :
    (batch p ⟨.commitDecided,y,x⟩ o rs).1 = ⟨.commitDecided,y,x⟩ := by
  induction rs generalizing o with
  | nil => rfl
  | cons r rs ih =>
    have a : attempt p ⟨.commitDecided,y,x⟩ r = (false, ⟨.commitDecided,y,x⟩) := by
      obtain ⟨op, v⟩ := r
      cases op <;> simp [attempt, step, txTransition, deny]
    simp only [batch, dispatch, a]
    cases stepEmitBytes o (reply false) with
    | trapped => rfl
    | advanced t => exact ih t

theorem pending_interval (p : Schedule) (i x y : Nat) (o : OutputMachineState)
    (xs : Script) (deny : ∀ j, i ≤ j → j < i + xs.length → p j .commit = false) :
    (execute p i ⟨.commitDecided,y,x⟩ o xs).1 = ⟨.commitDecided,y,x⟩ := by
  induction xs generalizing i o with
  | nil => rfl
  | cons rs xs ih =>
    simp only [List.length_cons] at deny
    have keep : (executeAdmittedBatch (p i) ⟨.commitDecided,y,x⟩ o rs).1 = ⟨.commitDecided,y,x⟩ := by
      unfold executeAdmittedBatch
      split
      · split
        · exact pending_batch _ _ _ _ _ (deny i (by omega) (by omega))
        · rfl
      · rfl
    simp only [execute, keep]
    cases (executeAdmittedBatch (p i) ⟨.commitDecided,y,x⟩ o rs).2 with
    | trapped => rfl
    | advanced t => exact ih (i+1) t (fun j _ _ => deny j (by omega) (by omega))

end CapstanVerification.TransactionRevocation
