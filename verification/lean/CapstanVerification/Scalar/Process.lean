import CapstanVerification.Scalar.Sound
import CapstanVerification.Source.DirectTop

/-!
# From the meaning of scalar source to the running process

The theorem about translated programs joined to the theorem about the direct backend. What is missing between them is the
lowering's own source: that `verification/ccam_lowering.cap` gives a program for which `ProgramAt` holds is not proved here.
-/

namespace CapstanVerification.Scalar

open Compiler Compiler.Ccam
open CapstanVerification.Source (Works)
open Compiler.Direct (Byte)

theorem runs_of_ends {P : Program} {lim : Limits} {o : Outcome} {k : Nat} (h : Direct.Ends P lim o k) : Runs P lim o := by
  obtain ⟨n, h⟩ := h
  exact ⟨n, by rw [← Direct.runSteps_run, h]; rfl⟩

/-- **From source to process.** Let `P` be the translation of `fns`, and `file` a program file that does what `P` means
(`direct_backend_correct` gives that for each file the direct backend makes). A process started from `file` ends by
itself, never by a fault. What it shows is a limit of the machine, a check that fails in the source, or the value that the
source gives. -/
theorem source_to_process {P : Program} {fns : List Fn} (A : ProgramAt fns P) {fn : Fn} (he : fns[P.entry]? = some fn) (hp : fn.params = []) {o : Direct.Options} {file : List Byte} (W : Works P o file)
    {E s} (S : Direct.Started file Direct.room E s) :
    (∃ n r, Direct.run E n s = some r) ∧ ∀ n r, Direct.run E n s = some r → ∃ out k st w, r = .exit st w ∧ Direct.Shows P o E.answer out k st w ∧
      (Over out ∨ (∃ t, Call fns P.entry [] (.error t) ∧ Fails t out) ∨ ∃ v, Call fns P.entry [] (.ok v) ∧ out = shown v) := by
  constructor
  · obtain ⟨out, k, h⟩ := W.outcome
    obtain ⟨n, st, w, h, -⟩ := W.ends E s S out k h
    exact ⟨n, _, h⟩
  · intro n r h
    obtain ⟨out, k, st, w, e, z, Z⟩ := W.only E s S n r h
    exact ⟨out, k, st, w, e, Z, program_works A he hp (runs_of_ends z)⟩

end CapstanVerification.Scalar
