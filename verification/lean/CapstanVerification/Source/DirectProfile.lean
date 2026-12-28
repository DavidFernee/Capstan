import CapstanVerification.Source.DirectLink

/-!
The direct backend's own source, ninth part: `ccam_direct_profile`. When it accepts a function, no path reads a
register before something has written it.
-/

set_option maxHeartbeats 1600000

namespace CapstanVerification.Source

open Evaluator Compiler
open Compiler.Direct (reads writes Unset Initialised)

attribute [local irreducible] execs exec Ok callN

/-! ### What the profile notes for each instruction -/

/-- A `CCAMDirectFlow`; -1 stands for nothing. -/
structure Flow5 where
  r1 : Int
  r2 : Int
  w : Int
  n1 : Int
  n2 : Int

def flowObj (v : Flow5) : Obj := .struct "CCAMDirectFlow"
  [("read_first", .int v.r1), ("read_second", .int v.r2), ("write_register", .int v.w), ("next_first", .int v.n1),
   ("next_second", .int v.n2)]

/-- The note `v` is right for the instruction `r` at `pc`. -/
structure FlowIs (f : RawFunc) (pc : Nat) (r : RawInstr) (v : Flow5) : Prop where
  reads : ∀ x ∈ reads (decodeInstr f.sites pc r), (x : Int) = v.r1 ∨ (x : Int) = v.r2 ∨
    r.op = 17 ∧ ∃ s, f.sites.find? (fun s : RawSite => decide (s.pc = (pc : Int))) = some s ∧ (x : Int) ∈ s.args
  writes : ∀ x : Nat, v.w = x → writes (decodeInstr f.sites pc r) = some x
  succs : ∀ t ∈ Ccam.succs pc (decodeInstr f.sites pc r), (t : Int) = v.n1 ∨ (t : Int) = v.n2 ∨ f.code.length ≤ t

/-- The object that is being filled in. -/
theorem app_set (h : Heap) (o o' : Obj) : (h ++ [o]).set h.length o' = h ++ [o'] := by simp

theorem app_get (h : Heap) (o : Obj) : (h ++ [o])[h.length]? = some o := holds_new h o []

/-- The body of the first loop. -/
def noteStmts : List Stmt := nthInside (nthInside ccam_direct_profile.body 1) 1

def noteEnv (a fl pc : Nat) : Env := [("pc", .int pc), ("flow", .ref fl), ("fn", .ref a)]

section
variable {h0 h : Heap} {a fl pc : Nat} {q : Places} {fs : List RawFunc} {f : RawFunc} {r : RawInstr}

/-- The statement that chooses by the instruction's number. -/
def noteChoice : List Stmt := (noteStmts.drop 3).take 1

theorem index_ins {h : Heap} (I : FuncIs h a q f) (hr : f.code[pc]? = some r) :
    getIndex h (.ref q.il) (.int pc) = .ok (.ref (q.as.getD pc 0)) ∧ InstrIs h (q.as.getD pc 0) r := by
  have h1 := (List.getElem?_eq_some_iff.1 hr).1
  have h2 := I.code.length
  obtain ⟨r', hr', I'⟩ := I.code.at (i := pc) (by omega)
  rw [Int.toNat_ofNat] at hr' I'
  rw [hr] at hr'; cases hr'
  refine ⟨?_, I'⟩
  rw [index_map .ref 0 I.code.list, if_pos (by omega), Int.toNat_ofNat]

/-- The first statement of a block, from what it does alone. -/
theorem step_first {glob : String → R Val} {call : String → List Val → Heap → R (Val × Heap)} {n : Nat} {env : Env} {h : Heap}
    {s : Stmt} {rest : List Stmt} {Q R' : Flow × Env × Heap → Prop} (H : Ok (execs glob call n [s] env h) R')
    (K : ∀ y, R' y → Goes (execs glob call n rest) Q y) : Ok (execs glob call n (s :: rest) env h) Q := by
  rw [execs_cons, ok_andThen] at H ⊢
  refine H.mono ?_
  rintro ⟨fl, e, h⟩ a
  refine K _ ?_
  cases fl
  · rw [goes_next, execs_nil, ok_ok] at a; exact a
  all_goals exact a

theorem step_setf {glob : String → R Val} {call : String → List Val → Heap → R (Val × Heap)} {n : Nat} {env : Env} {h : Heap}
    {rest : List Stmt} {Q : Flow × Env × Heap → Prop} {x g : String} {e : Expr} {v : Val} {o o' : Obj}
    (hx : get env x = some (.ref h.length)) (he : evalE glob call env e (h ++ [o]) = .ok (v, h ++ [o]))
    (hw : withField (some o) g v = .ok o') (H : Ok (execs glob call n rest env (h ++ [o'])) Q) :
    Ok (execs glob call n (.assign (.field (.var x) g) e :: rest) env (h ++ [o])) Q := by
  rw [execs_cons, exec_assign_field]
  simp only [evalE, hx, orStuck_some, ok_bind, he, setField_ref, app_get, hw, app_set, andThen_next]; exact H

syntax "note_run" : tactic
set_option hygiene false in
macro_rules
  | `(tactic| note_run) => `(tactic|
      run_ok [h, g_op_jump hn0, g_op_trap hn0, g_op_call hn0, g_op_ret_void hn0, g_op_const_i hn0, g_op_add_i hn0, g_op_lt_i hn0,
        g_op_const_b hn0, g_op_move hn0, g_op_ret hn0, g_op_branch hn0, g_op_not_b hn0, app_set, app_get, flowObj, (J _).dst,
        (J _).lhs, (J _).rhs, (J _).src, (J _).target, (J _).ifTrue, (J _).ifFalse,
        (F _).il, (F _).code.list, List.length_map, I.code.length, Int.reduceLE, Int.reduceLT])

/-- The note is right: a case of `FlowIs`. -/
syntax "note_end" "[" Lean.Parser.Tactic.simpLemma,* "]" : tactic
set_option hygiene false in
macro_rules
  | `(tactic| note_end [$ls,*]) => `(tactic| (
      refine ⟨⟨_, _, _, _, _⟩, ⟨?_, ?_, ?_⟩, rfl⟩
      all_goals
        simp [decodeInstr, h, reads, writes, Ccam.succs, $ls,*]
        try omega))

syntax "note_next" "[" Lean.Parser.Tactic.simpLemma,* "]" : tactic
set_option hygiene false in
macro_rules
  | `(tactic| note_next [$ls,*]) => `(tactic| (
      refine fun _ => ⟨fun _ _ => ?_, fun _ => ?_⟩
      all_goals note_end [$ls,*]))

theorem note_ok (I : FuncIs h a q f) (hr : f.code[pc]? = some r) (B : BodyOk fs f) (h18 : r.op ≠ 18) {n : Nat} (hn : 1 ≤ n) :
    Ok (execs (globVal program n) (callN program n) n noteChoice
        (("instruction", .ref h.length) :: ("op", .int r.op) :: ("ins", .ref (q.as.getD pc 0)) :: noteEnv a fl pc)
        (h ++ [flowObj ⟨-1, -1, -1, -1, -1⟩]))
      fun y => y.1 = .next ∧ y.2.1 = ("instruction", .ref h.length) :: ("op", .int r.op) :: ("ins", .ref (q.as.getD pc 0)) :: noteEnv a fl pc ∧
        ∃ v, FlowIs f pc r v ∧ y.2.2 = h ++ [flowObj v] := by
  have hn0 : 0 < n := hn
  have hm := List.mem_of_getElem? hr
  have hlen := (List.getElem?_eq_some_iff.1 hr).1
  have J : ∀ o, InstrIs (h ++ [o]) (q.as.getD pc 0) r := fun o => (index_ins I hr).2.grow (grows_append h _)
  have F : ∀ o, FuncIs (h ++ [o]) a q f := fun o => I.grow (grows_append h _)
  have hsz := B.single.sizes.2
  rw [List.length_map] at hsz
  simp only [noteChoice, noteStmts, nthInside, Stmt.inside, ccam_direct_profile, List.getD_cons_succ, List.getD_cons_zero, List.drop_succ_cons,
    List.drop_zero, List.take_succ_cons, List.take_zero, noteEnv]
  by_cases h17 : r.op = 17
  · obtain ⟨s, hs, hpc⟩ := B.sites.all pc r hr h17
    have hfind : ∃ s', f.sites.find? (fun s : RawSite => decide (s.pc = (pc : Int))) = some s' := by
      rw [← Option.isSome_iff_exists, List.find?_isSome]; exact ⟨s, hs, by simpa using hpc⟩
    obtain ⟨s', hs'⟩ := hfind
    have G := B.sites.good s' (List.mem_of_find?_eq_some hs')
    have op := h17
    have hpc' := G.pos
    iterate 3 refine step_else (by op_is) ?_
    refine step_then (by op_is) ?_
    refine step_else (by ev [op, g_op_add_i hn0, g_op_lt_i hn0, Int.reduceLE]) ?_
    iterate 2 refine step_else (by op_is) ?_
    refine step_then (by op_is) ?_
    refine step_decl_call (by ev []) (direct_site_ok (F _) hs' n) ?_
    rintro _ _ ⟨rfl, b, rfl, HS⟩
    have S := fun o => HS _ (F o)
    refine step_skip (by ev [(S _).pc]; cond_eq) ?_
    fin
    refine step_setf rfl (by ev [(J _).dst]) rfl ?_
    refine step_then (by op_is) ?_
    refine step_decl_call (by ev []) (direct_site_ok (F _) hs' n) ?_
    rintro _ _ ⟨rfl, b, rfl, HS⟩
    replace HS := fun o => HS _ (F o)
    obtain ⟨-, g, hg, hga, hT, hv, hd⟩ := G.callee
    have hw : s'.has = true → ∃ d : Nat, s'.dst = d := fun e => by
      have : ¬g.ret = 3 := fun e' => by rw [hv e'] at e; cases e
      obtain ⟨d, hd, -⟩ := (hd this).2.nat
      exact ⟨d, hd⟩
    have hA : ∀ x ∈ s'.args.map Int.toNat, (x : Int) ∈ s'.args := fun x hx => by
      obtain ⟨y, hy, rfl⟩ := List.mem_map.1 hx
      obtain ⟨k, hk⟩ := List.getElem?_of_mem hy
      obtain ⟨t, ht, -⟩ := hT k y hk
      rwa [Int.toNat_of_nonneg ht.1]
    cases hh : s'.has with
    | false =>
      run_ok [app_set, app_get, flowObj, (HS _).has, hh, (HS _).dst, (F _).il, (F _).code.list, List.length_map, I.code.length]
      refine fun _ _ => ⟨fun _ _ => ?_, fun _ => ?_⟩
      all_goals
        refine ⟨⟨_, _, _, _, _⟩, ⟨fun x hx => .inr (.inr ⟨h17, s', hs', hA x (by simpa [decodeInstr, h17, hs', decodeSite, reads] using hx)⟩), ?_, ?_⟩, rfl⟩
        all_goals
          simp [decodeInstr, h17, hs', decodeSite, hh, writes, Ccam.succs]
          try omega
          try (intro x hx; have hx : s'.dst = x := hx; omega)
    | true =>
      obtain ⟨d, hd⟩ := hw hh
      run_ok [app_set, app_get, flowObj, (HS _).has, hh, (HS _).dst, (F _).il, (F _).code.list, List.length_map, I.code.length]
      refine fun _ _ => ⟨fun _ _ => ?_, fun _ => ?_⟩
      all_goals
        refine ⟨⟨_, _, _, _, _⟩, ⟨fun x hx => .inr (.inr ⟨h17, s', hs', hA x (by simpa [decodeInstr, h17, hs', decodeSite, reads] using hx)⟩), ?_, ?_⟩, rfl⟩
        all_goals
          simp [decodeInstr, h17, hs', decodeSite, hh, writes, Ccam.succs]
          try omega
          try (intro x hx; have hx : s'.dst = x := hx; omega)
  · have G := B.single.instrs r.static (List.mem_map_of_mem hm)
    rw [RawInstr.static, if_neg h17, List.length_map] at G
    rcases G with h | ⟨h, h1⟩ | ⟨h, h1⟩ | ⟨h, t, h1, h2⟩ | ⟨h, h1, h2, h3⟩ | ⟨h, h1, h2, h3⟩ | ⟨h, h1, h2⟩ | ⟨h, h1, h2⟩ |
      ⟨h, h1, h2, h3⟩ | ⟨h, t, h1, h2, h3, h4⟩ | ⟨h, h1⟩ | ⟨h, h1⟩
    · exact absurd h h18
    · obtain ⟨d, e1, b1⟩ := h1.nat
      note_run
      note_next [e1]
    · obtain ⟨d, e1, b1⟩ := h1.nat
      note_run
      note_next [e1]
    · obtain ⟨d, e1, b1⟩ := h1.nat
      obtain ⟨e, e2, b2⟩ := h2.nat
      note_run
      note_next [e1, e2]
    · obtain ⟨d, e1, b1⟩ := h1.nat
      obtain ⟨l, e2, b2⟩ := h2.nat
      obtain ⟨u, e3, b3⟩ := h3.nat
      rcases h with h | h | h | h | h
      all_goals
        note_run
        note_next [e1, e2, e3]
    · obtain ⟨d, e1, b1⟩ := h1.nat
      obtain ⟨l, e2, b2⟩ := h2.nat
      obtain ⟨u, e3, b3⟩ := h3.nat
      rcases h with h | h
      all_goals
        note_run
        note_next [e1, e2, e3]
    · obtain ⟨d, e1, b1⟩ := h1.nat
      obtain ⟨l, e2, b2⟩ := h2.nat
      note_run
      note_next [e1, e2]
    · obtain ⟨t, e⟩ : ∃ t : Nat, r.target = t := ⟨r.target.toNat, by omega⟩
      note_run
      note_end [e]
    · obtain ⟨l, e1, b1⟩ := h1.nat
      obtain ⟨t2, e2⟩ : ∃ t : Nat, r.ifTrue = t := ⟨r.ifTrue.toNat, by omega⟩
      obtain ⟨t3, e3⟩ : ∃ t : Nat, r.ifFalse = t := ⟨r.ifFalse.toNat, by omega⟩
      note_run
      note_end [e1, e2, e3]
    · obtain ⟨l, e1, b1⟩ := h1.nat
      note_run
      note_end [e1]
    · note_run
      note_end []
    · note_run
      note_end []

/-- After `i` rounds of the first loop. -/
structure Notes (f : RawFunc) (h0 : Heap) (fl i : Nat) (h : Heap) : Prop where
  grows : Grows h0 h
  notes : ∃ vs : List Flow5, vs.length = i ∧ Holds h fl (vs.map flowObj) ∧
    ∀ (k : Nat) r v, f.code[k]? = some r → vs[k]? = some v → FlowIs f k r v

theorem notes_round (N : Notes f h0 fl pc h) (hfl : h0.length ≤ fl) (I : FuncIs h0 a q f) (hr : f.code[pc]? = some r) (B : BodyOk fs f)
    (h18 : r.op ≠ 18) {n : Nat} (hn : 1 ≤ n) :
    Ok (execs (globVal program n) (callN program n) n noteStmts (noteEnv a fl pc) h)
      (Left (noteEnv a fl pc).length fun y => y.1 = .next ∧ y.2.1 = noteEnv a fl pc ∧ Notes f h0 fl (pc + 1) y.2.2) := by
  have I1 := I.grow N.grows
  obtain ⟨vs, v1, v2, v3⟩ := N.notes
  obtain ⟨e1, J⟩ := index_ins I1 hr
  have h := note_ok (fl := fl) I1 hr B h18 hn
  simp only [noteChoice, noteStmts, nthInside, Stmt.inside, ccam_direct_profile, List.getD_cons_succ, List.getD_cons_zero, List.drop_succ_cons,
    List.drop_zero, List.take_succ_cons, List.take_zero, noteEnv] at h ⊢
  refine step_decl (by ev [I1.il, e1]) ?_
  refine step_decl (by ev [J.op]) ?_
  refine step_decl (v := .ref _) (h' := _ ++ [flowObj ⟨-1, -1, -1, -1, -1⟩]) (by ev [fits' (x := 0 - 1) (by decide) (by decide)]) ?_
  refine step_first h ?_
  rintro ⟨_, _, _⟩ ⟨rfl, rfl, v, v4, rfl⟩
  have st : ∀ o ∈ vs.map flowObj, ∃ n fs, o = .struct n fs := fun o ho => by
    obtain ⟨p, -, rfl⟩ := List.mem_map.1 ho; exact ⟨_, _, rfl⟩
  obtain ⟨xs, x1, x2⟩ := v2.push (o := flowObj v) st
  rw [goes_next]
  run_ok [holds_append x1]
  refine ⟨((N.grows.put _).set hfl _), vs ++ [v], by simp [v1], by simpa using x2, fun k r' v' h5 h6 => ?_⟩
  rcases Nat.lt_or_ge k vs.length with h7 | h7
  · rw [List.getElem?_append_left h7] at h6; exact v3 k r' v' h5 h6
  · have h8 := (List.getElem?_eq_some_iff.1 h6).1
    simp only [List.length_append, List.length_cons, List.length_nil] at h8
    obtain rfl : k = vs.length := by omega
    rw [v1, hr] at h5
    simp only [List.getElem?_concat_length, Option.some.injEq] at h6
    cases h5; subst h6; rw [v1]; exact v4

end

end CapstanVerification.Source
