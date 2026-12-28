import CapstanVerification.Source.DirectInstr

/-!
The direct backend's own source, fifth part: the call instruction, and then every instruction.
-/

set_option maxHeartbeats 1600000

namespace CapstanVerification.Source

open Evaluator Compiler
open Compiler.Direct (Byte bytes le16 le32 le64 n32 le64n)
open Compiler.Ccam (InRange)

attribute [local irreducible] execs exec Ok callN

theorem g_direct_call_depth {n : Nat} (hn : 0 < n) : globVal program n "CCAM_DIRECT_CALL_DEPTH" = .ok (.int 16) := glob_int rfl hn

theorem Setting.Good.base_at {S : Setting} (I : S.Good) {h : Heap} (G : Grows S.C.h0 h) {i : Nat} (hi : i < S.fs.length) :
    getIndex h (.ref S.bl) (.int i) = .ok (.int (base S.fs i : Nat)) := by
  rw [index_map (fun k : Nat => Val.int k) 0 (G.list I.bases), if_pos ⟨by omega, by simpa using hi⟩, Int.toNat_ofNat]
  simp [List.getD_eq_getElem?_getD, hi]

theorem mul8_fit {a : Nat} (h : a ≤ 1000000) : fit ((a : Int) * 8) = .ok (.int ((a * 8 : Nat) : Int)) := by
  rw [fits (by omega) (by omega)]; rfl

section
variable {S : Setting} {k a pc : Nat} {q : Places} {f : RawFunc} {r : RawInstr}

theorem instr_call (I : At S k a pc q f r) (op : r.op = 17) {s : RawSite} (G : SiteGood S.fs f s)
    (hs : f.sites.find? (fun s : RawSite => decide (s.pc = (pc : Int))) = some s) :
    Steps S k a pc q f r (decodeSite s) := by
  have hdep : labId S.fs (.trap k Direct.codeDepth) = base S.fs k + f.code.length + 3 := I.trap 3
  op_start
  have hr3 : f.types.length ≤ 256 := by omega
  iterate 2 refine step_skip (by op_is) ?_
  refine step_then (by op_is) ?_
  refine step_decl_call (by ev []) (direct_site_ok (I.func.grow E.grows) hs n) ?_
  rintro _ h1 ⟨rfl, b, rfl, HS⟩
  replace HS : ∀ {h'}, Grows S.C.h0 h' → SiteIs h' b s := fun G => HS _ (I.func.grow G)
  epush; epush; epush
  refine Sink.num (Em.sink' (by assumption)) 16 rfl (by ev [g_direct_call_depth hn0]) (by decide) (Em.start (by assumption)) fun _ E => ?_
  refine step_code (fixup_ok 131 _ (by decide)) E (by ev [← hdep]) fun _ E => ?_
  refine em_call (stack_adjust_ok S.C.c true (Direct.slots S.P * 8) (by omega)) E (by ev [mul8_fit (a := Direct.slots S.P) (by omega)]) fun h2 E => ?_
  obtain ⟨al, -, -⟩ := (HS E.grows).args
  obtain ⟨T1, hT, E⟩ : ∃ T1, T1 = _ ∧ Em S.C T1 Y h2 := ⟨_, rfl, E⟩
  obtain ⟨g, hg, hga, hT', hv, hd⟩ := G.callee.2
  have hcal : s.callee = (s.callee.toNat : Int) := by have := G.callee.1; omega
  have hcl := (List.getElem?_eq_some_iff.1 hg).1
  refine step_for s.args.length (fun i h' => Em S.C (T1 ++ toks (Direct.passArgs S.P 0 ((s.args.map Int.toNat).take i))) Y h')
    (Em.eq E (by simp [Direct.passArgs, toks])) (fun i h' hi E => ?_) (fun i h' hi E => ?_) (fun h' E => ?_)
  · obtain ⟨al, hal, hA⟩ := (HS E.grows).args
    ev [hal, hA, List.length_map]
    simp
  · have h2 := hi
    have hi6 : i < 65536 := by
      have h4 := I.good.regs g (List.mem_of_getElem? hg)
      have h5 := (I.good.ok.heads g (List.mem_of_getElem? hg)).params
      omega
    obtain ⟨t, ht, -⟩ := hT' i _ (List.getElem?_eq_getElem h2)
    obtain ⟨x, hx, hxl⟩ := ht.nat
    have e1 : ∀ {h'}, Grows S.C.h0 h' → ∃ al, fieldOf h'[b]? "argument_registers" = .ok (.ref al) ∧
        getIndex h' (.ref al) (.int i) = .ok (.int x) := fun G => by
      obtain ⟨al, hal, hA⟩ := (HS G).args
      refine ⟨al, hal, ?_⟩
      rw [index_map .int 0 hA, if_pos (by omega), Int.toNat_ofNat, List.getD_eq_getElem?_getD,
        List.getElem?_eq_getElem h2, ← hx]; rfl
    obtain ⟨al, e2, e3⟩ := e1 E.grows
    refine em_call (slot_ok S.C.c true 0 (Direct.slots S.P + Direct.off S.P + x) (by omega) (by omega)) E
      (by ev [e2, e3, add_fit (a := Direct.slots S.P) (b := Direct.off S.P) (by omega),
            add_fit (a := Direct.slots S.P + Direct.off S.P) (b := x) (by omega)]) fun _ E => ?_
    refine em_call (slot_ok S.C.c false 0 i (by omega) hi6) E (by ev []) fun _ E => ?_
    fin'
    refine .inr ⟨.inl trivial, trivial, Em.eq E ?_⟩
    have : (s.args.map Int.toNat).take (i + 1) = (s.args.map Int.toNat).take i ++ [x] := by
      rw [List.take_succ, List.getElem?_map, List.getElem?_eq_getElem h2, hx]; rfl
    rw [this, passArgs_snoc]
    simp [toks, Nat.min_eq_left (Nat.le_of_lt h2)]
  · replace E := E.eq rfl
    simp only at E
    rw [List.take_of_length_le (by simp)] at E
    epush; epush
    refine em_lit (by decide) rfl (by assumption) fun _ E => ?_
    refine step_code (call_ok' (labId S.fs (.instr s.callee.toNat 0))) E
      (by ev [(HS E.grows).callee]; rw [hcal, I.good.base_at E.grows hcl]; rfl) fun _ E => ?_
    epush; epush; epush
    refine em_call (stack_adjust_ok S.C.c false (Direct.slots S.P * 8) (by omega)) (by assumption) (by ev [mul8_fit (a := Direct.slots S.P) (by omega)]) fun h2 E => ?_
    refine step_ite (t := s.has) (by ev [(HS E.grows).has]) ?_
    cases hh : s.has with
    | false =>
      simp only [if_false, Bool.false_eq_true]
      fin'
      refine step_cont ?_
      fin'
      refine ⟨.inr rfl, rfl, Em.eq (by assumption) ?_⟩
      rw [hT]
      simp [Direct.body, decodeSite, hh, Direct.jcc, Direct.call, flat, toks, bytes, flat_append]
    | true =>
      have : ¬g.ret = 3 := fun e => by rw [hv e] at hh; cases hh
      obtain ⟨d, hd1, hd2⟩ := (hd this).2.nat
      simp only [if_true]
      op_slot false 0 d [(HS E.grows).dst, hd1]
      fin'
      refine step_cont ?_
      fin'
      refine ⟨.inr rfl, rfl, Em.eq (by assumption) ?_⟩
      rw [hT]
      simp [Direct.body, decodeSite, hh, hd1, Direct.jcc, Direct.call, flat, toks, bytes, flat_append]

/-- The statements after the step charge, for any instruction that the validator accepts. -/
theorem steps_ok (I : At S k a pc q f r) : Steps S k a pc q f r (decodeInstr f.sites pc r) := by
  have hm := List.mem_of_getElem? I.code
  have hf := List.mem_of_getElem? I.here
  have B := I.good.ok.bodies f hf
  by_cases h17 : r.op = 17
  · obtain ⟨s, hs, hpc⟩ := B.sites.all pc r I.code h17
    have hfind : ∃ s', f.sites.find? (fun s : RawSite => decide (s.pc = (pc : Int))) = some s' := by
      rw [← Option.isSome_iff_exists, List.find?_isSome]; exact ⟨s, hs, by simpa using hpc⟩
    obtain ⟨s', hs'⟩ := hfind
    simp only [decodeInstr, h17, Int.reduceEq, if_false, if_true, hs']
    exact instr_call I h17 (B.sites.good s' (List.mem_of_find?_eq_some hs')) hs'
  · have G := B.single.instrs r.static (List.mem_map_of_mem hm)
    rw [RawInstr.static, if_neg h17, List.length_map] at G
    rcases G with h | ⟨h, h1⟩ | ⟨h, h1⟩ | ⟨h, t, h1, h2⟩ | ⟨h, h1, h2, h3⟩ | ⟨h, h1, h2, h3⟩ | ⟨h, h1, h2⟩ | ⟨h, h1, h2⟩ |
      ⟨h, h1, h2, h3⟩ | ⟨h, t, h1, h2, h3, h4⟩ | ⟨h, h1⟩ | ⟨h, h1⟩
    · exact absurd h (I.good.plain f hf r hm).1
    · obtain ⟨d, e1, b1⟩ := h1.nat
      simp only [decodeInstr, h, e1]; exact instr_constI I h e1 b1
    · obtain ⟨d, e1, b1⟩ := h1.nat
      simp only [decodeInstr, h, e1]; exact instr_constB I h e1 b1
    · obtain ⟨d, e1, b1⟩ := h1.nat
      obtain ⟨e, e2, b2⟩ := h2.nat
      simp only [decodeInstr, h, e1, e2]
      first | exact instr_move I h e1 b1 e2 b2 | exact instr_move I h e2 b2 e1 b1
    · obtain ⟨d, e1, b1⟩ := h1.nat
      obtain ⟨l, e2, b2⟩ := h2.nat
      obtain ⟨u, e3, b3⟩ := h3.nat
      rcases h with h | h | h | h | h <;> simp only [decodeInstr, h, e1, e2, e3]
      · exact instr_arith I .add h e1 b1 e2 b2 e3 b3
      · exact instr_arith I .sub h e1 b1 e2 b2 e3 b3
      · exact instr_arith I .mul h e1 b1 e2 b2 e3 b3
      · exact instr_arith I .div h e1 b1 e2 b2 e3 b3
      · exact instr_arith I .rem h e1 b1 e2 b2 e3 b3
    · obtain ⟨d, e1, b1⟩ := h1.nat
      obtain ⟨l, e2, b2⟩ := h2.nat
      obtain ⟨u, e3, b3⟩ := h3.nat
      rcases h with h | h <;> simp only [decodeInstr, h, e1, e2, e3]
      · exact instr_cmp I .eq h e1 b1 e2 b2 e3 b3
      · exact instr_cmp I .lt h e1 b1 e2 b2 e3 b3
    · obtain ⟨d, e1, b1⟩ := h1.nat
      obtain ⟨l, e2, b2⟩ := h2.nat
      simp only [decodeInstr, h, e1, e2]; exact instr_not I h e1 b1 e2 b2
    · have e : r.target = (r.target.toNat : Int) := by omega
      simp only [decodeInstr, h]; exact instr_jump I h e (by omega)
    · obtain ⟨l, e1, b1⟩ := h1.nat
      simp only [decodeInstr, h, e1]
      exact instr_branch I h e1 b1 (Int.toNat_of_nonneg h2.1).symm (by omega) (Int.toNat_of_nonneg h3.1).symm (by omega)
    · obtain ⟨l, e1, b1⟩ := h1.nat
      simp only [decodeInstr, h, e1]; exact instr_ret I h e1 b1
    · simp only [decodeInstr, h]; exact instr_retVoid I h
    · simp only [decodeInstr, h]; exact instr_trap I h

/-- **One round of the loop over the instructions** writes the code of the instruction and the place of its label. -/
theorem round_ok (I : At S k a pc q f r) {n : Nat} (hn : 1 ≤ n) {h : Heap} {T Y} (E : Em S.C T Y h) :
    Ok (execs (globVal program n) (callN program n) n instrStmts (("pc", .int pc) :: S.funcEnv k a f) h)
      (Left (("pc", .int pc) :: S.funcEnv k a f).length (Wrote S (("pc", .int pc) :: S.funcEnv k a f)
        (T ++ flat (labId S.fs) (Direct.instrItems S.P S.o k (decodeFunc f) pc (decodeInstr f.sites pc r)))
        (Y ++ [(labId S.fs (.instr k pc), (zeroed T).length)]))) := by
  refine charge_ok I E fun h' E => ?_
  rw [Direct.instrItems, flat_append, ← List.append_assoc]
  exact steps_ok I n hn h' _ _ E

end

end CapstanVerification.Source
