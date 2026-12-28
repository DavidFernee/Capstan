import CapstanVerification.Source.DirectElf

/-!
The direct backend's own source, eighth part: the linker, which fills in the distances.
-/

set_option maxHeartbeats 1600000

namespace CapstanVerification.Source

open Evaluator Compiler
open Compiler.Direct (Byte bytes le16 le32 le64 n32 le64n)

attribute [local irreducible] execs exec Ok callN

theorem fits' {x : Int} (h1 : -(2 ^ 62) ≤ x) (h2 : x ≤ 2 ^ 62) : fit x = .ok (.int x) := by
  unfold fit; rw [if_pos ⟨by unfold intMin; omega, by unfold intMax; omega⟩]

/-! ### A distance -/

theorem g_rel32_limit {n : Nat} (hn : 0 < n) : globVal program n "NATIVE_REL32_IMAGE_LIMIT" = .ok (.int 4294967296) := glob_int rfl hn

theorem lowInt4 (v : Int) : lowInt v 4 = le32 (BitVec.ofInt 32 v) := by
  simp only [lowInt, List.range_succ, List.range_zero, le32, List.nil_append, List.map_append, List.map_cons, List.map_nil,
    List.cons_append, List.cons.injEq, and_true]
  refine ⟨?_, ?_, ?_, ?_⟩ <;> apply BitVec.eq_of_toNat_eq <;>
    simp only [BitVec.toNat_ofInt, BitVec.extractLsb'_toNat, Nat.shiftRight_eq_div_pow] <;> omega

/-- `native_rel32_encode(next, target)` -/
theorem rel32_ok (next target : Nat) (h1 : next < 2 ^ 31) (h2 : target < 2 ^ 31) (h : Heap) (n : Nat) :
    Ok (callN program n "native_rel32_encode" [.int next, .int target] h) (Gives h fun bs => bs = Direct.rel32 next target) := by
  refine ok_call_more (g := native_rel32_encode) 1 rfl rfl (fun n hn => ?_) n
  simp only [native_rel32_encode]
  refine step_decl (by ev []) ?_
  have G : Grows h (h ++ [.list []]) := grows_append h _
  have hc : (h ++ [Obj.list []])[h.length]? = some (.list []) := holds_new _ _ _
  generalize h ++ [Obj.list []] = h0 at G hc ⊢
  refine step_skip (by ev [g_rel32_limit hn]; cond_eq) ?_
  refine step_decl (v := .int ((target : Int) - next)) (by ev [fits' (x := (target : Int) - next) (by omega) (by omega)]) ?_
  refine step_skip (by ev [fits' (x := 0 - 2147483648) (by decide) (by decide)]; cond_eq) ?_
  have last : ∀ D : Int, 0 ≤ D → D < 4294967296 → BitVec.ofInt 32 D = BitVec.ofInt 32 ((target : Int) - next) →
      Ok (execs (globVal program n) (callN program n) n (native_rel32_encode.body.drop 5)
        [("displacement", .int D), ("bytes", .ref h.length), ("next_ip", .int next), ("target", .int target)] h0)
        (Returned (Gives h fun bs => bs = Direct.rel32 next target)) := by
    intro D h3 h4 h5
    simp only [native_rel32_encode, List.drop_succ_cons, List.drop_zero]
    have S := Sink.of ⟨_, hc⟩
    refine step_loop 0 4 (fun i e h' => e = [("displacement", .int (D / 256 ^ i)), ("bytes", .ref h.length), ("next_ip", .int next),
        ("target", .int target)] ∧ Adds h.length (lowInt D i) h0 h') (by decide) (by ev []) ⟨by simp, by simpa [lowInt] using Adds.refl _ _⟩
      (by rintro _ _ _ ⟨rfl, -⟩; rfl) ?_ ?_ ?_
    · rintro i _ h' hi ⟨rfl, -⟩
      ev []; cond_eq
    · rintro i _ h' hi ⟨rfl, A⟩
      have h6 : 0 ≤ D / 256 ^ i := Int.ediv_nonneg h3 (Int.pow_nonneg (by decide))
      have h7 : D / 256 ^ i ≤ D := Int.ediv_le_self _ h3
      have e1 : (D / 256 ^ i).tmod 256 = D / 256 ^ i % 256 := Int.tmod_eq_emod_of_nonneg h6
      have e2 : (D / 256 ^ i).tdiv 256 = D / 256 ^ (i + 1) := by rw [div_step D (by omega), Int.tdiv_eq_ediv_of_nonneg h6]
      refine S.push (b := BitVec.ofInt 8 (D / 256 ^ i)) rfl ?_ A fun h2 A => ?_
      · ev [Int.reduceEq, e1, fits (x := D / 256 ^ i % 256) (by omega) (by omega)]
        simp only [byteVal, BitVec.toNat_ofInt, Except.ok.injEq, Prod.mk.injEq, Val.int.injEq, and_true]; omega
      refine step_assign (v := .int (D / 256 ^ (i + 1))) (h' := h2) ?_ rfl ?_
      · have : D / 256 ^ (i + 1) ≤ D := Int.ediv_le_self _ h3
        have : 0 ≤ D / 256 ^ (i + 1) := Int.ediv_nonneg h3 (Int.pow_nonneg (by decide))
        ev [Int.reduceEq, e2, fits' (x := D / 256 ^ (i + 1)) (by omega) (by omega)]
      fin
      exact .inr ⟨.inl trivial, _, rfl, rfl, A.eq (by simp [lowInt, List.range_succ])⟩
    · rintro _ h' ⟨rfl, A⟩
      run_ok []
      refine gives_new (A.grows G (Nat.le_refl _)) fun _ => ⟨Nat.le_refl _, _, A.code _ hc, ?_⟩
      rw [Direct.rel32, ← h5, lowInt4]
  simp only [native_rel32_encode, List.drop_succ_cons, List.drop_zero] at last
  by_cases h3 : target < next
  · refine step_then (by ev []; cond_eq) ?_
    refine step_update (w := .int ((target : Int) - next + 4294967296)) rfl (by ev [])
      (by ev [fits' (x := (target : Int) - next + 4294967296) (by omega) (by omega)]) rfl ?_
    fin
    exact last _ (by omega) (by omega) (by apply BitVec.eq_of_toNat_eq; simp only [BitVec.toNat_ofInt]; omega)
  · refine step_skip (by ev []; cond_eq) ?_
    exact last _ (by omega) (by omega) rfl

/-! ### What the linker computes -/

/-- The place of the label `id`: that of the last symbol with this number, or -1. -/
def look (id : Nat) : List (Nat × Nat) → Int := List.foldl (fun t s => if s.1 = id then s.2 else t) (-1)

theorem look_mem {id : Nat} {Y : List (Nat × Nat)} (h : 0 ≤ look id Y) : (id, (look id Y).toNat) ∈ Y := by
  have : ∀ (Y Y' : List (Nat × Nat)) (t : Int), (0 ≤ t → (id, t.toNat) ∈ Y') → 0 ≤ Y.foldl (fun t s => if s.1 = id then (s.2 : Int) else t) t →
      (id, (Y.foldl (fun t s => if s.1 = id then (s.2 : Int) else t) t).toNat) ∈ Y' ++ Y := by
    intro Y
    induction Y with
    | nil => intro Y' t h1 h2; simpa using h1 h2
    | cons s Y ih =>
      intro Y' t h1 h2
      have := ih (Y' ++ [s]) _ (fun h3 => ?_) h2
      · simpa using this
      · by_cases e : s.1 = id
        · subst e; simp
        · simp only [e, if_false] at h3 ⊢
          simp [h1 h3]
  simpa using this Y [] (-1) (by simp) h

theorem look_snoc (id : Nat) (Y : List (Nat × Nat)) (s : Nat × Nat) : look id (Y ++ [s]) = if s.1 = id then (s.2 : Int) else look id Y := by
  simp [look]

/-- The code with the distances filled in, for labels at `sym`. -/
def filled (sym : Nat → Nat) : Nat → List Tok → List Byte
  | _, [] => []
  | pos, .byte b :: r => b :: filled sym (pos + 1) r
  | pos, .rel id :: r => Direct.rel32 (pos + 4) (sym id) ++ filled sym (pos + 4) r

/-- Bytes written over a list from place `p`. -/
def over (l : List Byte) (p : Nat) : List Byte → List Byte
  | [] => l
  | b :: bs => over (l.set p b) (p + 1) bs

theorem over_length : ∀ (bs l : List Byte) (p : Nat), (over l p bs).length = l.length
  | [], _, _ => rfl
  | b :: bs, l, p => by rw [over, over_length bs]; simp

theorem over_snoc : ∀ (bs l : List Byte) (p : Nat) (b : Byte), over l p (bs ++ [b]) = (over l p bs).set (p + bs.length) b
  | [], _, _, _ => rfl
  | c :: bs, l, p, b => by
    rw [List.cons_append, over, over_snoc bs, over, List.length_cons, show p + 1 + bs.length = p + (bs.length + 1) by omega]

theorem over_mid : ∀ (bs Z A B : List Byte), Z.length = bs.length → over (A ++ (Z ++ B)) A.length bs = A ++ (bs ++ B)
  | [], [], _, _, _ => rfl
  | b :: bs, z :: Z, A, B, h => by
    have := over_mid bs Z (A ++ [b]) B (by simpa using h)
    simpa [over] using this

def patch (sym : Nat → Nat) (l : List Byte) (f : Nat × Nat) : List Byte := over l f.1 (Direct.rel32 (f.1 + 4) (sym f.2))

theorem patch_all (sym : Nat → Nat) : ∀ (T : List Tok) (A : List Byte),
    (fixes A.length T).foldl (patch sym) (A ++ zeroed T) = A ++ filled sym A.length T
  | [], _ => rfl
  | .byte b :: T, A => by
    have := patch_all sym T (A ++ [b])
    simpa [fixes, zeroed, filled] using this
  | .rel id :: T, A => by
    have := patch_all sym T (A ++ Direct.rel32 (A.length + 4) (sym id))
    have h4 : (Direct.rel32 (A.length + 4) (sym id)).length = 4 := rfl
    rw [List.length_append, h4] at this
    simp only [fixes, zeroed, filled, List.foldl_cons]
    rw [patch, over_mid _ _ _ _ (by rfl), ← List.append_assoc, this, List.append_assoc]

/-! ### Reading the lists of the backend -/

theorem Holds.grow {h h' : Heap} {p : Nat} {l : List Obj} (G : Grows h h') (H : Holds h p l) : Holds h' p l :=
  H.keep (fun o => G p o) fun a o e _ => G a o e

theorem Holds.at {h : Heap} {p : Nat} {l : List Obj} (H : Holds h p l) {i : Nat} (hi : i < l.length) :
    ∃ a, getIndex h (.ref p) (.int i) = .ok (.ref a) ∧ h[a]? = some l[i] := by
  obtain ⟨as, h1, h2⟩ := H
  have hl : as.length = l.length := by simpa using congrArg List.length h2
  refine ⟨as.getD i 0, ?_, ?_⟩
  · rw [index_map .ref 0 (l := as) (by rw [h1]; rfl), if_pos (by omega), Int.toNat_ofNat]
  · have := congrArg (·[i]?) h2
    simpa [hi, hl] using this

theorem Holds.len {h : Heap} {p : Nat} {l : List Obj} (H : Holds h p l) : ∃ xs, listOf h[p]? = .ok xs ∧ xs.length = l.length := by
  obtain ⟨as, h1, h2⟩ := H
  exact ⟨as.map .ref, by rw [h1]; rfl, by simpa using congrArg List.length h2⟩

theorem sym_at {h : Heap} {p : Nat} {Y : List (Nat × Nat)} (H : Holds h p (Y.map symObj)) {i : Nat} (hi : i < Y.length) :
    ∃ a, getIndex h (.ref p) (.int i) = .ok (.ref a) ∧ fieldOf h[a]? "id" = .ok (.int Y[i].1) ∧
      fieldOf h[a]? "offset" = .ok (.int Y[i].2) := by
  obtain ⟨a, h1, h2⟩ := H.at (i := i) (by simpa using hi)
  rw [List.getElem_map] at h2
  exact ⟨a, h1, by rw [h2]; rfl, by rw [h2]; rfl⟩

theorem fix_at {h : Heap} {p : Nat} {F : List (Nat × Nat)} (H : Holds h p (F.map fixObj)) {i : Nat} (hi : i < F.length) :
    ∃ a, getIndex h (.ref p) (.int i) = .ok (.ref a) ∧ fieldOf h[a]? "field" = .ok (.int F[i].1) ∧
      fieldOf h[a]? "symbol" = .ok (.int F[i].2) := by
  obtain ⟨a, h1, h2⟩ := H.at (i := i) (by simpa using hi)
  rw [List.getElem_map] at h2
  exact ⟨a, h1, by rw [h2]; rfl, by rw [h2]; rfl⟩

theorem take_snoc {α : Type} {F : List α} {i : Nat} (hi : i < F.length) : F.take (i + 1) = F.take i ++ [F[i]] := by
  rw [List.take_succ, List.getElem?_eq_getElem hi]; rfl

theorem flat4 {α β : Type} (g : α → List β) (hg : ∀ a, (g a).length = 4) : ∀ (F : List α) (i j : Nat) (hi : i < F.length), j < 4 →
    (F.flatMap g)[i * 4 + j]? = (g F[i])[j]?
  | a :: F, 0, j, _, hj => by
    simp only [List.flatMap_cons, Nat.zero_mul, Nat.zero_add, List.getElem_cons_zero]
    rw [List.getElem?_append_left (by rw [hg]; exact hj)]
  | a :: F, i + 1, j, hi, hj => by
    simp only [List.flatMap_cons, List.getElem_cons_succ]
    rw [List.getElem?_append_right (by rw [hg]; omega), hg, show (i + 1) * 4 + j - 4 = i * 4 + j by omega]
    exact flat4 g hg F i j (by simpa using hi) hj

/-- The bytes of the distance of a fixup. -/
def distance (Y : List (Nat × Nat)) (f : Nat × Nat) : List Byte := Direct.rel32 (f.1 + 4) (look f.2 Y).toNat

/-- The linker's answer when it refuses. -/
macro "refuse" G:term : tactic => `(tactic| (run_ok []; exact gives_new $G (fun h => by cases h)))

/-- **The linker.** If it succeeds, the labels have different numbers, every distance has a label, and the result is the
code with the distances to those labels. -/
theorem link_ok {h : Heap} {c s x : Nat} {T : List Tok} {Y : List (Nat × Nat)} (hc : h[c]? = some (.list ((zeroed T).map byteVal)))
    (HS : Holds h s (Y.map symObj)) (HX : Holds h x ((fixes 0 T).map fixObj)) (n : Nat) :
    Ok (callN program n "native_link_image" [.ref c, .ref s, .ref x] h)
      (Gives h fun bs => (∀ (a b : Nat) (sa sb : Nat × Nat), a < b → Y[a]? = some sa → Y[b]? = some sb → sa.1 ≠ sb.1) ∧
        (∀ f ∈ fixes 0 T, (f.2, (look f.2 Y).toNat) ∈ Y) ∧ bs = filled (fun id => (look id Y).toNat) 0 T) := by
  have hp := patch_all (fun id => (look id Y).toNat) T []
  simp only [List.nil_append, List.length_nil] at hp
  rw [← hp]
  clear hp
  generalize hF : fixes 0 T = F at HX ⊢
  generalize zeroed T = l at hc ⊢
  refine ok_call (g := native_link_image) rfl rfl (fun n => ?_) n
  simp only [native_link_image]
  refine step_decl (by ev []) ?_
  have G : Grows h (h ++ [.list []]) := grows_append h _
  have ho : (h ++ [Obj.list []])[h.length]? = some (.list []) := holds_new _ _ _
  generalize h ++ [Obj.list []] = h1 at G ho ⊢
  have hcl : ∀ {h'}, Grows h h' → listOf h'[c]? = .ok (l.map byteVal) := fun G => by rw [G _ _ hc]; rfl
  refine step_decl (by ev [hcl G, List.length_map]) ?_
  obtain ⟨xs, hs1, hs2⟩ := (HS.grow G).len
  obtain ⟨ys, hx1, hx2⟩ := (HX.grow G).len
  rw [List.length_map] at hs2 hx2
  by_cases ht : 1 ≤ l.length ∧ l.length ≤ 1048576 ∧ Y.length ≤ 256 ∧ F.length ≤ 1024
  case neg =>
    refine step_then (by ev [hs1, hx1, hs2, hx2]; cond_eq) ?_
    refuse G
  refine step_skip (by ev [hs1, hx1, hs2, hx2]; cond_eq) ?_
  refine step_for l.length (fun _ h' => h' = h1) rfl (fun i h' hi e => ?_) (fun i h' hi e => ?_) (fun h' e => ?_)
  · ev []; cond_eq
  · subst e
    refine step_skip (by ev [byte_index (hcl G) hi, byte_lt, byte_gt]) ?_
    fin
    exact .inr ⟨.inl trivial, trivial, trivial⟩
  subst e
  -- The numbers of the labels are different, and their places are inside the code.
  refine step_for Y.length (fun i h1 => h1 = h' ∧ (∀ (a b : Nat) (sa sb : Nat × Nat), a < b → b < i → Y[a]? = some sa → Y[b]? = some sb → sa.1 ≠ sb.1) ∧
      ∀ s ∈ Y.take i, s.2 < l.length) ⟨rfl, by omega, by simp⟩
    (fun i h1 hi e => ?_) (fun i h1 hi e => ?_) (fun h1 e => ?_)
  · obtain ⟨rfl, -⟩ := e
    ev [hs1, hs2]; cond_eq
  · obtain ⟨rfl, e1, e2⟩ := e
    obtain ⟨a, r1, r2, r3⟩ := sym_at (HS.grow G) hi
    by_cases h3 : Y[i].2 < l.length
    case neg =>
      refine step_then (by ev [r1, r2, r3]; cond_eq) ?_
      run_ok []
      exact .inl ⟨_, rfl, fun e => gives_new G (fun h => by cases h)⟩
    refine step_skip (by ev [r1, r2, r3]; cond_eq) ?_
    refine step_for i (fun j h2 => h2 = h1 ∧ ∀ (a : Nat) (ha : a < Y.length), a < j → Y[a].1 ≠ Y[i].1) ⟨rfl, by omega⟩
      (fun j h2 hj e => ?_) (fun j h2 hj e => ?_) (fun h2 e => ?_)
    · ev []; cond_eq
    · obtain ⟨rfl, e3⟩ := e
      obtain ⟨b, q1, q2, q3⟩ := sym_at (HS.grow G) (i := j) (by omega)
      by_cases h4 : Y[i].1 = Y[j].1
      · refine step_then (by ev [r1, r2, q1, q2, h4]) ?_
        run_ok []
        exact .inl ⟨_, rfl, fun e => .inl ⟨_, rfl, fun e => gives_new G (fun h => by cases h)⟩⟩
      · refine step_skip (by ev [r1, r2, q1, q2]; cond_eq) ?_
        fin
        refine .inr ⟨.inl trivial, trivial, trivial, fun a ha h5 => ?_⟩
        rcases Nat.lt_succ_iff_lt_or_eq.1 h5 with h6 | rfl
        · exact e3 a ha h6
        · exact fun e => h4 e.symm
    · obtain ⟨rfl, e3⟩ := e
      fin
      refine .inr ⟨.inl trivial, trivial, trivial, fun a b sa sb h5 h6 h7 h8 => ?_, fun s hs => ?_⟩
      · rcases Nat.lt_succ_iff_lt_or_eq.1 h6 with h9 | rfl
        · exact e1 a b sa sb h5 h9 h7 h8
        · obtain ⟨p1, rfl⟩ := List.getElem?_eq_some_iff.1 h7
          obtain ⟨p2, rfl⟩ := List.getElem?_eq_some_iff.1 h8
          exact e3 a p1 h5
      · rw [List.take_succ, List.getElem?_eq_getElem hi] at hs
        rcases List.mem_append.1 hs with hs | hs
        · exact e2 s hs
        · simp only [Option.toList_some, List.mem_singleton] at hs; subst hs; exact h3
  obtain ⟨rfl, e1, e2⟩ := e
  rw [List.take_length] at e2
  replace e1 : ∀ (a b : Nat) (sa sb : Nat × Nat), a < b → Y[a]? = some sa → Y[b]? = some sb → sa.1 ≠ sb.1 := fun a b sa sb h1 h2 h3 =>
    e1 a b sa sb h1 (List.getElem?_eq_some_iff.1 h3).1 h2 h3
  -- The bytes of the distances.
  refine step_decl (by ev []) ?_
  have G2 : Grows h1 (h1 ++ [.list []]) := grows_append h1 _
  have hq : (h1 ++ [Obj.list []])[h1.length]? = some (.list []) := holds_new _ _ _
  generalize h1 ++ [Obj.list []] = h2 at G2 hq ⊢
  have gs := G.size
  have hol := lt_of_holds ho
  have S := Sink.of ⟨_, hq⟩
  have GA : ∀ {bs h'}, Adds h1.length bs h2 h' → Grows h h' := fun A => A.grows (G.trans G2) gs
  refine step_for F.length (fun i h' => Adds h1.length ((F.take i).flatMap (distance Y)) h2 h' ∧
      ∀ f ∈ F.take i, f.1 + 4 ≤ l.length ∧ 0 ≤ look f.2 Y)
    ⟨by simpa using Adds.refl _ _, by simp⟩ (fun i h' hi e => ?_) (fun i h' hi e => ?_) (fun h3 e => ?_)
  · obtain ⟨ys, hx1, hx2⟩ := (HX.grow (GA e.1)).len
    rw [List.length_map] at hx2
    ev [hx1, hx2]; cond_eq
  · obtain ⟨A, e3⟩ := e
    have G3 := GA A
    obtain ⟨a, r1, r2, r3⟩ := fix_at (HX.grow G3) hi
    refine step_decl (by ev [r1, r2]) ?_
    by_cases h4 : F[i].1 + 4 ≤ l.length
    case neg =>
      refine step_then (by ev [fits' (x := (l.length : Int) - 4) (by omega) (by omega)]; cond_eq) ?_
      run_ok []
      exact .inl ⟨_, rfl, fun e => gives_new G3 (fun h => by cases h)⟩
    refine step_skip (by ev [fits' (x := (l.length : Int) - 4) (by omega) (by omega)]; cond_eq) ?_
    refine step_for i (fun _ h4 => h4 = h') rfl (fun j h4 hj e => ?_) (fun j h4 hj e => ?_) (fun h4 e => ?_)
    · ev []; cond_eq
    · subst e
      obtain ⟨b, q1, q2, q3⟩ := fix_at (HX.grow G3) (i := j) (by omega)
      have hj1 := (e3 F[j] (List.mem_take_iff_getElem.2 ⟨j, by omega, rfl⟩)).1
      refine step_decl (by ev [q1, q2]) ?_
      by_cases h5 : F[i].1 < F[j].1 + 4 ∧ F[j].1 < F[i].1 + 4
      · refine step_then (by ev [fits' (x := (F[j].1 : Int) + 4) (by omega) (by omega), fits' (x := (F[i].1 : Int) + 4) (by omega) (by omega)]; cond_eq) ?_
        run_ok []
        exact .inl ⟨_, rfl, fun e => .inl ⟨_, rfl, fun e => gives_new G3 (fun h => by cases h)⟩⟩
      · refine step_skip (by ev [fits' (x := (F[j].1 : Int) + 4) (by omega) (by omega), fits' (x := (F[i].1 : Int) + 4) (by omega) (by omega)]; cond_eq) ?_
        fin
        exact .inr ⟨.inl trivial, trivial, trivial⟩
    subst e
    refine step_decl (v := .int (-1)) (by ev [fits' (x := 0 - 1) (by decide) (by decide)]) ?_
    refine step_loop 0 Y.length (fun j e h5 => h5 = h4 ∧ e = [("target", .int (look F[i].2 (Y.take j))), ("field", .int F[i].1), ("i", .int i),
        ("patches", .ref h1.length), ("size", .int l.length), ("output", .ref h.length), ("image", .ref c), ("symbols", .ref s), ("fixups", .ref x)])
      (Nat.zero_le _) (by ev []) ⟨rfl, rfl⟩ (by rintro _ _ _ ⟨-, rfl⟩; rfl) ?_ ?_ ?_
    · rintro j _ h5 hj ⟨rfl, rfl⟩
      obtain ⟨xs, hs1, hs2⟩ := (HS.grow G3).len
      rw [List.length_map] at hs2
      ev [hs1, hs2]; cond_eq
    · rintro j _ h5 hj ⟨rfl, rfl⟩
      obtain ⟨b, q1, q2, q3⟩ := sym_at (HS.grow G3) hj
      have hsn : look F[i].2 (Y.take (j + 1)) = if Y[j].1 = F[i].2 then (Y[j].2 : Int) else look F[i].2 (Y.take j) := by
        rw [List.take_succ, List.getElem?_eq_getElem hj, Option.toList_some, look_snoc]
      by_cases h6 : Y[j].1 = F[i].2
      · refine step_then (by ev [q1, q2, r1, r3, h6]) ?_
        refine step_assign (by ev [q1, q3]) rfl ?_
        fin
        exact .inr ⟨.inl trivial, _, rfl, trivial, by rw [hsn, if_pos h6]⟩
      · refine step_skip (by ev [q1, q2, r1, r3]; cond_eq) ?_
        fin
        exact .inr ⟨.inl trivial, _, rfl, trivial, by rw [hsn, if_neg h6]⟩
    rintro _ h5 ⟨rfl, rfl⟩
    rw [List.take_length]
    by_cases h6 : 0 ≤ look F[i].2 Y
    case neg =>
      refine step_then (by ev []; cond_eq) ?_
      run_ok []
      exact .inl ⟨_, rfl, fun e => gives_new G3 (fun h => by cases h)⟩
    refine step_skip (by ev []; cond_eq) ?_
    have h7 := e2 _ (look_mem h6)
    have h8 : look F[i].2 Y = ((look F[i].2 Y).toNat : Int) := (Int.toNat_of_nonneg h6).symm
    simp only at h7
    refine step_decl_call (vs := [.int (F[i].1 + 4 : Nat), .int (look F[i].2 Y).toNat])
      (by ev [fits' (x := (F[i].1 : Int) + 4) (by omega) (by omega), ← h8]) (rel32_ok _ _ (by omega) (by omega) _ _) ?_
    rintro _ h6 ⟨G4, a, b, ok, rfl, k1, k2, k3, k4⟩
    simp only at G4 k2 k3 k4
    cases ok
    · refine step_then (by ev [k2]) ?_
      run_ok []
      exact .inl ⟨_, rfl, fun e => gives_new (G3.trans G4) (fun h => by cases h)⟩
    refine step_skip (by ev [k2]) ?_
    obtain ⟨k5, bs, k6, k7⟩ := k4 rfl
    have hq2 := lt_of_holds (A.code _ hq)
    have hb4 : bs.length = 4 := by rw [k7]; rfl
    have A1 := A.trans (.of_grows G4)
    rw [List.append_nil] at A1
    have S1 := Sink.of ⟨_, A1.code _ hq⟩
    refine step_for 4 (fun j h' => Adds h1.length (bs.take j) h6 h') (Adds.refl _ _) (fun j h' hj e => ?_) (fun j h' hj e => ?_) (fun h' e => ?_)
    · ev []; cond_eq
    · refine S1.push (b := bs[j]) rfl (by ev [e.field (by omega) k3, byte_index (e.listOf (by omega) k6) (i := j) (by omega)]) e fun h' A => ?_
      fin
      refine .inr ⟨.inl trivial, trivial, A.eq ?_⟩
      rw [List.take_succ, List.getElem?_eq_getElem (by omega)]; rfl
    · fin
      refine .inr ⟨.inl trivial, trivial, (A1.trans e).eq ?_, fun f hf => ?_⟩
      · rw [List.take_of_length_le (show bs.length ≤ 4 by omega), take_snoc hi, List.flatMap_append, k7]
        simp [distance]
      · rw [List.take_succ, List.getElem?_eq_getElem hi] at hf
        rcases List.mem_append.1 hf with hf | hf
        · exact e3 f hf
        · simp only [Option.toList_some, List.mem_singleton] at hf; subst hf; exact ⟨h4, by omega⟩
  obtain ⟨A, e3⟩ := e
  rw [List.take_length] at A e3
  have G3 := GA A
  have ho3 : h3[h.length]? = some (.list []) := A.rest _ _ (by omega) (G2 _ _ ho)
  have hq3 := A.code _ hq
  rw [List.nil_append] at hq3
  have hcl2 := lt_of_holds hc
  refine (Sink.of ⟨_, ho3⟩).copy l rfl (by decide) (.refl _ _) (fun i bs h4 A => by ev [])
    (fun i bs h4 A hi => by ev [byte_index (A.listOf (by omega) (hcl G3)) hi]) fun h4 A4 => ?_
  have ho4 := A4.code _ ho3
  have hq4 := A4.rest _ _ (by omega) hq3
  rw [List.nil_append, List.nil_append] at ho4
  have G4 := A4.grows G3 (Nat.le_refl _)
  clear A4 ho3 hq3 G3 A
  have lens : ∀ (F' : List (Nat × Nat)) (l : List Byte), (F'.foldl (patch fun id => (look id Y).toNat) l).length = l.length := by
    intro F'
    induction F' with
    | nil => exact fun _ => rfl
    | cons f F' ih => exact fun l => by rw [List.foldl_cons, ih, patch, over_length]
  refine step_for F.length (fun i h' => Grows h h' ∧ h'[h1.length]? = some (.list ((F.flatMap (distance Y)).map byteVal)) ∧
      h'[h.length]? = some (.list (((F.take i).foldl (patch fun id => (look id Y).toNat) l).map byteVal)))
    ⟨G4, hq4, ho4⟩ (fun i h' hi e => ?_) (fun i h' hi e => ?_) (fun h5 e => ?_)
  · obtain ⟨ys, hx1, hx2⟩ := (HX.grow e.1).len
    rw [List.length_map] at hx2
    ev [hx1, hx2]; cond_eq
  · obtain ⟨G5, hq5, ho5⟩ := e
    have hF1 := (e3 _ (List.getElem_mem hi)).1
    generalize hL : (F.take i).foldl (patch fun id => (look id Y).toNat) l = L at ho5
    have hLl : L.length = l.length := by rw [← hL, lens]
    have hd : (distance Y F[i]).length = 4 := rfl
    refine step_for 4 (fun j h' => Grows h h' ∧ h'[h1.length]? = some (.list ((F.flatMap (distance Y)).map byteVal)) ∧
        h'[h.length]? = some (.list ((over L F[i].1 ((distance Y F[i]).take j)).map byteVal)))
      ⟨G5, hq5, ho5⟩ (fun j h' hj e => ?_) (fun j h' hj e => ?_) (fun h6 e => ?_)
    · ev []; cond_eq
    · obtain ⟨G6, hq6, ho6⟩ := e
      obtain ⟨a, r1, r2, r3⟩ := fix_at (HX.grow G6) hi
      have hj4 : j < (distance Y F[i]).length := by omega
      have f4 := flat4 (distance Y) (fun _ => rfl) F i j hi hj
      rw [List.getElem?_eq_getElem hj4] at f4
      obtain ⟨p1, p2⟩ := List.getElem?_eq_some_iff.1 f4
      have hr := byte_index (h := h') (a := h1.length) (by rw [hq6]; rfl) p1
      rw [p2] at hr
      have hs : ∀ v, setIndex h' (.ref h.length) (.int (F[i].1 + j : Nat)) v = .ok (h'.set h.length (.list
          (((over L F[i].1 ((distance Y F[i]).take j)).map byteVal).set (F[i].1 + j) v))) := fun v => by
        rw [setIndex_ref (by rw [ho6]; rfl), if_pos (by rw [List.length_map, over_length]; omega), Int.toNat_ofNat]
      ev [r1, r2, add_fit (a := F[i].1) (b := j) (by omega), fits (x := (i : Int) * 4) (by omega) (by omega),
        fits (x := ((i * 4 + j : Nat) : Int)) (by omega) (by omega), show (i : Int) * 4 + j = ((i * 4 + j : Nat) : Int) by omega, hr, hs]
      fin
      refine .inr ⟨.inl trivial, trivial, G6.set (Nat.le_refl _) _, holds_set_ne hq6 (by omega), ?_⟩
      rw [holds_set ho6, take_snoc hj4, over_snoc, List.length_take, Nat.min_eq_left (Nat.le_of_lt hj4), List.map_set]
      rfl
    · fin
      refine .inr ⟨.inl trivial, trivial, e.1, e.2.1, ?_⟩
      rw [e.2.2, take_snoc hi, List.foldl_append, hL]
      rfl
  · run_ok []
    obtain ⟨G5, hq5, ho5⟩ := e
    refine gives_new G5 fun _ => ⟨Nat.le_refl _, _, ho5, e1, fun f hf => look_mem (e3 f hf).2, by rw [List.take_length]⟩

end CapstanVerification.Source
