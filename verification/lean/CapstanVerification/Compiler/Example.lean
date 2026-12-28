import CapstanVerification.Compiler.Correct

/-!
A validator for CCAM v0.1 programs, sound for `Valid`, and one program for which every hypothesis
of the compiler theorem holds. Without the example the theorem could be true only because nothing
satisfies its hypotheses.
-/

namespace CapstanVerification.Compiler

open X64 (Env Stop State)
open Ccam (Program Func Limits InstrOk DstOk Valid FuncOk Reach succs Runs)

/-- Structural validation of one instruction. It asks that every successor is inside the function,
also for instructions that cannot be reached; `Valid` asks it only of those that can. -/
def instrCheck (P : Program) (f : Func) (pc : Nat) (i : CInstr) : Bool :=
  (succs pc i).all (fun t => decide (t < f.code.length)) &&
  match i with
  | .constI d x => decide (f.regTypes[d]? = some .int ∧ Ccam.InRange x)
  | .constB d _ => decide (f.regTypes[d]? = some .bool)
  | .move d r => (f.regTypes[d]?).isSome && decide (f.regTypes[r]? = f.regTypes[d]?)
  | .arith _ d l r =>
      decide (f.regTypes[d]? = some .int ∧ f.regTypes[l]? = some .int ∧ f.regTypes[r]? = some .int)
  | .cmp _ d l r =>
      decide (f.regTypes[d]? = some .bool ∧ f.regTypes[l]? = some .int ∧ f.regTypes[r]? = some .int)
  | .notB d r => decide (f.regTypes[d]? = some .bool ∧ f.regTypes[r]? = some .bool)
  | .jump _ => true
  | .branch c _ _ => decide (f.regTypes[c]? = some .bool)
  | .call dst callee args =>
      match P.funcs[callee]? with
      | none => false
      | some g =>
          (match dst, g.retType with
            | none, none => true
            | some d, some t => decide (f.regTypes[d]? = some t)
            | _, _ => false) &&
          decide (args.map (fun a => f.regTypes[a]?) = (g.regTypes.take g.paramCount).map some)
  | .ret r => f.retType.isSome && decide (f.regTypes[r]? = f.retType)
  | .retVoid => decide (f.retType = none)
  | .trap reason => Ccam.reasonOk reason

def funcCheck (P : Program) (f : Func) : Bool :=
  decide (f.paramCount ≤ f.regTypes.length) && decide (0 < f.code.length) &&
    f.code.zipIdx.all fun (i, pc) => instrCheck P f pc i

def validate (P : Program) : Bool :=
  decide ((P.funcs.map Func.name).Nodup) && P.funcs.all (fun f => decide (f.name ≠ "")) &&
    P.funcs.all (funcCheck P) &&
    match P.funcs[P.entry]? with
    | none => false
    | some f => decide (f.paramCount = 0 ∧ f.retType ≠ some .bool)

theorem instrCheck_succs {P f pc i} (h : instrCheck P f pc i = true) :
    ∀ t ∈ succs pc i, t < f.code.length := by
  unfold instrCheck at h
  simp only [Bool.and_eq_true, List.all_eq_true, decide_eq_true_eq] at h
  exact h.1

theorem instrCheck_ok {P f pc i} (h : instrCheck P f pc i = true) : InstrOk P f i := by
  have hs := instrCheck_succs h
  unfold instrCheck at h
  rw [Bool.and_eq_true] at h
  replace h := h.2
  cases i with
  | move d r =>
      simp only [Bool.and_eq_true, decide_eq_true_eq, Option.isSome_iff_exists] at h
      obtain ⟨⟨t, ht⟩, he⟩ := h
      exact ⟨t, ht, he.trans ht⟩
  | jump t => exact hs t (by simp [succs])
  | branch c t e =>
      exact ⟨by simpa using h, hs t (by simp [succs]), hs e (by simp [succs])⟩
  | call dst callee args =>
      simp only at h
      split at h
      · simp at h
      · rename_i g hg
        rw [Bool.and_eq_true] at h
        refine ⟨g, hg, ?_, by simpa using h.2⟩
        have h1 := h.1
        unfold DstOk
        split at h1 <;> simp_all
  | ret r =>
      simp only [Bool.and_eq_true, decide_eq_true_eq, Option.isSome_iff_exists] at h
      obtain ⟨⟨t, ht⟩, he⟩ := h
      exact ⟨t, ht, he.trans ht⟩
  | trap reason => exact h
  | _ => simpa [InstrOk] using h

theorem validate_sound {P : Program} (h : validate P = true) : Valid P := by
  unfold validate at h
  simp only [Bool.and_eq_true, List.all_eq_true, decide_eq_true_eq] at h
  obtain ⟨⟨⟨h1, h2⟩, h3⟩, h4⟩ := h
  refine ⟨⟨h1, h2⟩, fun f hf => ?_, ?_⟩
  · have hc := h3 f hf
    unfold funcCheck at hc
    simp only [Bool.and_eq_true, List.all_eq_true, decide_eq_true_eq] at hc
    obtain ⟨⟨hp, h0⟩, hi⟩ := hc
    have hat : ∀ (pc : Nat) (i : CInstr), f.code[pc]? = some i → instrCheck P f pc i = true :=
      fun pc i h => hi (i, pc) (List.mem_zipIdx_iff_getElem?.mpr h)
    refine ⟨hp, fun pc i h => instrCheck_ok (hat pc i h), fun pc hr => ?_⟩
    cases hr with
    | entry => exact h0
    | next _ hi hm => exact instrCheck_succs (hat _ _ hi) _ hm
  · split at h4
    · simp at h4
    · rename_i f hf; exact ⟨f, hf, by simpa using h4⟩

/-- `int fact(int n) { if (n < 1) return 1; return n * fact(n - 1); }`
`int main() { return fact(5); }` -/
def factorial : Program where
  entry := 0
  funcs := [
    { name := "main", regTypes := [.int, .int], paramCount := 0, retType := some .int
      code := [.constI 0 5, .call (some 1) 1 [0], .ret 1] },
    { name := "fact", regTypes := [.int, .int, .bool, .int], paramCount := 1, retType := some .int
      code := [.constI 1 1, .cmp .lt 2 0 1, .branch 2 3 4, .ret 1, .arith .sub 3 0 1,
               .call (some 3) 1 [3], .arith .mul 3 0 3, .ret 3] }]

def factorialLimits : Limits := ⟨1000, 16⟩

/-- Sixteen frames of the larger size, 80 bytes each. -/
def factorialEnv : Env := ⟨compile factorial, 4096, 4096 + 1280⟩

theorem factorial_valid : Valid factorial := validate_sound (by decide)

set_option maxRecDepth 10000 in
theorem factorial_fits : Fits factorial factorialLimits factorialEnv 80 where
  code := rfl
  codeSmall := by decide
  params := by decide
  frames := by decide
  stack := by decide
  small := by decide
  align := by decide
  steps := by decide
  depth := by decide

theorem factorial_result : Runs factorial factorialLimits (.halt (.int 120)) := ⟨60, by decide⟩

/-- The compiled code returns 120, by the compiler theorem and not by running it. -/
theorem factorial_compiled {s : State} (hs : Start factorialLimits factorialEnv s) :
    ∃ n, X64.run factorialEnv n s = some (.stop .halt 120) := by
  obtain ⟨n, k, w, h, hk, hw⟩ := compile_correct factorial_fits factorial_valid hs factorial_result
  subst hk; subst hw
  exact ⟨n, h⟩

/-- There is a start state: the hypotheses can be met. -/
theorem factorial_starts : ∃ s, Start factorialLimits factorialEnv s :=
  ⟨{ regs := fun _ => 5376, mem := fun _ => 0, flags := X64.undef, pc := 0
     glob := fun g => match g with | .steps => 0 | .maxSteps => 1000 | .depth => 1 | .maxDepth => 16 },
   rfl, rfl, rfl, rfl, rfl, rfl⟩

end CapstanVerification.Compiler
