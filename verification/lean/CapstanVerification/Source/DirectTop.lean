import CapstanVerification.Source.DirectTail
import CapstanVerification.Compiler.Direct.Correct

/-!
The direct backend's own source, last part: the checks of `ccam_direct_elf_with_record`, and the theorem about the
whole function.
-/

set_option maxHeartbeats 1600000

namespace CapstanVerification.Source

open Evaluator Compiler
open Compiler.Direct (Byte Initialised Taken)
open Compiler.Ccam (Valid)

attribute [local irreducible] execs exec Ok callN

theorem g_direct_register_limit {n : Nat} (hn : 0 < n) : globVal program n "CCAM_DIRECT_REGISTER_LIMIT" = .ok (.int 256) := glob_int rfl hn
theorem g_direct_call_registers {n : Nat} (hn : 0 < n) : globVal program n "CCAM_DIRECT_CALL_REGISTERS" = .ok (.int 15) := glob_int rfl hn
theorem g_direct_instruction_limit {n : Nat} (hn : 0 < n) : globVal program n "CCAM_DIRECT_INSTRUCTION_LIMIT" = .ok (.int 252) := glob_int rfl hn

/-- Finish an evaluated chain of comparisons. -/
macro "cmp" : tactic => `(tactic| (
  repeat' split
  all_goals first
    | rfl
    | (exfalso; omega)
    | (simp only [Except.ok.injEq, Prod.mk.injEq, Val.bool.injEq, decide_eq_true_eq, decide_eq_false_iff_not, and_true]; omega)))

/-! ### The size of a frame -/

/-- `frame_slots` after some functions. -/
def slotsOf (fs : List RawFunc) : Nat := fs.foldl (fun n f => max n f.types.length) 0

theorem slotsOf_snoc (fs : List RawFunc) (f : RawFunc) : slotsOf (fs ++ [f]) = max (slotsOf fs) f.types.length := by
  simp [slotsOf, List.foldl_append]

theorem slots_decode (fs : List RawFunc) (entry : Int) : Direct.slots (decode fs entry) = slotsOf fs := by
  simp [Direct.slots, slotsOf, decode, List.foldl_map, decodeFunc]

theorem slotsOf_ge {fs : List RawFunc} {f : RawFunc} (hf : f ∈ fs) : f.types.length ≤ slotsOf fs := by
  have : ∀ (fs : List RawFunc) (n : Nat), n ≤ fs.foldl (fun n f => max n f.types.length) n ∧
      ∀ f ∈ fs, f.types.length ≤ fs.foldl (fun n f => max n f.types.length) n := by
    intro fs
    induction fs with
    | nil => simp
    | cons g fs ih =>
      intro n
      have h := ih (max n g.types.length)
      refine ⟨by simp only [List.foldl_cons]; omega, fun f hf => ?_⟩
      rcases List.mem_cons.1 hf with rfl | hf
      · simp only [List.foldl_cons]; omega
      · exact h.2 f hf
  exact (this _ 0).2 _ hf

theorem slotsOf_le {m : Nat} {fs : List RawFunc} (H : ∀ f ∈ fs, f.types.length ≤ m) : slotsOf fs ≤ m := by
  have : ∀ (fs : List RawFunc) (n : Nat), n ≤ m → (∀ f ∈ fs, f.types.length ≤ m) →
      fs.foldl (fun n f => max n f.types.length) n ≤ m := by
    intro fs
    induction fs with
    | nil => intro n h _; exact h
    | cons g fs ih =>
      intro n h H
      have := H g (List.mem_cons_self ..)
      exact ih (max n g.types.length) (by omega) fun f hf => H f (List.mem_cons_of_mem _ hf)
  exact this _ 0 (Nat.zero_le _) H

theorem step_expr {glob : String → R Val} {call : String → List Val → Heap → R (Val × Heap)} {n : Nat} {env : Env} {h h' : Heap}
    {rest : List Stmt} {Q : Flow × Env × Heap → Prop} {e : Expr} {v : Val} (he : evalE glob call env e h = .ok (v, h'))
    (H : Ok (execs glob call n rest env h') Q) : Ok (execs glob call n (.expr e :: rest) env h) Q := by
  rw [execs_cons, exec_expr, he]; exact H

theorem label_add {a b : Nat} (h : a + b ≤ 1000) : binop .add (.int a) (.int b) = .ok (.int (a + b : Nat)) := by
  rw [binop_add]; exact add_fit (by omega)

/-! ### The first loop: sizes and label numbers -/

/-- The variables when the first loop starts, with the label number and the frame size of a later time. -/
def sizeEnv (fl bl ef : Nat) (entry steps : Int) (rec c b1 b2 : Bool) (slots labels : Nat) : Env :=
  [("frame_slots", .int slots), ("labels", .int labels), ("bases", .ref bl), ("calls", .bool c), ("void_record_entry", .bool b2),
   ("integer_entry", .bool b1), ("entry_function", .ref ef), ("functions", .ref fl), ("entry", .int entry),
   ("max_steps", .int steps), ("record", .bool rec)]

structure Sizes (fs : List RawFunc) (h0 : Heap) (bl : Nat) (c : Bool) (i : Nat) (h : Heap) : Prop where
  grows : Grows h0 h
  bases : listOf h[bl]? = .ok (((List.range i).map (base fs)).map fun k => .int (k : Nat))
  total : base fs i ≤ 256
  regs : ∀ f ∈ fs.take i, f.types.length ≤ if c then 15 else 256

theorem take_succ_of {α : Type} {l : List α} {i : Nat} {a : α} (h : l[i]? = some a) : l.take (i + 1) = l.take i ++ [a] := by
  rw [List.take_succ, h]; rfl

section
variable {h : Heap} {fl : Nat} {as : List Nat} {fs : List RawFunc}

theorem sizes_ok (P : ProgIs h fl as fs) {ef : Nat} {entry steps : Int} {rec c b1 b2 : Bool} {n : Nat} (hn0 : 0 < n)
    {good : List Byte → Prop} {rest : List Stmt}
    (H : ∀ h', Sizes fs h h.length c fs.length h' → Ok (execs (globVal program n) (callN program n) n rest
      (sizeEnv fl h.length ef entry steps rec c b1 b2 (slotsOf fs) (base fs fs.length)) h') (Returned (Gives h good))) :
    Ok (execs (globVal program n) (callN program n) n ((ccam_direct_elf_with_record.body.getD 10 .cont) :: rest)
      (sizeEnv fl h.length ef entry steps rec c b1 b2 0 0) (h ++ [.list []])) (Returned (Gives h good)) := by
  simp only [ccam_direct_elf_with_record, List.getD_cons_succ, List.getD_cons_zero]
  refine step_loop 0 fs.length (fun i e h' => e = sizeEnv fl h.length ef entry steps rec c b1 b2 (slotsOf (fs.take i)) (base fs i) ∧
    Sizes fs h h.length c i h') (Nat.zero_le _) (by ev []) ⟨rfl, grows_append _ _, by rw [holds_new]; rfl, by simp [base], by simp⟩
    (by rintro _ _ _ ⟨rfl, -⟩; rfl) ?_ ?_ ?_
  · rintro i _ h1 hi ⟨rfl, S⟩
    ev [sizeEnv, (P.grow S.grows).list, List.length_map, P.length]; simp
  rotate_left
  · rintro _ h1 ⟨rfl, S⟩
    rw [List.take_length]
    exact H _ S
  rintro i _ h1 hi ⟨rfl, S⟩
  obtain ⟨f, q, hf, F0⟩ := P.at (i := i) (by have := P.length; omega)
  rw [Int.toNat_ofNat] at hf F0
  have F := F0.grow S.grows
  have hi' : i < as.length := by have := P.length; omega
  have hs := slotsOf_snoc (fs.take i) f
  rw [← take_succ_of hf] at hs
  have hb := base_succ hf
  have htot := S.total
  have hcl := F.code.length
  simp only [sizeEnv]
  refine step_decl (v := .ref (as.getD i 0)) (h' := h1) (by ev [index_map .ref 0 (P.grow S.grows).list, hi']; simp [hi']) ?_
  refine step_decl (v := .int f.types.length) (h' := h1) (by ev [F.tl, F.types, List.length_map]) ?_
  by_cases bad : (f.types.length > if c then 15 else 256) ∨ f.code.length > 252
  · refine step_refuse S.grows (s := "unsupported_direct_profile") ?_ (by ev []) fun x hx e => .inl ⟨_, rfl, fun e => hx⟩
    ev [g_direct_register_limit hn0, g_direct_call_registers hn0, g_direct_instruction_limit hn0, F.il, F.code.list, List.length_map]
    cases c <;> simp only [Bool.false_eq_true, if_false, if_true] at bad ⊢ <;> repeat' split
    all_goals first | rfl | (simp only [Except.ok.injEq, Prod.mk.injEq, Val.bool.injEq, decide_eq_true_eq, and_true]; omega)
  refine step_skip ?_ ?_
  · ev [g_direct_register_limit hn0, g_direct_call_registers hn0, g_direct_instruction_limit hn0, F.il, F.code.list, List.length_map]
    cases c <;> simp only [Bool.false_eq_true, if_false, if_true] at bad ⊢ <;> repeat' split
    all_goals first | (exfalso; omega) | (simp only [Except.ok.injEq, Prod.mk.injEq, Val.bool.injEq, decide_eq_false_iff_not, and_true]; omega)
  obtain ⟨b1', b2'⟩ := not_or.1 bad
  have hbase := S.bases
  refine step_expr (v := .unit) (h' := h1.set h.length (.list ((((List.range i).map (base fs)).map fun k => .int (k : Nat)) ++ [.int (base fs i : Nat)])))
    (by ev [hbase]) ?_
  have hset : listOf (h1.set h.length (.list ((((List.range i).map (base fs)).map fun k => .int (k : Nat)) ++ [.int (base fs i : Nat)])))[h.length]? =
      .ok (((List.range (i + 1)).map (base fs)).map fun k => .int (k : Nat)) := by
    rw [holds_set (listOf_ok hbase)]; simp [listOf, List.range_succ]
  have G2 : Grows h (h1.set h.length (.list ((((List.range i).map (base fs)).map fun k => .int (k : Nat)) ++ [.int (base fs i : Nat)]))) :=
    S.grows.set (Nat.le_refl _) _
  generalize h1.set h.length _ = h2 at hset G2 ⊢
  have F := F0.grow G2
  have e4 : fit ((f.code.length : Int) + 4) = .ok (.int (f.code.length + 4 : Nat)) := by rw [fits (by omega) (by omega)]; rfl
  refine step_update (v := .int (f.code.length + 4 : Nat)) (w := .int (base fs (i + 1) : Nat)) rfl
    (by ev [F.il, F.code.list, List.length_map, hcl, e4])
    (by have h9 := label_add (a := base fs i) (b := f.code.length + 4) (by omega); rwa [← hb] at h9) rfl ?_
  by_cases ht : base fs (i + 1) > 256
  · exact step_refuse G2 (s := "unsupported_direct_profile") (by ev []; simp; omega) (by ev []) fun x hx e => .inl ⟨_, rfl, fun e => hx⟩
  refine step_skip (by ev []; simp; omega) ?_
  have S' : Sizes fs h h.length c (i + 1) h2 := ⟨G2, hset, by omega, fun g hg => by
    rw [take_succ_of hf] at hg
    rcases List.mem_append.1 hg with hg | hg
    · exact S.regs g hg
    · rw [List.mem_singleton.1 hg]; omega⟩
  by_cases hr : f.types.length > slotsOf (fs.take i)
  · refine step_then (by ev []; simpa using hr) ?_
    refine step_assign (by ev []) rfl ?_
    fin
    rw [Nat.max_eq_right (by omega)] at hs
    exact .inr ⟨.inl trivial, _, rfl, by rw [hs], S'⟩
  · refine step_skip (by ev []; simpa using hr) ?_
    fin
    rw [Nat.max_eq_left (by omega)] at hs
    exact .inr ⟨.inl trivial, _, rfl, by rw [hs], S'⟩

/-! ### The second loop: no call of the entry, no register read too early -/

structure Allowed (fs : List RawFunc) (entry : Int) (h0 : Heap) (i : Nat) (h : Heap) : Prop where
  grows : Grows h0 h
  sites : ∀ (k : Nat) f, k < i → fs[k]? = some f → ∀ s ∈ f.sites, s.callee ≠ entry
  init : ∀ (k : Nat) f, k < i → fs[k]? = some f → Initialised (decodeFunc f)

theorem direct_checks_ok {h1 : Heap} (P : ProgIs h1 fl as fs) (G : Grows h h1) (O : ProgOk fs entry) (hp : Plain fs) {n : Nat}
    {good : List Byte → Prop} {rest : List Stmt} {env : Env} (e1 : get env "functions" = some (.ref fl)) (e2 : get env "entry" = some (.int entry))
    (H : ∀ h', Allowed fs entry h1 fs.length h' → Ok (execs (globVal program n) (callN program n) n rest env h') (Returned (Gives h good))) :
    Ok (execs (globVal program n) (callN program n) n ((ccam_direct_elf_with_record.body.getD 13 .cont) :: rest) env h1) (Returned (Gives h good)) := by
  simp only [ccam_direct_elf_with_record, List.getD_cons_succ, List.getD_cons_zero]
  refine step_for fs.length (Allowed fs entry h1) ⟨.refl _, by omega, by omega⟩ (fun i h' hi C => ?_) (fun i h' hi C => ?_) (fun h' C => H h' C)
  · ev [e1, (P.grow C.grows).list, List.length_map, P.length]; simp
  have hi' : i < as.length := by have := P.length; omega
  obtain ⟨f, q, hf, F0⟩ := P.at (i := i) (by omega)
  rw [Int.toNat_ofNat] at hf F0
  have hm := List.mem_of_getElem? hf
  have F := F0.grow C.grows
  have a1 : getIndex h' (.ref fl) (.int i) = .ok (.ref (as.getD i 0)) := by
    rw [index_map .ref 0 (P.grow C.grows).list, if_pos (by omega), Int.toNat_ofNat]
  refine step_decl (v := .ref (as.getD i 0)) (h' := h') (by ev [e1, a1]) ?_
  refine step_for f.sites.length (fun j h2 => h' = h2 ∧ ∀ (k : Nat) s, k < j → f.sites[k]? = some s → s.callee ≠ entry) ⟨rfl, by omega⟩
    (fun j h2 hj J => ?_) (fun j h2 hj J => ?_) (fun h2 J => ?_)
  · obtain ⟨rfl, -⟩ := J
    ev [F.sl, F.sites, List.length_map, F.count]; simp
  · obtain ⟨rfl, J⟩ := J
    have hj' : j < q.ss.length := F.count ▸ hj
    obtain ⟨s, hs, SI⟩ := F.siteAt hj'
    have a2 : getIndex h' (.ref q.sl) (.int j) = .ok (.ref (q.ss.getD j 0)) := by
      rw [index_map .ref 0 F.sites, if_pos (by omega), Int.toNat_ofNat]
    by_cases hc : s.callee = entry
    · exact step_refuse (G.trans C.grows) (s := "unsupported_call_to_direct_entry") (by ev [F.sl, a2, SI.callee, e2, hc]) (by ev [])
        fun x hx e => .inl ⟨_, rfl, fun e => .inl ⟨_, rfl, fun e => hx⟩⟩
    refine step_skip (by ev [F.sl, a2, SI.callee, e2, hc]) ?_
    fin
    refine .inr ⟨.inl trivial, trivial, trivial, fun k s' hk hs' => ?_⟩
    by_cases e : k < j
    · exact J k s' e hs'
    · obtain rfl : k = j := by omega
      rw [hs] at hs'; cases hs'; exact hc
  obtain ⟨rfl, J⟩ := J
  refine step_decl_call (by ev [e1, a1]) (profile_ok F (O.bodies f hm) (fun r hr => (hp f hm r hr).1) (O.heads f hm).params n) ?_
  rintro _ h3 ⟨g3, s, rfl, hs⟩
  by_cases e : s = ""
  · refine step_skip (by ev [e]) ?_
    fin
    refine .inr ⟨.inl trivial, by rw [show env.length + 1 + 1 + 1 - (env.length + 1) = 2 by omega]; rfl, C.grows.trans g3, fun k f' hk hf' s hs => ?_, fun k f' hk hf' => ?_⟩
    · by_cases e : k < i
      · exact C.sites k f' e hf' s hs
      · obtain rfl : k = i := by omega
        rw [hf] at hf'; cases hf'
        obtain ⟨j, hj⟩ := List.mem_iff_getElem?.1 hs
        exact J j s (List.getElem?_eq_some_iff.1 hj).1 hj
    · by_cases e : k < i
      · exact C.init k f' e hf'
      · obtain rfl : k = i := by omega
        rw [hf] at hf'; cases hf'; exact hs ‹_›
  · exact step_refuse (G.trans (C.grows.trans g3)) (s := s) (by ev [e]) (by ev []) fun x hx e => .inl ⟨_, rfl, fun e => hx⟩

/-- What a file that `ccam_direct_elf_with_record` answers with `ok` is, for the program `P`. -/
structure Filed (P : Ccam.Program) (o : Direct.Options) (file : List Byte) : Prop where
  valid : Valid P
  taken : Taken P o
  file : file = Direct.elf P o

theorem Gives.mono {h h' : Heap} (G : Grows h h') {good good' : List Byte → Prop} (H : ∀ bs, good bs → good' bs) {x : Val × Heap}
    (K : Gives h' good x) : Gives h good' x := by
  obtain ⟨g, a, b, ok, h1, h2, h3, h4, h5⟩ := K
  have := G.size
  refine ⟨G.trans g, a, b, ok, h1, by omega, h3, h4, fun e => ?_⟩
  obtain ⟨h6, bs, h7, h8⟩ := h5 e
  exact ⟨by omega, bs, h7, H bs h8⟩

theorem decode_call {f : RawFunc} {pc : Nat} {r : RawInstr} {dst : Option Nat} {c : Nat} {args : List Nat}
    (h : decodeInstr f.sites pc r = .call dst c args) : ∃ s ∈ f.sites, s.callee.toNat = c := by
  by_cases h17 : r.op = 17
  · simp only [decodeInstr, h17, Int.reduceEq, if_false, if_true] at h
    cases hs : f.sites.find? fun s : RawSite => decide (s.pc = (pc : Int)) with
    | none => rw [hs] at h; cases h
    | some s =>
      rw [hs] at h
      simp only [decodeSite, Ccam.Instr.call.injEq] at h
      exact ⟨s, List.mem_of_find?_eq_some hs, h.2.1⟩
  · simp only [decodeInstr, if_neg h17] at h
    have go : ∀ {p : Prop} [Decidable p] {a b : Ccam.Instr}, a ≠ .call dst c args → (if p then a else b) = .call dst c args →
        b = .call dst c args := by
      intro p _ a b h1 h2
      by_cases hp : p
      · rw [if_pos hp] at h2; exact absurd h2 h1
      · rwa [if_neg hp] at h2
    iterate 15 replace h := go (fun e => by cases e) h
    cases h

/-- **The direct backend's source writes the proved program file.** Given records that hold a CCAM v0.1 program, whenever
`ccam_direct_elf_with_record` returns and answers `ok`, the program is valid and its bytes are `Direct.elf`. -/
theorem direct_ok (P : ProgIs h fl as fs) (hp : Plain fs) (hl : ∀ f ∈ fs, Latin f.name) (entry steps : Int) (rec : Bool) (n : Nat) :
    Ok (callN program n "ccam_direct_elf_with_record" [.ref fl, .int entry, .int steps, .bool rec] h)
      (Gives h (Filed (decode fs entry) ⟨rec, steps.toNat⟩)) := by
  refine ok_call_more (g := ccam_direct_elf_with_record) 1 rfl rfl (fun n hn => ?_) n
  have hn0 : 0 < n := hn
  have first := @sizes_ok h fl as fs P
  have second := @direct_checks_ok h fl as fs
  have third := @tail_ok
  simp only [tailStmts, ccam_direct_elf_with_record, List.getD_cons_succ, List.getD_cons_zero, List.drop_succ_cons, List.drop_zero] at first second third ⊢
  by_cases h0 : steps < 0 ∨ steps > 10000000
  · refine step_refuse (.refl h) (s := "invalid_step_budget") (by ev [g_max_steps hn0]; cmp) (by ev []) fun _ h _ => h
  refine step_skip (by ev [g_max_steps hn0]; cmp) ?_
  by_cases h1 : entry < 0 ∨ entry ≥ as.length
  · refine step_refuse (.refl h) (s := "direct_backend_requires_one_entry") (by ev [P.list, List.length_map]; cmp) (by ev []) fun _ h _ => h
  refine step_skip (by ev [P.list, List.length_map]; cmp) ?_
  obtain ⟨f, q, hf, F⟩ := P.at (i := entry) (by omega)
  refine step_decl (v := .ref (as.getD entry.toNat 0)) (h' := h) (by ev [index_map .ref 0 P.list]; rw [if_pos (by omega)]) ?_
  obtain ⟨b1, e1, k1⟩ : ∃ b1 : Bool, b1 = (decide (f.ret = 1) && decide (0 < f.types.length)) ∧ (b1 = true → f.ret = 1) :=
    ⟨_, rfl, by simp; intro h _; exact h⟩
  obtain ⟨b2, e2, k2⟩ : ∃ b2 : Bool, b2 = (rec && decide (f.ret = 3)) ∧ (b2 = true → rec = true ∧ f.ret = 3) := ⟨_, rfl, by simp⟩
  refine step_decl (v := .bool b1) (h' := h) (by
    ev [F.ret, g_return_int hn0, F.tl, F.types, List.length_map]; rw [e1]; by_cases e : f.ret = 1 <;> simp [e]) ?_
  refine step_decl (v := .bool b2) (h' := h) (by
    ev [F.ret, g_return_void hn0]; rw [e2]; cases rec <;> simp) ?_
  clear e1 e2
  by_cases h2 : f.params ≠ 0 ∨ (b1 = false ∧ b2 = false)
  · refine step_refuse (.refl h) (s := "unsupported_direct_profile") (by
      ev [F.params]; rcases h2 with e | ⟨e, e'⟩ <;> cases b1 <;> cases b2 <;> simp_all) (by ev []) fun _ h _ => h
  refine step_skip (by ev [F.params]; cases b1 <;> cases b2 <;> simp_all) ?_
  obtain ⟨c, ec⟩ : ∃ c : Bool, c = (decide (1 < fs.length) || decide (0 < f.sites.length)) := ⟨_, rfl⟩
  have hlen := P.length
  refine step_decl (v := .bool c) (h' := h) (by
    ev [P.list, List.length_map, F.sl, F.sites, F.count, hlen]; rw [ec]; by_cases e : 1 < fs.length <;> by_cases e' : 0 < f.sites.length <;> simp [e, e'] <;> omega) ?_
  refine step_decl (v := .ref h.length) (h' := h ++ [.list []]) (by ev []) ?_
  refine step_decl (v := .int 0) (h' := h ++ [.list []]) (by ev []) ?_
  refine step_decl (v := .int 0) (h' := h ++ [.list []]) (by ev []) ?_
  refine first hn0 fun h3 Z => ?_
  refine step_decl_call (by ev [sizeEnv]) (multi_ok (P.grow Z.grows) n) ?_
  rintro _ h4 ⟨a, b, s, rfl, g4, k4, H4⟩
  have g34 := g4
  replace g4 := Z.grows.trans g4
  simp only at k4
  cases b with
  | false => exact step_refuse g4 (s := s) (by ev [k4, verdictObj]) (by ev [k4, verdictObj]) fun _ h _ => h
  | true =>
  refine step_skip (by ev [k4, verdictObj]) ?_
  have O := H4 rfl
  refine second (P.grow g4) g4 O hp rfl rfl fun h5 C => ?_
  have he : ((entry.toNat : Nat) : Int) = entry := by omega
  let S : Setting := { C := ⟨h5, h5.length + 1, h5.length, h5.length + 2, by omega, by omega⟩, fl := fl, ef := as.getD entry.toNat 0, bl := h.length, vl := a, as := as, fs := fs, entry := entry.toNat, o := ⟨rec, steps.toNat⟩, b1 := b1, b2 := b2 }
  have SP : S.P = decode fs entry := by simp only [Setting.P, S, he]
  have hent : entry.toNat < fs.length := by omega
  have noEntry : ∀ g ∈ fs, ∀ s ∈ g.sites, s.callee ≠ entry := fun g hg => by
    obtain ⟨k, hk⟩ := List.mem_iff_getElem?.1 hg
    exact C.sites k g (List.getElem?_eq_some_iff.1 hk).1 hk
  have calls : c = Direct.calls (decode fs entry) := by
    have h6 : (decode fs entry).funcs.length = fs.length := by simp [decode]
    rw [ec, Direct.calls, h6]
    by_cases h7 : 1 < fs.length
    · simp [h7]
    · have : ¬0 < f.sites.length := fun h8 => by
        have hs := List.getElem_mem h8
        obtain ⟨h9, g, hg, -⟩ := ((O.bodies f (List.mem_of_getElem? hf)).sites.good _ hs).callee
        have := (List.getElem?_eq_some_iff.1 hg).1
        exact noEntry f (List.mem_of_getElem? hf) _ hs (by omega)
      simp [h7, this]
  have slots : Direct.slots (decode fs entry) = slotsOf fs := slots_decode fs entry
  have regs : ∀ g ∈ fs, g.types.length ≤ if c then 15 else 256 := by simpa using Z.regs
  have regs' : ∀ g ∈ fs, g.types.length ≤ 256 := fun g hg => Nat.le_trans (regs g hg) (by split <;> omega)
  have good : S.Good := {
    prog := P.grow (g4.trans C.grows)
    ok := by simpa only [S, he] using O
    plain := hp
    bases := (g34.trans C.grows).list Z.bases
    total := Z.total
    budget := by simp only [S]; omega
    regs := fun g hg => by rw [SP, slots]; exact slotsOf_ge hg
    slots := by rw [SP, slots]; exact slotsOf_le regs'
    name := fun g hg => ⟨hl g hg, by have := (O.heads g hg).nameLen; omega⟩ }
  have env : S.env.drop 4 = ("valid", .ref a) :: sizeEnv fl h.length (as.getD entry.toNat 0) entry steps rec c b1 b2 (slotsOf fs) (base fs fs.length) := by
    simp only [Setting.env, SP, slots, ← calls, List.drop_succ_cons, List.drop_zero, sizeEnv]
    simp only [S, he, show ((steps.toNat : Nat) : Int) = steps by omega]
  have last := third good (h := h5) rfl rfl rfl rfl hn
  rw [env, SP] at last
  refine last.mono fun y hy => ?_
  have fin : ∀ bs, (bs = Direct.elf (decode fs entry) S.o ∧ (Direct.code (decode fs entry) S.o).length ≤ 1048576) →
      Filed (decode fs entry) ⟨rec, steps.toNat⟩ bs := by
    rintro bs ⟨k5, k6⟩
    refine ⟨decode_valid hp O, ⟨fun g hg => ?_, fun g hg hr => ?_, fun g hg i hi dst args e => ?_, fun g hg => ?_, by simp only; omega, k6, fun g hg => ?_⟩, k5⟩
    · obtain ⟨g, hg', rfl⟩ := List.mem_map.1 hg
      obtain ⟨k, hk⟩ := List.mem_iff_getElem?.1 hg'
      exact C.init k g (List.getElem?_eq_some_iff.1 hk).1 hk
    · have : g = decodeFunc f := by simpa [decode, hf] using hg.symm
      subst this
      cases b2 with
      | true => exact (k2 rfl).1
      | false =>
        cases b1 with
        | true => simp [decodeFunc, retOf, k1 rfl] at hr
        | false => simp at h2
    · obtain ⟨g, hg', rfl⟩ := List.mem_map.1 hg
      obtain ⟨pc, hpc⟩ := List.mem_iff_getElem?.1 hi
      simp only [decodeFunc, List.getElem?_mapIdx, Option.map_eq_some'] at hpc
      obtain ⟨r, -, hr⟩ := hpc
      obtain ⟨s, hs, hs'⟩ := decode_call (hr.trans e)
      have := ((O.bodies g hg').sites.good s hs).callee.1
      refine noEntry g hg' s hs ?_
      simp only [decode] at hs'
      omega
    · obtain ⟨g, hg', rfl⟩ := List.mem_map.1 hg
      rw [← calls]
      simpa [decodeFunc] using regs g hg'
    · obtain ⟨g, hg', rfl⟩ := List.mem_map.1 hg
      exact (O.heads g hg').nameLen
  rcases y with ⟨fl, e, h9⟩
  cases fl with
  | ret v => exact Gives.mono (g4.trans C.grows) fin hy
  | next => exact Gives.mono (g4.trans C.grows) fin hy
  | brk => trivial
  | cont => trivial

/-- What the bytes of a program file for `P` do when a process starts from them. -/
structure Works (P : Ccam.Program) (o : Direct.Options) (file : List Byte) : Prop where
  /-- The program is valid CCAM, so its meaning is defined. -/
  valid : Valid P
  /-- Under these limits CCAM gives the program one outcome, after some number of steps. -/
  outcome : ∃ out k, Direct.Ends P (Direct.limits o) out k
  /-- The process ends, and shows that outcome and that number of steps. -/
  ends : ∀ E s, Direct.Started file Direct.room E s → ∀ out k, Direct.Ends P (Direct.limits o) out k →
    ∃ n st w, Direct.run E n s = some (.exit st w) ∧ Direct.Shows P o E.answer out k st w
  /-- However it ends, it shows CCAM's outcome; it never faults. -/
  only : ∀ E s, Direct.Started file Direct.room E s → ∀ n r, Direct.run E n s = some r →
    ∃ out k st w, r = .exit st w ∧ Direct.Ends P (Direct.limits o) out k ∧ Direct.Shows P o E.answer out k st w

theorem Filed.works {P : Ccam.Program} {o : Direct.Options} {file : List Byte} (F : Filed P o file) : Works P o file := by
  obtain ⟨V, T, rfl⟩ := F
  exact ⟨V, Direct.ends_total P o, fun _ _ hs _ _ he => Direct.elf_correct V T hs he, fun _ _ hs _ _ hr => Direct.elf_refines V T hs hr⟩

/-- **The direct backend is correct, from its source to the running process.** Given records that hold a CCAM v0.1 program,
whenever `ccam_direct_elf_with_record` returns and answers `ok`, a process started from its bytes ends with CCAM's
outcome and step count, and in no other way. -/
theorem direct_backend_correct (P : ProgIs h fl as fs) (hp : Plain fs) (hl : ∀ f ∈ fs, Latin f.name) (entry steps : Int) (rec : Bool)
    (n : Nat) : Ok (callN program n "ccam_direct_elf_with_record" [.ref fl, .int entry, .int steps, .bool rec] h)
      (Gives h (Works (decode fs entry) ⟨rec, steps.toNat⟩)) :=
  (direct_ok P hp hl entry steps rec n).mono fun _ => Gives.mono (.refl h) fun _ => Filed.works
end

end CapstanVerification.Source
