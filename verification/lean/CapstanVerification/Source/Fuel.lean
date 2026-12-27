import CapstanVerification.Source.Partial

/-!
More fuel never changes an answer: what a call returns with the bound `n` on calls and iterations, it
returns with every larger bound.
-/

set_option linter.unusedSectionVars false

namespace CapstanVerification.Source

open Evaluator

/-- If `r` has a value, `r'` has the same value. -/
def Le {α : Type} (r r' : R α) : Prop := ∀ x, r = .ok x → r' = .ok x

theorem Le.refl {α : Type} (r : R α) : Le r r := fun _ h => h

theorem Le.bind {α β : Type} {r r' : R α} {f f' : α → R β} (h : Le r r') (hf : ∀ x, Le (f x) (f' x)) :
    Le (r >>= f) (r' >>= f') := by
  cases r with
  | error e => intro x hx; cases hx
  | ok a => rw [h a rfl]; exact hf a

theorem Le.ite {α : Type} {c : Prop} [Decidable c] {a a' b b' : R α} (ha : Le a a') (hb : Le b b') :
    Le (if c then a else b) (if c then a' else b') := by by_cases h : c <;> simpa [h]

section
variable {g g' : String → R Val} {c c' : String → List Val → Heap → R (Val × Heap)}
variable (hg : ∀ x, Le (g x) (g' x)) (hc : ∀ f vs h, Le (c f vs h) (c' f vs h))
include hg hc

mutual
theorem evalE_mono (env : Env) : ∀ (e : Expr) (h : Heap), Le (evalE g c env e h) (evalE g' c' env e h)
  | .int _, _ | .bool _, _ | .str _, _ | .var _, _ | .newList, _ => by simp only [evalE]; exact .refl _
  | .glob x, _ => by simp only [evalE]; exact (hg x).bind fun _ => .refl _
  | .bin op l r, h => by
    have hl := evalE_mono env l h
    have hr := evalE_mono env r
    cases op
    case and => simp only [evalE]; exact hl.bind fun _ => (Le.refl _).bind fun _ => .ite ((hr _).bind fun _ => .refl _) (.refl _)
    case or => simp only [evalE]; exact hl.bind fun _ => (Le.refl _).bind fun _ => .ite (.refl _) ((hr _).bind fun _ => .refl _)
    all_goals simp only [evalE]; exact hl.bind fun _ => (hr _).bind fun _ => .refl _
  | .not e, h => by simp only [evalE]; exact (evalE_mono env e h).bind fun _ => .refl _
  | .neg e, h => by simp only [evalE]; exact (evalE_mono env e h).bind fun _ => .refl _
  | .field e _, h => by simp only [evalE]; exact (evalE_mono env e h).bind fun _ => .refl _
  | .index e i, h => by
    simp only [evalE]; exact (evalE_mono env e h).bind fun _ => (evalE_mono env i _).bind fun _ => .refl _
  | .len e, h => by simp only [evalE]; exact (evalE_mono env e h).bind fun _ => .refl _
  | .push l e, h => by
    simp only [evalE]; exact (evalE_mono env l h).bind fun _ => (evalE_mono env e _).bind fun _ => .refl _
  | .call f args, h => by simp only [evalE]; exact (evalArgs_mono env args h).bind fun _ => hc f _ _
  | .new s inits, h => by simp only [evalE]; exact (evalInits_mono env inits h).bind fun _ => .refl _
  | .prim p args, h => by simp only [evalE]; exact (evalArgs_mono env args h).bind fun _ => .refl _

theorem evalArgs_mono (env : Env) : ∀ (es : List Expr) (h : Heap), Le (evalArgs g c env es h) (evalArgs g' c' env es h)
  | [], _ => by simp only [evalArgs]; exact .refl _
  | e :: es, h => by
    simp only [evalArgs]; exact (evalE_mono env e h).bind fun _ => (evalArgs_mono env es _).bind fun _ => .refl _

theorem evalInits_mono (env : Env) : ∀ (es : List (String × Expr)) (h : Heap),
    Le (evalInits g c env es h) (evalInits g' c' env es h)
  | [], _ => by simp only [evalInits]; exact .refl _
  | (f, e) :: es, h => by
    simp only [evalInits]; exact (evalE_mono env e h).bind fun _ => (evalInits_mono env es _).bind fun _ => .refl _
end

omit hg hc in
theorem iter_mono {cond cond' : Env → Heap → R (Bool × Heap)} {body body' step step' : Env → Heap → SR}
    (h1 : ∀ e h, Le (cond e h) (cond' e h)) (h2 : ∀ e h, Le (body e h) (body' e h))
    (h3 : ∀ e h, Le (step e h) (step' e h)) : ∀ (n m : Nat), n ≤ m → ∀ e h,
      Le (iter cond body step n e h) (iter cond' body' step' m e h)
  | 0, _, _, _, _ => by intro x hx; simp only [iter] at hx; cases hx
  | n + 1, m, hm, e, h => by
    obtain ⟨m, rfl⟩ : ∃ k, m = k + 1 := ⟨m - 1, by omega⟩
    have ih := iter_mono h1 h2 h3 n m (by omega)
    simp only [iter]
    refine (h1 e h).bind fun ⟨b, h'⟩ => .ite ?_ (.refl _)
    refine (h2 e h').bind fun ⟨fl, e1, h4⟩ => ?_
    cases fl with
    | brk | ret v => exact .refl _
    | next | cont =>
      refine (h3 e1 h4).bind fun ⟨fl, e2, h5⟩ => ?_
      cases fl with
      | next => exact ih e2 h5
      | _ => exact .refl _

omit hg hc in
theorem leave_mono (env : Env) {r r' : SR} (h : Le r r') : Le (leave env r) (leave env r') :=
  h.bind fun _ => .refl _

variable {n m : Nat} (hm : n ≤ m)
include hm

mutual
theorem exec_mono : ∀ (s : Stmt) (env : Env) (h : Heap), Le (exec g c n s env h) (exec g' c' m s env h)
  | .decl _ e, env, h => by simp only [exec]; exact (evalE_mono hg hc env e h).bind fun _ => .refl _
  | .assign (.var _) e, env, h => by simp only [exec]; exact (evalE_mono hg hc env e h).bind fun _ => .refl _
  | .assign (.field o _) e, env, h => by
    simp only [exec]; exact (evalE_mono hg hc env o h).bind fun _ => (evalE_mono hg hc env e _).bind fun _ => .refl _
  | .assign (.index o i) e, env, h => by
    simp only [exec]
    exact (evalE_mono hg hc env o h).bind fun _ => (evalE_mono hg hc env i _).bind fun _ =>
      (evalE_mono hg hc env e _).bind fun _ => .refl _
  | .update (.var _) _ e, env, h => by
    simp only [exec]; exact (Le.refl _).bind fun _ => (evalE_mono hg hc env e h).bind fun _ => .refl _
  | .update (.field o _) _ e, env, h => by
    simp only [exec]
    exact (evalE_mono hg hc env o h).bind fun _ => (Le.refl _).bind fun _ => (evalE_mono hg hc env e _).bind fun _ => .refl _
  | .update (.index _ _) _ _, _, _ => by simp only [exec]; exact .refl _
  | .expr e, env, h => by simp only [exec]; exact (evalE_mono hg hc env e h).bind fun _ => .refl _
  | .ite e a b, env, h => by
    simp only [exec]
    exact (evalE_mono hg hc env e h).bind fun _ => (Le.refl _).bind fun _ =>
      .ite (leave_mono _ (execs_mono a env _)) (leave_mono _ (execs_mono b env _))
  | .block b, env, h => by simp only [exec]; exact leave_mono _ (execs_mono b env h)
  | .loop e body step, env, h => by
    simp only [exec]
    exact iter_mono (fun env h => (evalE_mono hg hc env e h).bind fun _ => .refl _)
      (fun env h => leave_mono _ (execs_mono body env h)) (fun env h => execs_mono step env h) n m hm env h
  | .ret e, env, h => by simp only [exec]; exact (evalE_mono hg hc env e h).bind fun _ => .refl _
  | .retVoid, _, _ | .brk, _, _ | .cont, _, _ => by simp only [exec]; exact .refl _

theorem execs_mono : ∀ (ss : List Stmt) (env : Env) (h : Heap), Le (execs g c n ss env h) (execs g' c' m ss env h)
  | [], _, _ => by simp only [execs]; exact .refl _
  | s :: ss, env, h => by
    simp only [execs]
    refine (exec_mono s env h).bind fun ⟨fl, e1, h1⟩ => ?_
    cases fl with
    | next => exact execs_mono ss e1 h1
    | _ => exact .refl _
end
end

theorem globVal_mono (P : Program) : ∀ (n m : Nat), n ≤ m → ∀ x, Le (globVal P n x) (globVal P m x)
  | 0, _, _, _ => by intro x hx; simp only [globVal] at hx; cases hx
  | n + 1, m, hm, x => by
    obtain ⟨m, rfl⟩ : ∃ k, m = k + 1 := ⟨m - 1, by omega⟩
    simp only [globVal]
    exact (Le.refl _).bind fun e => (evalE_mono (globVal_mono P n m (by omega)) (fun _ _ _ => .refl _) [] e []).bind
      fun _ => .refl _

theorem callN_mono (P : Program) : ∀ (n m : Nat), n ≤ m → ∀ f vs h, Le (callN P n f vs h) (callN P m f vs h)
  | 0, _, _, _, _, _ => by intro x hx; simp only [callN] at hx; cases hx
  | n + 1, m, hm, f, vs, h => by
    obtain ⟨m, rfl⟩ : ∃ k, m = k + 1 := ⟨m - 1, by omega⟩
    simp only [callN]
    refine (Le.refl _).bind fun g => .ite ?_ (.refl _)
    exact (execs_mono (globVal_mono P n m (by omega)) (callN_mono P n m (by omega)) (by omega) g.body _ h).bind
      fun _ => .refl _

/-- To prove what holds if a call returns, the bound may be taken as large as is useful. -/
theorem ok_more {f : String} {vs : List Val} {h : Heap} {Q : Val × Heap → Prop} (k : Nat)
    (H : ∀ n, k ≤ n → Ok (callN program n f vs h) Q) (n : Nat) : Ok (callN program n f vs h) Q :=
  fun x hx => H (n + k) (by omega) x (callN_mono program n (n + k) (by omega) f vs h x hx)

/-- Two runs that return, return the same. -/
theorem callN_unique {P : Program} {n m : Nat} {f : String} {vs : List Val} {h : Heap} {x y : Val × Heap}
    (hx : callN P n f vs h = .ok x) (hy : callN P m f vs h = .ok y) : x = y := by
  have h1 := callN_mono P n (n + m) (by omega) f vs h x hx
  have h2 := callN_mono P m (n + m) (by omega) f vs h y hy
  rw [h1] at h2; cases h2; rfl

end CapstanVerification.Source
