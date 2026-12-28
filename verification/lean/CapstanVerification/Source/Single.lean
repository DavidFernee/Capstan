import CapstanVerification.Source.Flow

/-!
What `ccam_validate_single_frame` has checked when it accepts: each instruction's operands. Its walk over
the control flow is not used here, because `ccam_validate_function_control_flow` repeats it for the
real instructions.
-/

namespace CapstanVerification.Source

open Evaluator Compiler.Ccam

/-- What the validator asks of one instruction, in a function with registers of types `ts`, the
return type `rt` and `len` instructions. -/
def InstrGood (ts : List Int) (rt : Int) (len : Nat) (r : RawInstr) : Prop :=
  r.op = 18 ∨ (r.op = 1 ∧ HasTy ts r.dst 1) ∨ (r.op = 2 ∧ HasTy ts r.dst 2) ∨
  (r.op = 16 ∧ ∃ t, HasTy ts r.src t ∧ HasTy ts r.dst t) ∨
  ((r.op = 3 ∨ r.op = 4 ∨ r.op = 5 ∨ r.op = 6 ∨ r.op = 7) ∧ HasTy ts r.dst 1 ∧ HasTy ts r.lhs 1 ∧ HasTy ts r.rhs 1) ∨
  ((r.op = 8 ∨ r.op = 9) ∧ HasTy ts r.dst 2 ∧ HasTy ts r.lhs 1 ∧ HasTy ts r.rhs 1) ∨
  (r.op = 10 ∧ HasTy ts r.dst 2 ∧ HasTy ts r.lhs 2) ∨
  (r.op = 11 ∧ 0 ≤ r.target ∧ r.target < len) ∨
  (r.op = 12 ∧ HasTy ts r.lhs 2 ∧ (0 ≤ r.ifTrue ∧ r.ifTrue < len) ∧ 0 ≤ r.ifFalse ∧ r.ifFalse < len) ∨
  (r.op = 13 ∧ ∃ t, HasTy ts r.lhs t ∧ (rt = 1 → t = 1) ∧ (rt = 2 → t = 2) ∧ rt ≠ 3) ∨
  (r.op = 14 ∧ rt = 3) ∨ (r.op = 15 ∧ reasonOk r.reason = true)

structure SingleOk (ts : List Int) (rt : Int) (rs : List RawInstr) : Prop where
  sizes : ts.length ≤ 4096 ∧ rs.length ≤ 65536
  types : ∀ t ∈ ts, t = 1 ∨ t = 2
  ret : rt = 1 ∨ rt = 2 ∨ rt = 3
  instrs : ∀ r ∈ rs, InstrGood ts rt rs.length r

attribute [local irreducible] Ok in
theorem single_ok {ts : List Int} {tl il : Nat} {as : List Nat} {rs : List RawInstr} {rt : Int} {h : Heap}
    (ht0 : listOf h[tl]? = .ok (ts.map .int)) (hc0 : RawCode h il as rs) (n : Nat) :
    Ok (callN program n "ccam_validate_single_frame" [.ref tl, .ref il, .int rt] h)
      (Verdict h (SingleOk ts rt rs)) := by
  refine ok_call (g := ccam_validate_single_frame) rfl rfl (fun n => ?_) n
  simp only [ccam_validate_single_frame]
  rcases Nat.eq_zero_or_pos n with rfl | hn
  · simp only [execs_cons, exec_ite, evalE, globVal, ok_andThen, ht0, lenOf_ref, List.length_map]
    run_ok [ht0, callN_zero]
  run_ok [ht0, hc0.list, List.length_map, g_max_registers hn, g_max_instructions hn, error_run _ hn]
  refine ⟨fun _ => verdict_error (.refl h) _ _, fun h1 => ⟨fun _ => verdict_error (.refl h) _ _, fun h2 => ?_⟩⟩
  have sizes : ts.length ≤ 4096 ∧ rs.length ≤ 65536 := by have := hc0.length; omega
  rw [ok_seq]
  refine (registers_ok ht0 n).mono ?_
  rintro ⟨_, h1⟩ ⟨rc, b, l, e, rfl, G, e1, hT⟩
  simp only at G e1
  have ht := G.list ht0
  have hc := hc0.grow G
  run_ok [e1, ht, hc.list, List.length_map, g_return_int hn, g_return_bool hn, g_return_void hn, error_run _ hn,
    and_one, or_one, not_one]
  refine ⟨fun _ => verdict_error G _ _, fun h3 => ⟨fun _ => verdict_error G _ _, fun h4 =>
    ⟨fun _ => verdict_error G _ _, fun h5 => ?_⟩⟩⟩
  replace hT := hT (by simpa using h3)
  have hrt : rt = 1 ∨ rt = 2 ∨ rt = 3 := by omega
  let env (i t : Int) : Env := [("i", .int i), ("total_output_literal_bytes", .int t), ("register_check", .ref rc),
    ("register_types", .ref tl), ("instructions", .ref il), ("return_type", .int rt)]
  refine ok_loop (fun e h' => h' = h1 ∧ ∃ (i : Nat) (t : Int), e = env i t ∧
    ∀ k r, k < i → rs[k]? = some r → InstrGood ts rt rs.length r) ?_ _ _ _ ⟨rfl, 0, 0, rfl, by omega⟩
  rintro _ h1 ⟨rfl, i, t, rfl, hi⟩
  run_ok [env, Val.bool.injEq, decide_eq_false_iff_not, hc.list, List.length_map]
  refine ⟨fun h6 => ?_, fun h6 => ?_⟩
  · have good : SingleOk ts rt rs := ⟨sizes, hT, hrt, fun r hr => by
      obtain ⟨k, hk⟩ := List.mem_iff_getElem?.1 hr
      have := (List.getElem?_eq_some_iff.1 hk).1
      have := hc.length
      exact hi k r (by omega) hk⟩
    have hn0 : ¬(rs.length = 0) := by have := hc.length; omega
    clear hi h6 e1
    refine ok_loop (fun e h' => Grows h h' ∧ (∃ M : List Bool, listOf h'[h1.length]? = .ok (M.map .bool)) ∧ ∃ i : Nat,
      e = [("i", .int i), ("reachable", .ref h1.length), ("total_output_literal_bytes", .int t), ("register_check", .ref rc),
        ("register_types", .ref tl), ("instructions", .ref il), ("return_type", .int rt)]) ?_ _ _ _
      ⟨G.put _, ⟨[], by rw [holds_new]; rfl⟩, 0, rfl⟩
    rintro _ h2 ⟨G2, ⟨M, hm⟩, i, rfl⟩
    run_ok [Val.bool.injEq, decide_eq_false_iff_not, (hc0.grow G2).list, List.length_map, hm]
    refine ⟨fun _ => ?_, fun _ _ => ⟨G2.set G.size _, ⟨M ++ [false], ?_⟩, i + 1, rfl⟩⟩
    rotate_left
    · rw [holds_set (listOf_ok hm)]; simp [listOf]
    have hm1 : listOf (h2 ++ [Obj.list []])[h1.length]? = .ok (M.map .bool) := by
      rw [holds_append (listOf_ok hm)]; rfl
    have hw0 : h1.length ≠ h2.length := by have := lt_of_holds (listOf_ok hm); omega
    have hw1 : ∀ o, listOf ((h2 ++ [Obj.list []]).set h1.length o)[h2.length]? = .ok [] := fun o => by
      rw [get_set_ne hw0, holds_new]; rfl
    run_ok [setIndex_ref hm1, hw1]
    intro _
    refine ok_loop (fun e h' => ∃ (c : Nat) (M : List Bool) (W : List Int), e = [("worklist_index", .int c),
      ("worklist", .ref h2.length), ("reachable", .ref h1.length), ("total_output_literal_bytes", .int t),
      ("register_check", .ref rc), ("register_types", .ref tl), ("instructions", .ref il), ("return_type", .int rt)] ∧
      WalkAt h h' h1.length h2.length M W) ?_ _ _ _ ⟨0, M.set 0 true, [0], rfl, ?_⟩
    rotate_left
    · refine ⟨((G2.put _).set G.size _).set G2.size _, ?_, ?_, G.size, G2.size, hw0⟩
      · rw [get_set_ne (Ne.symm hw0), holds_set (listOf_ok hm1)]; simp [listOf, List.map_set]
      · rw [holds_set (listOf_ok (hw1 _))]; rfl
    rintro _ h3 ⟨c, M, W, rfl, H⟩
    have hc := hc0.grow H.grows
    run_ok [Val.bool.injEq, decide_eq_false_iff_not, H.work, List.length_map]
    refine ⟨fun _ => ?_, fun _ => ?_⟩
    · run_ok [okay_run hn]
      exact verdict_ok H.grows good
    generalize hp : W.getD c 0 = p at *
    by_cases hr : ¬(0 ≤ p ∧ p < as.length)
    · run_ok [index_map .int 0 H.work, Int.toNat_ofNat, hp, index_map .ref 0 hc.list, hr]
    have hr := Decidable.not_not.1 hr
    obtain ⟨r, -, I⟩ := hc0.at hr
    have I2 := I.grow H.grows
    have Is := fun o => I.grow (H.grows.set G.size o)
    have Ws : ∀ o, listOf (h3.set h1.length o)[h2.length]? = .ok (W.map .int) := fun o => by
      rw [get_set_ne hw0]; exact H.work
    have mt := H.mark r.ifTrue
    have It := I.grow mt.grows
    have Its := fun o => I.grow (mt.grows.set G.size o)
    have Wts := fun o => (by rw [get_set_ne hw0]; exact mt.work :
      listOf (List.set _ h1.length o)[h2.length]? = .ok ((W ++ [r.ifTrue]).map .int))
    run_ok [index_map .int 0 H.work, Int.toNat_ofNat, hp, index_map .ref 0 hc.list, hr, and_self, List.length_map,
      I2.op, I2.target, I2.ifTrue, I2.ifFalse, hc.list, index_map .bool false H.marks, setIndex_ref H.marks,
      (Is _).target, (Is _).ifTrue, (Is _).ifFalse, Ws, It.ifFalse,
      (Its _).ifFalse, Wts, index_map .bool false mt.marks, setIndex_ref mt.marks, error_run _ hn,
      g_op_jump hn, g_op_branch hn, g_op_ret hn, g_op_ret_void hn, g_op_trap hn, and_one, not_one]
    repeat' first | apply And.intro | intro _
    all_goals first
      | exact verdict_error H.grows _ _
      | exact ⟨c + 1, _, _, rfl, H⟩
      | exact ⟨c + 1, _, _, rfl, mt⟩
      | exact ⟨c + 1, _, _, rfl, H.mark _⟩
      | exact ⟨c + 1, _, _, rfl, mt.mark _⟩
  · obtain ⟨r, hr, I⟩ := hc.at (i := i) (by omega)
    rw [Int.toNat_ofNat] at hr I
    obtain ⟨b, hb1, hb2⟩ := I.bytes
    have next : InstrGood ts rt rs.length r → ∀ k r, k < i + 1 → rs[k]? = some r → InstrGood ts rt rs.length r :=
      fun H k r' hk hr' => by
        by_cases hk : k < i
        · exact hi k r' hk hr'
        · obtain rfl : k = i := by omega
          rw [hr] at hr'; exact Option.some.inj hr' ▸ H
    run_ok [index_map .ref 0 hc.list, Int.toNat_ofNat, ht, List.length_map, I.op, I.dst, I.lhs, I.rhs, I.src, I.target, I.ifTrue, I.ifFalse,
      I.reason, hb1, hb2, has_type_run ht _ _ hn, target_run hc.list _ hn, index_map .int 0 ht, error_run _ hn,
      g_type_int hn, g_type_bool hn, g_return_int hn, g_return_bool hn, g_return_void hn, g_max_output_bytes hn,
      g_op_emit_bytes hn, g_op_const_i hn, g_op_const_b hn, g_op_move hn, g_op_add_i hn, g_op_sub_i hn, g_op_mul_i hn,
      g_op_div_i hn, g_op_rem_i hn, g_op_eq_i hn, g_op_lt_i hn, g_op_not_b hn, g_op_jump hn, g_op_branch hn, g_op_ret hn,
      g_op_ret_void hn, g_op_trap hn, and_one, or_one, not_one]
    intro _
    have cont : InstrGood ts rt rs.length r → ∀ t : Int, ∃ (i' : Nat) (t' : Int), env (i + 1) t = env i' t' ∧
        ∀ k r, k < i' → rs[k]? = some r → InstrGood ts rt rs.length r := fun H t => ⟨i + 1, t, rfl, next H⟩
    have bad : ∀ s, Verdict h (SingleOk ts rt rs) (.ref h1.length, h1 ++ [verdictObj false s]) := verdict_error G _
    have hl := hc.length
    refine ⟨fun o _ => ⟨fun _ => bad _, fun _ _ => ?_⟩, fun o1 => ?_⟩
    · refine ok_loop (fun e h' => h' = h1 ∧ ∃ (j : Int), e = [("b", .int j), ("instruction", .ref (as.getD i 0))] ++
        env i (t + r.bytes.length)) ?_ _ _ _ ⟨rfl, _, rfl⟩
      rintro _ h1 ⟨rfl, j, rfl⟩
      run_ok [env, List.cons_append, List.nil_append, Val.bool.injEq, decide_eq_false_iff_not, hb1, hb2, List.length_map,
        index_map .int 0 hb2, error_run _ hn]
      repeat' first | apply And.intro | intro _
      all_goals first
        | exact bad _
        | exact cont (.inl o) _
        | exact ⟨j + 1, rfl⟩
    · have two : ∀ {i : Int}, ¬i < 0 → ¬(ts.length : Int) ≤ i → HasTy ts i (ts.getD i.toNat 0) :=
        fun h1 h2 => hasTy_getD (by omega)
      clear next hi hr I hb1 hb2 e1 ht hc hT h6 hrt
      -- a 64-bit bound must not be unfolded when a hypothesis is looked for
      generalize (intMin ≤ (i : Int) + 1 ∧ (i : Int) + 1 ≤ intMax) = inRange
      repeat' first
        | apply And.intro
        | intro _
        | rw [ok_seq]
          refine (reason_ok _ _ _).mono ?_
          rintro ⟨_, _⟩ ⟨rfl, b, rfl, hb⟩
          run_ok [error_run _ hn]
          generalize (intMin ≤ (i : Int) + 1 ∧ (i : Int) + 1 ≤ intMax) = inRange
      all_goals first
        | exact bad _
        | refine cont ?_ _
      all_goals simp only [Decidable.not_not] at *
      all_goals rw [← hl]; clear hl cont bad
      all_goals first
        | simp [InstrGood, *]; done
        | exact .inr (.inr (.inr (.inl ⟨‹r.op = 16›, _, two ‹¬r.src < 0› ‹¬(ts.length : Int) ≤ r.src›,
            ‹ts.getD r.src.toNat 0 = _› ▸ two ‹¬r.dst < 0› ‹¬(ts.length : Int) ≤ r.dst›⟩)))
        | refine .inr (.inr (.inr (.inr (.inr (.inr (.inr (.inr (.inr (.inl ⟨‹r.op = 13›, _,
            two ‹¬r.lhs < 0› ‹¬(ts.length : Int) ≤ r.lhs›, ?_⟩)))))))))
          clear two
          refine ⟨fun _ => ?_, fun _ => ?_, fun _ => ?_⟩ <;> simp_all; done
        | refine .inr (.inr (.inr (.inr (.inr (.inr (.inr (.inr (.inl ⟨‹r.op = 12›, ‹HasTy ts r.lhs 2›, ?_⟩))))))))
          have both := ‹¬(¬(0 ≤ r.ifTrue ∧ r.ifTrue < (as.length : Int)) ∨ _)›
          simpa only [not_or, Decidable.not_not] using both
        | exact .inr (.inr (.inr (.inr (.inr (.inr (.inr (.inr (.inr (.inr (.inr ⟨‹r.op = 15›,
            hb (by simpa using ‹¬(!b) = true›)⟩))))))))))

end CapstanVerification.Source
