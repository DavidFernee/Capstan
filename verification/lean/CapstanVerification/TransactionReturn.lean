import CapstanVerification.TransactionOutput
import CapstanVerification.NativeMachineBridge

namespace CapstanVerification.TransactionReturn
open TransactionOutput TransactionObservations

-- In terminal position advanced denotes a successful void return.
def finish : OutputStepOutcome → OutputStepOutcome
  | .trapped e t => .trapped e t
  | .advanced t =>
    if t.steps < t.maxSteps then .advanced { t with steps := t.steps + 1 }
    else .trapped .instructionLimit t

theorem return_guard (t : OutputMachineState) :
    finish (.advanced t) =
      match nativeStepAdmission t.steps t.maxSteps with
      | .ok k => .advanced { t with steps := k.toNat }
      | .error _ => .trapped .instructionLimit t := by
  by_cases h : t.steps < t.maxSteps
  · simp [finish, nativeStepAdmission, h, Nat.not_le.mpr h]
  · simp [finish, nativeStepAdmission, h, Nat.le_of_not_gt h]

-- Specialise a known public script to literal one-byte emissions.
def lower (p : Policy) (q : TxPhase) : List TxOperation → List Bool
  | [] => []
  | op :: ops =>
    let next := if p op then txTransition q op else none
    next.isSome :: lower p (next.getD q) ops

theorem lower_length (p : Policy) (q : TxPhase) (ops : List TxOperation) :
    (lower p q ops).length = ops.length := by
  induction ops generalizing q <;> simp_all [lower]

def run (o : OutputMachineState) : List Bool → OutputStepOutcome
  | [] => finish (.advanced o)
  | b :: bs =>
    match stepEmitBytes o (reply b) with
    | .advanced t => run t bs
    | .trapped e t => .trapped e t

theorem public_run (p : Policy) (q : TxPhase) (o : OutputMachineState)
    (ops : List TxOperation) :
    run o (lower p q ops) = finish (visible p q o ops).2 := by
  induction ops generalizing q o with
  | nil => rfl
  | cons op ops ih =>
    simp only [lower, run, visible]
    cases stepEmitBytes o (reply (if p op then txTransition q op else none).isSome) with
    | advanced t => exact ih _ t
    | trapped => rfl

theorem lower_correct (p : Policy) (c : Cell) (o : OutputMachineState)
    (rs : List Request) :
    run o (lower p c.phase (rs.map Prod.fst)) = finish (batch p c o rs).2 := by
  rw [public_run, ← erase_payload]
  rfl

theorem run_fits (o : OutputMachineState) (bs : List Bool) :
    complete (run o bs) ↔ bs.length + 1 ≤ o.maxSteps - o.steps ∧
      bs.length ≤ o.trace.maxBytes - o.trace.bytes.length := by
  induction bs generalizing o with
  | nil =>
    by_cases h : o.steps < o.maxSteps <;> simp [run, finish, h, complete] <;> omega
  | cons b bs ih =>
    cases he : stepEmitBytes o (reply b) with
    | trapped e t =>
      have hn : ¬ fits o 1 := by
        rw [← emit_fits o b, he]
        simp
      simp [run, he, complete]
      unfold fits at hn
      omega
    | advanced t =>
      obtain ⟨steps, lim, bytes, cap, avail⟩ := emit_cost o t b he
      simp only [run, he, ih, steps, lim, bytes, cap, List.length_append,
        List.length_cons, show (reply b).length = 1 from rfl]
      unfold fits at avail
      omega

theorem terminal_fits (p : Policy) (c : Cell) (o : OutputMachineState)
    (rs : List Request) :
    complete (finish (batch p c o rs).2) ↔ rs.length + 1 ≤ o.maxSteps - o.steps ∧
      rs.length ≤ o.trace.maxBytes - o.trace.bytes.length := by
  rw [← lower_correct, run_fits, lower_length, List.length_map]

theorem commit_before_return (x y : Nat) :
    let z := batch (fun _ => true) ⟨.open,0,x⟩ (start 4) (requests y)
    z.1.committed = y ∧ ∃ t, finish z.2 = .trapped .instructionLimit t ∧
      t.trace.bytes = [1,1,1,1] := by
  exact ⟨rfl, _, rfl, rfl⟩

end CapstanVerification.TransactionReturn
