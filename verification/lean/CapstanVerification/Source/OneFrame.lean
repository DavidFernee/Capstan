import CapstanVerification.Compiler.OneFrame
import CapstanVerification.Source.Create

/-!
The evaluator's own source and the older model of one function (`Machine.lean`), through the model of
whole programs.
-/

namespace CapstanVerification.Source

open Evaluator Compiler.Ccam Compiler.OneFrame

/-- **The evaluator's source follows `Machine.lean`.** If the evaluator makes a machine from the records of
a program whose entry function makes no call and does not end in an instruction that goes on, then the
function is a program `F` of `Machine.lean`, the evaluator's loop ends, and `F`, run under the same step
limit, ends in the same way. -/
theorem evaluator_follows_machine {h : Heap} {fl : Nat} {fas : List Nat} {fs : List RawFunc} {entry steps depth : Int}
    (P : ProgIs h fl fas fs) (hp : Plain fs) {n : Nat} {a m : Nat} {h' : Heap}
    (run : callN program n "ccam_call_machine_create" [.ref fl, .int entry, .int steps, .int depth] h = .ok (.ref a, h'))
    (accepted : fieldOf h'[a]? "ok" = .ok (.bool true)) (hm : fieldOf h'[a]? "machine" = .ok (.ref m))
    {N : Nat} (hN : Enough (decode fs entry) { maxSteps := steps.toNat, maxDepth := depth.toNat } N)
    {f : Compiler.Ccam.Func} (hf : (decode fs entry).funcs[(decode fs entry).entry]? = some f)
    (hn : ∀ i ∈ f.code, NoCall i) (hl : ∀ i, f.code.getLast? = some i → Final i) (e : String → CapstanVerification.Trap) :
    ∃ (k : Nat) (F : FiniteProgram f.regTypes.length k (typesOf f)) (o : Outcome) (h2 : Heap) (j : Nat),
      FuncAs e f F ∧ F.entry.val = 0 ∧ Drive m (N + 1) h' h2 ∧ Ends h2 m (decode fs entry) o ∧
        runBudgeted F j (start F steps.toNat) = some (endAs e o) := by
  obtain ⟨V, o, h2, R, D, E⟩ := evaluator_sound P hp run accepted hm hN
  obtain ⟨k, F, H, h0⟩ := ofValid e V hf hn hl
  obtain ⟨j, hj⟩ := runs_same e H hf h0 R
  exact ⟨k, F, o, h2, j, H, h0, D, E, hj⟩

end CapstanVerification.Source
