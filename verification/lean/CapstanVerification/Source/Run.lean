import CapstanVerification.Source.Inside
import CapstanVerification.Source.Call

/-!
The evaluator refines the model: one step for every instruction, and whole runs.

`Rep h m M P lim s ..` says that the `CCAMCallMachine` at address `m` of the evaluator's heap stands
for the state `s` of the model, and `Ends h m P o` that it has halted with the outcome `o`.
-/

namespace CapstanVerification.Source

open Evaluator Compiler.Ccam

/-- Enough depth of nested calls and loops for one step of `P` under `lim`. -/
def Enough (P : Compiler.Ccam.Program) (lim : Limits) (F : Nat) : Prop :=
  lim.maxDepth + 5 ≤ F ∧ ∀ g ∈ P.funcs, g.regTypes.length + 5 ≤ F

/-- Whatever the state, `ccam_call_machine_step` does what the model's `step` does. -/
theorem call_machine_step_refines {h m M P lim s A as rl next maxR maxC} (V : Valid P)
    (R : Rep h m M P lim s A as rl next maxR maxC) {F : Nat} (hF : Enough P lim F) :
    ∃ h', callN program (F + 1) "ccam_call_machine_step" [.ref m] h = .ok (.unit, h') ∧
      Leaves h' m P lim (step P lim s) := by
  obtain ⟨aa, id, r, dd, fa, lk, rt, ci, cs, pcn, lks, ss, f, T⟩ := R.active
  have hF1 : s.rest.length + 5 ≤ F := by
    have := R.bounds.2.2; have := stackOf_length s; have := hF.1; omega
  rcases call_fetch R T F hF1 with ⟨h', t, e, H, hs⟩ | ⟨i, ia, fs, hst, hi, hia, hf, K⟩
  · exact ⟨h', e, by rw [hs]; exact H⟩
  have ok := (V.funcs f (List.mem_of_getElem? T.frame.func)).instrs _ _ hi
  suffices ∃ h', Runs' F m aa fa ia s.top.pc h h' ∧ Leaves h' m P lim (step P lim s) by
    obtain ⟨h', H, L⟩ := this
    exact ⟨h', K h' H, L⟩
  by_cases hl : Local i
  · exact local_run R T hia hf hl hi ok hst F hF1
  cases i with
  | call dst callee args =>
    have ok' := ok
    obtain ⟨g, hg, -⟩ := ok'
    have hm := List.mem_of_getElem? hg
    exact call_run R T hia hf hi hg (V.funcs g hm).params ok hst F hF1 (hF.2 g hm)
  | ret q =>
    obtain ⟨t, ht, hq⟩ := ok
    cases t with
    | int => exact retInt_run R T hia hf hi ht hq hst F hF1
    | bool => exact retBool_run R T hia hf hi ht hq hst F hF1
  | retVoid => exact retVoid_run R T hia hf hi ok hst F hF1
  | _ => exact absurd trivial hl

/-- `while (!machine.halted) { ccam_call_machine_step(machine); }`, from the heap `h` to the heap `h'`,
with `F` levels of nesting allowed in each step. -/
inductive Drive (m F : Nat) : Heap → Heap → Prop
  | stop {h} {M : MachineRec} : h[m]? = some M.obj → M.halted = true → Drive m F h h
  | step {h h1 h'} {M : MachineRec} : h[m]? = some M.obj → M.halted = false →
      callN program F "ccam_call_machine_step" [.ref m] h = .ok (.unit, h1) → Drive m F h1 h' →
      Drive m F h h'

/-- A run of the model is a run of the evaluator. -/
theorem drive_refines {P lim} (V : Valid P) {F : Nat} (hF : Enough P lim F) {m : Nat} {o : Outcome} :
    ∀ (n : Nat) {h M s A as rl next maxR maxC}, Rep h m M P lim s A as rl next maxR maxC →
      run P lim n s = some o → ∃ h', Drive m (F + 1) h h' ∧ Ends h' m P o
  | 0, _, _, _, _, _, _, _, _, _, _, hr => by simp [run] at hr
  | n + 1, h, M, s, _, _, _, _, _, _, R, hr => by
    obtain ⟨h1, e, L⟩ := call_machine_step_refines V R hF
    simp only [run] at hr
    cases hs : step P lim s with
    | done o' =>
      rw [hs] at hr L
      obtain rfl : o' = o := by simpa using hr
      have L' := L
      obtain ⟨M', h2, h3, -⟩ := L'
      exact ⟨h1, .step R.machine R.fresh.1 e (.stop h2 h3), L⟩
    | cont s' =>
      rw [hs] at hr L
      obtain ⟨M', A', as', _, _, _, _, R'⟩ := L
      obtain ⟨h', D, E⟩ := drive_refines V hF n R' hr
      exact ⟨h', .step R.machine R.fresh.1 e D, E⟩

/-- The loop ends in one way. -/
theorem Drive.unique {m F h h1 h2} (D : Drive m F h h1) (D' : Drive m F h h2) : h1 = h2 := by
  have key : ∀ {M M' : MachineRec}, M.obj = M'.obj → M.halted = M'.halted := by
    intro M M' e; simp [MachineRec.obj] at e; exact e.2.2.2.2.2.2.2.2.2.1
  induction D with
  | stop a b =>
    cases D' with
    | stop => rfl
    | step a' b' => rw [a] at a'; have := key (Option.some.inj a'); simp [b, b'] at this
  | step a b c _ ih =>
    cases D' with
    | stop a' b' => rw [a] at a'; have := key (Option.some.inj a'); simp [b, b'] at this
    | step _ _ c' d' =>
      rw [c] at c'
      obtain rfl := (Prod.mk.inj (Except.ok.inj c')).2
      exact ih d'

end CapstanVerification.Source
