import CapstanVerification.SeverityBound

namespace CapstanVerification.TransactionObservations

-- A single in-memory cell. Both the staged and committed payloads are private.
structure Cell where
  phase : TxPhase
  staged : Nat
  committed : Nat

abbrev Request := TxOperation × Nat

-- Each attempt emits one public acceptance bit. Rejection is a stutter.
def step (c : Cell) (r : Request) : Bool × Cell :=
  match txTransition c.phase r.1 with
  | none => (false, c)
  | some q =>
    (true, { phase := q
             staged := if r.1 = .write then r.2 else c.staged
             committed := if r.1 = .commit then c.staged else c.committed })

def serve (c : Cell) : List Request → List Bool × Cell
  | [] => ([], c)
  | r :: rs =>
    let a := step c r
    let b := serve a.2 rs
    (a.1 :: b.1, b.2)

theorem reject_stutters (c : Cell) (r : Request) (h : (step c r).1 = false) :
    (step c r).2 = c := by
  unfold step at *
  split at h <;> simp_all

theorem publication (c : Cell) (r : Request)
    (h : (step c r).2.committed ≠ c.committed) :
    c.phase = .commitDecided ∧ r.1 = .commit ∧
    (step c r).1 = true ∧ (step c r).2.committed = c.staged := by
  obtain ⟨p, x, y⟩ := c
  obtain ⟨op, n⟩ := r
  cases p <;> cases op <;> simp_all [step, txTransition]

-- Public reference machine: private arguments are erased before interpretation.
def publicRun (p : TxPhase) : List TxOperation → List Bool × TxPhase
  | [] => ([], p)
  | op :: rest =>
    let q := txTransition p op
    let b := publicRun (q.getD p) rest
    (q.isSome :: b.1, b.2)

theorem refinement (c : Cell) (rs : List Request) :
    ((serve c rs).1, (serve c rs).2.phase) = publicRun c.phase (rs.map Prod.fst) := by
  induction rs generalizing c with
  | nil => rfl
  | cons r rs ih =>
    have h := ih (step c r).2
    have hb := congrArg Prod.fst h
    have hp := congrArg Prod.snd h
    simp only [Prod.fst, Prod.snd] at hb hp
    simp only [serve, List.map, publicRun, hb, hp]
    cases e : txTransition c.phase r.1 <;> simp [step, e]

theorem noninterference (a b : Cell) (xs ys : List Request)
    (phase : a.phase = b.phase) (ops : xs.map Prod.fst = ys.map Prod.fst) :
    ((serve a xs).1, (serve a xs).2.phase) =
    ((serve b ys).1, (serve b ys).2.phase) := by
  rw [refinement, refinement, phase, ops]

theorem response_count (c : Cell) (rs : List Request) :
    (serve c rs).1.length = rs.length := by
  induction rs generalizing c with
  | nil => rfl
  | cons r rs ih => simp [serve, ih]

-- Relate accepted sequences to the existing fail-fast transaction semantics.
theorem successful_trace (c : Cell) (rs : List Request) (q : TxPhase)
    (ok : SeverityBound.run c.phase (rs.map Prod.fst) = some q) :
    (serve c rs).1 = List.replicate rs.length true ∧ (serve c rs).2.phase = q := by
  induction rs generalizing c with
  | nil => simpa [SeverityBound.run, serve] using ok
  | cons r rs ih =>
    cases e : txTransition c.phase r.1 with
    | none => simp [SeverityBound.run, e] at ok
    | some p =>
      simp [SeverityBound.run, e] at ok
      have next : (step c r).2.phase = p := by simp [step, e]
      have accepted : (step c r).1 = true := by simp [step, e]
      have h := ih (step c r).2 (by rw [next]; exact ok)
      simp [serve, accepted, h.1, h.2, List.replicate_succ]

theorem commit_example (x y : Nat) :
    (serve ⟨.open, 0, x⟩ [(.write,y),(.prepare,0),(.decideCommit,0),(.commit,0),
      (.release,0)]).2.committed = y := by rfl

theorem abort_example (x y : Nat) :
    (serve ⟨.open, 0, x⟩ [(.write,y),(.prepare,0),(.abort,0),(.release,0)]).2.committed = x := by rfl

theorem no_commit_preserves (c : Cell) (rs : List Request)
    (absent : TxOperation.commit ∉ rs.map Prod.fst) :
    (serve c rs).2.committed = c.committed := by
  induction rs generalizing c with
  | nil => rfl
  | cons r rs ih =>
    simp only [List.map, List.mem_cons, not_or] at absent
    have unchanged : (step c r).2.committed = c.committed := by
      by_cases h : (step c r).2.committed = c.committed
      · exact h
      · exact (absent.1 (publication c r h).2.1.symm).elim
    exact (ih (step c r).2 absent.2).trans unchanged

-- The phase assumption matters even if only the response bits are visible.
theorem phase_observable :
    (serve ⟨.open, 0, 0⟩ [(.prepare,0)]).1 ≠
    (serve ⟨.prepared, 0, 0⟩ [(.prepare,0)]).1 := by decide

end CapstanVerification.TransactionObservations
