import CapstanVerification.Source.DirectProfile

/-!
The direct backend's own source, tenth part: the walk of `ccam_direct_profile`, for each register that is not a
parameter, along the instructions that control can reach before the register is written.
-/

set_option maxHeartbeats 1600000

namespace CapstanVerification.Source

open Evaluator Compiler
open Compiler.Direct (reads writes Unset Initialised)

attribute [local irreducible] execs exec Ok callN

/-- The instruction at `p` was looked at: it does not read register `g` and, unless it writes it, the instructions after it are
marked. -/
def Seen5 (f : RawFunc) (vs : List Flow5) (g : Nat) (M : List Bool) (p : Int) : Prop :=
  0 ≤ p ∧ ∃ v r, vs[p.toNat]? = some v ∧ f.code[p.toNat]? = some r ∧ v.r1 ≠ g ∧ v.r2 ≠ g ∧
    (r.op = 17 → ∀ s, f.sites.find? (fun s : RawSite => decide (s.pc = p)) = some s → (g : Int) ∉ s.args) ∧
    (v.w ≠ g → (0 ≤ v.n1 → Marked M v.n1) ∧ (0 ≤ v.n2 → Marked M v.n2))

/-- The walk after `c` turns. -/
structure Trail (f : RawFunc) (vs : List Flow5) (g : Nat) (M : List Bool) (W : List Int) (c : Nat) : Prop where
  first : Marked M 0
  listed : ∀ p, Marked M p → p ∈ W
  done : ∀ (k : Nat) p, k < c → W[k]? = some p → Seen5 f vs g M p

/-- No instruction that control reaches before register `g` is written reads it. -/
def Quiet (f : RawFunc) (vs : List Flow5) (g : Nat) : Prop := ∃ M, Marked M 0 ∧ ∀ p, Marked M p → Seen5 f vs g M p

theorem Seen5.more {f vs g M M' W W' p} (H : Seen5 f vs g M p) (h : More M W M' W') : Seen5 f vs g M' p := by
  obtain ⟨h0, v, r, h1, h2, h3, h4, h5, h6⟩ := H
  exact ⟨h0, v, r, h1, h2, h3, h4, h5, fun hw => ⟨fun e => h.marks _ ((h6 hw).1 e), fun e => h.marks _ ((h6 hw).2 e)⟩⟩

theorem Trail.turn {f vs g M W c M' W' p} (H : Trail f vs g M W c) (hp : W[c]? = some p) (h : More M W M' W')
    (hd : Seen5 f vs g M' p) : Trail f vs g M' W' (c + 1) := by
  refine ⟨h.marks _ H.first, h.listed H.listed, fun k p' hk hp' => ?_⟩
  obtain ⟨l, rfl⟩ := h.list
  have hc := (List.getElem?_eq_some_iff.1 hp).1
  rw [List.getElem?_append_left (by omega)] at hp'
  by_cases hk : k < c
  · exact (H.done k p' hk hp').more h
  · obtain rfl : k = c := by omega
    rw [hp] at hp'; cases hp'; exact hd

theorem Trail.quiet {f vs g M W c} (H : Trail f vs g M W c) (hc : W.length ≤ c) : Quiet f vs g :=
  ⟨M, H.first, fun p hp => by
    obtain ⟨k, hk⟩ := List.mem_iff_getElem?.1 (H.listed p hp)
    have := (List.getElem?_eq_some_iff.1 hk).1
    exact H.done k p (by omega) hk⟩

/-- What the profile shows is what the theorem about the backend asks for. -/
theorem quiet_initialised {f : RawFunc} {vs : List Flow5} (hv : vs.length = f.code.length)
    (F : ∀ (k : Nat) r v, f.code[k]? = some r → vs[k]? = some v → FlowIs f k r v)
    (H : ∀ g : Nat, f.params ≤ g → g < f.types.length → Quiet f vs g) (hp : 0 ≤ f.params) : Initialised (decodeFunc f) := by
  intro g h1 h2 pc i hu hi
  have hlen : (decodeFunc f).code.length = f.code.length := by simp [decodeFunc]
  obtain ⟨M, m0, hM⟩ := H g (by simp only [decodeFunc] at h1; omega) (by simpa [decodeFunc] using h2)
  have at' : ∀ {pc : Nat} {i}, (decodeFunc f).code[pc]? = some i → Marked M pc → ∃ v r, FlowIs f pc r v ∧ i = decodeInstr f.sites pc r ∧
      v.r1 ≠ g ∧ v.r2 ≠ g ∧ (r.op = 17 → ∀ s, f.sites.find? (fun s : RawSite => decide (s.pc = pc)) = some s → (g : Int) ∉ s.args) ∧
      (v.w ≠ g → (0 ≤ v.n1 → Marked M v.n1) ∧ (0 ≤ v.n2 → Marked M v.n2)) := by
    intro pc i hi hm
    obtain ⟨-, v, r, q1, q2, q3, q4, q5, q6⟩ := hM _ hm
    rw [Int.toNat_ofNat] at q1 q2
    simp only [decodeFunc, List.getElem?_mapIdx, q2, Option.map_some', Option.some.injEq] at hi
    exact ⟨v, r, F _ _ _ q2 q1, hi.symm, q3, q4, q5, q6⟩
  have key : ∀ {pc : Nat}, Unset (decodeFunc f) g pc → Marked M pc ∨ f.code.length ≤ pc := by
    intro pc hu
    induction hu with
    | entry => exact .inl m0
    | @next pc i pc' _ hi hw ht ih =>
      have hl := (List.getElem?_eq_some_iff.1 hi).1
      obtain ⟨v, r, q1, rfl, q2, q3, q4, q5⟩ := at' hi (ih.resolve_right (by omega))
      have q5 := q5 fun e => hw (q1.writes g e)
      rcases q1.succs pc' ht with e | e | e
      · exact .inl (e ▸ q5.1 (by omega))
      · exact .inl (e ▸ q5.2 (by omega))
      · exact .inr e
  have hl := (List.getElem?_eq_some_iff.1 hi).1
  obtain ⟨v, r, q1, rfl, q2, q3, q4, q5⟩ := at' hi ((key hu).resolve_right (by omega))
  intro hr
  rcases q1.reads g hr with e | e | ⟨e, s, e1, e2⟩
  · exact q2 e.symm
  · exact q3 e.symm
  · exact q4 e s e1 e2

/-- Every place in the work list is a place in the function. -/
def Within (M : List Bool) (W : List Int) : Prop := ∀ p ∈ W, 0 ≤ p ∧ p < M.length

theorem visit_ok {h0 h : Heap} {m w : Nat} {M W} (H : WalkAt h0 h m w M W) (R : Within M W) (t : Int) (n : Nat) :
    Ok (callN program n "ccam_direct_visit" [.ref w, .ref m, .int t] h) fun r => ∃ M' W', WalkAt h0 r.2 m w M' W' ∧ More M W M' W' ∧
      Within M' W' ∧ (0 ≤ t → Marked M' t) := by
  refine ok_call (g := ccam_direct_visit) rfl rfl (fun n => ?_) n
  simp only [ccam_direct_visit]
  by_cases ht : 0 ≤ t
  case neg =>
    run_ok [ht]
    exact ⟨M, W, H, .refl _ _, R⟩
  by_cases hl : t < M.length
  case neg => run_ok [ht, index_map .bool false H.marks, hl]
  have h1 := H.new
  have h2 : ∀ o, listOf (h.set m o)[w]? = .ok (W.map .int) := fun o => by rw [get_set_ne h1.2.2]; exact H.work
  cases hb : M.getD t.toNat false
  · run_ok [ht, index_map .bool false H.marks, hl, hb, setIndex_ref H.marks, List.length_map, h2]
    refine ⟨_, _, H.mark t, (More.mark ⟨ht, hl⟩).1, fun p hp => ?_, (More.mark (W := W) ⟨ht, hl⟩).2⟩
    rw [List.length_set]
    rcases List.mem_append.1 hp with hp | hp
    · exact R p hp
    · rw [List.mem_singleton.1 hp]; exact ⟨ht, hl⟩
  · run_ok [ht, index_map .bool false H.marks, hl, hb]
    exact ⟨M, W, H, .refl _ _, R, marked_getD ⟨ht, hl⟩ hb⟩

/-- A loop that counts up from 0 while its condition holds, however long that takes. -/
theorem step_while {glob : String → R Val} {call : String → List Val → Heap → R (Val × Heap)} {n : Nat} {env : Env} {h : Heap}
    {rest : List Stmt} {Q : Flow × Env × Heap → Prop} {x : String} {c : Expr} {body : List Stmt} (I : Nat → Heap → Prop) (I0 : I 0 h)
    (H : ∀ (i : Nat) h, I i h → ∃ t : Bool, evalE glob call ((x, .int i) :: env) c h = .ok (.bool t, h) ∧
      (t = false → Ok (execs glob call n rest env h) Q) ∧
      (t = true → Ok (execs glob call n body ((x, .int i) :: env) h) (Left (((x, .int i) :: env) : Env).length
        fun y => (∃ v, y.1 = .ret v ∧ ∀ e, Q (.ret v, e, y.2.2)) ∨
          (y.1 = .next ∧ y.2.1 = (x, .int i) :: env ∧ I (i + 1) y.2.2)))) :
    Ok (execs glob call n (.block [.decl x (.int 0), .loop c body [.update (.var x) .add (.int 1)]] :: rest) env h) Q := by
  refine step_block (step_decl (v := .int 0) (h' := h) (by simp only [evalE]) ?_)
  rw [execs_cons, exec_loop, ok_andThen]
  refine ok_loop (fun e h' => ∃ i : Nat, e = (x, .int i) :: env ∧ I i h') ?_ _ _ _ ⟨0, rfl, I0⟩
  rintro _ h1 ⟨i, rfl, p⟩
  obtain ⟨t, h2, h3, h4⟩ := H i h1 p
  rw [h2, ok_ok]
  refine ⟨fun e => ?_, fun e => ?_⟩
  · simp only [Val.bool.injEq] at e
    run_ok [Nat.add_sub_cancel_left]
    exact h3 e
  · simp only [Val.bool.injEq] at e
    rw [ok_leave]
    refine (h4 e).mono ?_
    rintro ⟨fl, e2, h5⟩ a
    rw [left_eq] at a ⊢
    simp only at a
    rcases a with ⟨v, rfl, a⟩ | ⟨rfl, e1, a3⟩
    · exact a _
    · simp only [e1]
      run_ok []
      exact fun _ => ⟨i + 1, rfl, a3⟩

/-- The body of the loop over the registers. -/
def walkStmts : List Stmt := nthInside (nthInside ccam_direct_profile.body 2) 1

/-- The last statement of a turn: go on to the instructions after this one. -/
def walkLast : List Stmt := (nthInside (nthInside walkStmts 4) 1).drop 3

def walkEnv (a fl g : Nat) : Env := [("reg", .int g), ("flow", .ref fl), ("fn", .ref a)]

theorem flow_field {h : Heap} {b : Nat} {v : Flow5} (e : h[b]? = some (flowObj v)) :
    fieldOf h[b]? "read_first" = .ok (.int v.r1) ∧ fieldOf h[b]? "read_second" = .ok (.int v.r2) ∧
    fieldOf h[b]? "write_register" = .ok (.int v.w) ∧ fieldOf h[b]? "next_first" = .ok (.int v.n1) ∧
    fieldOf h[b]? "next_second" = .ok (.int v.n2) := by
  rw [e]; exact ⟨rfl, rfl, rfl, rfl, rfl⟩

theorem walk_ok {h : Heap} {a fl g : Nat} {q : Places} {f : RawFunc} {vs : List Flow5} (I : FuncIs h a q f)
    (hv : vs.length = f.code.length) (V : Holds h fl (vs.map flowObj)) (B : BodyOk fs f) {n : Nat} (hn : 1 ≤ n) :
    Ok (execs (globVal program n) (callN program n) n walkStmts (walkEnv a fl g) h)
      (Left (walkEnv a fl g).length fun y => (y.1 = .ret (.str "uninitialised_register") ∧ Grows h y.2.2) ∨
        y.1 = .next ∧ y.2.1 = walkEnv a fl g ∧ Grows h y.2.2 ∧ Quiet f vs g) := by
  have hn0 : 0 < n := hn
  simp only [walkStmts, nthInside, Stmt.inside, ccam_direct_profile, List.getD_cons_succ, List.getD_cons_zero, walkEnv]
  have hvl : (vs.map flowObj).length = vs.length := by simp
  refine step_decl (v := .ref h.length) (h' := h ++ [.list []]) (by ev []) ?_
  refine step_for vs.length (fun i h' => Grows h h' ∧ listOf h'[h.length]? = .ok ((List.replicate i false).map .bool))
    ⟨grows_append _ _, by rw [holds_new]; rfl⟩ (fun i h' hi H => ?_) (fun i h' hi H => ?_) (fun h1 H => ?_)
  · obtain ⟨xs, e1, e2⟩ := (V.grow H.1).len
    ev [e1, e2, hvl]; simp
  · run_ok [H.2]
    refine .inr ⟨.inl trivial, H.1.set (Nat.le_refl _) _, ?_⟩
    rw [holds_set (listOf_ok H.2)]; simp [listOf, List.replicate_succ']
  obtain ⟨G1, hm⟩ := H
  have hml := lt_of_holds (listOf_ok hm)
  have hle := G1.length
  refine step_decl (v := .ref h1.length) (h' := h1 ++ [.list []]) (by ev []) ?_
  have W0 : WalkAt h (h1 ++ [.list []]) h.length h1.length (List.replicate vs.length false) [] :=
    ⟨G1.put _, by rw [holds_append (listOf_ok hm)]; rfl, by rw [holds_new]; rfl, by omega, by omega, by omega⟩
  refine step_call (by ev []) (visit_ok W0 (fun _ h => by simp at h) 0 n) ?_
  rintro _ h2 ⟨M0, W1, H1, m1, R1, mk⟩
  have hM0 : M0.length = vs.length := by rw [m1.length, List.length_replicate]
  refine step_while (fun c h' => ∃ M W, WalkAt h h' h.length h1.length M W ∧ M.length = vs.length ∧ Within M W ∧ Trail f vs g M W c)
    ⟨M0, W1, H1, hM0, R1, mk (by decide), m1.listed (fun p hp => ?_), by omega⟩ (fun c h3 H => ?_)
  · have h4 := hp.2
    rw [List.getElem?_replicate] at h4; split at h4 <;> simp at h4
  obtain ⟨M, W, H, hM, R, T⟩ := H
  refine ⟨decide (c < W.length), by ev [H.work, List.length_map]; simp, fun hc => ?_, fun hc => ?_⟩
  · rw [execs_nil, ok_ok, left_eq]
    exact .inr ⟨rfl, rfl, H.grows, T.quiet (by simpa using hc)⟩
  have hc : c < W.length := by simpa using hc
  obtain ⟨p, hp⟩ : ∃ p, W[c]? = some p := ⟨_, List.getElem?_eq_getElem hc⟩
  obtain ⟨p0, pl⟩ := R p (List.mem_of_getElem? hp)
  obtain ⟨k, rfl⟩ : ∃ k : Nat, p = k := ⟨p.toNat, by omega⟩
  have hk : k < vs.length := by omega
  obtain ⟨r, hr⟩ : ∃ r, f.code[k]? = some r := ⟨_, List.getElem?_eq_getElem (by omega)⟩
  have hw : ∀ {h'}, listOf h'[h1.length]? = .ok (W.map .int) → getIndex h' (.ref h1.length) (.int c) = .ok (.int k) := fun e => by
    rw [index_map .int 0 e, if_pos (by omega), Int.toNat_ofNat, List.getD_eq_getElem?_getD, hp]; rfl
  obtain ⟨b, b1, b2⟩ := V.at (i := k) (by simpa using hk)
  replace b1 : getIndex h3 (.ref fl) (.int k) = .ok (.ref b) := by
    obtain ⟨as, e1, -⟩ := V
    simpa only [getIndex, getList, e1, H.grows _ _ e1] using b1
  rw [List.getElem_map] at b2
  have F : ∀ {h'}, Grows h h' → _ := fun G => flow_field (G _ _ b2)
  obtain ⟨f1, f2, f3, f4, -⟩ := F H.grows
  obtain ⟨j1, J⟩ := index_ins (I.grow H.grows) hr
  refine step_decl (v := .ref b) (h' := h3) (by ev [hw H.work, b1]) ?_
  by_cases hr1 : vs[k].r1 = g ∨ vs[k].r2 = g
  · refine step_then (by ev [f1, f2]; rcases hr1 with e | e <;> simp [e]) ?_
    run_ok []
    exact .inl ⟨_, rfl, fun e => .inl ⟨rfl, H.grows⟩⟩
  obtain ⟨n1, n2⟩ := not_or.1 hr1
  refine step_skip (by ev [f1, f2]; simp [n1, n2]) ?_
  generalize hQ : Left _ _ = Q
  have rest : (r.op = 17 → ∀ s, f.sites.find? (fun s : RawSite => decide (s.pc = (k : Int))) = some s → (g : Int) ∉ s.args) →
      Ok (execs (globVal program n) (callN program n) n walkLast (("ins", .ref b) :: ("cursor", .int c) ::
        ("work", .ref h1.length) :: ("seen", .ref h.length) :: walkEnv a fl g) h3) Q := by
    intro hcall
    simp only [walkLast, walkStmts, nthInside, Stmt.inside, ccam_direct_profile, List.getD_cons_succ, List.getD_cons_zero,
      List.drop_succ_cons, List.drop_zero, walkEnv]
    have seen : ∀ {M'}, (vs[k].w ≠ g → (0 ≤ vs[k].n1 → Marked M' vs[k].n1) ∧ (0 ≤ vs[k].n2 → Marked M' vs[k].n2)) →
        Seen5 f vs g M' k := fun h => ⟨p0, vs[k], r, List.getElem?_eq_getElem hk, hr, n1, n2, hcall, h⟩
    subst hQ
    by_cases hwr : vs[k].w = g
    · refine step_skip (by ev [f3, hwr]) ?_
      fin
      exact .inr ⟨trivial, trivial, M, W, H, hM, R, T.turn hp (.refl _ _) (seen fun h => absurd hwr h)⟩
    refine step_then (by ev [f3, hwr]) ?_
    refine step_call (by ev [f4]) (visit_ok H R _ n) ?_
    rintro _ h4 ⟨M2, W2, H2, m2, R2, k2⟩
    refine step_call (by ev [(F H2.grows).2.2.2.2]) (visit_ok H2 R2 _ n) ?_
    rintro _ h5 ⟨M3, W3, H3, m3, R3, k3⟩
    fin
    exact .inr ⟨trivial, trivial, M3, W3, H3, by rw [m3.length, m2.length, hM], R3,
      T.turn hp (m2.trans m3) (seen fun _ => ⟨fun h => m3.marks _ (k2 h), k3⟩)⟩
  simp only [walkLast, walkStmts, nthInside, Stmt.inside, ccam_direct_profile, List.getD_cons_succ, List.getD_cons_zero,
      List.drop_succ_cons, List.drop_zero, walkEnv] at rest
  by_cases h17 : r.op = 17
  · obtain ⟨s, hs, hpc⟩ := B.sites.all k r hr h17
    obtain ⟨s', hs'⟩ : ∃ s', f.sites.find? (fun s : RawSite => decide (s.pc = (k : Int))) = some s' := by
      rw [← Option.isSome_iff_exists, List.find?_isSome]; exact ⟨s, hs, by simpa using hpc⟩
    refine step_then (by ev [(I.grow H.grows).il, hw H.work, j1, J.op, h17, g_op_call hn0]) ?_
    refine step_decl_call (by ev [hw H.work]) (direct_site_ok (I.grow H.grows) hs' n) ?_
    rintro _ h4 ⟨e4, b', rfl, HS⟩
    simp only at e4; subst h4
    obtain ⟨al, a1, a2⟩ := (HS _ (I.grow H.grows)).args
    refine step_for s'.args.length (fun i h' => h3 = h' ∧ ∀ j : Nat, j < i → s'.args[j]? ≠ some (g : Int)) ⟨rfl, by omega⟩
      (fun i h' hi H' => ?_) (fun i h' hi H' => ?_) (fun h' H' => ?_)
    · obtain ⟨rfl, -⟩ := H'
      ev [a1, a2, List.length_map]; simp
    · obtain ⟨rfl, H'⟩ := H'
      have e1 : getIndex h3 (.ref al) (.int i) = .ok (.int s'.args[i]) := by
        rw [index_map .int 0 a2, if_pos (by omega), Int.toNat_ofNat, List.getD_eq_getElem?_getD, List.getElem?_eq_getElem hi]; rfl
      by_cases hg : s'.args[i] = g
      · refine step_then (by ev [a1, e1, hg]) ?_
        run_ok []
        subst hQ
        exact .inl ⟨_, rfl, fun e => .inl ⟨_, rfl, fun e => .inl ⟨rfl, H.grows⟩⟩⟩
      · refine step_skip (by ev [a1, e1, hg]) ?_
        fin
        refine .inr ⟨.inl trivial, trivial, trivial, fun j hj => ?_⟩
        by_cases hj' : j < i
        · exact H' j hj'
        · obtain rfl : j = i := by omega
          rw [List.getElem?_eq_getElem hi]; simpa using hg
    obtain ⟨rfl, H'⟩ := H'
    fin
    refine rest fun _ s hs hg => ?_
    rw [hs'] at hs; cases hs
    obtain ⟨j, hj⟩ := List.mem_iff_getElem?.1 hg
    exact H' j (List.getElem?_eq_some_iff.1 hj).1 hj
  · refine step_skip (by ev [(I.grow H.grows).il, hw H.work, j1, J.op, h17, g_op_call hn0]) ?_
    exact rest fun h => absurd h h17

/-- **The profile.** If `ccam_direct_profile` accepts a function, no path reads a register before something wrote it. -/
theorem profile_ok {h : Heap} {a : Nat} {q : Places} {f : RawFunc} (I : FuncIs h a q f) (B : BodyOk fs f)
    (h18 : ∀ r ∈ f.code, r.op ≠ 18) (hp : 0 ≤ f.params ∧ f.params ≤ f.types.length) (n : Nat) :
    Ok (callN program n "ccam_direct_profile" [.ref a] h) fun x => Grows h x.2 ∧ ∃ s, x.1 = .str s ∧ (s = "" → Initialised (decodeFunc f)) := by
  refine ok_call_more (g := ccam_direct_profile) 1 rfl rfl (fun n hn => ?_) n
  have hn0 : 1 ≤ n := hn
  simp only [ccam_direct_profile]
  have hfl : ∀ {h'}, Grows (h ++ [.list []]) h' → Grows h h' := (grows_append h _).trans
  refine step_decl (v := .ref h.length) (h' := h ++ [.list []]) (by ev []) ?_
  refine step_for f.code.length (Notes f h h.length)
    ⟨grows_append _ _, [], rfl, ⟨[], holds_new _ _ _, rfl⟩, by simp⟩ (fun pc h' hi N => ?_) (fun pc h' hi N => ?_) (fun h1 N => ?_)
  · have I1 := I.grow N.grows
    ev [I1.il, I1.code.list, List.length_map, I1.code.length]; simp
  · refine (notes_round N (Nat.le_refl _) I (List.getElem?_eq_getElem hi) B (h18 _ (List.getElem_mem hi)) hn0).mono ?_
    rintro ⟨fl, e, h2⟩ H
    exact .inr ⟨.inl H.1, H.2.1, H.2.2⟩
  obtain ⟨vs, v1, v2, v3⟩ := N.notes
  refine step_from f.params.toNat f.types.length (fun g h' => Grows h1 h' ∧ ∀ g' : Nat, f.params ≤ g' → g' < g → Quiet f vs g')
    (by omega) (by ev [(I.grow N.grows).params]; rw [Int.toNat_of_nonneg hp.1]) ⟨.refl _, by omega⟩ (fun g h' hi H => ?_) (fun g h' hi H => ?_)
    (fun h' H => ?_)
  · have I1 := I.grow (N.grows.trans H.1)
    ev [I1.tl, I1.types, List.length_map]; simp
  · refine (walk_ok (I.grow (N.grows.trans H.1)) v1 (v2.grow H.1) B hn0).mono ?_
    rintro ⟨fl, e, h2⟩ H2
    rcases H2 with ⟨rfl, H2⟩ | ⟨rfl, h5, H2, H3⟩
    · exact .inl ⟨_, rfl, fun _ => ⟨N.grows.trans (H.1.trans H2), _, rfl, fun e => absurd e (by decide)⟩⟩
    · refine .inr ⟨.inl rfl, h5, H.1.trans H2, fun g' h3 h4 => ?_⟩
      by_cases e : g' < g
      · exact H.2 g' h3 e
      · obtain rfl : g' = g := by omega
        exact H3
  · run_ok []
    exact ⟨N.grows.trans H.1, _, rfl, fun _ => quiet_initialised v1 v3 (fun g h3 h4 => H.2 g h3 h4) hp.1⟩

end CapstanVerification.Source
