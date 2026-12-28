import CapstanVerification.Source.AlwaysSingle
import CapstanVerification.Source.AlwaysSites
import CapstanVerification.Source.Validate
import CapstanVerification.Source.Fuel

/-!
`ccam_validate_multi_function` always answers: for every program that can be put before it, well formed
or not, it returns, with a bound on the iterations of its loops that depends only on the longest literal in the
program. `Validate.lean` says what holds if it returns; together they say that the validator decides.
-/

namespace CapstanVerification.Source

open Evaluator Compiler.Ccam

theorem InstrGood.inside {ts rt len r} (H : InstrGood ts rt len r) : (r.op = 11 → 0 ≤ r.target ∧ r.target < len) ∧
    (r.op = 12 → (0 ≤ r.ifTrue ∧ r.ifTrue < len) ∧ 0 ≤ r.ifFalse ∧ r.ifFalse < len) := by
  unfold InstrGood at H; omega

theorem static_inside {ts rt} {rs : List RawInstr} (H : SingleOk ts rt (rs.map RawInstr.static)) : Inside rs.length rs :=
  fun r hr => by
    have h := (H.instrs r.static (List.mem_map_of_mem hr)).inside
    rw [List.length_map] at h
    unfold RawInstr.static at h
    split at h
    · constructor <;> intro <;> omega
    · exact h

/-- What the first pass has found of a function, as far as the second one needs it to end. -/
structure Sized (f : RawFunc) : Prop where
  params : f.params ≤ f.types.length
  code : f.code.length ≤ 65536
  sites : f.sites.length ≤ 65536

/-- Every literal of the program has at most `B` bytes. -/
def Literals (B : Nat) (fs : List RawFunc) : Prop := ∀ f ∈ fs, ∀ r ∈ f.code, r.bytes.length ≤ B

attribute [local irreducible] Tot in
theorem multi_tot {fl : Nat} {fas : List Nat} {fs : List RawFunc} {entry : Int} {h : Heap} (P : ProgIs h fl fas fs)
    {B : Nat} (hB : B < 9223372036854775807) (hLit : Literals B fs) (n : Nat) (hn : B + 1048610 < n) :
    ∃ x, callN program n "ccam_validate_multi_function" [.ref fl, .int entry] h = .ok x := by
  refine returns_of fun Q hQ => ?_
  refine tot_call (g := ccam_validate_multi_function) rfl rfl (B + 1048610) (fun n hN => ?_) n hn
  have hn : 0 < n := by omega
  simp only [ccam_validate_multi_function]
  run_tot [P.list, List.length_map, g_max_functions hn, error_run _ hn, or_one, prim]
  refine ⟨fun _ => hQ _, fun h0 => ⟨fun _ => hQ _, fun he => ?_⟩⟩
  let env (i a b c o : Int) : Env := [("i", .int i), ("function_names", .ref h.length), ("total_output_literal_bytes", .int o),
    ("total_call_arguments", .int 0), ("total_name_bytes", .int a), ("total_registers", .int b),
    ("total_instructions", .int c), ("functions", .ref fl), ("entry_function", .int entry)]
  refine tot_loop (fun k e h' => Grows h h' ∧ ∃ (i : Nat) (a b c o : Int) (kvs : List (String × Val)), e = env i a b c o ∧
    h'[h.length]? = some (.map kvs) ∧ (∀ (k : Nat) f, k < i → fs[k]? = some f → Sized f) ∧ i ≤ fas.length ∧
    (0 ≤ a ∧ a ≤ 262144) ∧ (0 ≤ b ∧ b ≤ 262144) ∧ (0 ≤ c ∧ c ≤ 65536) ∧ (0 ≤ o ∧ o ≤ 1048576) ∧ k = fas.length - i)
    ?_ _ fas.length _ _ (by omega)
    ⟨grows_append _ _, 0, 0, 0, 0, 0, [], rfl, holds_new _ _ _, by omega, by omega, by omega, by omega, by omega, by omega, rfl⟩
  rintro _ _ h1 ⟨G, i, a, b, c, o, kvs, rfl, hm, H, hi, ha, hb, hc, ho, rfl⟩
  run_tot [env, (P.grow G).list, List.length_map]
  refine ⟨fun h2 => ?_, fun h2 => ?_⟩
  · have sized : ∀ f ∈ fs, Sized f := fun f hf => by
      obtain ⟨k, hk⟩ := List.mem_iff_getElem?.1 hf
      have := (List.getElem?_eq_some_iff.1 hk).1
      have := P.length
      exact H k f (by omega) hk
    clear H hm
    let env2 (i t : Int) : Env := [("i", .int i), ("function_names", .ref h.length), ("total_output_literal_bytes", .int o),
      ("total_call_arguments", .int t), ("total_name_bytes", .int a), ("total_registers", .int b),
      ("total_instructions", .int c), ("functions", .ref fl), ("entry_function", .int entry)]
    refine tot_loop (fun k e h' => Grows h h' ∧ ∃ (i : Nat) (t : Int), e = env2 i t ∧ i ≤ fas.length ∧ (0 ≤ t ∧ t ≤ 262144) ∧
      k = fas.length - i) ?_ _ fas.length _ _ (by omega) ⟨G, 0, 0, rfl, by omega, by omega, rfl⟩
    clear G h1 h2 hi i
    rintro _ _ h1 ⟨G, i, t, rfl, hi, ht, rfl⟩
    run_tot [env2, (P.grow G).list, List.length_map]
    refine ⟨fun h2 => ?_, fun h2 => ?_⟩
    · have he' : 0 ≤ entry ∧ entry < fas.length := by omega
      obtain ⟨f, q, hf, F0⟩ := P.at he'
      have F := F0.grow G
      run_tot [index_map .ref 0 (P.grow G).list, he', F.params, F.ret, g_return_int hn, g_return_void hn, or_one, and_one,
        error_run _ hn, okay_run hn, and_self]
      exact ⟨fun _ => hQ _, fun _ => hQ _⟩
    · have hi : 0 ≤ (i : Int) ∧ (i : Int) < fas.length := by omega
      obtain ⟨f, q, hf, F0⟩ := P.at hi
      rw [Int.toNat_ofNat] at hf F0
      have F := F0.grow G
      have S := sized f (List.mem_of_getElem? hf)
      have hcl := F0.code.length
      have hsl := F0.count
      have hcode := S.code
      have hsites := S.sites
      run_tot [index_map .ref 0 (P.grow G).list, hi, Int.toNat_ofNat, and_self]
      refine tot_loop (fun k e h' => h' = h1 ∧ ∃ (j : Nat) (t : Int), e = ("site_index", .int j) :: ("fn", .ref (fas.getD i 0)) :: env2 i t ∧
        j ≤ q.ss.length ∧ (0 ≤ t ∧ t ≤ 262144) ∧ (∀ (k : Nat) s, k < j → f.sites[k]? = some s → s.args.length ≤ 262144) ∧
        k = q.ss.length - j) ?_ _ q.ss.length _ _ (by omega) ⟨rfl, 0, t, rfl, by omega, ht, by omega, rfl⟩
      rintro _ _ h1 ⟨rfl, j, t, rfl, hj, ht, hA, rfl⟩
      run_tot [env2, F.sl, F.sites, List.length_map, error_run _ hn]
      refine ⟨fun h3 => ?_, fun h3 => ?_⟩
      rotate_left
      · have h0 : 0 ≤ (j : Int) ∧ (j : Int) < q.ss.length := by omega
        obtain ⟨s, hs, S⟩ := F.siteAt (i := j) (by omega)
        obtain ⟨p, hb1, hb2⟩ := S.args
        have in1 : intMin ≤ 262144 - t ∧ 262144 - t ≤ intMax := by in64
        run_tot [index_map .ref 0 F.sites, h0, Int.toNat_ofNat, hb1, hb2, g_max_call_arguments hn, List.length_map, error_run _ hn, in1, and_self]
        refine ⟨fun _ => hQ _, fun _ => ⟨by in64, by in64, _, by omega, j + 1, _, rfl, by omega, by omega, fun k s' hk hs' => ?_, rfl⟩⟩
        by_cases hk : k < j
        · exact hA k s' hk hs'
        · obtain rfl : k = j := by omega
          rw [hs] at hs'; cases hs'; omega
      have args : ∀ s ∈ f.sites, s.args.length ≤ 262144 := fun s hs => by
        obtain ⟨k, hk⟩ := List.mem_iff_getElem?.1 hs
        have := (List.getElem?_eq_some_iff.1 hk).1
        exact hA k s (by omega) hk
      clear hA
      rw [tot_seq]
      refine (returns_tot (sites_tot (P.grow G) hf hcode hsites args (fun g hg => (sized g hg).params) n (by omega))
        (sites_ok (P.grow G) hf n)).mono ?_
      rintro ⟨_, h4⟩ ⟨v, b', s, rfl, G4, e4, -⟩
      simp only at G4 e4
      have G5 := G.trans G4
      run_tot [e4, verdictObj]
      refine ⟨fun _ => hQ _, fun _ => ?_⟩
      clear e4
      refine tot_loop (fun k e h' => Grows h4 h' ∧ ∃ (j : Nat) (cs : List Nat), j ≤ q.as.length ∧
        e = ("pc", .int j) :: ("static_code", .ref h4.length) :: ("calls", .ref v) :: ("fn", .ref (fas.getD i 0)) :: env2 i t ∧
        listOf h'[h4.length]? = .ok (cs.map .ref) ∧ cs.length = j ∧
        (∀ (k a : Nat) r, cs[k]? = some a → f.code[k]? = some r → Held h' h4.length a r.static) ∧ k = q.as.length - j)
        ?_ _ q.as.length _ _ (by omega) ⟨grows_append _ _, 0, [], by omega, rfl, by rw [holds_new]; rfl, rfl, by simp, rfl⟩
      clear h3 hj j
      rintro _ _ h1 ⟨G6, j, cs, hj, rfl, hc, hj', hh, rfl⟩
      have G := G5.trans G6
      have F := F0.grow G
      have hL : h4.length < h1.length := lt_of_holds (listOf_ok hc)
      run_tot [env2, F.il, F.code.list, F.tl, F.ret, List.length_map]
      refine ⟨fun h3 => ?_, fun h3 => ?_⟩
      · have C : RawCode h1 h4.length cs (f.code.map RawInstr.static) := by
          refine ⟨hc, ?_, fun k a r ha hr => ?_⟩
          · simp; omega
          · rw [List.getElem?_map] at hr
            cases hr' : f.code[k]? with
            | none => rw [hr'] at hr; cases hr
            | some r' =>
              rw [hr'] at hr; cases hr
              obtain ⟨b, h5, h6, -⟩ := hh k a r' ha hr'
              exact instrObj_is h5 h6
        clear hh hc
        rw [tot_seq]
        refine (returns_tot (single_tot F.types C n (by omega)) (single_ok F.types C n)).mono ?_
        rintro ⟨_, h7⟩ ⟨v, b', s, rfl, G7, e7, hS1⟩
        simp only at G7 e7
        have G := G.trans G7
        have F := F0.grow G
        run_tot [e7, verdictObj, F.il]
        refine ⟨fun _ => hQ _, fun hb => ?_⟩
        have hS1 := static_inside (hS1 (by simpa using hb))
        rw [← hcl] at hS1
        clear e7 hb
        rw [tot_seq]
        refine (returns_tot (flow_tot F.code (by omega) hS1 n (by omega)) (flow_ok F.code n)).mono ?_
        rintro ⟨_, h8⟩ ⟨v, b', s, rfl, G8, e8, -⟩
        simp only at G8 e8
        have G := G.trans G8
        run_tot [e8, verdictObj]
        exact ⟨fun _ => hQ _, fun _ => ⟨by in64, _, by omega, G, i + 1, _, rfl, by omega, ht, rfl⟩⟩
      have h0 : 0 ≤ (j : Int) ∧ (j : Int) < q.as.length := by omega
      obtain ⟨r, hr, I⟩ := F.code.at h0
      rw [Int.toNat_ofNat] at hr I
      have hrB := hLit f (List.mem_of_getElem? hf) r (List.mem_of_getElem? hr)
      run_tot [index_map .ref 0 F.code.list, h0, Int.toNat_ofNat, and_self]
      rw [tot_seq]
      refine (returns_tot (copy_instruction_tot I (by omega) n (by omega)) (copy_instruction_ok I n)).mono ?_
      rintro _ rfl
      have eN : (h1 ++ [Obj.list (r.bytes.map .int), instrObj r h1.length])[h1.length + 1]? = some (instrObj r h1.length) :=
        new_at _ _ 1 rfl
      have eB : (h1 ++ [Obj.list (r.bytes.map .int), instrObj r h1.length])[h1.length]? = some (.list (r.bytes.map .int)) :=
        holds_new _ _ _
      have eL : listOf (h1 ++ [Obj.list (r.bytes.map .int), instrObj r h1.length])[h4.length]? = .ok (cs.map .ref) := by
        rw [holds_append (listOf_ok hc)]; rfl
      have eL' : ∀ o, listOf ((h1 ++ [Obj.list (r.bytes.map .int), instrObj r h1.length]).set (h1.length + 1) o)[h4.length]? =
          .ok (cs.map .ref) := fun o => by rw [get_set_ne (by omega)]; exact eL
      have GH : Grows h4 (h1 ++ [Obj.list (r.bytes.map .int), instrObj r h1.length]) := G6.put _
      have hh' : ∀ (k a : Nat) r', cs[k]? = some a → f.code[k]? = some r' →
          Held (h1 ++ [Obj.list (r.bytes.map .int), instrObj r h1.length]) h4.length a r'.static ∧
          ∀ o, Held ((h1 ++ [Obj.list (r.bytes.map .int), instrObj r h1.length]).set (h1.length + 1) o) h4.length a r'.static :=
        fun k a r' h1 h2 => ⟨(hh k a r' h1 h2).put _, (hh k a r' h1 h2).set_new _ (by omega)⟩
      generalize h1 ++ [Obj.list (r.bytes.map .int), instrObj r h1.length] = H1 at eN eB eL eL' GH hh' ⊢
      have last : ∀ H', Held H' h4.length (h1.length + 1) r.static →
          (∀ (k a : Nat) r', cs[k]? = some a → f.code[k]? = some r' → Held H' h4.length a r'.static) →
          ∀ (k a : Nat) r', (cs ++ [h1.length + 1])[k]? = some a → f.code[k]? = some r' → Held H' h4.length a r'.static :=
        fun H' h1 h2 k a r' h5 h6 => by
          rcases Nat.lt_or_ge k cs.length with hk | hk
          · rw [List.getElem?_append_left hk] at h5; exact h2 k a r' h5 h6
          · obtain rfl : k = cs.length := by
              have := (List.getElem?_eq_some_iff.1 h5).1; simp at this; omega
            rw [hj', hr] at h6; cases h6
            simp at h5; exact h5 ▸ h1
      by_cases ho : r.op = 17
      · have eS := holds_set eN
        run_tot [eN, instrObj, ho, g_op_call hn, g_op_trap hn, eS, eL']
        refine ⟨by in64, _, by omega, (GH.set (by omega) _).set (Nat.le_refl _) _, j + 1, cs ++ [h1.length + 1], by omega, rfl, ?_, by simp [hj'], ?_, rfl⟩
        · rw [holds_set (listOf_ok (eL' _))]; simp [listOf]
        · refine fun k a r' h5 h6 => (last _ ⟨h1.length, ?_, holds_set_ne ?_ ?_, ?_, ?_⟩ (fun k a r' h5 h6 => (hh' k a r' h5 h6).2 _) k a r' h5 h6).set _
          · rw [eS, RawInstr.static, if_pos ho]; rfl
          · rw [eB, RawInstr.static, if_pos ho]
          all_goals omega
      · run_tot [eN, instrObj, ho, g_op_call hn, eL]
        refine ⟨by in64, _, by omega, GH.set (Nat.le_refl _) _, j + 1, cs ++ [h1.length + 1], by omega, rfl, ?_, by simp [hj'], ?_, rfl⟩
        · rw [holds_set (listOf_ok eL)]; simp [listOf]
        · refine fun k a r' h5 h6 => (last _ ⟨h1.length, ?_, ?_, ?_, ?_⟩ (fun k a r' h5 h6 => (hh' k a r' h5 h6).1) k a r' h5 h6).set _
          · rw [eN, RawInstr.static, if_neg ho]
          · rw [eB, RawInstr.static, if_neg ho]
          all_goals omega
  · have hi : 0 ≤ (i : Int) ∧ (i : Int) < fas.length := by omega
    obtain ⟨f, q, hf, F0⟩ := P.at hi
    have F := F0.grow G
    rw [Int.toNat_ofNat] at hf F
    have in1 : intMin ≤ 262144 - a ∧ 262144 - a ≤ intMax := by in64
    run_tot [index_map .ref 0 (P.grow G).list, hi, Int.toNat_ofNat, F.name, error_run _ hn, g_max_function_name_bytes hn, and_self]
    refine ⟨fun _ => hQ _, fun hl => ⟨fun _ => hQ _, fun hnl => ?_⟩⟩
    refine tot_loop (fun k e h' => h' = h1 ∧ ∃ j : Nat, e = ("byte_index", .int j) :: ("name_bytes", .int f.name.length) ::
      ("fn", .ref (fas.getD i 0)) :: env i a b c o ∧ j ≤ f.name.length ∧ k = f.name.length - j) ?_ _ f.name.length _ _ (by omega)
      ⟨rfl, 0, rfl, by omega, rfl⟩
    rintro _ _ h1 ⟨rfl, j, rfl, hj, rfl⟩
    have G2 : ∀ o, Grows h (h1.set h.length o) := fun o => G.set (Nat.le_refl _) o
    have F2 := fun o => F0.grow (G2 o)
    rw [Int.toNat_ofNat] at F2
    run_tot [env, F.name, prim, error_run _ hn, g_max_total_function_name_bytes hn,
      hm, mapHas, mapPut, (F2 _).params, (F2 _).tl, (F2 _).types, List.length_map, or_one, and_one, (F2 _).ret,
      g_return_int hn, g_return_bool hn, g_return_void hn, g_max_registers hn, g_max_total_registers hn, (F2 _).il,
      (F2 _).code.list, g_max_instructions hn, in1]
    have in2 : intMin ≤ 262144 - b ∧ 262144 - b ≤ intMax := by in64
    have in3 : intMin ≤ 65536 - c ∧ 65536 - c ≤ intMax := by in64
    have hiN := i.zero_le
    refine ⟨fun _ => ⟨fun _ => hQ _, fun _ => ⟨by in64, fun _ => hQ _, fun _ => ⟨fun _ => hQ _, fun hp => ⟨fun _ => hQ _, fun _ =>
      ⟨fun _ => hQ _, fun _ => ⟨in2, fun _ => hQ _, fun _ => ⟨by in64, in3, fun _ => hQ _, fun _ => ⟨by in64, ?_⟩⟩⟩⟩⟩⟩⟩⟩, fun hj' => ?_⟩
    · generalize (set kvs f.name (.int 1)).getD (kvs ++ [(f.name, .int 1)]) = kvs'
      have hm' : (h1.set h.length (Obj.map kvs'))[h.length]? = some (.map kvs') := holds_set hm _
      have G' := G2 (.map kvs')
      have F' := F2 (.map kvs')
      generalize h1.set h.length (Obj.map kvs') = h3 at hm' G' F' ⊢
      have ha' : 0 ≤ a + (f.name.length : Int) ∧ a + (f.name.length : Int) ≤ 262144 := by omega
      have hb' : 0 ≤ b + (f.types.length : Int) ∧ b + (f.types.length : Int) ≤ 262144 := by omega
      have hc' : 0 ≤ c + (q.as.length : Int) ∧ c + (q.as.length : Int) ≤ 65536 := by omega
      have hcode : f.code.length ≤ 65536 := by have := F'.code.length; omega
      clear F2 G2 hm F G in1 in2 in3 ha hb
      generalize a + (f.name.length : Int) = a' at *
      generalize b + (f.types.length : Int) = b' at *
      generalize hcc : c + (q.as.length : Int) = c' at *
      refine tot_loop (fun k e h' => h' = h3 ∧ ∃ (j : Nat) (o : Int), e = ("pc", .int j) :: ("name_bytes", .int f.name.length) ::
        ("fn", .ref (fas.getD i 0)) :: env i a' b' c' o ∧ j ≤ q.as.length ∧ (0 ≤ o ∧ o ≤ 1048576) ∧ k = q.as.length - j)
        ?_ _ q.as.length _ _ (by omega) ⟨rfl, 0, o, rfl, by omega, ho, rfl⟩
      rintro _ _ h3 ⟨rfl, j', o', rfl, hj', ho', rfl⟩
      run_tot [env, F'.il, F'.code.list, F'.sl, F'.sites, List.length_map, error_run _ hn]
      refine ⟨fun _ => ⟨fun _ => hQ _, fun hs => ⟨by in64, _, by omega, G', i + 1, _, _, _, _, _, rfl, hm', ?_, by omega, ha', hb', hc',
        ho', rfl⟩⟩, fun hj => ?_⟩
      · intro k g hk hg
        by_cases hk : k < i
        · exact H k g hk hg
        · obtain rfl : k = i := by omega
          rw [hf] at hg; cases hg
          exact ⟨by omega, hcode, by have := F'.count; have := F'.code.length; omega⟩
      have h0 : 0 ≤ (j' : Int) ∧ (j' : Int) < q.as.length := by omega
      obtain ⟨r, hr, I⟩ := F'.code.at h0
      obtain ⟨p, hb1, hb2⟩ := I.bytes
      have in1 : intMin ≤ 1048576 - o' ∧ 1048576 - o' ≤ intMax := by in64
      have in2 : intMin ≤ (j' : Int) + 1 ∧ (j' : Int) + 1 ≤ intMax := by in64
      run_tot [index_map .ref 0 F'.code.list, h0, I.op, g_op_emit_bytes hn, hb1, hb2, g_max_output_bytes hn, List.length_map, error_run _ hn,
        in1, in2]
      exact ⟨fun _ => ⟨fun _ => hQ _, fun _ => ⟨by in64, _, by omega, j' + 1, _, rfl, by omega, by omega, rfl⟩⟩,
        fun _ => ⟨_, by omega, j' + 1, _, rfl, by omega, ho', rfl⟩⟩
    · have h5 : 0 ≤ (j : Int) ∧ (j : Int) < f.name.length := by omega
      obtain ⟨c0, hc0, -⟩ := slice_one h5.1 h5.2
      run_tot [h5, hc0, and_self]
      exact ⟨fun _ => hQ _, fun _ => ⟨by in64, _, by omega, j + 1, rfl, by omega, rfl⟩⟩

/-- The validator answers every program, and what it says yes to is well formed. -/
theorem validator_answers {fl : Nat} {fas : List Nat} {fs : List RawFunc} {entry : Int} {h : Heap} (P : ProgIs h fl fas fs)
    (hL : Literals 9223372036854775806 fs) : ∃ v h', Returns program "ccam_validate_multi_function" [.ref fl, .int entry] h v h' ∧
      Verdict h (ProgOk fs entry) (v, h') := by
  obtain ⟨⟨v, h'⟩, hx⟩ := multi_tot (entry := entry) P (by decide) hL _ (Nat.lt_succ_self _)
  exact ⟨v, h', ⟨_, fun m hm => callN_mono program _ m hm _ _ _ _ hx⟩, multi_ok P _ _ hx⟩

end CapstanVerification.Source
