import CapstanVerification.Source.DirectWalk
import CapstanVerification.Source.DirectFuncs

/-!
The direct backend's own source, eleventh part: `ccam_direct_elf_with_record` after its checks. The start code, all
functions, the linker and the header together give the proved program file.
-/

set_option maxHeartbeats 1600000

namespace CapstanVerification.Source

open Evaluator Compiler
open Compiler.Direct (Byte bytes n32)
open Compiler.Ccam (Valid InstrOk)

attribute [local irreducible] execs exec Ok callN

/-! ### The labels -/

/-- Filling in the linker's numbers gives the code with its labels at their places. -/
theorem filled_place (id : Direct.Lab → Nat) (sym : Nat → Nat) (pos : Direct.Lab → Nat) : ∀ (its : List Direct.Item) (p : Nat),
    (∀ l, Direct.Item.rel l ∈ its → sym (id l) = pos l) → filled sym p (flat id its) = Direct.place pos p its
  | [], _, _ => rfl
  | .raw bs :: r, p, H => by
    have h1 : ∀ (bs : List Byte) (p : Nat) T, filled sym p (toks bs ++ T) = bs ++ filled sym (p + bs.length) T := by
      intro bs
      induction bs with
      | nil => intro p T; rfl
      | cons b bs ih =>
        intro p T
        have := ih (p + 1) T
        simp only [toks, List.map_cons, List.cons_append, filled, List.length_cons] at this ⊢
        rw [this, show p + 1 + bs.length = p + (bs.length + 1) by omega]
    rw [flat, h1, Direct.place, filled_place id sym pos r _ fun l h => H l (List.mem_cons_of_mem _ h)]
  | .rel l :: r, p, H => by
    rw [flat, filled, Direct.place, H l (List.mem_cons_self ..), filled_place id sym pos r _ fun l h => H l (List.mem_cons_of_mem _ h)]

/-- The number of every distance in the code is noted. -/
theorem fix_mem (id : Direct.Lab → Nat) {l : Direct.Lab} : ∀ (its : List Direct.Item) (p : Nat), Direct.Item.rel l ∈ its →
    ∃ q, (q, id l) ∈ fixes p (flat id its)
  | .raw bs :: r, p, h => by
    obtain ⟨q, hq⟩ := fix_mem id r (p + (zeroed (toks bs)).length) (by simpa using h)
    exact ⟨q, by rw [flat, fixes_append, fixes_toks]; exact hq⟩
  | .rel l' :: r, p, h => by
    rcases List.mem_cons.1 h with h | h
    · cases h; exact ⟨p, List.mem_cons_self ..⟩
    · obtain ⟨q, hq⟩ := fix_mem id r (p + 4) h
      exact ⟨q, List.mem_cons_of_mem _ hq⟩

section
variable {S : Setting}

theorem before_all : before S S.fs.length = Direct.items S.P S.o := by
  simp only [before, Direct.items]
  rw [List.take_of_length_le (by simp [Setting.P, decode])]

/-- A label that the source writes. -/
def Known (P : Ccam.Program) (l : Direct.Lab) : Prop :=
  ∃ k f, P.funcs[k]? = some f ∧ ((∃ pc, pc < f.code.length ∧ l = .instr k pc) ∨ ∃ t, l = .trap k t)

theorem known_mem {l : Direct.Lab} (H : Known S.P l) : l ∈ labsBefore S S.fs.length := by
  obtain ⟨k, f, hf, h⟩ := H
  rw [labsBefore, List.take_of_length_le (by simp [Setting.P, decode]), List.mem_flatMap]
  refine ⟨(f, k), List.mem_zipIdx_iff_getElem?.2 (by simpa using hf), ?_⟩
  simp only [funcLabs, List.mem_append, List.mem_map, List.mem_range]
  rcases h with ⟨pc, h, rfl⟩ | ⟨t, rfl⟩
  · exact .inl ⟨pc, h, rfl⟩
  · exact .inr ⟨t, by revert t; decide, rfl⟩

/-- Every distance in the code leads to a label that the source writes. -/
theorem rel_known {P : Ccam.Program} (V : Valid P) (o : Direct.Options) {l : Direct.Lab} (H : Direct.Item.rel l ∈ Direct.items P o) :
    Known P l := by
  have first : ∀ {k f}, P.funcs[k]? = some f → Known P (.instr k 0) := fun {k f} h =>
    ⟨k, f, h, .inl ⟨0, (V.funcs f (List.mem_of_getElem? h)).flow 0 .entry, rfl⟩⟩
  rw [Direct.items, List.mem_append] at H
  rcases H with H | H
  · obtain ⟨f, hf, -⟩ := V.entry
    have : l = .instr P.entry 0 := by
      revert H; unfold Direct.startItems; split <;> simp [Direct.call]
    exact this ▸ first hf
  obtain ⟨⟨f, k⟩, h1, h2⟩ := List.mem_flatMap.1 H
  have hf : P.funcs[k]? = some f := by simpa using List.mem_zipIdx_iff_getElem?.1 h1
  have tr : ∀ t, Known P (.trap k t) := fun t => ⟨k, f, hf, .inr ⟨t, rfl⟩⟩
  simp only [Direct.funcItems, List.mem_append] at h2
  rcases h2 with h2 | h2
  rotate_left
  · simp [Direct.exitItems] at h2
  obtain ⟨⟨i, pc⟩, h3, h4⟩ := List.mem_flatMap.1 h2
  have hi : f.code[pc]? = some i := by simpa using List.mem_zipIdx_iff_getElem?.1 h3
  have J := (V.funcs f (List.mem_of_getElem? hf)).instrs pc i hi
  have at' : ∀ {t}, t < f.code.length → Known P (.instr k t) := fun h => ⟨k, f, hf, .inl ⟨_, h, rfl⟩⟩
  simp only [Direct.instrItems, List.mem_append] at h4
  rcases h4 with h4 | h4
  · simp [Direct.charge, Direct.jcc] at h4; exact h4 ▸ tr _
  cases i with
  | arith op d a b =>
    cases op <;> simp [Direct.body, Direct.arith, Direct.division, Direct.jcc] at h4
    all_goals first
      | exact h4 ▸ tr _
      | (rcases h4 with h4 | h4 <;> exact h4 ▸ tr _)
  | jump t => simp [Direct.body, Direct.jmp] at h4; exact h4 ▸ at' J
  | branch c t e =>
    simp [Direct.body, Direct.jmp, Direct.jcc] at h4
    rcases h4 with h4 | h4
    · exact h4 ▸ at' J.2.1
    · exact h4 ▸ at' J.2.2
  | call dst c args =>
    simp [Direct.body, Direct.call, Direct.jcc] at h4
    rcases h4 with h4 | h4
    · exact h4 ▸ tr _
    · obtain ⟨g, hg, -⟩ := J; exact h4 ▸ first hg
  | _ => simp [Direct.body] at h4

/-! ### The rest of `ccam_direct_elf_with_record` -/

theorem gives3 {h h' : Heap} (G : Grows h h') {s : String} {b : Nat} {ok : Bool} {e : String} {good : List Byte → Prop}
    (H : ok = true → h.length ≤ b ∧ ∃ bs, h'[b]? = some (.list (bs.map byteVal)) ∧ good bs) :
    Gives h good (.ref h'.length, h' ++ [.struct s [("ok", .bool ok), ("bytes", .ref b), ("error", .str e)]]) := by
  refine ⟨G.put _, _, b, ok, rfl, G.size, by simp only [holds_new]; rfl, by simp only [holds_new]; rfl, fun e => ?_⟩
  obtain ⟨h1, bs, h2, h3⟩ := H e
  exact ⟨h1, bs, by simp only [holds_append h2]; rfl, h3⟩

theorem holds_new' (h : Heap) (o : Obj) {a : Nat} (e : a = h.length) : (h ++ [o])[a]? = some o := e ▸ holds_new h o []

theorem direct_error_ok {h0 h : Heap} (G : Grows h0 h) (good) (e : String) (n : Nat) :
    Ok (callN program n "ccam_direct_error" [.str e] h) (Gives h0 good) := by
  refine ok_call (g := ccam_direct_error) rfl rfl (fun n => ?_) n
  simp only [ccam_direct_error]
  run_ok []
  exact gives3 (G.put _) (fun h => by cases h)

/-- A function that returns what another function returns. -/
theorem step_ret {glob : String → R Val} {call : String → List Val → Heap → R (Val × Heap)} {n : Nat} {env : Env} {h : Heap}
    {rest : List Stmt} {Q : Flow × Env × Heap → Prop} {f : String} {args : List Expr} {vs : List Val}
    (ha : evalArgs glob call env args h = .ok (vs, h)) (hf : Ok (call f vs h) fun x => Q (.ret x.1, env, x.2)) :
    Ok (execs glob call n (.ret (.call f args) :: rest) env h) Q := by
  rw [execs_cons, exec_ret, ok_andThen]
  simp only [evalE, ha, ok_bind, ok_seq]
  refine hf.mono ?_
  rintro ⟨v, h'⟩ a
  simp only [ok_ok]
  exact a

/-- A refusal. -/
theorem step_refuse {n : Nat} {env : Env} {h0 h : Heap} {good : List Byte → Prop} {rest : List Stmt} {Q : Flow × Env × Heap → Prop}
    {c e : Expr} {s : String} (G : Grows h0 h) (hc : evalE (globVal program n) (callN program n) env c h = .ok (.bool true, h))
    (he : evalArgs (globVal program n) (callN program n) env [e] h = .ok ([.str s], h))
    (K : ∀ x, Gives h0 good x → ∀ e, Q (.ret x.1, e, x.2)) :
    Ok (execs (globVal program n) (callN program n) n (.ite c [.ret (.call "ccam_direct_error" [e])] [] :: rest) env h) Q := by
  refine step_then hc (step_ret he ((direct_error_ok G good s n).mono fun x hx => ?_))
  rw [left_eq, goes_ret]; exact K x hx _

/-- What follows the checks. -/
def tailStmts : List Stmt := ccam_direct_elf_with_record.body.drop 14

theorem tail_ok (G : S.Good) {h : Heap} (h0 : S.C.h0 = h) (hx : S.C.x = h.length) (hc : S.C.c = h.length + 1) (hs : S.C.s = h.length + 2)
    {n : Nat} (hn : 1 ≤ n) :
    Ok (execs (globVal program n) (callN program n) n tailStmts (S.env.drop 4) h)
      (Returned (Gives h fun bs => bs = Direct.elf S.P S.o ∧ (Direct.code S.P S.o).length ≤ 1048576)) := by
  have hn0 : 0 < n := hn
  have hsl := G.slots
  have hbu := G.budget
  have E0 : Em S.C [] [] (h ++ [.list []] ++ [.list []] ++ [.list []]) := by
    subst h0
    refine ⟨((grows_append _ _).put _).put _, ?_, ⟨[], ?_, rfl⟩, ⟨[], ?_, rfl⟩⟩
    · rw [hc, holds_append (holds_new' _ _ (by simp))]; rfl
    · rw [hx, holds_append (holds_append (holds_new' _ _ rfl) _) _]; rfl
    · rw [hs, holds_new' _ _ (by simp)]; rfl
  simp only [tailStmts, ccam_direct_elf_with_record, List.drop_succ_cons, List.drop_zero, Setting.env]
  refine step_decl (v := .ref S.C.x) (h' := h ++ [.list []]) (by ev [hx]) ?_
  refine step_decl (v := .ref S.C.c) (h' := h ++ [.list []] ++ [.list []]) (by ev [hc]; simp) ?_
  refine step_decl (v := .ref S.C.s) (h' := h ++ [.list []] ++ [.list []] ++ [.list []]) (by ev [hs]; simp) ?_
  refine step_decl (v := .int 0) (h' := h ++ [.list []] ++ [.list []] ++ [.list []]) (by ev []) ?_
  refine em_call (stack_adjust_ok S.C.c true (Direct.slots S.P * 8) (by omega)) E0 (by ev [mul8_fit (a := Direct.slots S.P) (by omega)]) fun h2 E => ?_
  epush; epush
  refine em_f4 S.o.budget rfl (by ev []) (by omega) (by assumption) fun h3 E3 => ?_
  obtain ⟨xe, hxe, -⟩ := G.ok.entry.2
  have hcl : S.entry < S.fs.length := (List.getElem?_eq_some_iff.1 (by simpa using hxe)).1
  have rest : ∀ h', Put S (Direct.startItems S.P S.o) [] h' →
      Ok (execs (globVal program n) (callN program n) n (tailStmts.drop 9) S.env h')
        (Returned (Gives h fun bs => bs = Direct.elf S.P S.o ∧ (Direct.code S.P S.o).length ≤ 1048576)) := by
    clear E3 hx hc hs E0
    intro h3 E
    simp only [tailStmts, ccam_direct_elf_with_record, List.drop_succ_cons, List.drop_zero, Setting.env]
    refine step_for S.fs.length (fun k h' => Put S (before S k) (labsBefore S k) h') ?_ (fun k h' hk E => ?_) (fun k h' hk E => ?_) (fun h4 E => ?_)
    · simpa [before, labsBefore] using E
    · ev [(G.prog.grow (Em.grows E)).list, List.length_map, G.prog.length]; simp
    · refine (func_ok G (List.getElem?_eq_getElem hk) hn E).mono ?_
      rintro ⟨fl, e, h2⟩ H
      exact .inr ⟨.inl H.1, H.2.1, H.2.2⟩
    replace E : Put S (Direct.items S.P S.o) (labsBefore S S.fs.length) h4 := by rw [← before_all]; exact E
    have V : Valid S.P := decode_valid G.plain G.ok
    refine step_decl_call (by ev []) (link_ok E.code E.sym E.fix n) ?_
    rintro _ h5 ⟨g5, a5, b5, ok5, rfl, l5, f5, f6, H5⟩
    replace g5 : Grows h h5 := by rw [← h0]; exact E.grows.trans g5
    have size : h.length ≤ h4.length := by rw [← h0]; exact E.grows.size
    cases ok5 with
    | false =>
      exact step_refuse g5 (by ev [f5]) (by ev []) fun _ h _ => h
    | true =>
    refine step_skip (by ev [f5]) ?_
    obtain ⟨-, bs, h6, h7, h8, h9⟩ := H5 rfl
    have hbs : bs = Direct.code S.P S.o := by
      rw [h9]
      refine filled_place _ _ _ _ _ fun l hl => ?_
      obtain ⟨q, hq⟩ := fix_mem (labId S.fs) (Direct.items S.P S.o) 0 hl
      have m1 := h8 _ hq
      have m2 : (labId S.fs l, Direct.labelPos S.P S.o l) ∈ S.syms (labsBefore S S.fs.length) :=
        List.mem_map.2 ⟨l, known_mem (rel_known V _ hl), rfl⟩
      obtain ⟨i, hi⟩ := List.mem_iff_getElem?.1 m1
      obtain ⟨j, hj⟩ := List.mem_iff_getElem?.1 m2
      rcases Nat.lt_trichotomy i j with e | rfl | e
      · exact (h7 _ _ _ _ e hi hj rfl).elim
      · rw [hi] at hj; exact (Prod.mk.inj (Option.some.inj hj)).2
      · exact (h7 _ _ _ _ e hj hi rfl).elim
    subst hbs
    refine step_decl_call (by ev [f6]) (elf_image_ok h6 n) ?_
    rintro _ h10 ⟨g10, a10, b10, ok10, rfl, l10, k5, k6, H10⟩
    replace g10 := g5.trans g10
    cases ok10 with
    | false =>
      exact step_refuse g10 (by ev [k5]) (by ev []) fun _ h _ => h
    | true =>
    refine step_skip (by ev [k5]) ?_
    obtain ⟨l11, bs, h11, h12, h13⟩ := H10 rfl
    run_ok [k6]
    simp only at l11
    refine gives3 g10 fun _ => ⟨by have := g5.size; omega, bs, listOf_ok h11, h12, h13⟩
  simp only [tailStmts, ccam_direct_elf_with_record, List.drop_succ_cons, List.drop_zero, Setting.env] at rest
  have hof : Direct.off S.P = if Direct.calls S.P then 1 else 0 := rfl
  refine step_ite (t := Direct.calls S.P) (by ev []) ?_
  cases hcc : Direct.calls S.P with
  | false =>
    rw [hcc] at rest hof
    simp only [Bool.false_eq_true, if_false] at hof ⊢
    rw [hof] at rest
    fin
    refine rest _ (Em.eq E3 ?_)
    simp [Direct.startItems, hcc, flat, toks, bytes]
  | true =>
    rw [hcc] at rest hof
    simp only [if_true] at hof ⊢
    rw [hof] at rest
    refine step_assign (v := .int 1) (by ev []) rfl ?_
    epush; epush
    refine em_f4 1 rfl (by ev []) (by omega) (by assumption) fun _ _ => ?_
    refine step_code (call_ok' (labId S.fs (.instr S.entry 0))) (by assumption) (by ev [G.base_at (Em.grows (by assumption)) hcl]) fun _ E => ?_
    epush
    refine em_lit (by decide) rfl (by assumption) fun _ E => ?_
    fin
    refine rest _ (Em.eq E ?_)
    simp [Direct.startItems, hcc, flat, toks, bytes, Direct.call]
    show _ = labId S.fs (.instr ((S.entry : Int).toNat) 0)
    rw [Int.toNat_ofNat]
end

end CapstanVerification.Source
