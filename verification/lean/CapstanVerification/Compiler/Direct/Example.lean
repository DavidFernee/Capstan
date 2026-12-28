import CapstanVerification.Compiler.Example
import CapstanVerification.Compiler.Direct.Correct

/-!
One program that meets every hypothesis of `elf_correct`, and the way to show that a function never
reads an unwritten register. Without the example the theorem could be true only because nothing
satisfies its hypotheses.
-/

namespace CapstanVerification.Compiler.Direct

open Ccam (Program Func Outcome)

/-- `A pc r` marks the registers that may be unwritten at `pc`. If the marks include the start, are
carried along every edge, and are never read, no path reads an unwritten register. -/
theorem initialised_of {f : Func} (A : Nat → Nat → Bool)
    (h0 : ∀ r, f.paramCount ≤ r → r < f.regTypes.length → A 0 r = true)
    (hs : ∀ pc i, f.code[pc]? = some i → ∀ r, r < f.regTypes.length → A pc r = true →
      writes i ≠ some r → ∀ t ∈ Ccam.succs pc i, A t r = true)
    (hr : ∀ pc i, f.code[pc]? = some i → ∀ r, r < f.regTypes.length → A pc r = true → r ∉ reads i) :
    Initialised f := by
  intro r h1 h2 pc i hu hi
  have : ∀ {pc}, Unset f r pc → A pc r = true := by
    intro pc hu
    induction hu with
    | entry => exact h0 r h1 h2
    | next _ hi hw ht ih => exact hs _ _ hi r h2 ih hw _ ht
  exact hr pc i hi r h2 (this hu)

/-- The same as a test. `A pc` lists the registers that may be unwritten at `pc`. -/
def initCheck (f : Func) (A : List (List Nat)) : Bool :=
  let may := fun pc r => decide (r ∈ A.getD pc [])
  (List.range f.regTypes.length).all fun r =>
    (decide (r < f.paramCount) || may 0 r) &&
    f.code.zipIdx.all fun (i, pc) =>
      !may pc r || (decide (r ∉ reads i) &&
        (decide (writes i = some r) || (Ccam.succs pc i).all fun t => may t r))

theorem initCheck_sound {f : Func} {A : List (List Nat)} (h : initCheck f A = true) :
    Initialised f := by
  unfold initCheck at h
  simp only [List.all_eq_true, List.mem_range, Bool.and_eq_true, Bool.or_eq_true, Bool.not_eq_true',
    decide_eq_true_eq, decide_eq_false_iff_not] at h
  refine initialised_of (fun pc r => decide (r ∈ A.getD pc [])) ?_ ?_ ?_
  · intro r h1 h2
    exact decide_eq_true ((h r h2).1.resolve_left (by omega))
  · intro pc i hi r hr hA hw t ht
    have := ((h r hr).2 (i, pc) (List.mem_zipIdx_iff_getElem?.mpr hi)).resolve_left
      fun e => e (of_decide_eq_true hA)
    exact decide_eq_true ((this.2.resolve_left hw) t ht)
  · intro pc i hi r hr hA
    have := ((h r hr).2 (i, pc) (List.mem_zipIdx_iff_getElem?.mpr hi)).resolve_left
      fun e => e (of_decide_eq_true hA)
    exact this.1

def factorialOptions : Options := ⟨true, 1000⟩

set_option maxRecDepth 20000 in
theorem factorial_taken : Taken factorial factorialOptions where
  init := by
    intro f hf
    simp only [factorial, List.mem_cons, List.not_mem_nil, or_false] at hf
    rcases hf with rfl | rfl
    · exact initCheck_sound (A := [[0, 1], [1], []]) (by decide)
    · exact initCheck_sound (A := [[1, 2, 3], [2, 3], [3], [3], [3], [], [], []]) (by decide)
  ret := by decide
  noEntryCall := by
    intro f hf i hi dst args e
    subst e
    simp [factorial] at hf
    rcases hf with rfl | rfl <;> simp [factorial] at hi
  regs := by decide
  budget := by decide
  code := by rw [code, place_length]; decide
  names := by decide

theorem factorial_ends : Ends factorial (limits factorialOptions) (.halt (.int 120)) 42 :=
  ⟨60, by decide⟩

/-- The file writes the record that says 120, by `elf_correct` and not by running it. -/
theorem factorial_file {E : Env} {s : State} (hs : Started (elf factorial factorialOptions) room E s)
    (hw : E.answer 48 = 48) :
    ∃ n, run E n s = some (.exit 0 (record 0 0 120 42 4294967295 4294967295 "" "")) := by
  obtain ⟨n, st, w, h, bs, st', h1, h2⟩ := elf_correct factorial_valid factorial_taken hs factorial_ends
  simp only [shown, factorialOptions, Option.some.injEq, Prod.mk.injEq] at h1
  obtain ⟨rfl, rfl⟩ := h1
  have hl : ∀ v n, (record 0 0 v n 4294967295 4294967295 "" "").length = 48 := fun v n => record_length ..
  rw [hl] at h2
  rcases h2 with ⟨_, h3, h4⟩ | ⟨⟨_, h3⟩, _⟩
  · subst h3; subst h4; exact ⟨n, h⟩
  · exact absurd hw h3

/-- Every file that the backend gives can be started: the hypotheses about the start can be met. -/
theorem started_exists {P : Program} {o : Options} (hT : Taken P o) :
    ∃ E s, Started (elf P o) room E s := by
  have hc := hT.code
  have hl : (elf P o).length ≤ 1048752 := by rw [elf, List.length_append, header_length]; omega
  refine ⟨{ base := 4194304, image := elf P o, lo := 8388608, hi := 8391792, answer := fun n => BitVec.ofNat 64 n
            junk := 0 },
    { regs := fun _ => 8391792, mem := fun _ => 0, flags := X64.undef, df := false, rip := origin, out := [] },
    load_header rfl code_pos (by omega), rfl,
    show 8388608 + 3184 ≤ 8391792 by decide, show 8391792 ≤ 8391792 by decide,
    show 8391792 < 2 ^ 64 by decide, .inl ?_, rfl⟩
  show 4194304 + (elf P o).length ≤ 8388608
  omega

end CapstanVerification.Compiler.Direct
