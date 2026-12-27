import CapstanVerification.Source.Partial

/-!
The validator's small functions: results, single registers, targets, trap reasons, and copies.
-/

namespace CapstanVerification.Source

open Evaluator

/-! ### Results -/

def verdictObj (b : Bool) (s : String) : Obj :=
  .struct "CCAMValidationResult" [("ok", .bool b), ("error", .str s)]

/-- The `CCAMValidationResult` that a check returns: nothing older than the call has changed, and
`P` holds if the result says `ok`. -/
def Verdict (h0 : Heap) (P : Prop) (x : Val × Heap) : Prop :=
  ∃ a b s, x.1 = .ref a ∧ Grows h0 x.2 ∧ x.2[a]? = some (verdictObj b s) ∧ (b = true → P)

theorem error_run (s : String) {n : Nat} (hn : 0 < n) (h : Heap) :
    callN program n "ccam_validation_error" [.str s] h = .ok (.ref h.length, h ++ [verdictObj false s]) := by
  obtain ⟨n, rfl⟩ : ∃ m, n = m + 1 := ⟨n - 1, by omega⟩
  rw [callN_eq program n "ccam_validation_error" ccam_validation_error _ _ rfl rfl]
  simp only [ccam_validation_error, verdictObj]
  run_source []

theorem okay_run {n : Nat} (hn : 0 < n) (h : Heap) :
    callN program n "ccam_validation_ok" [] h = .ok (.ref h.length, h ++ [verdictObj true ""]) := by
  obtain ⟨n, rfl⟩ : ∃ m, n = m + 1 := ⟨n - 1, by omega⟩
  rw [callN_eq program n "ccam_validation_ok" ccam_validation_ok _ _ rfl rfl]
  simp only [ccam_validation_ok, verdictObj]
  run_source []

theorem verdict_error {h0 h : Heap} (G : Grows h0 h) (P : Prop) (s : String) :
    Verdict h0 P (.ref h.length, h ++ [verdictObj false s]) :=
  ⟨_, false, s, rfl, G.put _, holds_new _ _ _, nofun⟩

theorem verdict_ok {h0 h : Heap} (G : Grows h0 h) {P : Prop} (H : P) :
    Verdict h0 P (.ref h.length, h ++ [verdictObj true ""]) :=
  ⟨_, true, "", rfl, G.put _, holds_new _ _ _, fun _ => H⟩

/-! ### Conditions that cannot fail, as one -/

theorem and_one (p q : Prop) [Decidable p] [Decidable q] (h : Heap) :
    (if p then .ok (.bool (decide q), h) else .ok (.bool false, h) : R (Val × Heap)) =
      .ok (.bool (decide (p ∧ q)), h) := by by_cases hp : p <;> simp [hp]

theorem or_one (p q : Prop) [Decidable p] [Decidable q] (h : Heap) :
    (if p then .ok (.bool true, h) else .ok (.bool (decide q), h) : R (Val × Heap)) =
      .ok (.bool (decide (p ∨ q)), h) := by by_cases hp : p <;> simp [hp]

theorem not_one (p : Prop) [Decidable p] : (!decide p) = decide (¬p) := by by_cases hp : p <;> simp [hp]

/-! ### Registers and targets -/

/-- `i` is a register of type `e`. -/
def HasTy (ts : List Int) (i e : Int) : Prop := 0 ≤ i ∧ ts[i.toNat]? = some e

instance (ts i e) : Decidable (HasTy ts i e) := by unfold HasTy; infer_instance

/-- The same, read off an element that is known to be there. -/
theorem hasTy_getD {ts : List Int} {i : Int} (h : 0 ≤ i ∧ i < ts.length) : HasTy ts i (ts.getD i.toNat 0) :=
  ⟨h.1, by have : i.toNat < ts.length := by omega
           simp [this]⟩

theorem has_type_run {ts : List Int} {tl : Nat} {h : Heap} (ht : listOf h[tl]? = .ok (ts.map .int))
    (i e : Int) {n : Nat} (hn : 0 < n) :
    callN program n "ccam_register_has_type" [.ref tl, .int i, .int e] h =
      .ok (.bool (decide (HasTy ts i e)), h) := by
  obtain ⟨n, rfl⟩ : ∃ m, n = m + 1 := ⟨n - 1, by omega⟩
  rw [callN_eq program n "ccam_register_has_type" ccam_register_has_type _ _ rfl rfl]
  simp only [ccam_register_has_type]
  by_cases h0 : i < 0
  · have : ¬HasTy ts i e := fun H => by have := H.1; omega
    run_source [ht, h0, decide_true, this, decide_false]
  · by_cases h1 : (ts.length : Int) ≤ i
    · have : ¬HasTy ts i e := fun H => by
        have := (List.getElem?_eq_some_iff.1 H.2).1; omega
      run_source [ht, h0, h1, List.length_map, decide_true, this, decide_false]
    · have hh : 0 ≤ i ∧ i < ts.length := by omega
      have he : (HasTy ts i e) = (ts.getD i.toNat 0 = e) := by
        have := hasTy_getD hh
        exact propext ⟨fun H => Option.some.inj (this.2.symm.trans H.2), fun H => H ▸ this⟩
      run_source [ht, h0, h1, List.length_map, decide_false, index_map .int 0 ht, hh, and_self, he]

theorem target_run {xs : List Val} {il : Nat} {h : Heap} (hi : listOf h[il]? = .ok xs) (t : Int)
    {n : Nat} (hn : 0 < n) : callN program n "ccam_valid_target" [.ref il, .int t] h =
      .ok (.bool (decide (0 ≤ t ∧ t < xs.length)), h) := by
  obtain ⟨n, rfl⟩ : ∃ m, n = m + 1 := ⟨n - 1, by omega⟩
  rw [callN_eq program n "ccam_valid_target" ccam_valid_target _ _ rfl rfl]
  simp only [ccam_valid_target]
  by_cases h0 : 0 ≤ t
  · run_source [hi, h0, decide_true, true_and]
  · run_source [hi, h0, decide_false, false_and]

end CapstanVerification.Source
