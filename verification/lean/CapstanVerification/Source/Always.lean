import CapstanVerification.Source.Partial

/-!
What a function returns, *and that it returns*. `Tot r Q` says that `r` has a value and that `Q` holds of
it. The rules are those of `Ok` in `Partial.lean`, except that an overflow, an index out of range or
too little fuel must be shown not to happen, and that a loop needs a count that goes down.
-/

namespace CapstanVerification.Source

open Evaluator

def Tot {α : Type} (r : R α) (Q : α → Prop) : Prop := ∃ x, r = .ok x ∧ Q x

theorem Tot.mono {α : Type} {r : R α} {Q Q' : α → Prop} (H : Tot r Q) (h : ∀ x, Q x → Q' x) : Tot r Q' := by
  obtain ⟨x, e, hx⟩ := H; exact ⟨x, e, h x hx⟩

/-- What is known if it returns holds, once it does. -/
theorem Tot.also {α : Type} {r : R α} {Q Q' : α → Prop} (H : Tot r Q) (h : Ok r Q') : Tot r fun x => Q x ∧ Q' x := by
  obtain ⟨x, e, hx⟩ := H; exact ⟨x, e, hx, h x e⟩

/-- To show that a call returns, whatever it returns. The result is kept apart in `Q`, so that no rule
takes it for a condition. -/
theorem returns_of {r : R (Val × Heap)} (H : ∀ Q : Val × Heap → Prop, (∀ x, Q x) → Tot r Q) : ∃ x, r = .ok x :=
  (H (fun _ => True) fun _ => trivial).imp fun _ h => h.1

theorem returns_tot {r : R (Val × Heap)} (H : ∃ x, r = .ok x) {Q : Val × Heap → Prop} (h : Ok r Q) : Tot r Q :=
  H.imp fun x e => ⟨e, h x e⟩

theorem tot_ok {α : Type} (a : α) (Q : α → Prop) : Tot (.ok a) Q = Q a :=
  propext ⟨fun ⟨_, e, h⟩ => by cases e; exact h, fun h => ⟨a, rfl, h⟩⟩

theorem tot_error {α : Type} (e : Err) (Q : α → Prop) : Tot (.error e) Q = False :=
  propext ⟨fun ⟨_, h, _⟩ => (by cases h), False.elim⟩

theorem tot_ite {α : Type} (c : Prop) [Decidable c] (a b : R α) (Q : α → Prop) :
    Tot (if c then a else b) Q = ((c → Tot a Q) ∧ (¬c → Tot b Q)) := by
  by_cases h : c <;> simp [h]

theorem tot_seq {α β : Type} (r : R α) (f : α → R β) (Q : β → Prop) :
    Tot (r >>= f) Q = Tot r fun x => Tot (f x) Q := by
  cases r with
  | error e => simp only [error_bind, tot_error]
  | ok a => simp only [ok_bind, tot_ok]

theorem tot_fit (x : Int) (Q : Val → Prop) : Tot (fit x) Q = ((intMin ≤ x ∧ x ≤ intMax) ∧ Q (.int x)) := by
  unfold fit; split <;> rename_i h <;> simp only [tot_ok, tot_error, h, true_and, false_and, and_self]

theorem tot_fit_seq {β : Type} (x : Int) (f : Val → R β) (Q : β → Prop) :
    Tot (fit x >>= f) Q = ((intMin ≤ x ∧ x ≤ intMax) ∧ Tot (f (.int x)) Q) := by rw [tot_seq, tot_fit]

/-- How a statement goes on: with the rest of its block, or not. -/
def GoesT (k : Env → Heap → SR) (Q : Flow × Env × Heap → Prop) : Flow × Env × Heap → Prop
  | (.next, env, h) => Tot (k env h) Q
  | (.ret v, env, h) => Q (.ret v, env, h)
  | (.brk, env, h) => Q (.brk, env, h)
  | (.cont, env, h) => Q (.cont, env, h)

theorem tot_andThen (r : SR) (k : Env → Heap → SR) (Q : Flow × Env × Heap → Prop) :
    Tot (andThen r k) Q = Tot r (GoesT k Q) := by
  unfold andThen
  rw [tot_seq]
  congr; funext ⟨fl, env, h⟩
  cases fl <;> simp only [GoesT, tot_ok]

theorem tot_leave (env : Env) (r : SR) (Q : Flow × Env × Heap → Prop) :
    Tot (leave env r) Q = Tot r (Left env.length Q) := by
  unfold leave; rw [tot_seq]; congr; funext ⟨fl, env, h⟩; simp only [tot_ok, Left]

def ReturnedT (Q : Val × Heap → Prop) : Flow × Env × Heap → Prop
  | (.ret v, _, h) => Q (v, h)
  | (.next, _, h) => Q (.unit, h)
  | _ => False

theorem tot_result (r : SR) (Q : Val × Heap → Prop) : Tot (result r) Q = Tot r (ReturnedT Q) := by
  unfold result; rw [tot_seq]; congr; funext ⟨fl, env, h⟩
  cases fl <;> simp only [ReturnedT, tot_ok, tot_error]

theorem goesT_next (k Q) (env : Env) (h : Heap) : GoesT k Q (.next, env, h) = Tot (k env h) Q := id rfl
theorem goesT_ret (k Q) (v : Val) (env : Env) (h : Heap) :
    GoesT k Q (.ret v, env, h) = Q (.ret v, env, h) := id rfl
theorem returnedT_ret (Q) (v : Val) (env : Env) (h : Heap) :
    ReturnedT Q (.ret v, env, h) = Q (v, h) := id rfl
theorem returnedT_next (Q) (env : Env) (h : Heap) : ReturnedT Q (.next, env, h) = Q (.unit, h) := id rfl

/-- A call returns with every bound above `k`, if its body does with every bound from `k`. -/
theorem tot_call {f : String} {g : Func} {vs : List Val} {h : Heap} {Q : Val × Heap → Prop}
    (hf : program.func f = some g) (hl : g.params.length = vs.length) (k : Nat)
    (H : ∀ n, k ≤ n → Tot (execs (globVal program n) (callN program n) n g.body (g.params.zip vs) h) (ReturnedT Q))
    (n : Nat) (hn : k < n) : Tot (callN program n f vs h) Q := by
  obtain ⟨n, rfl⟩ : ∃ m, n = m + 1 := ⟨n - 1, by omega⟩
  rw [callN_eq program n f g vs h hf hl, tot_result]; exact H n (by omega)

section
variable {glob : String → R Val} {call : String → List Val → Heap → R (Val × Heap)} {fuel : Nat}
variable {c : Expr} {body step : List Stmt}

/-- A loop ends: `I` holds of each state in which its condition is evaluated, with a count that every
turn makes smaller. -/
theorem tot_loop (I : Nat → Env → Heap → Prop) {Q : Flow × Env × Heap → Prop}
    (H : ∀ k env h, I k env h → Tot (evalE glob call env c h) fun x =>
      (x.1 = .bool false ∧ Q (.next, env, x.2)) ∨
      (x.1 = .bool true ∧ Tot (leave env (execs glob call fuel body env x.2)) fun y =>
        match y.1 with
        | .brk => Q (.next, y.2)
        | .ret v => Q (.ret v, y.2)
        | _ => Tot (execs glob call fuel step y.2.1 y.2.2) fun z => z.1 = .next ∧ ∃ k', k' < k ∧ I k' z.2.1 z.2.2)) :
    ∀ n k env h, k < n → I k env h → Tot (loopN glob call fuel c body step n env h) Q
  | 0, _, _, _, hk, _ => by omega
  | n + 1, k, env, h, hk, hi => by
    have ih := tot_loop I H n
    have H := H k env h hi
    simp only [loopN, iter, tot_seq] at ih ⊢
    refine H.mono fun ⟨v, h1⟩ h2 => ?_
    rcases h2 with ⟨e, h2⟩ | ⟨e, h2⟩ <;> simp only at e h2 <;> subst e
    · simpa only [asBool, Bool.false_eq_true, if_false, tot_ok] using h2
    · simp only [asBool, tot_ok, if_true, tot_seq]
      refine h2.mono fun ⟨fl, e2, h3⟩ h4 => ?_
      cases fl with
      | brk => simpa only [tot_ok] using h4
      | ret v => simpa only [tot_ok] using h4
      | next | cont =>
        simp only [tot_seq] at h4 ⊢
        refine h4.mono fun ⟨fl, e3, h5⟩ ⟨e, k', hk', h6⟩ => ?_
        simp only at e h6; subst e
        exact ih k' _ _ (by omega) h6
end

theorem bool_cases (p : Prop) [Decidable p] (A B : Prop) :
    ((Val.bool (decide p) = .bool false ∧ A) ∨ (Val.bool (decide p) = .bool true ∧ B)) = ((¬p → A) ∧ (p → B)) := by
  by_cases h : p <;> simp [h]

syntax "run_tot" "[" Lean.Parser.Tactic.simpLemma,* "]" : tactic

macro_rules
  | `(tactic| run_tot [$ls,*]) => `(tactic| run_source [tot_ok, tot_error, tot_ite, tot_andThen, tot_leave, left_eq,
      goesT_next, goesT_ret, returnedT_ret, returnedT_next, tot_fit_seq, tot_fit, bind_bind, implies_true, and_true, true_and,
      true_implies, and_self, decide_true, decide_false, false_implies, bool_cases, imp_false, Decidable.not_not, $ls,*])

end CapstanVerification.Source
