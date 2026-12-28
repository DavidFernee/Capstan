import CapstanVerification.Source.Flow

/-!
A whole program as the validator meets it, and what `ccam_validate_call_sites` has checked when it accepts:
the call sites of a function match its call instructions, one to one, and fit the functions they call.
-/

namespace CapstanVerification.Source

open Evaluator Compiler.Ccam

structure RawSite where
  pc : Int
  callee : Int
  args : List Int
  dst : Int
  has : Bool

structure RawFunc where
  name : String
  types : List Int
  params : Int
  ret : Int
  code : List RawInstr
  sites : List RawSite

/-- The object at `a` is the call site `s`. -/
structure SiteIs (h : Heap) (a : Nat) (s : RawSite) : Prop where
  pc : fieldOf h[a]? "instruction_index" = .ok (.int s.pc)
  callee : fieldOf h[a]? "callee_index" = .ok (.int s.callee)
  dst : fieldOf h[a]? "destination_register" = .ok (.int s.dst)
  has : fieldOf h[a]? "has_destination" = .ok (.bool s.has)
  args : ∃ b, fieldOf h[a]? "argument_registers" = .ok (.ref b) ∧ listOf h[b]? = .ok (s.args.map .int)

theorem SiteIs.grow {h h' a s} (G : Grows h h') (H : SiteIs h a s) : SiteIs h' a s where
  pc := G.field H.pc
  callee := G.field H.callee
  dst := G.field H.dst
  has := G.field H.has
  args := by obtain ⟨b, h1, h2⟩ := H.args; exact ⟨b, G.field h1, G.list h2⟩

/-- Where the lists of a function are. -/
structure Places where
  tl : Nat
  il : Nat
  sl : Nat
  as : List Nat
  ss : List Nat

/-- The object at `a` is the function `f`. -/
structure FuncIs (h : Heap) (a : Nat) (p : Places) (f : RawFunc) : Prop where
  name : fieldOf h[a]? "name" = .ok (.str f.name)
  tl : fieldOf h[a]? "register_types" = .ok (.ref p.tl)
  params : fieldOf h[a]? "parameter_count" = .ok (.int f.params)
  ret : fieldOf h[a]? "return_type" = .ok (.int f.ret)
  il : fieldOf h[a]? "instructions" = .ok (.ref p.il)
  sl : fieldOf h[a]? "call_sites" = .ok (.ref p.sl)
  types : listOf h[p.tl]? = .ok (f.types.map .int)
  code : RawCode h p.il p.as f.code
  sites : listOf h[p.sl]? = .ok (p.ss.map .ref)
  count : p.ss.length = f.sites.length
  site : ∀ (k a : Nat) s, p.ss[k]? = some a → f.sites[k]? = some s → SiteIs h a s

theorem FuncIs.grow {h h' a p f} (G : Grows h h') (H : FuncIs h a p f) : FuncIs h' a p f where
  name := G.field H.name
  tl := G.field H.tl
  params := G.field H.params
  ret := G.field H.ret
  il := G.field H.il
  sl := G.field H.sl
  types := G.list H.types
  code := H.code.grow G
  sites := G.list H.sites
  count := H.count
  site := fun k a s h1 h2 => (H.site k a s h1 h2).grow G

theorem FuncIs.siteAt {h a p f} (H : FuncIs h a p f) {i : Nat} (hi : i < p.ss.length) :
    ∃ s, f.sites[i]? = some s ∧ SiteIs h (p.ss.getD i 0) s := by
  have h2 : i < f.sites.length := H.count ▸ hi
  exact ⟨f.sites[i], by simp [h2], H.site i _ _ (by simp [hi]) (by simp [h2])⟩

/-- The list at `p` holds the functions `fs`. -/
structure ProgIs (h : Heap) (p : Nat) (as : List Nat) (fs : List RawFunc) : Prop where
  list : listOf h[p]? = .ok (as.map .ref)
  length : as.length = fs.length
  holds : ∀ (k a : Nat) f, as[k]? = some a → fs[k]? = some f → ∃ q, FuncIs h a q f

theorem ProgIs.grow {h h' p as fs} (G : Grows h h') (H : ProgIs h p as fs) : ProgIs h' p as fs :=
  ⟨G.list H.list, H.length, fun k a f h1 h2 => by
    obtain ⟨q, hq⟩ := H.holds k a f h1 h2; exact ⟨q, hq.grow G⟩⟩

theorem ProgIs.at {h p as fs} (H : ProgIs h p as fs) {i : Int} (hi : 0 ≤ i ∧ i < as.length) :
    ∃ f q, fs[i.toNat]? = some f ∧ FuncIs h (as.getD i.toNat 0) q f := by
  have h1 : i.toNat < as.length := by omega
  have h2 : i.toNat < fs.length := H.length ▸ h1
  obtain ⟨q, hq⟩ := H.holds i.toNat _ fs[i.toNat] (List.getElem?_eq_getElem h1) (List.getElem?_eq_getElem h2)
  exact ⟨_, q, List.getElem?_eq_getElem h2, by
    rwa [List.getD_eq_getElem?_getD, List.getElem?_eq_getElem h1]⟩

/-! ### What the check establishes -/

/-- A call site of `f` fits its instruction and the function it calls. -/
structure SiteGood (fs : List RawFunc) (f : RawFunc) (s : RawSite) : Prop where
  pos : 0 ≤ s.pc
  call : ∃ r, f.code[s.pc.toNat]? = some r ∧ r.op = 17
  callee : 0 ≤ s.callee ∧ ∃ g, fs[s.callee.toNat]? = some g ∧ (s.args.length : Int) = g.params ∧
    (∀ (k : Nat) a, s.args[k]? = some a → ∃ t, HasTy f.types a t ∧ g.types[k]? = some t) ∧
    (g.ret = 3 → s.has = false) ∧
    (¬g.ret = 3 → s.has = true ∧ HasTy f.types s.dst (if g.ret = 2 then 2 else 1))

structure SitesOk (fs : List RawFunc) (f : RawFunc) : Prop where
  good : ∀ s ∈ f.sites, SiteGood fs f s
  one : ∀ (j k : Nat) s s', f.sites[j]? = some s → f.sites[k]? = some s' → s.pc = s'.pc → j = k
  all : ∀ (pc : Nat) r, f.code[pc]? = some r → r.op = 17 → ∃ s ∈ f.sites, s.pc = pc

/-- After `i` call sites, with the marks `M` on the instructions that have one. -/
structure Seen' (fs : List RawFunc) (f : RawFunc) (M : List Bool) (i : Nat) : Prop where
  length : M.length = f.code.length
  good : ∀ (k : Nat) s, k < i → f.sites[k]? = some s → SiteGood fs f s
  one : ∀ (j k : Nat) s s', j < i → k < i → f.sites[j]? = some s → f.sites[k]? = some s' → s.pc = s'.pc → j = k
  marks : ∀ p : Nat, M[p]? = some true ↔ ∃ k s, k < i ∧ f.sites[k]? = some s ∧ s.pc = p

theorem Seen'.next {fs f M i s} (H : Seen' fs f M i) (hs : f.sites[i]? = some s) (hg : SiteGood fs f s)
    (hr : 0 ≤ s.pc ∧ s.pc < M.length) (hn : ¬M.getD s.pc.toNat false = true) :
    Seen' fs f (M.set s.pc.toNat true) (i + 1) := by
  have hl : s.pc.toNat < M.length := by omega
  have fresh : ∀ (k : Nat) s', k < i → f.sites[k]? = some s' → s'.pc ≠ s.pc := fun k s' hk hs' e => by
    refine hn ?_
    have := (H.marks s.pc.toNat).2 ⟨k, s', hk, hs', by omega⟩
    rw [List.getD_eq_getElem?_getD, this]; rfl
  refine ⟨by simp [H.length], fun k s' hk hs' => ?_, fun j k s1 s2 hj hk h1 h2 e => ?_, fun p => ?_⟩
  · by_cases hk : k < i
    · exact H.good k s' hk hs'
    · obtain rfl : k = i := by omega
      rw [hs] at hs'; exact Option.some.inj hs' ▸ hg
  · by_cases hj : j < i <;> by_cases hk : k < i
    · exact H.one j k s1 s2 hj hk h1 h2 e
    · obtain rfl : k = i := by omega
      rw [hs] at h2; cases h2; exact absurd e (fresh j s1 hj h1)
    · obtain rfl : j = i := by omega
      rw [hs] at h1; cases h1; exact absurd e.symm (fresh k s2 hk h2)
    · omega
  · by_cases e : s.pc.toNat = p
    · subst e
      rw [List.getElem?_set_self hl]
      exact ⟨fun _ => ⟨i, s, by omega, hs, by omega⟩, fun _ => rfl⟩
    · rw [List.getElem?_set_ne e, H.marks]
      constructor
      · rintro ⟨k, s', hk, h1, h2⟩; exact ⟨k, s', by omega, h1, h2⟩
      · rintro ⟨k, s', hk, h1, h2⟩
        refine ⟨k, s', ?_, h1, h2⟩
        by_cases hk : k < i
        · exact hk
        · obtain rfl : k = i := by omega
          rw [hs] at h1; cases h1; omega

theorem sites_ok {fl : Nat} {fas : List Nat} {fs : List RawFunc} {h : Heap} (P : ProgIs h fl fas fs)
    {i : Nat} {f : RawFunc} (hf : fs[i]? = some f) (n : Nat) :
    Ok (callN program n "ccam_validate_call_sites" [.ref fl, .int i] h) (Verdict h (SitesOk fs f)) := by
  refine ok_call (g := ccam_validate_call_sites) rfl rfl (fun n => ?_) n
  simp only [ccam_validate_call_sites]
  have hi := (List.getElem?_eq_some_iff.1 hf).1
  have hi1 : 0 ≤ (i : Int) ∧ (i : Int) < fas.length := by have := P.length; omega
  obtain ⟨f', q, hf', F0⟩ := P.at hi1
  rw [Int.toNat_ofNat] at hf' F0
  obtain rfl : f' = f := by rw [hf] at hf'; exact (Option.some.inj hf').symm
  rcases Nat.eq_zero_or_pos n with rfl | hn
  · run_ok [index_map .ref 0 P.list, Int.toNat_ofNat, hi1, and_self, loopN, iter]
  run_ok [index_map .ref 0 P.list, Int.toNat_ofNat, hi1, and_self]
  refine ok_loop (fun e h' => Grows h h' ∧ ∃ j : Nat, j ≤ q.as.length ∧
    e = [("i", .int j), ("seen", .ref h.length), ("fn", .ref (fas.getD i 0)), ("functions", .ref fl),
      ("function_index", .int i)] ∧ listOf h'[h.length]? = .ok ((List.replicate j false).map .bool)) ?_ _ _ _
    ⟨grows_append _ _, 0, by omega, rfl, by rw [holds_new]; rfl⟩
  rintro _ h1 ⟨G, j, hj, rfl, hm⟩
  run_ok [Val.bool.injEq, decide_eq_false_iff_not, (F0.grow G).il, (F0.grow G).code.list, List.length_map, hm]
  refine ⟨fun h2 => ?_, fun h2 _ => ⟨G.set (Nat.le_refl _) _, j + 1, by omega, rfl, ?_⟩⟩
  rotate_left
  · rw [holds_set (listOf_ok hm)]; simp [listOf, List.replicate_succ']
  obtain rfl : j = q.as.length := by omega
  refine ok_loop (fun e h' => Grows h h' ∧ ∃ (k : Nat) (M : List Bool), k ≤ q.ss.length ∧
    e = [("i", .int k), ("seen", .ref h.length), ("fn", .ref (fas.getD i 0)), ("functions", .ref fl),
      ("function_index", .int i)] ∧ listOf h'[h.length]? = .ok (M.map .bool) ∧ Seen' fs f' M k) ?_ _ _ _
    ⟨G, 0, _, by omega, rfl, hm, ?_⟩
  rotate_left
  · refine ⟨by simp [F0.code.length], by omega, by omega, fun p => ⟨fun h => ?_, by rintro ⟨_, _, h, _⟩; omega⟩⟩
    rw [List.getElem?_replicate] at h; split at h <;> simp at h
  clear hm h2 hj G h1
  rintro _ h1 ⟨G, k, M, hk, rfl, hm, H⟩
  have F1 := F0.grow G
  run_ok [Val.bool.injEq, decide_eq_false_iff_not, F1.sl, F1.sites, List.length_map]
  refine ⟨fun h2 => ?_, fun h2 => ?_⟩
  · obtain rfl : k = q.ss.length := by omega
    clear hk h2
    refine ok_loop (fun e h' => h' = h1 ∧ ∃ j : Nat, e = [("i", .int j), ("seen", .ref h.length), ("fn", .ref (fas.getD i 0)),
      ("functions", .ref fl), ("function_index", .int i)] ∧
      ∀ (pc : Nat) r, pc < j → f'.code[pc]? = some r → r.op = 17 → ∃ s ∈ f'.sites, s.pc = pc) ?_ _ _ _
      ⟨rfl, 0, rfl, by omega⟩
    rintro _ h1 ⟨rfl, j, rfl, hj⟩
    run_ok [Val.bool.injEq, decide_eq_false_iff_not, F1.il, F1.code.list, List.length_map]
    refine ⟨fun h2 => ?_, fun h2 => ?_⟩
    · run_ok [okay_run hn]
      have := F0.count; have := F0.code.length
      refine verdict_ok G ⟨fun s hs => ?_, fun a b s s' ha hb => ?_, fun pc r hr => ?_⟩
      · obtain ⟨k, hk⟩ := List.mem_iff_getElem?.1 hs
        have := (List.getElem?_eq_some_iff.1 hk).1
        exact H.good k s (by omega) hk
      · have := (List.getElem?_eq_some_iff.1 ha).1; have := (List.getElem?_eq_some_iff.1 hb).1
        exact H.one a b s s' (by omega) (by omega) ha hb
      · have := (List.getElem?_eq_some_iff.1 hr).1
        exact hj pc r (by omega) hr
    · obtain ⟨r, hr, I⟩ := F1.code.at (i := j) (by omega)
      rw [Int.toNat_ofNat] at hr I
      run_ok [F1.il, index_map .ref 0 F1.code.list, index_map .bool false hm, Int.toNat_ofNat, I.op, g_op_call hn, error_run _ hn]
      have next : (r.op = 17 → M.getD j false = true) → ∀ (pc : Nat) r, pc < j + 1 → f'.code[pc]? = some r → r.op = 17 →
          ∃ s ∈ f'.sites, s.pc = pc := fun hs pc r' hpc hr' ho => by
        by_cases hpc : pc < j
        · exact hj pc r' hpc hr' ho
        · obtain rfl : pc = j := by omega
          rw [hr] at hr'; cases hr'
          have hl : pc < M.length := by have := H.length; have := (List.getElem?_eq_some_iff.1 hr).1; omega
          have hs := hs ho
          rw [List.getD_eq_getElem?_getD, List.getElem?_eq_getElem hl] at hs
          obtain ⟨k, s, -, h1, h2⟩ := (H.marks pc).1 ((List.getElem?_eq_getElem hl).trans (congrArg some hs))
          exact ⟨s, List.mem_of_getElem? h1, h2⟩
      have hj1 := next
      refine fun _ => ⟨fun o _ => ⟨fun _ => verdict_error G _ _, fun h3 => ?_⟩, fun o _ => ?_⟩
      · exact fun _ => ⟨fun h => absurd o h, fun _ _ => ⟨j + 1, rfl, next fun _ => by simpa using h3⟩⟩
      · exact ⟨fun _ _ => ⟨fun _ => verdict_error G _ _, fun _ _ => ⟨j + 1, rfl, next fun h => absurd h o⟩⟩,
          fun h => absurd o h⟩
  · obtain ⟨s, hs, S0⟩ := F0.siteAt (i := k) (by omega)
    have S := S0.grow G
    by_cases hp : ¬(0 ≤ s.pc ∧ s.pc < q.as.length)
    · run_ok [index_map .ref 0 F1.sites, Int.toNat_ofNat, F1.il, F1.code.list, List.length_map, S.pc, error_run _ hn, or_one]
      exact fun _ => ⟨fun _ => verdict_error G _ _, fun h => absurd h (by omega)⟩
    have hp := Decidable.not_not.1 hp
    obtain ⟨r, hr, -⟩ := F1.code.at hp
    have hp' : 0 ≤ s.pc ∧ s.pc < M.length := by have := H.length; have := F1.code.length; omega
    have G2 := fun o => G.set (Nat.le_refl _) o
    have I2 : ∀ o, InstrIs (h1.set h.length o) (q.as.getD s.pc.toNat 0) r := fun o => by
      obtain ⟨r', hr', I⟩ := (F0.code.grow (G2 o)).at hp
      rw [hr] at hr'; cases hr'; exact I
    have F2 := fun o => F0.grow (G2 o)
    have P2 := fun o => P.grow (G2 o)
    have S2 := fun o => S0.grow (G2 o)
    have bad : ∀ o t, Verdict h (SitesOk fs f') (.ref (h1.set h.length o).length, h1.set h.length o ++ [verdictObj false t]) :=
      fun o t => verdict_error (G2 o) _ t
    by_cases hc : ¬(0 ≤ s.callee ∧ s.callee < fas.length)
    · run_ok [index_map .ref 0 F1.sites, Int.toNat_ofNat, F1.il, F1.code.list, List.length_map, S.pc, error_run _ hn, or_one,
        index_map .bool false hm, setIndex_ref hm, (F2 _).il, (S2 _).pc, index_map .ref 0 (F2 _).code.list, (I2 _).op, hp, hp',
        and_self, g_op_call hn, (S2 _).callee, (P2 _).list, hc]
      exact fun _ => ⟨fun _ => verdict_error G _ _, fun _ => ⟨fun _ => verdict_error G _ _, fun hd => ⟨fun _ => bad _ _, fun ho =>
        ⟨fun _ => bad _ _, fun h => absurd h (by omega)⟩⟩⟩⟩
    have hc := Decidable.not_not.1 hc
    obtain ⟨g, qg, hg, D0⟩ := P.at hc
    have D2 := fun o => D0.grow (G2 o)
    obtain ⟨b, hb1, hb2⟩ := S0.args
    have A1 := fun o => (G2 o).field hb1
    have A2 := fun o => (G2 o).list hb2
    run_ok [index_map .ref 0 F1.sites, Int.toNat_ofNat, F1.il, F1.code.list, List.length_map, S.pc, error_run _ hn, or_one,
      index_map .bool false hm, setIndex_ref hm, (F2 _).il, (S2 _).pc, index_map .ref 0 (F2 _).code.list, (I2 _).op, hp, hp',
      and_self, g_op_call hn, (S2 _).callee, (P2 _).list, index_map .ref 0 (P2 _).list, hc, A1, A2, (D2 _).params]
    refine fun _ => ⟨fun _ => verdict_error G _ _, fun _ => ⟨fun _ => verdict_error G _ _, fun hd => ⟨fun _ => bad _ _, fun ho =>
      ⟨fun _ => bad _ _, fun _ => ⟨fun _ => bad _ _, fun ha => ?_⟩⟩⟩⟩⟩
    have ho := Decidable.not_not.1 ho
    have ha := Decidable.not_not.1 ha
    generalize hO : Obj.list ((List.map Val.bool M).set s.pc.toNat (Val.bool true)) = O
    refine ok_loop (fun e h' => h' = h1.set h.length O ∧ ∃ a : Nat, a ≤ s.args.length ∧
      e = [("arg", .int a), ("callee", .ref (fas.getD s.callee.toNat 0)),
        ("site", .ref (q.ss.getD k 0)), ("i", .int k), ("seen", .ref h.length), ("fn", .ref (fas.getD i 0)),
        ("functions", .ref fl), ("function_index", .int i)] ∧
      ∀ (m : Nat) x, m < a → s.args[m]? = some x → ∃ t, HasTy f'.types x t ∧ g.types[m]? = some t) ?_ _ _ _
      ⟨rfl, 0, by omega, rfl, by omega⟩
    rintro _ _ ⟨rfl, a, ha', rfl, hT⟩
    run_ok [Val.bool.injEq, decide_eq_false_iff_not, A1, A2, List.length_map]
    refine ⟨fun h3 => ?_, fun h3 => ?_⟩
    · obtain rfl : a = s.args.length := by omega
      have hg' : SiteGood fs f' s → Seen' fs f' (M.set s.pc.toNat true) (k + 1) := fun hg => H.next hs hg hp' hd
      have hM : listOf (h1.set h.length O)[h.length]? = .ok ((M.set s.pc.toNat true).map .bool) := by
        subst hO; rw [holds_set (listOf_ok hm), List.map_set]; rfl
      have good : (g.ret = 3 → s.has = false) → (¬g.ret = 3 → s.has = true ∧ HasTy f'.types s.dst (if g.ret = 2 then 2 else 1)) →
          SiteGood fs f' s := fun h1 h2 => ⟨hp.1, ⟨r, hr, ho⟩, hc.1, g, hg, ha,
            fun m x hx => hT m x (List.getElem?_eq_some_iff.1 hx).1 hx, h1, h2⟩
      have done : SiteGood fs f' s → ∀ _ : intMin ≤ (k : Int) + 1 ∧ (k : Int) + 1 ≤ intMax, Grows h (h1.set h.length O) ∧
          ∃ (k' : Nat) (M : List Bool), k' ≤ q.ss.length ∧
            [("i", Val.int ((k : Int) + 1)), ("seen", .ref h.length), ("fn", .ref (fas.getD i 0)), ("functions", .ref fl),
              ("function_index", .int i)] = [("i", Val.int k'), ("seen", .ref h.length), ("fn", .ref (fas.getD i 0)),
              ("functions", .ref fl), ("function_index", .int i)] ∧
            listOf (h1.set h.length O)[h.length]? = .ok (M.map .bool) ∧ Seen' fs f' M k' :=
        fun hg _ => ⟨G2 O, k + 1, _, by omega, rfl, hM, hg' hg⟩
      by_cases hd3 : ¬(0 ≤ s.dst ∧ s.dst < f'.types.length)
      · run_ok [(D2 _).ret, g_return_void hn, g_return_bool hn, g_type_int hn, g_type_bool hn, (S2 _).has, (S2 _).dst, error_run _ hn,
          (F2 _).tl, (F2 _).types, List.length_map, Val.int.injEq, not_one]
        refine ⟨fun h1 => ⟨fun _ => bad _ _, fun h2 => done (good (fun _ => by simpa using h2) (fun h => absurd h1 h))⟩,
          fun h1 => ⟨fun _ => bad _ _, fun h2 => ⟨fun _ => bad _ _, fun _ => ⟨fun _ => bad _ _, fun _ => absurd ?_ hd3⟩⟩⟩⟩
        omega
      have hd3 := Decidable.not_not.1 hd3
      run_ok [(D2 _).ret, g_return_void hn, g_return_bool hn, g_type_int hn, g_type_bool hn, (S2 _).has, (S2 _).dst, error_run _ hn,
        (F2 _).tl, (F2 _).types, List.length_map, Val.int.injEq, not_one, index_map .int 0 (F2 _).types, hd3]
      have ty : ∀ e, ¬¬f'.types.getD s.dst.toNat 0 = e → HasTy f'.types s.dst e := fun e he =>
        Decidable.not_not.1 he ▸ hasTy_getD hd3
      refine ⟨fun h1 => ⟨fun _ => bad _ _, fun h2 => done (good (fun _ => by simpa using h2) (fun h => absurd h1 h))⟩,
        fun h1 => ⟨fun _ => bad _ _, fun h2 => ⟨fun _ => bad _ _, fun _ => ⟨fun _ => bad _ _, fun _ =>
          ⟨fun h3 => ⟨fun _ => bad _ _, fun h4 => done (good (fun h => absurd h h1) fun _ => ⟨by simpa using h2, ?_⟩)⟩,
            fun h3 => ⟨fun _ => bad _ _, fun h4 => done (good (fun h => absurd h h1) fun _ => ⟨by simpa using h2, ?_⟩)⟩⟩⟩⟩⟩⟩
      · rw [if_pos h3]; exact ty _ h4
      · rw [if_neg h3]; exact ty _ h4
    · have ha3 : 0 ≤ (a : Int) ∧ (a : Int) < s.args.length := by omega
      by_cases hx : ¬(0 ≤ s.args.getD a 0 ∧ s.args.getD a 0 < f'.types.length)
      · run_ok [index_map .int 0 (A2 _), Int.toNat_ofNat, (F2 _).tl, (F2 _).types, List.length_map, or_one, error_run _ hn]
        exact fun _ => ⟨fun _ => bad _ _, fun h => absurd h (by omega)⟩
      have hx := Decidable.not_not.1 hx
      run_ok [index_map .int 0 (A2 _), Int.toNat_ofNat, (F2 _).tl, (F2 _).types, List.length_map, or_one, error_run _ hn,
        index_map .int 0 (F2 _).types, (D2 _).tl, index_map .int 0 (D2 _).types, hx]
      refine fun _ => ⟨fun _ => bad _ _, fun _ h5 => ⟨fun _ => bad _ _, fun h6 _ => ⟨a + 1, by omega, rfl, fun m x hm' hx' => ?_⟩⟩⟩
      by_cases h7 : m < a
      · exact hT m x h7 hx'
      · obtain rfl : m = a := by omega
        have h8 : s.args.getD m 0 = x := by rw [List.getD_eq_getElem?_getD, hx']; rfl
        refine ⟨g.types.getD m 0, ?_, ?_⟩
        · rw [← Decidable.not_not.1 h6, h8]; exact hasTy_getD (h8 ▸ hx)
        · have : m < g.types.length := by omega
          simp [this]

end CapstanVerification.Source
