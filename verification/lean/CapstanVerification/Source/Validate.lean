import CapstanVerification.Source.Sites
import CapstanVerification.Source.Single

/-!
What `ccam_validate_multi_function` has checked when it accepts a whole program.
-/

namespace CapstanVerification.Source

open Evaluator Compiler.Ccam

/-- The instruction as `ccam_validate_single_frame` sees it: a call is replaced by a trap, because the
call sites are checked apart. -/
def RawInstr.static (r : RawInstr) : RawInstr := if r.op = 17 then { r with op := 15, reason := "call" } else r

structure HeadOk (f : RawFunc) : Prop where
  name : f.name ≠ ""
  nameLen : f.name.length ≤ 1024
  params : 0 ≤ f.params ∧ f.params ≤ f.types.length
  ret : f.ret = 1 ∨ f.ret = 2 ∨ f.ret = 3

structure BodyOk (fs : List RawFunc) (f : RawFunc) : Prop where
  sites : SitesOk fs f
  single : SingleOk f.types f.ret (f.code.map RawInstr.static)
  flow : Flows f.code

structure ProgOk (fs : List RawFunc) (entry : Int) : Prop where
  heads : ∀ f ∈ fs, HeadOk f
  names : ∀ (j k : Nat) f g, fs[j]? = some f → fs[k]? = some g → f.name = g.name → j = k
  bodies : ∀ f ∈ fs, BodyOk fs f
  entry : 0 ≤ entry ∧ ∃ f, fs[entry.toNat]? = some f ∧ f.params = 0 ∧ (f.ret = 1 ∨ f.ret = 3)

/-- After the first `i` functions, with the names seen so far as the keys of `kvs`. -/
structure Heads (fs : List RawFunc) (kvs : List (String × Val)) (i : Nat) : Prop where
  heads : ∀ (k : Nat) f, k < i → fs[k]? = some f → HeadOk f
  names : ∀ (j k : Nat) f g, j < i → k < i → fs[j]? = some f → fs[k]? = some g → f.name = g.name → j = k
  keys : ∀ (k : Nat) f, k < i → fs[k]? = some f → (get kvs f.name).isSome

theorem get_put (k : String) (v : Val) (x : String) : ∀ kvs : List (String × Val), x = k ∨ (get kvs x).isSome →
    (get ((set kvs k v).getD (kvs ++ [(k, v)])) x).isSome
  | [], h => by
    rcases h with rfl | h
    · simp [set, get]
    · simp [get] at h
  | (y, w) :: r, h => by
    have ih := get_put k v x r
    by_cases hy : y = k
    · subst hy; simp only [set, if_true, Option.getD_some, get]
      split
      · rfl
      · rename_i hx; rcases h with h | h
        · exact absurd h.symm hx
        · simpa only [get, if_neg hx] using h
    · simp only [set, if_neg hy, get] at h ⊢
      cases hs : set r k v with
      | none =>
        rw [hs] at ih
        simp only [Option.map, Option.getD, List.cons_append, get] at ih ⊢
        split
        · rfl
        · rename_i hx; exact ih (by simpa only [if_neg hx] using h)
      | some r' =>
        rw [hs] at ih
        simp only [Option.map, Option.getD, get] at ih ⊢
        split
        · rfl
        · rename_i hx; exact ih (by simpa only [if_neg hx] using h)

theorem Heads.next {fs kvs i f} (H : Heads fs kvs i) (hf : fs[i]? = some f) (hg : HeadOk f)
    (hn : ¬(get kvs f.name).isSome = true) (v : Val) :
    Heads fs ((set kvs f.name v).getD (kvs ++ [(f.name, v)])) (i + 1) := by
  refine ⟨fun k g hk hg' => ?_, fun j k g g' hj hk h1 h2 e => ?_, fun k g hk hg' => ?_⟩
  · by_cases h : k < i
    · exact H.heads k g h hg'
    · obtain rfl : k = i := by omega
      rw [hf] at hg'; cases hg'; exact hg
  · by_cases hj : j < i <;> by_cases hk : k < i
    · exact H.names j k g g' hj hk h1 h2 e
    · obtain rfl : k = i := by omega
      rw [hf] at h2; cases h2; exact absurd (e ▸ H.keys j g hj h1) hn
    · obtain rfl : j = i := by omega
      rw [hf] at h1; cases h1; exact absurd (e ▸ H.keys k g' hk h2) hn
    · omega
  · refine get_put _ _ _ _ ?_
    by_cases h : k < i
    · exact .inr (H.keys k g h hg')
    · obtain rfl : k = i := by omega
      rw [hf] at hg'; cases hg'; exact .inl rfl

/-- A copy of the instruction `r` at `a`, apart from the list at `p`. -/
def Held (h : Heap) (p a : Nat) (r : RawInstr) : Prop :=
  ∃ b, h[a]? = some (instrObj r b) ∧ h[b]? = some (.list (r.bytes.map .int)) ∧ a ≠ p ∧ b ≠ p

theorem Held.put {h p a r} (H : Held h p a r) (l : Heap) : Held (h ++ l) p a r := by
  obtain ⟨b, h1, h2, h3⟩ := H
  exact ⟨b, holds_append h1 l, holds_append h2 l, h3⟩

theorem Held.set {h p a r} (H : Held h p a r) (o : Obj) : Held (h.set p o) p a r := by
  obtain ⟨b, h1, h2, h3, h4⟩ := H
  exact ⟨b, holds_set_ne h1 h3.symm, holds_set_ne h2 h4.symm, h3, h4⟩

/-- Changing an object past the end of the older heap. -/
theorem Held.set_new {h p a r} (H : Held h p a r) (l : Heap) {n : Nat} (hn : h.length ≤ n) (o : Obj) :
    Held ((h ++ l).set n o) p a r := by
  obtain ⟨b, h1, h2, h3⟩ := H
  have := lt_of_holds h1; have := lt_of_holds h2
  exact ⟨b, holds_set_ne (holds_append h1 l) (by omega), holds_set_ne (holds_append h2 l) (by omega), h3⟩

attribute [local irreducible] Ok in
theorem multi_ok {fl : Nat} {fas : List Nat} {fs : List RawFunc} {entry : Int} {h : Heap} (P : ProgIs h fl fas fs)
    (n : Nat) : Ok (callN program n "ccam_validate_multi_function" [.ref fl, .int entry] h)
      (Verdict h (ProgOk fs entry)) := by
  refine ok_call (g := ccam_validate_multi_function) rfl rfl (fun n => ?_) n
  simp only [ccam_validate_multi_function]
  rcases Nat.eq_zero_or_pos n with rfl | hn
  · simp only [execs_cons, exec_ite, evalE, globVal, ok_andThen, P.list, lenOf_ref, List.length_map]
    run_ok [P.list, callN_zero]
  run_ok [P.list, List.length_map, g_max_functions hn, error_run _ hn, or_one, prim]
  refine ⟨fun _ => verdict_error (.refl h) _ _, fun _ => ⟨fun _ => verdict_error (.refl h) _ _, fun he => ?_⟩⟩
  let env (i a b c o : Int) : Env := [("i", .int i), ("function_names", .ref h.length), ("total_output_literal_bytes", .int o),
    ("total_call_arguments", .int 0), ("total_name_bytes", .int a), ("total_registers", .int b),
    ("total_instructions", .int c), ("functions", .ref fl), ("entry_function", .int entry)]
  refine ok_loop (fun e h' => Grows h h' ∧ ∃ (i : Nat) (a b c o : Int) (kvs : List (String × Val)), e = env i a b c o ∧
    h'[h.length]? = some (.map kvs) ∧ Heads fs kvs i) ?_ _ _ _
    ⟨grows_append _ _, 0, 0, 0, 0, 0, [], rfl, holds_new _ _ _, ⟨by omega, by omega, by omega⟩⟩
  rintro _ h1 ⟨G, i, a, b, c, o, kvs, rfl, hm, H⟩
  run_ok [env, Val.bool.injEq, decide_eq_false_iff_not, (P.grow G).list, List.length_map]
  refine ⟨fun h2 => ?_, fun h2 => ?_⟩
  · have heads : ∀ f ∈ fs, HeadOk f := fun f hf => by
      obtain ⟨k, hk⟩ := List.mem_iff_getElem?.1 hf
      have := (List.getElem?_eq_some_iff.1 hk).1
      have := P.length
      exact H.heads k f (by omega) hk
    have names : ∀ (j k : Nat) f g, fs[j]? = some f → fs[k]? = some g → f.name = g.name → j = k := fun j k f g hj hk => by
      have := (List.getElem?_eq_some_iff.1 hj).1; have := (List.getElem?_eq_some_iff.1 hk).1
      have := P.length
      exact H.names j k f g (by omega) (by omega) hj hk
    clear H hm
    let env2 (i t : Int) : Env := [("i", .int i), ("function_names", .ref h.length), ("total_output_literal_bytes", .int o),
      ("total_call_arguments", .int t), ("total_name_bytes", .int a), ("total_registers", .int b),
      ("total_instructions", .int c), ("functions", .ref fl), ("entry_function", .int entry)]
    refine ok_loop (fun e h' => Grows h h' ∧ ∃ (i : Nat) (t : Int), e = env2 i t ∧
      ∀ (k : Nat) f, k < i → fs[k]? = some f → BodyOk fs f) ?_ _ _ _ ⟨G, 0, 0, rfl, by omega⟩
    clear G h1 h2 i
    rintro _ h1 ⟨G, i, t, rfl, H⟩
    run_ok [env2, Val.bool.injEq, decide_eq_false_iff_not, (P.grow G).list, List.length_map]
    refine ⟨fun h2 => ?_, fun h2 => ?_⟩
    · have he' : 0 ≤ entry ∧ entry < fas.length := by omega
      obtain ⟨f, q, hf, F0⟩ := P.at he'
      have F := F0.grow G
      run_ok [index_map .ref 0 (P.grow G).list, he', F.params, F.ret, g_return_int hn, g_return_void hn, or_one, and_one,
        error_run _ hn, okay_run hn]
      refine ⟨fun _ => verdict_error G _ _, fun h3 => verdict_ok G ⟨heads, names, fun f hf => ?_, he'.1, f, hf, ?_, ?_⟩⟩
      · obtain ⟨k, hk⟩ := List.mem_iff_getElem?.1 hf
        have := (List.getElem?_eq_some_iff.1 hk).1
        have := P.length
        exact H k f (by omega) hk
      · omega
      · omega
    · have hi : 0 ≤ (i : Int) ∧ (i : Int) < fas.length := by omega
      obtain ⟨f, q, hf, F0⟩ := P.at hi
      rw [Int.toNat_ofNat] at hf F0
      have F := F0.grow G
      run_ok [index_map .ref 0 (P.grow G).list, hi, Int.toNat_ofNat]
      refine ok_loop (fun e h' => h' = h1 ∧ ∃ j t : Int, e = ("site_index", .int j) :: ("fn", .ref (fas.getD i 0)) :: env2 i t)
        ?_ _ _ _ ⟨rfl, 0, t, rfl⟩
      rintro _ h1 ⟨rfl, j, t, rfl⟩
      run_ok [env2, Val.bool.injEq, decide_eq_false_iff_not, F.sl, F.sites, List.length_map, error_run _ hn]
      refine ⟨fun h3 => ?_, fun h3 => ?_⟩
      rotate_left
      · by_cases h0 : ¬(0 ≤ j ∧ j < q.ss.length)
        · run_ok [index_map .ref 0 F.sites, h0]
        have h0 := Decidable.not_not.1 h0
        obtain ⟨s, hs, S⟩ := F.siteAt (i := j.toNat) (by omega)
        obtain ⟨p, hb1, hb2⟩ := S.args
        run_ok [index_map .ref 0 F.sites, h0, hb1, hb2, g_max_call_arguments hn, List.length_map, error_run _ hn]
        exact fun _ => ⟨fun _ => verdict_error G _ _, fun _ _ _ => ⟨_, _, rfl⟩⟩
      rw [ok_seq]
      refine (sites_ok (P.grow G) hf n).mono ?_
      rintro ⟨_, h4⟩ ⟨v, b, s, rfl, G4, e4, hS⟩
      simp only at G4 e4
      have G5 := G.trans G4
      run_ok [e4, verdictObj]
      refine ⟨fun hb => ⟨v, b, s, rfl, G5, e4, fun h => by rw [h] at hb; cases hb⟩, fun hb => ?_⟩
      have hS := hS (by simpa using hb)
      clear e4 hb
      refine ok_loop (fun e h' => Grows h4 h' ∧ ∃ (j : Nat) (cs : List Nat), j ≤ q.as.length ∧
        e = ("pc", .int j) :: ("static_code", .ref h4.length) :: ("calls", .ref v) :: ("fn", .ref (fas.getD i 0)) :: env2 i t ∧
        listOf h'[h4.length]? = .ok (cs.map .ref) ∧ cs.length = j ∧
        ∀ (k a : Nat) r, cs[k]? = some a → f.code[k]? = some r → Held h' h4.length a r.static) ?_ _ _ _
        ⟨grows_append _ _, 0, [], by omega, rfl, by rw [holds_new]; rfl, rfl, by simp⟩
      clear h3 j
      rintro _ h1 ⟨G6, j, cs, hj, rfl, hc, hj', hh⟩
      have G := G5.trans G6
      have F := F0.grow G
      have hL : h4.length < h1.length := lt_of_holds (listOf_ok hc)
      run_ok [env2, Val.bool.injEq, decide_eq_false_iff_not, F.il, F.code.list, F.tl, F.ret, List.length_map]
      refine ⟨fun h3 => ?_, fun h3 => ?_⟩
      · have C : RawCode h1 h4.length cs (f.code.map RawInstr.static) := by
          refine ⟨hc, ?_, fun k a r ha hr => ?_⟩
          · have := F.code.length; simp; omega
          · rw [List.getElem?_map] at hr
            cases hr' : f.code[k]? with
            | none => rw [hr'] at hr; cases hr
            | some r' =>
              rw [hr'] at hr; cases hr
              obtain ⟨b, h5, h6, -⟩ := hh k a r' ha hr'
              exact instrObj_is h5 h6
        clear hh hc
        rw [ok_seq]
        refine (single_ok F.types C n).mono ?_
        rintro ⟨_, h7⟩ ⟨v, b, s, rfl, G7, e7, hS1⟩
        simp only at G7 e7
        have G := G.trans G7
        have F := F0.grow G
        run_ok [e7, verdictObj, F.il]
        refine ⟨fun hb => ⟨v, b, s, rfl, G, e7, fun h => by rw [h] at hb; cases hb⟩, fun hb => ?_⟩
        have hS1 := hS1 (by simpa using hb)
        clear e7 hb
        rw [ok_seq]
        refine (flow_ok F.code n).mono ?_
        rintro ⟨_, h8⟩ ⟨v, b, s, rfl, G8, e8, hS2⟩
        simp only at G8 e8
        have G := G.trans G8
        run_ok [e8, verdictObj]
        refine ⟨fun hb => ⟨v, b, s, rfl, G, e8, fun h => by rw [h] at hb; cases hb⟩, fun hb _ =>
          ⟨G, i + 1, _, rfl, fun k g hk hg => ?_⟩⟩
        by_cases hk : k < i
        · exact H k g hk hg
        · obtain rfl : k = i := by omega
          rw [hf] at hg; cases hg
          exact ⟨hS, hS1, hS2 (by simpa using hb)⟩
      have h0 : 0 ≤ (j : Int) ∧ (j : Int) < q.as.length := by omega
      obtain ⟨r, hr, I⟩ := F.code.at h0
      rw [Int.toNat_ofNat] at hr I
      run_ok [index_map .ref 0 F.code.list, h0, Int.toNat_ofNat]
      rw [ok_seq]
      refine (copy_instruction_ok I n).mono ?_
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
        run_ok [eN, instrObj, ho, g_op_call hn, g_op_trap hn, eS, eL']
        refine fun _ => ⟨(GH.set (by omega) _).set (Nat.le_refl _) _, j + 1, cs ++ [h1.length + 1], by omega, rfl, ?_, by simp [hj'], ?_⟩
        · rw [holds_set (listOf_ok (eL' _))]; simp [listOf]
        · refine fun k a r' h5 h6 => (last _ ⟨h1.length, ?_, holds_set_ne ?_ ?_, ?_, ?_⟩ (fun k a r' h5 h6 => (hh' k a r' h5 h6).2 _) k a r' h5 h6).set _
          · rw [eS, RawInstr.static, if_pos ho]; rfl
          · rw [eB, RawInstr.static, if_pos ho]
          all_goals omega
      · run_ok [eN, instrObj, ho, g_op_call hn, eL]
        refine fun _ => ⟨GH.set (Nat.le_refl _) _, j + 1, cs ++ [h1.length + 1], by omega, rfl, ?_, by simp [hj'], ?_⟩
        · rw [holds_set (listOf_ok eL)]; simp [listOf]
        · refine fun k a r' h5 h6 => (last _ ⟨h1.length, ?_, ?_, ?_, ?_⟩ (fun k a r' h5 h6 => (hh' k a r' h5 h6).1) k a r' h5 h6).set _
          · rw [eN, RawInstr.static, if_neg ho]
          · rw [eB, RawInstr.static, if_neg ho]
          all_goals omega
  · have hi : 0 ≤ (i : Int) ∧ (i : Int) < fas.length := by omega
    obtain ⟨f, q, hf, F0⟩ := P.at hi
    have F := F0.grow G
    rw [Int.toNat_ofNat] at hf F
    run_ok [index_map .ref 0 (P.grow G).list, hi, Int.toNat_ofNat, F.name, error_run _ hn, g_max_function_name_bytes hn]
    refine ⟨fun _ => verdict_error G _ _, fun hl => ⟨fun _ => verdict_error G _ _, fun hnl => ?_⟩⟩
    refine ok_loop (fun e h' => h' = h1 ∧ ∃ j : Int, e = ("byte_index", .int j) :: ("name_bytes", .int f.name.length) ::
      ("fn", .ref (fas.getD i 0)) :: env i a b c o) ?_ _ _ _ ⟨rfl, 0, rfl⟩
    rintro _ h1 ⟨rfl, j, rfl⟩
    have G2 : ∀ o, Grows h (h1.set h.length o) := fun o => G.set (Nat.le_refl _) o
    have F2 := fun o => F0.grow (G2 o)
    rw [Int.toNat_ofNat] at F2
    have bad : ∀ o t, Verdict h (ProgOk fs entry) (.ref (h1.set h.length o).length, h1.set h.length o ++ [verdictObj false t]) :=
      fun o t => verdict_error (G2 o) _ t
    run_ok [env, Val.bool.injEq, decide_eq_false_iff_not, F.name, prim, error_run _ hn, g_max_total_function_name_bytes hn,
      hm, mapHas, mapPut, (F2 _).params, (F2 _).tl, (F2 _).types, List.length_map, or_one, and_one, (F2 _).ret,
      g_return_int hn, g_return_bool hn, g_return_void hn, g_max_registers hn, g_max_total_registers hn, (F2 _).il,
      (F2 _).code.list, g_max_instructions hn]
    refine ⟨fun _ _ => ⟨fun _ => verdict_error G _ _, fun _ _ => ⟨fun _ => verdict_error G _ _, fun hd =>
      ⟨fun _ => bad _ _, fun hp => ⟨fun _ => bad _ _, fun hr => ⟨fun _ => bad _ _, fun _ _ => ⟨fun _ => bad _ _, fun _ _ _ =>
      ⟨fun _ => bad _ _, fun _ _ => ?_⟩⟩⟩⟩⟩⟩⟩, ?_⟩
    · have H' := H.next hf ⟨fun e => hl (by rw [e]; rfl), by omega, by omega, by omega⟩ hd (.int 1)
      generalize (set kvs f.name (.int 1)).getD (kvs ++ [(f.name, .int 1)]) = kvs' at H' ⊢
      have hm' : (h1.set h.length (Obj.map kvs'))[h.length]? = some (.map kvs') := holds_set hm _
      have G' := G2 (.map kvs')
      have F' := F2 (.map kvs')
      generalize h1.set h.length (Obj.map kvs') = h3 at hm' G' F' ⊢
      clear bad F2 G2 hm F G
      generalize a + (f.name.length : Int) = a'
      generalize b + (f.types.length : Int) = b'
      generalize c + (q.as.length : Int) = c'
      refine ok_loop (fun e h' => h' = h3 ∧ ∃ (j o : Int), e = ("pc", .int j) :: ("name_bytes", .int f.name.length) ::
        ("fn", .ref (fas.getD i 0)) :: env i a' b' c' o) ?_ _ _ _ ⟨rfl, 0, o, rfl⟩
      rintro _ h3 ⟨rfl, j', o', rfl⟩
      run_ok [env, Val.bool.injEq, decide_eq_false_iff_not, F'.il, F'.code.list, F'.sl, F'.sites, List.length_map, error_run _ hn]
      refine ⟨fun _ => ⟨fun _ => verdict_error G' _ _, fun _ _ => ⟨G', i + 1, _, _, _, _, _, rfl, hm', H'⟩⟩, fun hj => ?_⟩
      by_cases h0 : ¬(0 ≤ j' ∧ j' < q.as.length)
      · run_ok [index_map .ref 0 F'.code.list, h0]
      have h0 := Decidable.not_not.1 h0
      obtain ⟨r, hr, I⟩ := F'.code.at h0
      obtain ⟨p, hb1, hb2⟩ := I.bytes
      run_ok [index_map .ref 0 F'.code.list, h0, I.op, g_op_emit_bytes hn, hb1, hb2, g_max_output_bytes hn, List.length_map, error_run _ hn]
      exact ⟨fun _ _ => ⟨fun _ => verdict_error G' _ _, fun _ _ _ => ⟨_, _, rfl⟩⟩, fun _ _ => ⟨_, _, rfl⟩⟩
    · intro _ _
      cases f.name.toList[j.toNat]? with
      | none => run_ok [orStuck]
      | some c =>
        run_ok [orStuck]
        exact ⟨fun _ => verdict_error G _ _, fun _ _ => ⟨_, rfl⟩⟩

end CapstanVerification.Source
