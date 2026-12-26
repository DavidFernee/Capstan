import CapstanVerification.TransactionAdmission

namespace CapstanVerification.TransactionSeries
open TransactionObservations TransactionOutput TransactionAdmission

abbrev Script := List (List Request)
abbrev Event := TxPhase × OutputStepOutcome

-- Retain every public boundary including the first rejection. The cell stays private.
def series (p : Policy) (c : Cell) (o : OutputMachineState) :
    Script → Cell × List Event
  | [] => (c, [])
  | rs :: rest =>
    let z := executeAdmittedBatch p c o rs
    match z.2 with
    | .trapped _ _ => (z.1, [observe z])
    | .advanced t =>
      let tail := series p z.1 t rest
      (tail.1, observe z :: tail.2)

def shape (xs : Script) := xs.map (fun rs => rs.map Prod.fst)

theorem gate_public (p : Policy) (a b : Cell) (o : OutputMachineState)
    (xs ys : List Request) (phase : a.phase = b.phase)
    (ops : xs.map Prod.fst = ys.map Prod.fst) :
    observe (executeAdmittedBatch p a o xs) = observe (executeAdmittedBatch p b o ys) := by
  have len : xs.length = ys.length := by simpa using congrArg List.length ops
  have h := noninterference p a b o xs ys phase ops
  simp only [observe, Prod.mk.injEq] at h
  simp only [executeAdmittedBatch, len]
  split
  · split <;> simp [observe, phase, h.1, h.2]
  · simp [observe, phase]

theorem history_public (p : Policy) (a b : Cell) (o : OutputMachineState)
    (xs ys : Script) (phase : a.phase = b.phase) (ops : shape xs = shape ys) :
    (series p a o xs).2 = (series p b o ys).2 := by
  induction xs generalizing a b o ys with
  | nil => cases ys <;> simp_all [series, shape]
  | cons x xs ih =>
    cases ys with
    | nil => simp [shape] at ops
    | cons y ys =>
      simp only [shape, List.map_cons, List.cons.injEq] at ops
      have eq := gate_public p a b o x y phase ops.1
      have hp := congrArg Prod.fst eq
      have ho := congrArg Prod.snd eq
      simp only [observe] at hp ho
      simp only [series, eq, ho]
      cases (executeAdmittedBatch p b o y).2 with
      | trapped => rfl
      | advanced t => exact congrArg (List.cons _) (ih _ _ t ys hp ops.2)

theorem gate_preserves (p : Policy) (c : Cell) (o : OutputMachineState)
    (rs : List Request) (deny : p .commit = false) :
    (executeAdmittedBatch p c o rs).1.committed = c.committed := by
  unfold executeAdmittedBatch
  split
  · split
    · exact no_authority_no_change p c o rs deny
    · rfl
  · rfl

theorem series_preserves (p : Policy) (c : Cell) (o : OutputMachineState)
    (xs : Script) (deny : p .commit = false) :
    (series p c o xs).1.committed = c.committed := by
  induction xs generalizing c o with
  | nil => rfl
  | cons x xs ih =>
    have keep := gate_preserves p c o x deny
    simp only [series]
    cases (executeAdmittedBatch p c o x).2 with
    | trapped => exact keep
    | advanced t => exact (ih _ t).trans keep

theorem stop_on_rejection (p : Policy) (c : Cell) (o : OutputMachineState)
    (x : List Request) (xs : Script) (h : enough o x.length = false) :
    ∃ e, series p c o (x :: xs) = (c, [(c.phase, .trapped e o)]) := by
  obtain ⟨e, he⟩ := rejected p c o x h
  exact ⟨e, by simp [series, he, observe]⟩

-- A successful commit remains published when the next return cannot be funded.
theorem committed_prefix (x y : Nat) (xs : Script) :
    let z := series (fun _ => true) ⟨.open,0,x⟩ { start 4 with maxSteps := 5 }
      (requests y :: [] :: xs)
    z.1.committed = y ∧ ∃ q t, z.2 = [(q, .advanced t), (q, .trapped .instructionLimit t)]
      ∧ t.steps = 5 ∧ t.trace.bytes = [1,1,1,1] := by
  exact ⟨rfl, _, _, rfl, rfl, rfl⟩

def returned : List Event → Prop
  | [] => True
  | (_, outcome) :: tail => complete outcome ∧ returned tail

theorem series_budget (p : Policy) (c : Cell) (o : OutputMachineState) (xs : Script) :
    returned (series p c o xs).2 ↔
      xs.flatten.length + xs.length ≤ o.maxSteps - o.steps ∧
      xs.flatten.length ≤ o.trace.maxBytes - o.trace.bytes.length := by
  induction xs generalizing c o with
  | nil => simp [series, returned]
  | cons x xs ih =>
    cases h : enough o x.length with
    | false =>
      obtain ⟨e, he⟩ := stop_on_rejection p c o x xs h
      simp [he, returned, complete]
      simp [enough] at h
      omega
    | true =>
      obtain ⟨t, ht, s, m, v, k⟩ := admitted_trace p c o x h
      simp only [series, ht, observe, returned, ih, s, m, v, k, List.length_append,
        reply_count, TransactionReturn.lower_length, List.length_map,
        List.flatten_cons, List.length_cons]
      simp [enough] at h
      have ok : complete (.advanced t) := ⟨_, rfl⟩
      rw [and_iff_right ok]
      omega

end CapstanVerification.TransactionSeries
