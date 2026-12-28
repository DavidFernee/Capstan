import CapstanVerification.Source.AlwaysFlow
import CapstanVerification.Source.Sites

/-!
The check of a function's call sites always returns.
-/

namespace CapstanVerification.Source

open Evaluator Compiler.Ccam

theorem sites_tot {fl : Nat} {fas : List Nat} {fs : List RawFunc} {h : Heap} (P : ProgIs h fl fas fs)
    {i : Nat} {f : RawFunc} (hf : fs[i]? = some f) (hs1 : f.code.length ≤ 65536) (hs2 : f.sites.length ≤ 65536)
    (hs3 : ∀ s ∈ f.sites, s.args.length ≤ 262144) (hs4 : ∀ g ∈ fs, g.params ≤ g.types.length)
    (n : Nat) (hn : 262150 < n) :
    ∃ x, callN program n "ccam_validate_call_sites" [.ref fl, .int i] h = .ok x := by
  refine returns_of fun Q hQ => ?_
  refine tot_call (g := ccam_validate_call_sites) rfl rfl 262150 (fun n hN => ?_) n hn
  have hn : 0 < n := by omega
  simp only [ccam_validate_call_sites]
  have hi := (List.getElem?_eq_some_iff.1 hf).1
  have hi1 : 0 ≤ (i : Int) ∧ (i : Int) < fas.length := by have := P.length; omega
  obtain ⟨f', q, hf', F0⟩ := P.at hi1
  rw [Int.toNat_ofNat] at hf' F0
  obtain rfl : f' = f := by rw [hf] at hf'; exact (Option.some.inj hf').symm
  rw [← F0.code.length] at hs1; rw [← F0.count] at hs2
  run_tot [index_map .ref 0 P.list, Int.toNat_ofNat, hi1, and_self]
  refine tot_loop (fun k e h' => Grows h h' ∧ ∃ j : Nat, j ≤ q.as.length ∧
    e = [("i", .int j), ("seen", .ref h.length), ("fn", .ref (fas.getD i 0)), ("functions", .ref fl),
      ("function_index", .int i)] ∧ listOf h'[h.length]? = .ok ((List.replicate j false).map .bool) ∧ k = q.as.length - j)
    ?_ _ q.as.length _ _ (by omega) ⟨grows_append _ _, 0, by omega, rfl, by rw [holds_new]; rfl, rfl⟩
  rintro k _ h1 ⟨G, j, hj, rfl, hm, rfl⟩
  run_tot [(F0.grow G).il, (F0.grow G).code.list, List.length_map, hm]
  refine ⟨fun h2 => ?_, fun h2 => ⟨by in64, _, by omega, G.set (Nat.le_refl _) _, j + 1, by omega, rfl, ?_, rfl⟩⟩
  rotate_left
  · rw [holds_set (listOf_ok hm)]; simp [listOf, List.replicate_succ']
  obtain rfl : j = q.as.length := by omega
  refine tot_loop (fun k' e h' => Grows h h' ∧ ∃ (k : Nat) (M : List Bool), k ≤ q.ss.length ∧
    e = [("i", .int k), ("seen", .ref h.length), ("fn", .ref (fas.getD i 0)), ("functions", .ref fl),
      ("function_index", .int i)] ∧ listOf h'[h.length]? = .ok (M.map .bool) ∧ M.length = q.as.length ∧ k' = q.ss.length - k)
    ?_ _ q.ss.length _ _ (by omega) ⟨G, 0, _, by omega, rfl, hm, by simp, rfl⟩
  clear hm h2 hj G h1
  rintro _ _ h1 ⟨G, k, M, hk, rfl, hm, hML, rfl⟩
  have F1 := F0.grow G
  run_tot [F1.sl, F1.sites, List.length_map]
  refine ⟨fun h2 => ?_, fun h2 => ?_⟩
  · refine tot_loop (fun k' e h' => h' = h1 ∧ ∃ j : Nat, e = [("i", .int j), ("seen", .ref h.length), ("fn", .ref (fas.getD i 0)),
      ("functions", .ref fl), ("function_index", .int i)] ∧ j ≤ q.as.length ∧ k' = q.as.length - j) ?_ _ q.as.length _ _ (by omega)
      ⟨rfl, 0, rfl, by omega, rfl⟩
    rintro _ _ h1 ⟨rfl, j, rfl, hj, rfl⟩
    run_tot [F1.il, F1.code.list, List.length_map]
    refine ⟨fun h2 => ?_, fun h2 => ?_⟩
    · run_tot [okay_run hn]
      exact hQ _
    · have hj1 : 0 ≤ (j : Int) ∧ (j : Int) < q.as.length := by omega
      obtain ⟨r, hr, I⟩ := F1.code.at (i := j) hj1
      rw [Int.toNat_ofNat] at hr I
      have hj2 : 0 ≤ (j : Int) ∧ (j : Int) < M.length := by omega
      run_tot [F1.il, index_map .ref 0 F1.code.list, index_map .bool false hm, Int.toNat_ofNat, I.op, g_op_call hn,
        error_run _ hn, hj1, hj2, and_self]
      have next : (intMin ≤ (j : Int) + 1 ∧ (j : Int) + 1 ≤ intMax) ∧ ∃ k', k' < q.as.length - j ∧ ∃ j_1 : Nat,
          [("i", Val.int ((j : Int) + 1)), ("seen", .ref h.length), ("fn", .ref (fas.getD i 0)),
            ("functions", .ref fl), ("function_index", .int i)] = [("i", Val.int j_1), ("seen", .ref h.length),
            ("fn", .ref (fas.getD i 0)), ("functions", .ref fl), ("function_index", .int i)] ∧
          j_1 ≤ q.as.length ∧ k' = q.as.length - j_1 := ⟨by in64, _, by omega, j + 1, rfl, by omega, rfl⟩
      repeat' first | exact next | exact hQ _ | apply And.intro | intro _
      all_goals exact absurd ‹r.op = 17› ‹_›
  · obtain ⟨s, hs, S0⟩ := F0.siteAt (i := k) (by omega)
    have S := S0.grow G
    have hk1 : 0 ≤ (k : Int) ∧ (k : Int) < q.ss.length := by omega
    by_cases hp : ¬(0 ≤ s.pc ∧ s.pc < q.as.length)
    · run_tot [index_map .ref 0 F1.sites, Int.toNat_ofNat, F1.il, F1.code.list, List.length_map, S.pc, error_run _ hn, or_one, hk1, and_self]
      exact ⟨fun _ => hQ _, fun h => absurd h (by omega)⟩
    have hp := Decidable.not_not.1 hp
    obtain ⟨r, hr, -⟩ := F1.code.at hp
    have hp' : 0 ≤ s.pc ∧ s.pc < M.length := by omega
    have hp2 : ¬(s.pc < 0 ∨ (q.as.length : Int) ≤ s.pc) := by omega
    have G2 := fun o => G.set (Nat.le_refl _) o
    have I2 : ∀ o, InstrIs (h1.set h.length o) (q.as.getD s.pc.toNat 0) r := fun o => by
      obtain ⟨r', hr', I⟩ := (F0.code.grow (G2 o)).at hp
      rw [hr] at hr'; cases hr'; exact I
    have F2 := fun o => F0.grow (G2 o)
    have P2 := fun o => P.grow (G2 o)
    have S2 := fun o => S0.grow (G2 o)
    by_cases hc : ¬(0 ≤ s.callee ∧ s.callee < fas.length)
    · run_tot [index_map .ref 0 F1.sites, Int.toNat_ofNat, F1.il, F1.code.list, List.length_map, S.pc, error_run _ hn, or_one,
        index_map .bool false hm, setIndex_ref hm, (F2 _).il, (S2 _).pc, index_map .ref 0 (F2 _).code.list, (I2 _).op, hp, hp',
        and_self, g_op_call hn, (S2 _).callee, (P2 _).list, hk1, hp2, not_false_eq_true]
      exact ⟨fun _ => hQ _, fun _ => ⟨fun _ => hQ _, fun _ => ⟨fun _ => hQ _, fun h => absurd h (by omega)⟩⟩⟩
    have hc := Decidable.not_not.1 hc
    have hc2 : ¬(s.callee < 0 ∨ (fas.length : Int) ≤ s.callee) := by omega
    obtain ⟨g, qg, hg, D0⟩ := P.at hc
    have D2 := fun o => D0.grow (G2 o)
    obtain ⟨b, hb1, hb2⟩ := S0.args
    have A1 := fun o => (G2 o).field hb1
    have A2 := fun o => (G2 o).list hb2
    run_tot [index_map .ref 0 F1.sites, Int.toNat_ofNat, F1.il, F1.code.list, List.length_map, S.pc, error_run _ hn, or_one,
      index_map .bool false hm, setIndex_ref hm, (F2 _).il, (S2 _).pc, index_map .ref 0 (F2 _).code.list, (I2 _).op, hp, hp',
      and_self, g_op_call hn, (S2 _).callee, (P2 _).list, index_map .ref 0 (P2 _).list, hc, A1, A2, (D2 _).params, hk1, hp2, hc2,
      not_false_eq_true]
    refine ⟨fun _ => hQ _, fun _ => ⟨fun _ => hQ _, fun _ => ⟨fun _ => hQ _, fun ha => ?_⟩⟩⟩
    have hal := hs3 s (List.mem_of_getElem? hs)
    have hgt := hs4 g (List.mem_of_getElem? hg)
    generalize hO : Obj.list ((List.map Val.bool M).set s.pc.toNat (Val.bool true)) = O
    refine tot_loop (fun k' e h' => h' = h1.set h.length O ∧ ∃ a : Nat, a ≤ s.args.length ∧
      e = [("arg", .int a), ("callee", .ref (fas.getD s.callee.toNat 0)),
        ("site", .ref (q.ss.getD k 0)), ("i", .int k), ("seen", .ref h.length), ("fn", .ref (fas.getD i 0)),
        ("functions", .ref fl), ("function_index", .int i)] ∧ k' = s.args.length - a) ?_ _ s.args.length _ _ (by omega)
      ⟨rfl, 0, by omega, rfl, rfl⟩
    rintro _ _ _ ⟨rfl, a, ha', rfl, rfl⟩
    run_tot [A1, A2, List.length_map]
    refine ⟨fun h3 => ?_, fun h3 => ?_⟩
    · have hM : listOf (h1.set h.length O)[h.length]? = .ok ((M.set s.pc.toNat true).map .bool) := by
        subst hO; rw [holds_set (listOf_ok hm), List.map_set]; rfl
      have done : (intMin ≤ (k : Int) + 1 ∧ (k : Int) + 1 ≤ intMax) ∧ ∃ k', k' < q.ss.length - k ∧ Grows h (h1.set h.length O) ∧
          ∃ (k_1 : Nat) (M : List Bool), k_1 ≤ q.ss.length ∧
            [("i", Val.int ((k : Int) + 1)), ("seen", .ref h.length), ("fn", .ref (fas.getD i 0)), ("functions", .ref fl),
              ("function_index", .int i)] = [("i", Val.int k_1), ("seen", .ref h.length), ("fn", .ref (fas.getD i 0)),
              ("functions", .ref fl), ("function_index", .int i)] ∧
            listOf (h1.set h.length O)[h.length]? = .ok (M.map .bool) ∧ M.length = q.as.length ∧ k' = q.ss.length - k_1 :=
        ⟨by in64, _, by omega, G2 O, k + 1, _, by omega, rfl, hM, by simp [hML], rfl⟩
      run_tot [(D2 _).ret, g_return_void hn, g_return_bool hn, g_type_int hn, g_type_bool hn, (S2 _).has, (S2 _).dst, error_run _ hn,
        (F2 _).tl, (F2 _).types, List.length_map, Val.int.injEq, not_one, or_one, index_map .int 0 (F2 _).types]
      repeat' first | exact done | exact hQ _ | apply And.intro | intro _
      all_goals omega
    · have ha3 : 0 ≤ (a : Int) ∧ (a : Int) < s.args.length := by omega
      have ha4 : 0 ≤ (a : Int) ∧ (a : Int) < g.types.length := by omega
      have next : (intMin ≤ (a : Int) + 1 ∧ (a : Int) + 1 ≤ intMax) ∧ ∃ k', k' < s.args.length - a ∧ ∃ a_1 : Nat, a_1 ≤ s.args.length ∧
          [("arg", Val.int ((a : Int) + 1)), ("callee", .ref (fas.getD s.callee.toNat 0)),
            ("site", .ref (q.ss.getD k 0)), ("i", .int k), ("seen", .ref h.length), ("fn", .ref (fas.getD i 0)),
            ("functions", .ref fl), ("function_index", .int i)] = [("arg", Val.int a_1), ("callee", .ref (fas.getD s.callee.toNat 0)),
            ("site", .ref (q.ss.getD k 0)), ("i", .int k), ("seen", .ref h.length), ("fn", .ref (fas.getD i 0)),
            ("functions", .ref fl), ("function_index", .int i)] ∧ k' = s.args.length - a_1 :=
        ⟨by in64, _, by omega, a + 1, by omega, rfl, rfl⟩
      run_tot [index_map .int 0 (A2 _), Int.toNat_ofNat, (F2 _).tl, (F2 _).types, List.length_map, or_one, error_run _ hn,
        index_map .int 0 (F2 _).types, (D2 _).tl, index_map .int 0 (D2 _).types, ha3, ha4, and_self]
      repeat' first | exact next | exact hQ _ | apply And.intro | intro _
      all_goals omega

end CapstanVerification.Source
