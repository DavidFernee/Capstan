import CapstanVerification.Source.AlwaysFlow

/-!
The check of one function's instructions always returns.
-/

namespace CapstanVerification.Source

open Evaluator Compiler.Ccam

theorem single_tot {ts : List Int} {tl il : Nat} {as : List Nat} {rs : List RawInstr} {rt : Int} {h : Heap}
    (ht0 : listOf h[tl]? = .ok (ts.map .int)) (hc0 : RawCode h il as rs) (n : Nat) (hn : 1048600 < n) :
    ∃ x, callN program n "ccam_validate_single_frame" [.ref tl, .ref il, .int rt] h = .ok x := by
  refine returns_of fun Q hQ => ?_
  refine tot_call (g := ccam_validate_single_frame) rfl rfl 1048600 (fun n hN => ?_) n hn
  have hn : 0 < n := by omega
  simp only [ccam_validate_single_frame]
  run_tot [ht0, hc0.list, List.length_map, g_max_registers hn, g_max_instructions hn, error_run _ hn]
  refine ⟨fun _ => hQ _, fun h1 => ⟨fun _ => hQ _, fun h2 => ?_⟩⟩
  rw [tot_seq]
  refine (returns_tot (registers_tot ht0 (by omega) n (by omega)) (registers_ok ht0 n)).mono ?_
  rintro ⟨_, h1⟩ ⟨rc, b, l, e, rfl, G, e1, hT⟩
  simp only at G e1
  have ht := G.list ht0
  have hc := hc0.grow G
  run_tot [e1, ht, hc.list, List.length_map, g_return_int hn, g_return_bool hn, g_return_void hn, error_run _ hn,
    and_one, or_one, not_one]
  refine ⟨fun _ => hQ _, fun h3 => ⟨fun _ => hQ _, fun h4 => ⟨fun _ => hQ _, fun h5 => ?_⟩⟩⟩
  let env (i t : Int) : Env := [("i", .int i), ("total_output_literal_bytes", .int t), ("register_check", .ref rc),
    ("register_types", .ref tl), ("instructions", .ref il), ("return_type", .int rt)]
  refine tot_loop (fun k e h' => h' = h1 ∧ ∃ (i : Nat) (t : Int), e = env i t ∧ i ≤ as.length ∧ (0 ≤ t ∧ t ≤ 1048576) ∧
    (∀ k r, k < i → rs[k]? = some r → (r.op = 11 → 0 ≤ r.target ∧ r.target < as.length) ∧
      (r.op = 12 → (0 ≤ r.ifTrue ∧ r.ifTrue < as.length) ∧ 0 ≤ r.ifFalse ∧ r.ifFalse < as.length)) ∧ k = as.length - i) ?_ _ as.length _ _ (by omega)
    ⟨rfl, 0, 0, rfl, by omega, by omega, by omega, rfl⟩
  rintro _ _ h1 ⟨rfl, i, t, rfl, hi', ht', hi, rfl⟩
  run_tot [env, hc.list, List.length_map]
  refine ⟨fun h6 => ?_, fun h6 => ?_⟩
  · have good : Inside as.length rs := fun r hr => by
      obtain ⟨k, hk⟩ := List.mem_iff_getElem?.1 hr
      have := (List.getElem?_eq_some_iff.1 hk).1
      have := hc.length
      exact hi k r (by omega) hk
    clear hi h6 e1
    refine tot_loop (fun k e h' => Grows h h' ∧ ∃ i : Nat, listOf h'[h1.length]? = .ok ((List.replicate i false).map .bool) ∧
      e = [("i", .int i), ("reachable", .ref h1.length), ("total_output_literal_bytes", .int t), ("register_check", .ref rc),
        ("register_types", .ref tl), ("instructions", .ref il), ("return_type", .int rt)] ∧ i ≤ as.length ∧ k = as.length - i)
      ?_ _ as.length _ _ (by omega) ⟨G.put _, 0, by rw [holds_new]; rfl, rfl, by omega, rfl⟩
    rintro _ _ h2 ⟨G2, i, hm, rfl, hi, rfl⟩
    run_tot [(hc0.grow G2).list, List.length_map, hm]
    refine ⟨fun h7 => ?_, fun _ => ⟨by in64, _, by omega, G2.set G.size _, i + 1, ?_, rfl, by omega, rfl⟩⟩
    rotate_left
    · rw [holds_set (listOf_ok hm)]; simp [listOf, List.replicate_succ']
    obtain rfl : i = as.length := by omega
    have hm1 : listOf (h2 ++ [Obj.list []])[h1.length]? = .ok ((List.replicate as.length false).map .bool) := by
      rw [holds_append (listOf_ok hm)]; rfl
    have hw0 : h1.length ≠ h2.length := by have := lt_of_holds (listOf_ok hm); omega
    have hw1 : ∀ o, listOf ((h2 ++ [Obj.list []]).set h1.length o)[h2.length]? = .ok [] := fun o => by
      rw [get_set_ne hw0, holds_new]; rfl
    run_tot [setIndex_ref hm1, hw1]
    refine ⟨fun _ => ?_, by simp; omega⟩
    refine tot_loop (fun k e h' => ∃ (c : Nat) (M : List Bool) (W : List Int), e = [("worklist_index", .int c),
      ("worklist", .ref h2.length), ("reachable", .ref h1.length), ("total_output_literal_bytes", .int t),
      ("register_check", .ref rc), ("register_types", .ref tl), ("instructions", .ref il), ("return_type", .int rt)] ∧
      WalkAt h h' h1.length h2.length M W ∧ Room as.length M W ∧ k = as.length - c) ?_ _ as.length _ _ (by omega)
      ⟨0, _, [0], rfl, ?_, Room.start (by omega), rfl⟩
    rotate_left
    · refine ⟨((G2.put _).set G.size _).set G2.size _, ?_, ?_, G.size, G2.size, hw0⟩
      · rw [get_set_ne (Ne.symm hw0), holds_set (listOf_ok hm1)]; simp [listOf, List.map_set]
      · rw [holds_set (listOf_ok (hw1 _))]; rfl
    rintro _ _ h3 ⟨c, M, W, rfl, H, K, rfl⟩
    have hc := hc0.grow H.grows
    run_tot [H.work, List.length_map]
    refine ⟨fun _ => ?_, fun h3 => ?_⟩
    · run_tot [okay_run hn]
      exact hQ _
    have h3 : c < W.length := by omega
    have hr : 0 ≤ W.getD c 0 ∧ W.getD c 0 < as.length := K.inside c _ (by simp [h3])
    have hcN : c < as.length := by have := K.room; omega
    generalize hp : W.getD c 0 = p at *
    obtain ⟨r, hr1, I⟩ := hc0.at hr
    have hi2 := good r (List.mem_of_getElem? hr1)
    have I2 := I.grow H.grows
    have Is := fun o => I.grow (H.grows.set G.size o)
    have Ws : ∀ o, listOf (List.set _ h1.length o)[h2.length]? = .ok (W.map .int) := fun o => by
      rw [get_set_ne hw0]; exact H.work
    have mt := H.mark r.ifTrue
    have It := I.grow mt.grows
    have Its := fun o => I.grow (mt.grows.set G.size o)
    have Wts := fun o => (by rw [get_set_ne hw0]; exact mt.work :
      listOf (List.set _ h1.length o)[h2.length]? = .ok ((W ++ [r.ifTrue]).map .int))
    have hML := K.length
    have hcW : 0 ≤ (c : Int) ∧ (c : Int) < W.length := by omega
    have cont : ∀ {M' W' h'}, WalkAt h h' h1.length h2.length M' W' → Room as.length M' W' →
        ∃ k', k' < as.length - c ∧ ∃ (c' : Nat) (M : List Bool) (W : List Int), [("worklist_index", .int ((c : Int) + 1)),
          ("worklist", .ref h2.length), ("reachable", .ref h1.length), ("total_output_literal_bytes", .int t),
          ("register_check", .ref rc), ("register_types", .ref tl), ("instructions", .ref il), ("return_type", .int rt)] =
          [("worklist_index", Val.int c'), ("worklist", .ref h2.length), ("reachable", .ref h1.length),
          ("total_output_literal_bytes", .int t), ("register_check", .ref rc), ("register_types", .ref tl),
          ("instructions", .ref il), ("return_type", .int rt)] ∧
          WalkAt h h' h1.length h2.length M W ∧ Room as.length M W ∧ k' = as.length - c' := fun H' m =>
      ⟨_, by omega, c + 1, _, _, rfl, H', m, rfl⟩
    run_tot [index_map .int 0 H.work, Int.toNat_ofNat, hp, index_map .ref 0 hc.list, hr, hcW, and_self, List.length_map,
      I2.op, I2.target, I2.ifTrue, I2.ifFalse, hc.list, index_map .bool false H.marks, setIndex_ref H.marks,
      (Is _).target, (Is _).ifTrue, (Is _).ifFalse, Ws, It.ifFalse,
      (Its _).ifFalse, Wts, index_map .bool false mt.marks, setIndex_ref mt.marks, error_run _ hn,
      g_op_jump hn, g_op_branch hn, g_op_ret hn, g_op_ret_void hn, g_op_trap hn, and_one, not_one]
    clear It Its Is Ws Wts I I2 hp good hc
    repeat' first | apply And.intro | intro _
    all_goals first
      | exact hQ _
      | exact cont H K
      | exact cont (H.mark _) (K.mark ‹_› ‹_›)
      | exact cont (mt.mark _) ((K.mark ‹_› ‹_›).mark ‹_› ‹_›)
      | (try simp only [List.length_set]); in64
  · have hi1 : 0 ≤ (i : Int) ∧ (i : Int) < as.length := by omega
    obtain ⟨r, hr, I⟩ := hc.at (i := i) hi1
    rw [Int.toNat_ofNat] at hr I
    obtain ⟨b, hb1, hb2⟩ := I.bytes
    have hl := hc.length
    have next : ((r.op = 11 → 0 ≤ r.target ∧ r.target < as.length) ∧
        (r.op = 12 → (0 ≤ r.ifTrue ∧ r.ifTrue < as.length) ∧ 0 ≤ r.ifFalse ∧ r.ifFalse < as.length)) →
        ∀ t : Int, 0 ≤ t ∧ t ≤ 1048576 → ∃ k', k' < as.length - i ∧ ∃ (i' : Nat) (t' : Int), env (i + 1) t = env i' t' ∧
        i' ≤ as.length ∧ (0 ≤ t' ∧ t' ≤ 1048576) ∧ (∀ k r, k < i' → rs[k]? = some r →
          (r.op = 11 → 0 ≤ r.target ∧ r.target < as.length) ∧
          (r.op = 12 → (0 ≤ r.ifTrue ∧ r.ifTrue < as.length) ∧ 0 ≤ r.ifFalse ∧ r.ifFalse < as.length)) ∧ k' = as.length - i' :=
      fun H t ht => ⟨_, by omega, i + 1, t, rfl, by omega, ht, fun k r' hk hr' => by
        by_cases hk : k < i
        · exact hi k r' hk hr'
        · obtain rfl : k = i := by omega
          rw [hr] at hr'; exact Option.some.inj hr' ▸ H, rfl⟩
    have in1 : intMin ≤ (i : Int) + 1 ∧ (i : Int) + 1 ≤ intMax := by in64
    have in2 : intMin ≤ 1048576 - t ∧ 1048576 - t ≤ intMax := by in64
    run_tot [index_map .ref 0 hc.list, Int.toNat_ofNat, ht, List.length_map, I.op, I.dst, I.lhs, I.rhs, I.src, I.target, I.ifTrue, I.ifFalse,
      I.reason, hb1, hb2, has_type_run ht _ _ hn, target_run hc.list _ hn, index_map .int 0 ht, error_run _ hn,
      g_type_int hn, g_type_bool hn, g_return_int hn, g_return_bool hn, g_return_void hn, g_max_output_bytes hn,
      g_op_emit_bytes hn, g_op_const_i hn, g_op_const_b hn, g_op_move hn, g_op_add_i hn, g_op_sub_i hn, g_op_mul_i hn,
      g_op_div_i hn, g_op_rem_i hn, g_op_eq_i hn, g_op_lt_i hn, g_op_not_b hn, g_op_jump hn, g_op_branch hn, g_op_ret hn,
      g_op_ret_void hn, g_op_trap hn, and_one, or_one, not_one, hi1, in1, in2]
    refine ⟨fun o => ⟨fun _ => hQ _, fun h7 => ⟨by in64, ?_⟩⟩, fun o1 => ?_⟩
    · refine tot_loop (fun k e h' => h' = h1 ∧ ∃ (j : Nat), e = [("b", .int j), ("instruction", .ref (as.getD i 0))] ++
        env i (t + r.bytes.length) ∧ j ≤ r.bytes.length ∧ k = r.bytes.length - j) ?_ _ r.bytes.length _ _ (by omega)
        ⟨rfl, 0, rfl, by omega, rfl⟩
      rintro _ _ h1 ⟨rfl, j, rfl, hj, rfl⟩
      run_tot [env, List.cons_append, List.nil_append, hb1, hb2, List.length_map, index_map .int 0 hb2, error_run _ hn, in1]
      repeat' first | apply And.intro | intro _
      all_goals first
        | exact hQ _
        | exact next (by omega) _ (by omega)
        | exact ⟨_, by omega, j + 1, rfl, by omega, rfl⟩
        | in64
    · clear hi hr I hb1 hb2 e1 ht hc hT h6 in1 in2
      repeat' first
        | exact hQ _
        | apply And.intro
        | intro _
        | rw [tot_seq]
          refine (returns_tot (reason_tot _ _ _ (by omega)) (reason_ok _ _ _)).mono ?_
          rintro ⟨_, _⟩ ⟨rfl, b, rfl, hb⟩
          run_tot [error_run _ hn]
      all_goals first
        | exact next (by omega) _ (by omega)
        | in64

end CapstanVerification.Source
