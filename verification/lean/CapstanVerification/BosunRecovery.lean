import Std

namespace CapstanVerification.BosunRecovery

-- Exactly the phase/flag combinations satisfying bl_txn_invariant.
inductive Phase where
  | fresh | active | preparing | decided | durable | acknowledged | aborting | aborted
  deriving DecidableEq, Repr

structure State where
  phase : Phase
  remaining : Nat
  deriving DecidableEq, Repr

def visible (p : Phase) : Bool := p == .durable || p == .acknowledged

inductive Event where
  | persist | acknowledge | recover (found : Bool)
  deriving DecidableEq, Repr

-- Only the persistence, acknowledgement and recovery fragment.
def transition : Phase → Event → Option Phase
  | .decided, .persist => some .durable
  | .durable, .acknowledge | .acknowledged, .acknowledge => some .acknowledged
  | .fresh, .recover _ => none
  | .durable, .recover true => some .durable
  | .acknowledged, .recover true => some .acknowledged
  | .durable, .recover false | .acknowledged, .recover false => none
  | .decided, .recover true => some .durable
  | _, .recover false => some .aborted
  | _, _ => none

def step (s : State) (e : Event) : Bool × State :=
  let result := transition s.phase e
  (result.isSome, ⟨result.getD s.phase, s.remaining⟩)

def run (s : State) : List Event → State
  | [] => s
  | e :: es => run (step s e).2 es

theorem rejected_unchanged (s : State) (e : Event) (h : (step s e).1 = false) :
    (step s e).2 = s := by
  unfold step at *
  cases ht : transition s.phase e <;> simp_all

theorem ack_iff (s : State) :
    (step s .acknowledge).1 = visible s.phase := by
  cases s with | mk p n => cases p <;> rfl

theorem recovery_result (s : State) (b : Bool) (h : (step s (.recover b)).1 = true) :
    visible (step s (.recover b)).2.phase = b ∧
    ((step s (.recover b)).2.phase = .acknowledged ↔ s.phase = .acknowledged) := by
  cases s with
  | mk p n => cases p <;> cases b <;> simp_all [step, transition, visible]

theorem replay (s : State) (b : Bool) :
    step (step s (.recover b)).2 (.recover b) = step s (.recover b) := by
  cases s with | mk p n => cases p <;> cases b <;> rfl

theorem disagreement (s : State) (h : visible s.phase = true) :
    step s (.recover false) = (false, s) := by
  cases s with | mk p n => cases p <;> simp_all [visible, step, transition]

theorem decided_resolution (n : Nat) (b : Bool) :
    step ⟨.decided,n⟩ (.recover b) = (true, ⟨if b then .durable else .aborted,n⟩) := by
  cases b <;> rfl

theorem budget_preserved (s : State) (es : List Event) : (run s es).remaining = s.remaining := by
  induction es generalizing s with
  | nil => rfl
  | cons e es ih => exact ih (step s e).2

theorem visible_step (s : State) (e : Event) (h : visible s.phase = true) :
    visible (step s e).2.phase = true := by
  cases s with
  | mk p n =>
    cases p <;> simp [visible] at h <;> cases e with
    | recover b => cases b <;> rfl
    | _ => rfl

theorem visible_trace (s : State) (es : List Event) (h : visible s.phase = true) :
    visible (run s es).phase = true := by
  induction es generalizing s with
  | nil => exact h
  | cons e es ih => exact ih _ (visible_step s e h)

theorem ack_stable (n : Nat) (es : List Event) :
    run ⟨.acknowledged,n⟩ es = ⟨.acknowledged,n⟩ := by
  induction es with
  | nil => rfl
  | cons e es ih =>
    cases e with
    | recover b => cases b <;> exact ih
    | _ => exact ih

-- Projection of bl_storage_commit_survives_crash for the same transaction.
def found (commit durable : Nat) : Bool := decide (0 < commit ∧ commit ≤ durable)

theorem log_ack (commit durable n : Nat) :
    (step (step ⟨.decided,n⟩ (.recover (found commit durable))).2 .acknowledge).1 = true ↔
    0 < commit ∧ commit ≤ durable := by
  rw [ack_iff, decided_resolution]
  by_cases h : 0 < commit ∧ commit ≤ durable <;> simp [found, h, visible]

theorem stable_log (commit durable later : Nat) (h : found commit durable = true)
    (mono : durable ≤ later) : found commit later = true := by
  simp [found] at *
  omega

theorem acknowledged_recovery (commit durable later n : Nat)
    (h : found commit durable = true) (mono : durable ≤ later) :
    step ⟨.acknowledged,n⟩ (.recover (found commit later)) =
      (true, ⟨.acknowledged,n⟩) := by
  rw [stable_log commit durable later h mono]
  rfl

end CapstanVerification.BosunRecovery
