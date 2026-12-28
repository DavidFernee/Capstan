import CapstanVerification.Scalar.Eval

/-!
# The instructions of a program do what the program means

`program_works` is step 4 of the route on the side of the model: if a CCAM program is the translation of a scalar
Capstan program, then every run of it that ends shows what the source means, or stopped at one of the machine's two limits.
-/

set_option linter.unusedSectionVars false

namespace CapstanVerification.Scalar

open Compiler Compiler.Ccam
open CapstanVerification (Ty Val)

/-- The run goes on at `k` with the variables of `env`. -/
def GoesOn (P : Program) (lim : Limits) (C : Ctx) (i : Nat) (dst : Option Nat) (R : List Frame) (o : Outcome) (n k : Nat) (env : Env) : Prop :=
  ∃ ρ n' c, n' ≤ n ∧ Match C ρ env ∧ Fit C env ∧ run P lim n' ⟨⟨i, k, ρ, dst⟩, R, c⟩ = some o

/-- Where the machine is when a statement has ended in the given way. -/
def Leaves (P : Program) (lim : Limits) (C : Ctx) (i : Nat) (dst : Option Nat) (R : List Frame) (o : Outcome) (n : Nat) (b c : Option Nat) (k : Nat) (env : Env) : Flow → Prop
  | .next => GoesOn P lim C i dst R o n k env
  | .brk => ∃ t, b = some t ∧ GoesOn P lim C i dst R o n t env
  | .cont => ∃ t, c = some t ∧ GoesOn P lim C i dst R o n t env
  | .ret v => Promised C.ret v ∧ ∃ n', n' ≤ n ∧ Back P lim i dst R n' o v

/-- What a finished run says about a statement whose instructions it has reached. -/
def Done (P : Program) (lim : Limits) (C : Ctx) (i : Nat) (dst : Option Nat) (R : List Frame) (o : Outcome) (n : Nat) (b c : Option Nat) (k : Nat) (Q : Except TrapCode (Flow × Env) → Prop) : Prop :=
  Over o ∨ (∃ t, Q (.error t) ∧ Fails t o) ∨ ∃ fl env, Q (.ok (fl, env)) ∧ Leaves P lim C i dst R o n b c k env fl

theorem GoesOn.mono {P lim C i dst R o n m k env} (G : GoesOn P lim C i dst R o n k env) (h : n ≤ m) : GoesOn P lim C i dst R o m k env := by
  obtain ⟨ρ, n', c, l, G⟩ := G; exact ⟨ρ, n', c, by omega, G⟩

theorem Leaves.mono {P lim C i dst R o n m b c k env fl} (G : Leaves P lim C i dst R o n b c k env fl) (h : n ≤ m) : Leaves P lim C i dst R o m b c k env fl := by
  cases fl with
  | next => exact GoesOn.mono G h
  | brk | cont => obtain ⟨t, e, G⟩ := G; exact ⟨t, e, G.mono h⟩
  | ret v => obtain ⟨p, n', l, G⟩ := G; exact ⟨p, n', by omega, G⟩

theorem Done.mono {P lim C i dst R o n m b c k} {Q Q' : Except TrapCode (Flow × Env) → Prop} (D : Done P lim C i dst R o n b c k Q) (h : n ≤ m) (q : ∀ x, Q x → Q' x) :
    Done P lim C i dst R o m b c k Q' := by
  rcases D with z | ⟨t, z, f⟩ | ⟨fl, env, z, G⟩
  · exact .inl z
  · exact .inr (.inl ⟨t, q _ z, f⟩)
  · exact .inr (.inr ⟨fl, env, q _ z, G.mono h⟩)

theorem simple_next {fns env s fl env'} (h : s.Simple) (r : Run fns env s (.ok (fl, env'))) : fl = .next := by
  cases r <;> first | rfl | exact h.elim

/-- No two variables share a register. -/
def Apart (C : Ctx) : Prop := ∀ x y q, C.reg x = some q → C.reg y = some q → x = y

theorem match_set {C : Ctx} {ρ env x q v} (I : Apart C) (h : C.reg x = some q) (M : Match C ρ env) : Match C (setReg ρ q v) (bind env x v) := by
  intro y q' hy
  by_cases e : y = x
  · subst e; obtain rfl := Option.some.inj (h.symm.trans hy); simp [setReg, bind]
  · have : q' ≠ q := by rintro rfl; exact e (I y x _ hy h)
    simp only [setReg, bind, if_neg e, if_neg this]; exact M y q' hy

theorem fit_set {C : Ctx} {env x q t v} (h : C.reg x = some q) (ht : C.tys q = some t) (hv : ValOk v t) (F : Fit C env) : Fit C (bind env x v) := by
  intro y q' t' w hy ht' e
  by_cases z : y = x
  · subst z
    obtain rfl := Option.some.inj (h.symm.trans hy)
    obtain rfl := Option.some.inj (ht.symm.trans ht')
    simp only [bind, if_true, Option.some.injEq] at e; subst e; exact hv
  · simp only [bind, if_neg z] at e; exact F y q' t' w hy ht' e

section
variable {P : Program} {lim : Limits} {fns : List Fn} {N : Nat} {i : Nat} {g : Func} {reg : Nat → Option Nat} (hg : P.funcs[i]? = some g) (IH : Calls P lim fns N)
  (hc : ∀ (j : Nat) fn, fns[j]? = some fn → ∃ g', P.funcs[j]? = some g' ∧ g'.paramCount = fn.params.length ∧ g'.regTypes.take g'.paramCount = fn.params.map Prod.snd)
  (I : Apart (ctx g reg fns))
include hg IH hc I

/-- A value is moved to the register of a variable. -/
theorem move_told {x q t d v k ρ env dst R c o n b c' Q} (hq : reg x = some q) (tq : (ctx g reg fns).tys q = some t) (hk : g.code[k]? = some (.move q d)) (td : (ctx g reg fns).tys d = some t)
    (hd : ρ d = some v) (hv : ValOk v t) (M : Match (ctx g reg fns) ρ env) (F : Fit (ctx g reg fns) env) (z : Q (.ok (.next, bind env x v)))
    (h : run P lim n ⟨⟨i, k, ρ, dst⟩, R, c⟩ = some o) : Done P lim (ctx g reg fns) i dst R o n b c' (k + 1) Q := by
  rcases one h hg hk with a | ⟨m, l, a⟩
  · exact .inl a
  simp only [exec, read_reg td hd, write_temp tq hv] at a
  exact .inr (.inr ⟨.next, _, z, _, m, _, by omega, match_set I hq M, fit_set hq tq hv F, a⟩)

/-- **A loop,** given what its body does and what follows a turn. -/
theorem loop_told {e s st k0 r k1 r1 d k' kb ct} (L : e.At (ctx g reg fns) .bool k0 r k1 r1 d) (hk : g.code[k1]? = some (.branch d (k1 + 1) k'))
    (body : ∀ {n ρ env dst R c o}, n ≤ N → Match (ctx g reg fns) ρ env → Fit (ctx g reg fns) env → run P lim n ⟨⟨i, k1 + 1, ρ, dst⟩, R, c⟩ = some o →
      Done P lim (ctx g reg fns) i dst R o n (some k') (some ct) kb (Run fns env s))
    (turn : ∀ {n k ρ env dst R c o}, n ≤ N → k = kb ∨ k = ct → Match (ctx g reg fns) ρ env → Fit (ctx g reg fns) env → run P lim n ⟨⟨i, k, ρ, dst⟩, R, c⟩ = some o →
      Over o ∨ (∃ t, Run fns env st (.error t) ∧ Fails t o) ∨ ∃ env', Run fns env st (.ok (.next, env')) ∧ GoesOn P lim (ctx g reg fns) i dst R o n k0 env') {b c'} :
    ∀ (n : Nat) {ρ env dst R c o}, n ≤ N → Match (ctx g reg fns) ρ env → Fit (ctx g reg fns) env → run P lim n ⟨⟨i, k0, ρ, dst⟩, R, c⟩ = some o →
      Done P lim (ctx g reg fns) i dst R o n b c' k' (Loop fns env e st s) := by
  intro n
  induction n using Nat.strongRecOn with
  | ind n again =>
    intro ρ env dst R c o hn M F h
    have rg := L.range
    rcases eval_told hg IH hc L hn M F h with z | ⟨x, q, f⟩ | ⟨v, ρ1, n1, c1, q, hv, hd, W⟩
    · exact .inl z
    · exact .inr (.inl ⟨x, .condTrap q, f⟩)
    have ln := W.less
    obtain ⟨x, rfl⟩ := bool_of hv
    rcases one W.run hg hk with z | ⟨m, l, z⟩
    · exact .inl z
    simp only [exec, read_bool rg.2.2 hd, goto] at z
    cases x with
    | false => exact .inr (.inr ⟨.next, env, .done q, ρ1, m, _, by omega, W.match M, F, z⟩)
    | true =>
      have next : ∀ fl env1 k, fl = .next ∨ fl = .cont → k = kb ∨ k = ct → Run fns env s (.ok (fl, env1)) → GoesOn P lim (ctx g reg fns) i dst R o m k env1 →
          Done P lim (ctx g reg fns) i dst R o n b c' k' (Loop fns env e st s) := by
        rintro fl env1 k hfl hk q1 ⟨ρ2, n2, c2, l2, M2, F2, z2⟩
        rcases turn (by omega) hk M2 F2 z2 with z | ⟨t, q2, f⟩ | ⟨env2, q2, ρ3, n3, c3, l3, M3, F3, z3⟩
        · exact .inl z
        · exact .inr (.inl ⟨t, .stepTrap q q1 hfl q2, f⟩)
        · exact (again n3 (by omega) (by omega) M3 F3 z3).mono (by omega) fun _ => .turn q q1 hfl q2
      rcases body (by omega) (W.match M) F z with z | ⟨t, q1, f⟩ | ⟨fl, env1, q1, z⟩
      · exact .inl z
      · exact .inr (.inl ⟨t, .bodyTrap q q1, f⟩)
      cases fl with
      | next => exact next _ _ _ (.inl rfl) (.inl rfl) q1 z
      | cont => obtain ⟨t, e, z⟩ := z; exact next _ _ _ (.inr rfl) (.inr (Option.some.inj e).symm) q1 z
      | brk => obtain ⟨t, e, z⟩ := z; obtain rfl := Option.some.inj e; exact .inr (.inr ⟨.next, env1, .brk q q1, z.mono (by omega)⟩)
      | ret v => obtain ⟨p, n', l', z⟩ := z; exact .inr (.inr ⟨.ret v, env1, .ret q q1, p, n', by omega, z⟩)

/-- **A statement.** -/
theorem run_told : ∀ {s : Stmt} {b c' k k'}, s.At (ctx g reg fns) b c' k k' → ∀ {n ρ env dst R c o}, n ≤ N → Match (ctx g reg fns) ρ env → Fit (ctx g reg fns) env →
    run P lim n ⟨⟨i, k, ρ, dst⟩, R, c⟩ = some o → Done P lim (ctx g reg fns) i dst R o n b c' k' (Run fns env s)
  | .skip, b, c', k, k', L, n, ρ, env, dst, R, c, o, hn, M, F, h => by
    obtain rfl : k' = k := L
    exact .inr (.inr ⟨.next, env, .skip, ρ, n, c, Nat.le_refl _, M, F, h⟩)
  | .seq s t, b, c', k, k', L, n, ρ, env, dst, R, c, o, hn, M, F, h => by
    obtain ⟨k1, L1, L2⟩ := L
    rcases run_told L1 hn M F h with z | ⟨t, q, f⟩ | ⟨fl, env1, q, z⟩
    · exact .inl z
    · exact .inr (.inl ⟨t, .seqTrap q, f⟩)
    cases fl with
    | next =>
      obtain ⟨ρ1, n1, c1, l1, M1, F1, z⟩ := z
      exact (run_told L2 (by omega) M1 F1 z).mono l1 fun _ => .seq q
    | brk | cont | ret v => exact .inr (.inr ⟨_, env1, .seqLeave q (by simp), z⟩)
  | .decl x e, b, c', k, k', L, n, ρ, env, dst, R, c, o, hn, M, F, h => by
    obtain ⟨q, t, r, k1, r1, d, L1, hq, tq, hk, rfl⟩ := L
    rcases eval_told hg IH hc L1 hn M F h with z | ⟨x, q, f⟩ | ⟨v, ρ1, n1, c1, q1, hv, hd, W⟩
    · exact .inl z
    · exact .inr (.inl ⟨x, .declTrap q, f⟩)
    exact (move_told hg IH hc I hq tq hk L1.range.2.2 hd hv (W.match M) F (.decl q1) W.run).mono (Nat.le_of_lt W.less) fun _ => id
  | .assign x e, b, c', k, k', L, n, ρ, env, dst, R, c, o, hn, M, F, h => by
    obtain ⟨q, t, r, k1, r1, d, L1, hq, tq, hk, rfl⟩ := L
    rcases eval_told hg IH hc L1 hn M F h with z | ⟨x, q, f⟩ | ⟨v, ρ1, n1, c1, q1, hv, hd, W⟩
    · exact .inl z
    · exact .inr (.inl ⟨x, .assignTrap q, f⟩)
    exact (move_told hg IH hc I hq tq hk L1.range.2.2 hd hv (W.match M) F (.assign q1) W.run).mono (Nat.le_of_lt W.less) fun _ => id
  | .update op x e, b, c', k, k', L, n, ρ, env, dst, R, c, o, hn, M, F, h => by
    obtain ⟨q, r, k1, r1, d, hq, tq, T, hk, L1, T1, hk1, hk2, rfl⟩ := L
    have rg := L1.range
    rcases one h hg hk with z | ⟨m, l, z⟩
    · exact .inl z
    have lq := (List.getElem?_eq_some_iff.1 (show g.regTypes[q]? = some .int from tq)).1
    cases ex : env x with
    | none =>
      simp only [exec, readReg, if_pos lq, (M x q hq).trans ex] at z
      exact .inr (.inl ⟨_, .updateUnset ex, z⟩)
    | some v =>
      have hv := F x q _ v hq tq ex
      simp only [exec, read_reg tq ((M x q hq).trans ex), write_temp T.1 hv] at z
      have V : Went P lim (ctx g reg fns) i dst R o n r (k + 1) ρ _ m _ := went_set l T (Nat.le_refl _) z
      rcases eval_told hg IH hc L1 (by omega) (V.match M) F z with z | ⟨x, q, f⟩ | ⟨w, ρ1, n1, c1, q1, hw, hd, W⟩
      · exact .inl z
      · exact .inr (.inl ⟨x, .updateTrap ex q, f⟩)
      obtain ⟨a, rfl, ia⟩ := int_of hv
      obtain ⟨y, rfl, iy⟩ := int_of hw
      have ln := W.less
      rcases one W.run hg hk1 with z | ⟨m2, l2, z⟩
      · exact .inl z
      simp only [exec, read_int T.1 ((W.low r (Nat.lt_succ_self _)).trans set_same), read_int rg.2.2 hd] at z
      cases ea : evalArith op a y with
      | error t => rw [ea] at z; exact .inr (.inl ⟨t, .updateCheck ex q1 ea, z⟩)
      | ok u =>
        rw [ea] at z
        have iu : ValOk (.int u) .int := arith_ok ia ea
        simp only [write_temp T1.1 iu] at z
        have X : Went P lim (ctx g reg fns) i dst R o n1 r1 (k1 + 1) ρ1 _ m2 _ := went_set l2 T1 (Nat.le_refl _) z
        exact (move_told hg IH hc I hq tq hk2 T1.1 set_same iu (X.match (W.match (V.match M))) F (.update ex q1 ea) z).mono (by omega) fun _ => id
  | .call f args, b, c', k, k', L, n, ρ, env, dst, R, c, o, hn, M, F, h => by
    obtain ⟨fn, r, k1, r1, ds, dst', hf, L1, hd, hk, rfl⟩ := L
    rcases args_told hg IH hc L1 hn M F h with z | ⟨x, q, f⟩ | ⟨vs, ρ1, n1, c1, q1, ha, ln, low, vars, run1⟩
    · exact .inl z
    · exact .inr (.inl ⟨x, .argsTrap q, f⟩)
    have M1 : Match (ctx g reg fns) ρ1 env := fun x q h => (vars x q h).trans (M x q h)
    rcases call_told hg IH hc hf hk ha (by omega) run1 with z | ⟨x, q, f⟩ | ⟨v, n2, l, q, pr, regs, pc, c2, B⟩
    · exact .inl z
    · exact .inr (.inl ⟨x, .callTrap q1 q, f⟩)
    rcases hd with ⟨hr, rfl⟩ | ⟨t, hr, rfl, T⟩
    · rw [hr] at pr
      cases v with
      | some v => exact pr.elim
      | none => exact .inr (.inr ⟨.next, env, .call q1 q, ρ1, n2, c2, by omega, M1, F, B⟩)
    · rw [hr] at pr
      cases v with
      | none => exact pr.elim
      | some v =>
        have hw : writeReg g ρ1 r1 v = .ok (setReg ρ1 r1 v) := by
          have h : g.regTypes[r1]? = some t := T.1
          have pr : ValOk v t := pr
          simp only [writeReg, h, if_pos pr]
        simp only [doReturn, hg, hw] at B
        exact .inr (.inr ⟨.next, env, .call q1 q, _, n2, c2, by omega, fun x q hx => (set_other (by rintro rfl; exact T.2 x hx)).trans (M1 x q hx), F, B⟩)
  | .ret e, b, c', k, k', L, n, ρ, env, dst, R, c, o, hn, M, F, h => by
    obtain ⟨t, r, k1, r1, d, hr, L1, hk, rfl⟩ := L
    rcases eval_told hg IH hc L1 hn M F h with z | ⟨x, q, f⟩ | ⟨v, ρ1, n1, c1, q1, hv, hd, W⟩
    · exact .inl z
    · exact .inr (.inl ⟨x, .retTrap q, f⟩)
    have ln := W.less
    rcases one W.run hg hk with z | ⟨m, l, z⟩
    · exact .inl z
    simp only [exec, read_reg L1.range.2.2 hd] at z
    exact .inr (.inr ⟨.ret (some v), env, .ret q1, by rw [hr]; exact hv, m, by omega, _, _, _, z⟩)
  | .retVoid, b, c', k, k', L, n, ρ, env, dst, R, c, o, hn, M, F, h => by
    obtain ⟨hr, hk, rfl⟩ := L
    rcases one h hg hk with z | ⟨m, l, z⟩
    · exact .inl z
    exact .inr (.inr ⟨.ret none, env, .retVoid, by rw [hr]; trivial, m, by omega, _, _, _, z⟩)
  | .while e s, b, c', k, k', L, n, ρ, env, dst, R, c, o, hn, M, F, h => by
    obtain ⟨r, k1, r1, d, k2, L1, hk, L2, hk2, rfl⟩ := L
    refine (loop_told hg IH hc I (st := .skip) L1 hk (fun a b c d => run_told L2 a b c d) (fun {n2 k'' ρ2 env2 dst2 R2 c2 o2} hn2 hk' M2 F2 h2 => ?_) n hn M F h).mono (Nat.le_refl _) fun _ => .while
    rcases hk' with e | e
    · rw [e] at h2
      rcases one h2 hg hk2 with z | ⟨m, l, z⟩
      · exact .inl z
      exact .inr (.inr ⟨env2, .skip, ρ2, m, _, by omega, M2, F2, z⟩)
    · rw [e] at h2
      exact .inr (.inr ⟨env2, .skip, ρ2, n2, _, Nat.le_refl _, M2, F2, h2⟩)
  | .for e0 e st s, b, c', k, k', L, n, ρ, env, dst, R, c, o, hn, M, F, h => by
    obtain ⟨k0, r, k1, r1, d, k2, k3, si, ss, Li, L1, hk, L2, L3, hk3, rfl⟩ := L
    rcases run_told Li hn M F h with z | ⟨t, q, f⟩ | ⟨fl, env1, q, z⟩
    · exact .inl z
    · exact .inr (.inl ⟨t, .forTrap q, f⟩)
    obtain rfl := simple_next si q
    obtain ⟨ρ1, n1, c1, l1, M1, F1, z⟩ := z
    refine (loop_told hg IH hc I (st := st) L1 hk (fun a b c d => run_told L2 a b c d) (fun {n k'' ρ env dst R c o} hn hk' M F h => ?_) n1 (by omega) M1 F1 z).mono l1 fun _ => .for q
    obtain rfl : k'' = k2 := by rcases hk' with e | e <;> exact e
    rcases run_told L3 hn M F h with z | z | ⟨fl, env1, q, z⟩
    · exact .inl z
    · exact .inr (.inl z)
    obtain rfl := simple_next ss q
    obtain ⟨ρ1, n1, c1, l1, M1, F1, z⟩ := z
    rcases one z hg hk3 with z | ⟨m, l, z⟩
    · exact .inl z
    exact .inr (.inr ⟨env1, q, ρ1, m, _, by omega, M1, F1, z⟩)
  | .brk, b, c', k, k', L, n, ρ, env, dst, R, c, o, hn, M, F, h => by
    obtain ⟨t, rfl, hk, rfl⟩ := L
    rcases one h hg hk with z | ⟨m, l, z⟩
    · exact .inl z
    exact .inr (.inr ⟨.brk, env, .brk, t, rfl, ρ, m, _, by omega, M, F, z⟩)
  | .cont, b, c', k, k', L, n, ρ, env, dst, R, c, o, hn, M, F, h => by
    obtain ⟨t, rfl, hk, rfl⟩ := L
    rcases one h hg hk with z | ⟨m, l, z⟩
    · exact .inl z
    exact .inr (.inr ⟨.cont, env, .cont, t, rfl, ρ, m, _, by omega, M, F, z⟩)
  | .ite e s t, b, c', k, k', L, n, ρ, env, dst, R, c, o, hn, M, F, h => by
    obtain ⟨r, k1, r1, d, k2, L1, hk, L2, hk2, L3⟩ := L
    rcases eval_told hg IH hc L1 hn M F h with z | ⟨x, q, f⟩ | ⟨v, ρ1, n1, c1, q1, hv, hd, W⟩
    · exact .inl z
    · exact .inr (.inl ⟨x, .iteTrap q, f⟩)
    have ln := W.less
    obtain ⟨x, rfl⟩ := bool_of hv
    rcases one W.run hg hk with z | ⟨m, l, z⟩
    · exact .inl z
    simp only [exec, read_bool L1.range.2.2 hd, goto] at z
    cases x with
    | false => exact (run_told L3 (by omega) (W.match M) F z).mono (by omega) fun _ => .iteFalse q1
    | true =>
      rcases run_told L2 (by omega) (W.match M) F z with z | ⟨t, q, f⟩ | ⟨fl, env1, q, z⟩
      · exact .inl z
      · exact .inr (.inl ⟨t, .iteTrue q1 q, f⟩)
      cases fl with
      | next =>
        obtain ⟨ρ2, n2, c2, l2, M2, F2, z⟩ := z
        rcases one z hg hk2 with z | ⟨m2, l3, z⟩
        · exact .inl z
        exact .inr (.inr ⟨.next, env1, .iteTrue q1 q, ρ2, m2, _, by omega, M2, F2, z⟩)
      | brk | cont | ret v => exact .inr (.inr ⟨_, env1, .iteTrue q1 q, Leaves.mono (k := k') z (by omega)⟩)
end

/-! ### Functions and programs -/

theorem enter_at : ∀ {ps : List (Nat × Ty)} {vs : List Val}, (∀ (a b : Nat) x t u, ps[a]? = some (x, t) → ps[b]? = some (x, u) → a = b) → ∀ {a : Nat} {x t v}, ps[a]? = some (x, t) → vs[a]? = some v →
    enter ps vs x = some v
  | [], _, _, _, _, _, _, h, _ => by simp at h
  | _ :: _, [], _, _, _, _, _, _, h => by simp at h
  | (y, u) :: ps, w :: vs, D, a, x, t, v, h1, h2 => by
    unfold enter bind
    cases a with
    | zero => simp only [List.getElem?_cons_zero, Option.some.injEq, Prod.mk.injEq] at h1 h2; simp [h1.1, h2]
    | succ a =>
      have ne : x ≠ y := by rintro rfl; exact absurd (D (a + 1) 0 x t u h1 rfl) (by omega)
      simp only [if_neg ne]
      exact enter_at (fun a b x t u h1 h2 => by have := D (a + 1) (b + 1) x t u h1 h2; omega) h1 h2

theorem enter_none : ∀ {ps : List (Nat × Ty)} {vs : List Val} {x}, (∀ (a : Nat) t, ps[a]? ≠ some (x, t)) → enter ps vs x = none
  | [], _, _, _ => rfl
  | _ :: _, [], _, _ => rfl
  | (y, u) :: ps, w :: vs, x, h => by
    have ne : x ≠ y := by rintro rfl; exact h 0 u rfl
    simp only [enter, bind, if_neg ne]
    exact enter_none fun a t => h (a + 1) t

theorem calls {P : Program} {fns : List Fn} (A : ProgramAt fns P) (lim : Limits) : ∀ N, Calls P lim fns N := by
  have hc : ∀ (j : Nat) fn, fns[j]? = some fn → ∃ g', P.funcs[j]? = some g' ∧ g'.paramCount = fn.params.length ∧ g'.regTypes.take g'.paramCount = fn.params.map Prod.snd := by
    intro j fn hf
    have l : j < P.funcs.length := A.1 ▸ (List.getElem?_eq_some_iff.1 hf).1
    have hg := List.getElem?_eq_getElem l
    obtain ⟨reg, k, h1, -, h2, -⟩ := A.2 j fn _ hf hg
    refine ⟨_, hg, h1, List.ext_getElem? fun a => ?_⟩
    rw [h1, List.getElem?_take, List.getElem?_map]
    split
    · exact h2 a (by assumption)
    · rw [List.getElem?_eq_none (by omega)]; rfl
  intro N
  induction N with
  | zero => intro n h; omega
  | succ N IH =>
    intro n hn j fn vs dst R c o hf lv tv h
    obtain ⟨g, hg, -⟩ := hc j fn hf
    obtain ⟨reg, k, h1, h2, h3, h4, h5, h6, h7, h8⟩ := A.2 j fn g hf hg
    have D : ∀ (a b : Nat) x t u, fn.params[a]? = some (x, t) → fn.params[b]? = some (x, u) → a = b := fun a b x t u ha hb => Option.some.inj ((h4 a x t ha).symm.trans (h4 b x u hb))
    have M : Match (ctx g reg fns) (fun r => vs[r]?) (enter fn.params vs) := by
      intro x q hx
      by_cases lq : q < fn.params.length
      · have e := h5 x q hx lq
        rw [List.getElem?_eq_getElem lq] at e
        have e' : fn.params[q]? = some (x, fn.params[q].2) := by rw [List.getElem?_eq_getElem lq, ← Option.some.inj e]
        have ev := List.getElem?_eq_getElem (lv ▸ lq)
        exact ev.trans (enter_at D e' ev).symm
      · refine (List.getElem?_eq_none (by omega)).trans (enter_none fun a t ha => ?_).symm
        have := Option.some.inj ((h4 a x t ha).symm.trans hx)
        have := (List.getElem?_eq_some_iff.1 ha).1
        omega
    have F : Fit (ctx g reg fns) (enter fn.params vs) := by
      intro x q t v hx ht e
      have e := (M x q hx).trans e
      have lq : q < fn.params.length := lv ▸ (List.getElem?_eq_some_iff.1 e).1
      have ht := (h3 q lq).symm.trans ht
      rw [List.getElem?_eq_getElem lq] at ht
      obtain rfl := Option.some.inj ht
      exact tv q v _ e (List.getElem?_eq_getElem lq)
    rcases run_told hg IH hc h6 h7 (by omega) M F h with z | ⟨t, q, f⟩ | ⟨fl, env, q, z⟩
    · exact .inl z
    · exact .inr (.inl ⟨t, .trap hf q, f⟩)
    cases fl with
    | brk | cont => obtain ⟨t, e, -⟩ := z; simp at e
    | ret v =>
      obtain ⟨p, n', l, z⟩ := z
      have p : Promised g.retType v := p
      exact .inr (.inr ⟨v, n', l, .ret hf q, h2 ▸ p, z⟩)
    | next =>
      obtain ⟨ρ, n', c', l, -, -, z⟩ := z
      rcases one z hg h8 with z | ⟨m, l', z⟩
      · exact .inl z
      cases hr : fn.ret with
      | none => rw [hr] at z; exact .inr (.inr ⟨none, m, by omega, .fall hf hr q, trivial, _, _, _, z⟩)
      | some t => rw [hr] at z; exact .inr (.inl ⟨_, .missing hf hr q, z⟩)

/-- What the machine shows when a program has given `v`. -/
def shown : Option Val → Outcome
  | some v => .halt v
  | none => .haltVoid

/-- **A translated program does what the source means.** Every run that ends stopped at one of the machine's two limits, or at
a check that fails in the source, or with the value that the entry function gives. -/
theorem program_works {P : Program} {fns : List Fn} (A : ProgramAt fns P) {fn : Fn} (he : fns[P.entry]? = some fn) (hp : fn.params = []) {lim : Limits} {o : Outcome} (h : Runs P lim o) :
    Over o ∨ (∃ t, Call fns P.entry [] (.error t) ∧ Fails t o) ∨ ∃ v, Call fns P.entry [] (.ok v) ∧ o = shown v := by
  obtain ⟨n, h⟩ := h
  have h : run P lim n ⟨⟨P.entry, 0, fun r => ([] : List Val)[r]?, none⟩, [], 0⟩ = some o := by
    have : (fun r => ([] : List Val)[r]?) = fun _ => none := funext fun r => List.getElem?_nil
    rw [this]; exact h
  rcases calls A lim (n + 1) n (Nat.lt_succ_self _) _ fn [] none [] 0 o he (by simp [hp]) (fun a v p h => by simp at h) h with z | z | ⟨v, n', -, q, -, regs, pc, c, z⟩
  · exact .inl z
  · exact .inr (.inl z)
  · refine .inr (.inr ⟨v, q, ?_⟩)
    cases v <;> exact z

end CapstanVerification.Scalar
