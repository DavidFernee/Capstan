import CapstanVerification.TransactionObservations
import CapstanVerification.Output

namespace CapstanVerification.TransactionOutput

open TransactionObservations

-- A fixed, trusted public predicate for one principal and one resource.
abbrev Policy := TxOperation → Bool

def attempt (allow : Policy) (c : Cell) (r : Request) : Bool × Cell :=
  if allow r.1 then step c r else (false, c)

def reply (b : Bool) : List UInt8 := [if b then 1 else 0]

-- Stage a candidate. Publish the successor cell only if the output advances.
def dispatch (allow : Policy) (c : Cell) (r : Request) (o : OutputMachineState) :
    Cell × OutputStepOutcome :=
  let a := attempt allow c r
  match stepEmitBytes o (reply a.1) with
  | .advanced t => (a.2, .advanced t)
  | .trapped reason t => (c, .trapped reason t)

theorem denied (p : Policy) (c : Cell) (r : Request) (o : OutputMachineState)
    (h : p r.1 = false) : dispatch p c r o = (c, stepEmitBytes o [0]) := by
  simp [dispatch, attempt, h, reply]
  cases stepEmitBytes o [0] <;> rfl

theorem trap_preserves_cell (p : Policy) (c : Cell) (r : Request)
    (o t : OutputMachineState) (reason : OutputTrap)
    (h : (dispatch p c r o).2 = .trapped reason t) :
    (dispatch p c r o).1 = c := by
  unfold dispatch at *
  cases he : stepEmitBytes o (reply (attempt p c r).1) <;> simp_all

theorem authorized_publication (p : Policy) (c : Cell) (r : Request)
    (o : OutputMachineState)
    (h : (dispatch p c r o).1.committed ≠ c.committed) :
    p .commit = true ∧ r.1 = .commit ∧ c.phase = .commitDecided ∧
    (dispatch p c r o).1.committed = c.staged ∧
    ∃ t, stepEmitBytes o [1] = .advanced t := by
  cases ha : p r.1 with
  | false => exact False.elim (h (by rw [denied p c r o ha]))
  | true =>
    unfold dispatch at *
    simp only [attempt, ha, ↓reduceIte] at h ⊢
    cases he : stepEmitBytes o (reply (step c r).1) with
    | trapped reason t => simp [he] at h
    | advanced t =>
      simp only [he] at h ⊢
      obtain ⟨phase, op, bit, value⟩ := publication c r h
      rw [bit] at he
      exact ⟨op ▸ ha, op, phase, value, t, he⟩

-- Stop at the first trap. Earlier successful publications remain visible.
def batch (p : Policy) (c : Cell) (o : OutputMachineState) :
    List Request → Cell × OutputStepOutcome
  | [] => (c, .advanced o)
  | r :: rs =>
    let d := dispatch p c r o
    match d.2 with
    | .advanced t => batch p d.1 t rs
    | .trapped reason t => (d.1, .trapped reason t)

theorem no_authority_no_change (p : Policy) (c : Cell) (o : OutputMachineState)
    (rs : List Request) (noCommit : p .commit = false) :
    (batch p c o rs).1.committed = c.committed := by
  induction rs generalizing c o with
  | nil => rfl
  | cons r rs ih =>
    have keep : (dispatch p c r o).1.committed = c.committed := by
      by_cases eq : (dispatch p c r o).1.committed = c.committed
      · exact eq
      · have h := (authorized_publication p c r o eq).1
        simp [noCommit] at h
    simp only [batch]
    cases (dispatch p c r o).2 with
    | advanced t => exact (ih _ t).trans keep
    | trapped => exact keep

-- The public machine sees no payloads and makes the same output/trap decisions.
def visible (p : Policy) (q : TxPhase) (o : OutputMachineState) :
    List TxOperation → TxPhase × OutputStepOutcome
  | [] => (q, .advanced o)
  | op :: ops =>
    let next := if p op then txTransition q op else none
    match stepEmitBytes o (reply next.isSome) with
    | .advanced t => visible p (next.getD q) t ops
    | .trapped reason t => (q, .trapped reason t)

theorem projected (p : Policy) (c : Cell) (r : Request) :
    ((attempt p c r).1, (attempt p c r).2.phase) =
    let next := if p r.1 then txTransition c.phase r.1 else none
    (next.isSome, next.getD c.phase) := by
  cases ha : p r.1 <;> cases ht : txTransition c.phase r.1 <;>
    simp [attempt, step, ha, ht]

def observe (result : Cell × OutputStepOutcome) := (result.1.phase, result.2)

theorem erase_payload (p : Policy) (c : Cell) (o : OutputMachineState)
    (rs : List Request) :
    observe (batch p c o rs) = visible p c.phase o (rs.map Prod.fst) := by
  induction rs generalizing c o with
  | nil => rfl
  | cons r rs ih =>
    have hb := congrArg Prod.fst (projected p c r)
    have hq := congrArg Prod.snd (projected p c r)
    simp only [Prod.fst, Prod.snd] at hb hq
    simp only [batch, dispatch, List.map, visible, ← hb, ← hq]
    cases stepEmitBytes o (reply (attempt p c r).1) with
    | advanced t => exact ih _ t
    | trapped => rfl

theorem noninterference (p : Policy) (a b : Cell) (o : OutputMachineState)
    (xs ys : List Request) (phase : a.phase = b.phase)
    (ops : xs.map Prod.fst = ys.map Prod.fst) :
    observe (batch p a o xs) = observe (batch p b o ys) := by
  rw [erase_payload, erase_payload, phase, ops]

def fits (o : OutputMachineState) (n : Nat) : Prop :=
  n ≤ o.maxSteps - o.steps ∧ n ≤ o.trace.maxBytes - o.trace.bytes.length

theorem emit_cost (o t : OutputMachineState) (b : Bool)
    (ok : stepEmitBytes o (reply b) = .advanced t) :
    t.steps = o.steps + 1 ∧ t.maxSteps = o.maxSteps ∧
    t.trace.bytes = o.trace.bytes ++ reply b ∧ t.trace.maxBytes = o.trace.maxBytes ∧
    fits o 1 := by
  by_cases hs : o.steps < o.maxSteps
  · by_cases hb : (reply b).length ≤ o.trace.maxBytes - o.trace.bytes.length
    · simp [stepEmitBytes, hs, appendOutputBytes, hb] at ok
      cases ok
      exact ⟨rfl, rfl, rfl, rfl, by omega, hb⟩
    · simp [stepEmitBytes, hs, appendOutputBytes, hb] at ok
  · simp [stepEmitBytes, hs] at ok

theorem emit_fits (o : OutputMachineState) (b : Bool) :
    (∃ t, stepEmitBytes o (reply b) = .advanced t) ↔ fits o 1 := by
  constructor
  · rintro ⟨t, h⟩
    exact (emit_cost o t b h).2.2.2.2
  · intro h
    unfold fits at h
    have hs : o.steps < o.maxSteps := by omega
    have hb : (reply b).length ≤ o.trace.maxBytes - o.trace.bytes.length := h.2
    simp [stepEmitBytes, hs, appendOutputBytes, hb]

def complete (z : OutputStepOutcome) : Prop := ∃ t, z = .advanced t

theorem visible_fits (p : Policy) (q : TxPhase) (o : OutputMachineState)
    (ops : List TxOperation) : complete (visible p q o ops).2 ↔ fits o ops.length := by
  induction ops generalizing q o with
  | nil => simp [complete, visible, fits]
  | cons op ops ih =>
    let b := (if p op then txTransition q op else none).isSome
    cases he : stepEmitBytes o (reply b) with
    | trapped reason t =>
      have hn : ¬ fits o 1 := by
        rw [← emit_fits o b, he]
        simp
      change stepEmitBytes o (reply (if p op then txTransition q op else none).isSome) = _ at he
      simp [visible, he, complete, fits]
      unfold fits at hn
      omega
    | advanced t =>
      obtain ⟨steps, lim, bytes, cap, avail⟩ := emit_cost o t b he
      unfold b at he
      simp only [visible, he, ih, fits, steps, lim, bytes, cap, List.length_append,
        List.length_cons, show (reply b).length = 1 from rfl]
      unfold fits at avail
      omega

theorem batch_fits (p : Policy) (c : Cell) (o : OutputMachineState)
    (rs : List Request) : complete (batch p c o rs).2 ↔ fits o rs.length := by
  have e := congrArg Prod.snd (erase_payload p c o rs)
  simp only [observe] at e
  rw [e, visible_fits, List.length_map]

def emitted : OutputStepOutcome → List UInt8
  | .advanced t | .trapped _ t => t.trace.bytes

theorem receiver_agreement {D : Type} (receive : D → UInt8 → D) (initial : D)
    (p : Policy) (a b : Cell) (o : OutputMachineState)
    (xs ys : List Request) (phase : a.phase = b.phase)
    (ops : xs.map Prod.fst = ys.map Prod.fst) :
    (emitted (batch p a o xs).2).foldl receive initial =
      (emitted (batch p b o ys).2).foldl receive initial := by
  exact congrArg (fun z => (emitted z.2).foldl receive initial)
    (noninterference p a b o xs ys phase ops)

theorem output_full (p : Policy) (c : Cell) (r : Request) (o : OutputMachineState)
    (hs : o.steps < o.maxSteps) (full : o.trace.bytes.length = o.trace.maxBytes) :
    dispatch p c r o = (c, .trapped .outputLimit { o with steps := o.steps + 1 }) := by
  have over : o.trace.maxBytes - o.trace.bytes.length < (reply (attempt p c r).1).length := by
    simp [full, reply]
  simp [dispatch, stepEmitBytes_output_limit_atomic o _ hs over]

theorem steps_full (p : Policy) (c : Cell) (r : Request) (o : OutputMachineState)
    (full : o.maxSteps ≤ o.steps) :
    dispatch p c r o = (c, .trapped .instructionLimit o) := by
  simp [dispatch, stepEmitBytes, Nat.not_lt.mpr full]

def start (capacity : Nat) : OutputMachineState :=
  ⟨emptyByteTrace capacity, 0, 4⟩

def requests (n : Nat) : List Request :=
  [(.write,n),(.prepare,0),(.decideCommit,0),(.commit,0)]

theorem exact_fit (x y : Nat) :
    let result := batch (fun _ => true) ⟨.open,0,x⟩ (start 4) (requests y)
    result.1.committed = y ∧ emitted result.2 = [1,1,1,1] := by
  exact ⟨rfl,rfl⟩

theorem one_byte_short (x y : Nat) :
    let result := batch (fun _ => true) ⟨.open,0,x⟩ (start 3) (requests y)
    result.1.committed = x ∧ result.1.phase = .commitDecided ∧
      emitted result.2 = [1,1,1] := by
  exact ⟨rfl,rfl,rfl⟩

end CapstanVerification.TransactionOutput
