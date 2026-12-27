import CapstanVerification.Source.Copy

/-!
The validator's walk over a function's control flow. When it accepts, a set of instructions that contains
the first one is closed under "can go to", so no path leaves the function.
-/

namespace CapstanVerification.Source

open Evaluator Compiler.Ccam

/-- Where control can go after the instruction `r` at `p`. -/
def rawSuccs (p : Int) (r : RawInstr) : List Int :=
  if r.op = 11 then [r.target] else if r.op = 12 then [r.ifTrue, r.ifFalse]
  else if (r.op = 13 ∨ r.op = 14) ∨ r.op = 15 then [] else [p + 1]

/-- `s` is marked. -/
def Marked (M : List Bool) (s : Int) : Prop := 0 ≤ s ∧ M[s.toNat]? = some true

/-- The instruction at `p` was looked at, and all its successors are marked. -/
def Done (rs : List RawInstr) (M : List Bool) (p : Int) : Prop :=
  0 ≤ p ∧ ∃ r, rs[p.toNat]? = some r ∧ ∀ s ∈ rawSuccs p r, Marked M s

/-- What the walk establishes. -/
def Flows (rs : List RawInstr) : Prop :=
  ∃ M : List Bool, M.length = rs.length ∧ Marked M 0 ∧ ∀ p, Marked M p → Done rs M p

/-- The walk after `c` turns, with the marks `M` and the work list `W`. -/
structure Walk (rs : List RawInstr) (M : List Bool) (W : List Int) (c : Nat) : Prop where
  length : M.length = rs.length
  first : Marked M 0
  listed : ∀ p, Marked M p → p ∈ W
  done : ∀ (k : Nat) p, k < c → W[k]? = some p → Done rs M p

/-- From one state of the marks and the work list to a later one. -/
structure More (M : List Bool) (W : List Int) (M' : List Bool) (W' : List Int) : Prop where
  length : M'.length = M.length
  marks : ∀ p, Marked M p → Marked M' p
  listed : (∀ p, Marked M p → p ∈ W) → ∀ p, Marked M' p → p ∈ W'
  list : ∃ l, W' = W ++ l

theorem More.refl (M W) : More M W M W := ⟨rfl, fun _ h => h, fun h => h, [], by simp⟩

theorem More.trans {M W M' W' M'' W''} (H : More M W M' W') (H' : More M' W' M'' W'') : More M W M'' W'' :=
  ⟨H'.length.trans H.length, fun p h => H'.marks p (H.marks p h), fun h => H'.listed (H.listed h), by
    obtain ⟨l, rfl⟩ := H.list; obtain ⟨l', rfl⟩ := H'.list; exact ⟨l ++ l', by simp⟩⟩

theorem More.mark {M : List Bool} {W : List Int} {t : Int} (ht : 0 ≤ t ∧ t < M.length) :
    More M W (M.set t.toNat true) (W ++ [t]) ∧ Marked (M.set t.toNat true) t := by
  have hl : t.toNat < M.length := by omega
  refine ⟨⟨by simp, fun p h => ⟨h.1, ?_⟩, fun H p h => ?_, _, rfl⟩, ht.1, by simp [hl]⟩
  · by_cases e : t.toNat = p.toNat
    · rw [e, List.getElem?_set_self (e ▸ hl)]
    · rw [List.getElem?_set_ne e]; exact h.2
  · by_cases e : t.toNat = p.toNat
    · have : t = p := by have := h.1; omega
      simp [this]
    · have := h.2; rw [List.getElem?_set_ne e] at this
      exact List.mem_append_left _ (H p ⟨h.1, this⟩)

theorem marked_getD {M : List Bool} {t : Int} (ht : 0 ≤ t ∧ t < M.length) (h : M.getD t.toNat false = true) :
    Marked M t := by
  have hl : t.toNat < M.length := by omega
  refine ⟨ht.1, ?_⟩
  rw [List.getD_eq_getElem?_getD, List.getElem?_eq_getElem hl] at h
  rw [List.getElem?_eq_getElem hl]; exact congrArg some h

theorem Done.more {rs M M' p W W'} (H : Done rs M p) (h : More M W M' W') : Done rs M' p := by
  obtain ⟨h0, r, h1, h2⟩ := H
  exact ⟨h0, r, h1, fun s hs => h.marks s (h2 s hs)⟩

/-- One turn of the walk. -/
theorem Walk.turn {rs M W c M' W'} (H : Walk rs M W c) (hc : c < W.length) (h : More M W M' W')
    (hd : Done rs M' (W.getD c 0)) : Walk rs M' W' (c + 1) := by
  refine ⟨h.length.trans H.length, h.marks _ H.first, h.listed H.listed, fun k p hk hp => ?_⟩
  obtain ⟨l, rfl⟩ := h.list
  rw [List.getElem?_append_left (by omega)] at hp
  by_cases hk : k < c
  · exact (H.done k p hk hp).more h
  · obtain rfl : k = c := by omega
    rw [List.getD_eq_getElem?_getD, hp] at hd; exact hd

theorem Walk.flows {rs M W c} (H : Walk rs M W c) (hc : W.length ≤ c) : Flows rs :=
  ⟨M, H.length, H.first, fun p hp => by
    obtain ⟨k, hk⟩ := List.mem_iff_getElem?.1 (H.listed p hp)
    have := (List.getElem?_eq_some_iff.1 hk).1
    exact H.done k p (by omega) hk⟩

theorem get_set_ne {h : Heap} {a b : Nat} (n : a ≠ b) (o : Obj) : (h.set a o)[b]? = h[b]? :=
  List.getElem?_set_ne n

/-- The heap during the walk: the marks at `m`, the work list at `w`, both new. -/
structure WalkAt (h0 h : Heap) (m w : Nat) (M : List Bool) (W : List Int) : Prop where
  grows : Grows h0 h
  marks : listOf h[m]? = .ok (M.map .bool)
  work : listOf h[w]? = .ok (W.map .int)
  new : h0.length ≤ m ∧ h0.length ≤ w ∧ m ≠ w

theorem WalkAt.mark {h0 h m w M W} (H : WalkAt h0 h m w M W) (t : Int) :
    WalkAt h0 ((h.set m (.list ((M.map .bool).set t.toNat (.bool true)))).set w (.list (W.map .int ++ [.int t])))
      m w (M.set t.toNat true) (W ++ [t]) := by
  have h1 := H.new
  refine ⟨(H.grows.set h1.1 _).set h1.2.1 _, ?_, ?_, h1⟩
  · rw [get_set_ne (Ne.symm h1.2.2), holds_set (listOf_ok H.marks)]; simp [listOf, List.map_set]
  · rw [holds_set (by rw [get_set_ne h1.2.2]; exact listOf_ok H.work)]; simp [listOf]

theorem flow_ok {il : Nat} {as : List Nat} {rs : List RawInstr} {h : Heap} (hc0 : RawCode h il as rs) (n : Nat) :
    Ok (callN program n "ccam_validate_function_control_flow" [.ref il] h) (Verdict h (Flows rs)) := by
  refine ok_call (g := ccam_validate_function_control_flow) rfl rfl (fun n => ?_) n
  simp only [ccam_validate_function_control_flow]
  rcases Nat.eq_zero_or_pos n with rfl | hn
  · run_ok [hc0.list, List.length_map, callN_zero, loopN, iter]
  run_ok [hc0.list, List.length_map, error_run _ hn]
  refine ⟨fun _ => verdict_error (.refl h) _ _, fun h0 => ?_⟩
  refine ok_loop (fun e h' => Grows h h' ∧ ∃ i : Nat, i ≤ as.length ∧
    e = [("i", .int i), ("reachable", .ref h.length), ("instructions", .ref il)] ∧
    listOf h'[h.length]? = .ok ((List.replicate i false).map .bool)) ?_ _ _ _
    ⟨grows_append _ _, 0, by omega, rfl, by rw [holds_new]; rfl⟩
  rintro _ h1 ⟨G, i, hi, rfl, hm⟩
  run_ok [Val.bool.injEq, decide_eq_false_iff_not, (hc0.grow G).list, List.length_map, hm]
  refine ⟨fun h2 => ?_, fun h2 _ => ⟨G.set (Nat.le_refl _) _, i + 1, by omega, rfl, ?_⟩⟩
  rotate_left
  · rw [holds_set (listOf_ok hm)]; simp [listOf, List.replicate_succ']
  obtain rfl : i = as.length := by omega
  have hm1 : listOf (h1 ++ [Obj.list []])[h.length]? = .ok ((List.replicate as.length false).map .bool) := by
    rw [holds_append (listOf_ok hm)]; rfl
  have hw0 : h.length ≠ h1.length := by have := lt_of_holds (listOf_ok hm); omega
  have hw1 : ∀ o, listOf ((h1 ++ [Obj.list []]).set h.length o)[h1.length]? = .ok [] := fun o => by
    rw [get_set_ne hw0, holds_new]; rfl
  run_ok [setIndex_ref hm1, hw1]
  intro _
  refine ok_loop (fun e h' => ∃ (c : Nat) (M : List Bool) (W : List Int), e = [("cursor", .int c), ("worklist", .ref h1.length),
    ("reachable", .ref h.length), ("instructions", .ref il)] ∧ WalkAt h h' h.length h1.length M W ∧
      Walk rs M W c) ?_ _ _ _ ⟨0, (List.replicate as.length false).set 0 true, [0], rfl, ?_, ?_⟩
  rotate_left
  · refine ⟨((G.put _).set (Nat.le_refl _) _).set G.size _, ?_, ?_, Nat.le_refl _, G.size, hw0⟩
    · rw [get_set_ne (Ne.symm hw0), holds_set (listOf_ok hm1)]; simp [listOf, List.map_set]
    · rw [holds_set (listOf_ok (hw1 _))]; rfl
  · refine ⟨by simp [hc0.length], ⟨by omega, ?_⟩, fun p hp => ?_, by omega⟩
    · simp only [Int.toNat_zero, List.length_replicate]
      rw [List.getElem?_set_self (by simp; omega)]
    · have h3 := hp.2
      by_cases e : p.toNat = 0
      · simp; have := hp.1; omega
      · rw [List.getElem?_set_ne (Ne.symm e), List.getElem?_replicate] at h3; split at h3 <;> simp at h3
  rintro _ h2 ⟨c, M, W, rfl, H, K⟩
  have hc := hc0.grow H.grows
  run_ok [Val.bool.injEq, decide_eq_false_iff_not, H.work, List.length_map]
  refine ⟨fun h3 => ?_, fun h3 => ?_⟩
  · run_ok [okay_run hn]
    exact verdict_ok H.grows (K.flows (by omega))
  have h3 : c < W.length := by omega
  have hw : c = (c : Int).toNat := rfl
  generalize hp : W.getD c 0 = p at *
  by_cases hr : ¬(0 ≤ p ∧ p < as.length)
  · run_ok [index_map .int 0 H.work, Int.toNat_ofNat, hp, index_map .ref 0 hc.list, hr]
  have hr := Decidable.not_not.1 hr
  obtain ⟨r, hr1, I⟩ := hc0.at hr
  have I2 := I.grow H.grows
  have Is := fun o => I.grow (H.grows.set (Nat.le_refl _) o)
  have Ws : ∀ o, listOf (h2.set h.length o)[h1.length]? = .ok (W.map .int) := fun o => by
    rw [get_set_ne hw0]; exact H.work
  have mt := H.mark r.ifTrue
  have It := I.grow mt.grows
  have Its := fun o => I.grow (mt.grows.set (Nat.le_refl _) o)
  have Wts := fun o => (by rw [get_set_ne hw0]; exact mt.work :
    listOf (List.set _ h.length o)[h1.length]? = .ok ((W ++ [r.ifTrue]).map .int))
  run_ok [index_map .int 0 H.work, Int.toNat_ofNat, hp, index_map .ref 0 hc.list, hr, and_self, List.length_map,
    I2.op, I2.target, I2.ifTrue, I2.ifFalse, hc.list, index_map .bool false H.marks, setIndex_ref H.marks,
    (Is _).target, (Is _).ifTrue, (Is _).ifFalse, Ws, It.ifFalse,
    (Its _).ifFalse, Wts, index_map .bool false mt.marks, setIndex_ref mt.marks, error_run _ hn,
    g_op_jump hn, g_op_branch hn, g_op_ret hn, g_op_ret_void hn, g_op_trap hn, or_one]
  intro _ _
  have cont : ∀ {M' W' h'}, WalkAt h h' h.length h1.length M' W' → More M W M' W' →
      (∀ s ∈ rawSuccs p r, Marked M' s) → ∃ (c' : Nat) (M : List Bool) (W : List Int),
        [("cursor", .int ((c : Int) + 1)), ("worklist", .ref h1.length), ("reachable", .ref h.length),
          ("instructions", .ref il)] = [("cursor", Val.int c'), ("worklist", .ref h1.length),
          ("reachable", .ref h.length), ("instructions", .ref il)] ∧
        WalkAt h h' h.length h1.length M W ∧ Walk rs M W c' := fun H' m d =>
    ⟨c + 1, _, _, rfl, H', K.turn h3 m (by rw [hp]; exact ⟨hr.1, r, hr1, d⟩)⟩
  have one : ∀ {t : Int}, 0 ≤ t ∧ t < M.length → ¬(!M.getD t.toNat false) = true → Marked M t :=
    fun ht h => marked_getD ht (by simpa using h)
  refine ⟨fun h4 ht => ⟨fun _ _ => ?_, fun h5 => ?_⟩, fun h4 => ⟨fun h5 ht => ⟨fun _ _ hf => ⟨fun _ _ => ?_, fun h6 => ?_⟩,
    fun h6 hf => ⟨fun _ _ => ?_, fun h7 => ?_⟩⟩, fun h5 => ?_⟩⟩
  · exact cont (H.mark _) (More.mark ht).1 (by simpa [rawSuccs, h4] using (More.mark (W := W) ht).2)
  · exact cont H (.refl _ _) (by simpa [rawSuccs, h4] using one ht h5)
  · have m1 := More.mark (W := W) ht
    have m2 := More.mark (W := W ++ [r.ifTrue]) hf
    exact cont (mt.mark _) (m1.1.trans m2.1) (by simpa [rawSuccs, h5] using ⟨m2.1.marks _ m1.2, m2.2⟩)
  · have m1 := More.mark (W := W) ht
    exact cont mt m1.1 (by simpa [rawSuccs, h5] using ⟨m1.2, marked_getD hf (by simpa using h6)⟩)
  · have m1 := More.mark (W := W) hf
    exact cont (H.mark _) m1.1 (by simpa [rawSuccs, h5] using ⟨m1.1.marks _ (one ht h6), m1.2⟩)
  · exact cont H (.refl _ _) (by simpa [rawSuccs, h5] using ⟨one ht h6, one hf h7⟩)
  have none : (r.op = 13 ∨ r.op = 14) ∨ r.op = 15 → ∀ s ∈ rawSuccs p r, Marked M s := fun h => by
    unfold rawSuccs; rw [if_neg h4, if_neg h5, if_pos h]; simp
  refine ⟨fun h6 => cont H (.refl _ _) (none (.inl (.inl h6))), fun h6 =>
    ⟨fun h7 => cont H (.refl _ _) (none (.inl (.inr h7))), fun h7 =>
    ⟨fun h8 => cont H (.refl _ _) (none (.inr h8)), fun h8 _ =>
    ⟨fun _ => verdict_error H.grows _ _, fun _ _ ht => ⟨fun _ _ _ _ => ?_, fun h9 => ?_⟩⟩⟩⟩⟩
  · exact cont (H.mark _) (More.mark ht).1 (by simpa [rawSuccs, h4, h5, h6, h7, h8] using (More.mark (W := W) ht).2)
  · exact cont H (.refl _ _) (by simpa [rawSuccs, h4, h5, h6, h7, h8] using one ht h9)

end CapstanVerification.Source
