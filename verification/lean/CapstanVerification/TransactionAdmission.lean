import CapstanVerification.TransactionReturn

namespace CapstanVerification.TransactionAdmission
open TransactionOutput TransactionReturn TransactionObservations

-- Hypothetical preflight for an exclusive budget. The check itself is external.
def enough (o : OutputMachineState) (n : Nat) : Bool :=
  decide (n + 1 ≤ o.maxSteps - o.steps ∧ n ≤ o.trace.maxBytes - o.trace.bytes.length)

def executeAdmittedBatch (p : Policy) (c : Cell) (o : OutputMachineState) (rs : List Request) :
    Cell × OutputStepOutcome :=
  if rs.length + 1 ≤ o.maxSteps - o.steps then
    if rs.length ≤ o.trace.maxBytes - o.trace.bytes.length then
      let z := batch p c o rs
      (z.1, finish z.2)
    else (c, .trapped .outputLimit o)
  else (c, .trapped .instructionLimit o)

theorem exact_gate (p : Policy) (c : Cell) (o : OutputMachineState) (rs : List Request) :
    enough o rs.length = true ↔ complete (finish (batch p c o rs).2) := by
  simp [enough, terminal_fits]

theorem admitted (p : Policy) (c : Cell) (o : OutputMachineState) (rs : List Request)
    (h : enough o rs.length = true) :
    executeAdmittedBatch p c o rs = ((batch p c o rs).1, finish (batch p c o rs).2) := by
  simp [enough] at h
  simp [executeAdmittedBatch, h.1, h.2]

theorem rejected (p : Policy) (c : Cell) (o : OutputMachineState) (rs : List Request)
    (h : enough o rs.length = false) :
    ∃ e, executeAdmittedBatch p c o rs = (c, .trapped e o) := by
  unfold executeAdmittedBatch
  split
  · split
    · simp [enough, *] at h
    · exact ⟨_, rfl⟩
  · exact ⟨_, rfl⟩

theorem trap_atomic (p : Policy) (c d : Cell) (o t : OutputMachineState)
    (rs : List Request) (e : OutputTrap) (h : executeAdmittedBatch p c o rs = (d, .trapped e t)) :
    d = c ∧ t = o := by
  cases ha : enough o rs.length with
  | false =>
    obtain ⟨_, hr⟩ := rejected p c o rs ha
    rw [hr] at h
    cases h
    exact ⟨rfl,rfl⟩
  | true =>
    obtain ⟨_, hs⟩ := (exact_gate p c o rs).mp ha
    rw [admitted p c o rs ha, hs] at h
    cases h

theorem run_accounting (o t : OutputMachineState) (bs : List Bool)
    (h : run o bs = .advanced t) :
    t.steps = o.steps + bs.length + 1 ∧ t.maxSteps = o.maxSteps ∧
    t.trace.bytes = o.trace.bytes ++ bs.flatMap reply ∧ t.trace.maxBytes = o.trace.maxBytes := by
  induction bs generalizing o with
  | nil =>
    simp only [run, finish] at h
    split at h
    · cases h
      simp
    · contradiction
  | cons b bs ih =>
    simp only [run] at h
    cases he : stepEmitBytes o (reply b) with
    | trapped => rw [he] at h; contradiction
    | advanced u =>
      rw [he] at h
      obtain ⟨s,m,v,k,_⟩ := emit_cost o u b he
      obtain ⟨s',m',v',k'⟩ := ih u h
      simp only [s',m',v',k',s,m,v,k,List.flatMap_cons,List.append_assoc,List.length_cons]
      simp <;> omega

theorem admitted_trace (p : Policy) (c : Cell) (o : OutputMachineState) (rs : List Request)
    (h : enough o rs.length = true) :
    ∃ t, executeAdmittedBatch p c o rs = ((batch p c o rs).1, .advanced t) ∧
      t.steps = o.steps + rs.length + 1 ∧ t.maxSteps = o.maxSteps ∧
      t.trace.bytes = o.trace.bytes ++ (lower p c.phase (rs.map Prod.fst)).flatMap reply ∧
      t.trace.maxBytes = o.trace.maxBytes := by
  obtain ⟨t, ht⟩ := (exact_gate p c o rs).mp h
  rw [admitted p c o rs h, ht]
  refine ⟨t, rfl, ?_⟩
  have cost := run_accounting o t _ ((lower_correct p c o rs).trans ht)
  simpa only [lower_length,List.length_map] using cost

theorem reply_count (bs : List Bool) : (bs.flatMap reply).length = bs.length := by
  induction bs <;> simp_all [reply]

-- Two independently returning batches require two return steps.
theorem next_budget (p : Policy) (c : Cell) (o t : OutputMachineState)
    (rs : List Request) (n : Nat) (h : (executeAdmittedBatch p c o rs).2 = .advanced t) :
    enough t n = true ↔ rs.length + n + 2 ≤ o.maxSteps - o.steps ∧
      rs.length + n ≤ o.trace.maxBytes - o.trace.bytes.length := by
  cases ha : enough o rs.length with
  | false =>
    obtain ⟨_, hr⟩ := rejected p c o rs ha
    simp [hr] at h
  | true =>
    obtain ⟨u, hu, s, m, v, k⟩ := admitted_trace p c o rs ha
    simp only [hu, OutputStepOutcome.advanced.injEq] at h
    subst t
    simp only [enough, decide_eq_true_eq, s, m, v, k, List.length_append,
      reply_count, lower_length, List.length_map]
    simp [enough] at ha
    omega

theorem four_steps_reject (x y : Nat) :
    executeAdmittedBatch (fun _ => true) ⟨.open,0,x⟩ (start 4) (requests y) =
      (⟨.open,0,x⟩, .trapped .instructionLimit (start 4)) := by rfl

theorem five_steps_commit (x y : Nat) :
    let z := executeAdmittedBatch (fun _ => true) ⟨.open,0,x⟩ { start 4 with maxSteps := 5 } (requests y)
    z.1.committed = y ∧ ∃ t, z.2 = .advanced t ∧ t.steps = 5 ∧
      t.trace.bytes = [1,1,1,1] := by
  exact ⟨rfl, _, rfl, rfl, rfl⟩

end CapstanVerification.TransactionAdmission
