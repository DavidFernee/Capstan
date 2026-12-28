import CapstanVerification.Source.AlwaysParts
import CapstanVerification.Source.Single

/-!
The validator's walk over the control flow ends: an instruction goes on the work list only when its mark
is set for the first time, so the list is never longer than the function.
-/

namespace CapstanVerification.Source

open Evaluator Compiler.Ccam

/-- The work list `W` has room: what is on it, and what is not yet marked, is no more than the function. -/
structure Room (N : Nat) (M : List Bool) (W : List Int) : Prop where
  length : M.length = N
  room : W.length + M.count false ≤ N
  inside : ∀ (k : Nat) x, W[k]? = some x → 0 ≤ x ∧ x < N

theorem count_mark : ∀ {M : List Bool} {t : Nat}, M[t]? = some false → (M.set t true).count false + 1 = M.count false
  | [], _, h => by simp at h
  | b :: M, 0, h => by simp at h; subst h; simp
  | b :: M, t + 1, h => by
    have := count_mark (M := M) (t := t) (by simpa using h)
    simp only [List.set_cons_succ, List.count_cons]; omega

theorem Room.mark {N M W} (H : Room N M W) {t : Int} (ht : 0 ≤ t ∧ t < M.length) (hf : (!M.getD t.toNat false) = true) :
    Room N (M.set t.toNat true) (W ++ [t]) := by
  have h1 : t.toNat < M.length := by omega
  have h2 : M[t.toNat]? = some false := by
    rw [List.getD_eq_getElem?_getD, List.getElem?_eq_getElem h1] at hf
    rw [List.getElem?_eq_getElem h1]; simpa using hf
  have := count_mark h2; have := H.room; have hl := H.length
  refine ⟨by simp [hl], by simp; omega, fun k x hx => ?_⟩
  rcases Nat.lt_or_ge k W.length with hk | hk
  · rw [List.getElem?_append_left hk] at hx; exact H.inside k x hx
  · obtain rfl : k = W.length := by have := (List.getElem?_eq_some_iff.1 hx).1; simp at this; omega
    simp at hx; subst hx; omega

theorem Room.start {N : Nat} (hN : 0 < N) : Room N ((List.replicate N false).set 0 true) [0] := by
  have := count_mark (M := List.replicate N false) (t := 0) (by simp [hN])
  have h2 : (List.replicate N false).count false = N := by simp
  refine ⟨by simp, by simp only [List.length_cons, List.length_nil]; omega, fun k x hx => ?_⟩
  have hk := (List.getElem?_eq_some_iff.1 hx).1
  obtain rfl : k = 0 := by simpa using hk
  simp at hx; subst hx; omega

/-- The branch targets of the instructions are inside the function, as the operand check has found. -/
def Inside (N : Nat) (rs : List RawInstr) : Prop := ∀ r ∈ rs, (r.op = 11 → 0 ≤ r.target ∧ r.target < N) ∧
  (r.op = 12 → (0 ≤ r.ifTrue ∧ r.ifTrue < N) ∧ 0 ≤ r.ifFalse ∧ r.ifFalse < N)

theorem flow_tot {il : Nat} {as : List Nat} {rs : List RawInstr} {h : Heap} (hc0 : RawCode h il as rs)
    (hs : as.length ≤ 65536) (hin : Inside as.length rs) (n : Nat) (hn : 65540 < n) :
    ∃ x, callN program n "ccam_validate_function_control_flow" [.ref il] h = .ok x := by
  refine returns_of fun Q hQ => ?_
  refine tot_call (g := ccam_validate_function_control_flow) rfl rfl 65540 (fun n hN => ?_) n hn
  have hn : 0 < n := by omega
  simp only [ccam_validate_function_control_flow]
  run_tot [hc0.list, List.length_map, error_run _ hn]
  refine ⟨fun _ => hQ _, fun h0 => ?_⟩
  refine tot_loop (fun k e h' => Grows h h' ∧ ∃ i : Nat, i ≤ as.length ∧
    e = [("i", .int i), ("reachable", .ref h.length), ("instructions", .ref il)] ∧
    listOf h'[h.length]? = .ok ((List.replicate i false).map .bool) ∧ k = as.length - i) ?_ _ as.length _ _ (by omega)
    ⟨grows_append _ _, 0, by omega, rfl, by rw [holds_new]; rfl, rfl⟩
  rintro k _ h1 ⟨G, i, hi, rfl, hm, rfl⟩
  run_tot [(hc0.grow G).list, List.length_map, hm]
  refine ⟨fun h2 => ?_, fun h2 => ⟨by in64, _, by omega, G.set (Nat.le_refl _) _, i + 1, by omega, rfl, ?_, rfl⟩⟩
  rotate_left
  · rw [holds_set (listOf_ok hm)]; simp [listOf, List.replicate_succ']
  obtain rfl : i = as.length := by omega
  have hm1 : listOf (h1 ++ [Obj.list []])[h.length]? = .ok ((List.replicate as.length false).map .bool) := by
    rw [holds_append (listOf_ok hm)]; rfl
  have hw0 : h.length ≠ h1.length := by have := lt_of_holds (listOf_ok hm); omega
  have hw1 : ∀ o, listOf ((h1 ++ [Obj.list []]).set h.length o)[h1.length]? = .ok [] := fun o => by
    rw [get_set_ne hw0, holds_new]; rfl
  run_tot [setIndex_ref hm1, hw1]
  refine ⟨fun _ => ?_, by simp; omega⟩
  refine tot_loop (fun k e h' => ∃ (c : Nat) (M : List Bool) (W : List Int), e = [("cursor", .int c), ("worklist", .ref h1.length),
    ("reachable", .ref h.length), ("instructions", .ref il)] ∧ WalkAt h h' h.length h1.length M W ∧
      Room as.length M W ∧ k = as.length - c) ?_ _ as.length _ _ (by omega)
      ⟨0, (List.replicate as.length false).set 0 true, [0], rfl, ?_, Room.start (by omega), rfl⟩
  rotate_left
  · refine ⟨((G.put _).set (Nat.le_refl _) _).set G.size _, ?_, ?_, Nat.le_refl _, G.size, hw0⟩
    · rw [get_set_ne (Ne.symm hw0), holds_set (listOf_ok hm1)]; simp [listOf, List.map_set]
    · rw [holds_set (listOf_ok (hw1 _))]; rfl
  rintro k _ h2 ⟨c, M, W, rfl, H, K, rfl⟩
  have hc := hc0.grow H.grows
  run_tot [H.work, List.length_map]
  refine ⟨fun h3 => ?_, fun h3 => ?_⟩
  · run_tot [okay_run hn]
    exact hQ _
  have h3 : c < W.length := by omega
  have hr : 0 ≤ W.getD c 0 ∧ W.getD c 0 < as.length := K.inside c _ (by simp [h3])
  have hcN : c < as.length := by have := K.room; omega
  generalize hp : W.getD c 0 = p at *
  obtain ⟨r, hr1, I⟩ := hc0.at hr
  have hi2 := hin r (List.mem_of_getElem? hr1)
  have I2 := I.grow H.grows
  have Is := fun o => I.grow (H.grows.set (Nat.le_refl _) o)
  have Ws : ∀ o, listOf (h2.set h.length o)[h1.length]? = .ok (W.map .int) := fun o => by
    rw [get_set_ne hw0]; exact H.work
  have mt := H.mark r.ifTrue
  have It := I.grow mt.grows
  have Its := fun o => I.grow (mt.grows.set (Nat.le_refl _) o)
  have Wts := fun o => (by rw [get_set_ne hw0]; exact mt.work :
    listOf (List.set _ h.length o)[h1.length]? = .ok ((W ++ [r.ifTrue]).map .int))
  have hML := K.length
  have hcW : 0 ≤ (c : Int) ∧ (c : Int) < W.length := by omega
  have cont : ∀ {M' W' h'}, WalkAt h h' h.length h1.length M' W' → Room as.length M' W' →
      ∃ k', k' < as.length - c ∧ ∃ (c' : Nat) (M : List Bool) (W : List Int),
        [("cursor", .int ((c : Int) + 1)), ("worklist", .ref h1.length), ("reachable", .ref h.length),
          ("instructions", .ref il)] = [("cursor", Val.int c'), ("worklist", .ref h1.length),
          ("reachable", .ref h.length), ("instructions", .ref il)] ∧
        WalkAt h h' h.length h1.length M W ∧ Room as.length M W ∧ k' = as.length - c' := fun H' m =>
    ⟨_, by omega, c + 1, _, _, rfl, H', m, rfl⟩
  run_tot [index_map .int 0 H.work, Int.toNat_ofNat, hp, index_map .ref 0 hc.list, hr, hcW, and_self, List.length_map,
    I2.op, I2.target, I2.ifTrue, I2.ifFalse, hc.list, index_map .bool false H.marks, setIndex_ref H.marks,
    (Is _).target, (Is _).ifTrue, (Is _).ifFalse, Ws, It.ifFalse,
    (Its _).ifFalse, Wts, index_map .bool false mt.marks, setIndex_ref mt.marks, error_run _ hn,
    g_op_jump hn, g_op_branch hn, g_op_ret hn, g_op_ret_void hn, g_op_trap hn, or_one]
  clear It Its Is Ws Wts I I2 hp hin hc
  repeat' first | apply And.intro | intro _
  all_goals first
    | exact hQ _
    | exact cont H K
    | exact cont (H.mark _) (K.mark ‹_› ‹_›)
    | exact cont (mt.mark _) ((K.mark ‹_› ‹_›).mark ‹_› ‹_›)
    | (try simp only [List.length_set]); in64

end CapstanVerification.Source
