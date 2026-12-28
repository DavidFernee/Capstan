import CapstanVerification.Source.Lang

/-!
Rules that run the meaning of `Lang.lean` symbolically. `run_source [facts]` rewrites with them
until only the program's own conditions are left.

The rules are proved by `id rfl`, not `rfl`, so that `simp` keeps each rewrite as a step of the proof.
With `rfl` the kernel repeats them all at once, and can unfold a 64-bit bound in unary.
-/

namespace CapstanVerification.Source

theorem ok_bind {α β : Type} (a : α) (f : α → R β) : (Except.ok a >>= f) = f a := id rfl

theorem error_bind {α β : Type} (e : Err) (f : α → R β) :
    ((Except.error e : R α) >>= f) = .error e := id rfl

theorem ite_bind {α β : Type} (c : Prop) [Decidable c] (a b : R α) (f : α → R β) :
    ((if c then a else b) >>= f) = if c then a >>= f else b >>= f := by split <;> rfl

theorem asBool_bool (b : Bool) : asBool (.bool b) = .ok b := id rfl

theorem orStuck_some {α : Type} (a : α) : orStuck (some a) = .ok a := id rfl

section
variable (a b : Int) (p q : Bool) (s t : String)
theorem binop_add : binop .add (.int a) (.int b) = fit (a + b) := id rfl
theorem binop_sub : binop .sub (.int a) (.int b) = fit (a - b) := id rfl
theorem binop_mul : binop .mul (.int a) (.int b) = fit (a * b) := id rfl
theorem binop_div : binop .div (.int a) (.int b) =
    if b = 0 then .error .divByZero else fit (a.tdiv b) := id rfl
theorem binop_rem : binop .rem (.int a) (.int b) =
    if b = 0 then .error .divByZero else fit (a.tmod b) := id rfl
theorem binop_bitAnd : binop .bitAnd (.int a) (.int b) =
    .ok (.int (BitVec.ofInt 64 a &&& BitVec.ofInt 64 b).toInt) := id rfl
theorem binop_lt : binop .lt (.int a) (.int b) = .ok (.bool (decide (a < b))) := id rfl
theorem binop_le : binop .le (.int a) (.int b) = .ok (.bool (decide (a ≤ b))) := id rfl
theorem binop_gt : binop .gt (.int a) (.int b) = .ok (.bool (decide (a > b))) := id rfl
theorem binop_ge : binop .ge (.int a) (.int b) = .ok (.bool (decide (a ≥ b))) := id rfl
theorem binop_eq_int : binop .eq (.int a) (.int b) = .ok (.bool (decide (a = b))) := id rfl
theorem binop_eq_bool : binop .eq (.bool p) (.bool q) = .ok (.bool (decide (p = q))) := id rfl
theorem binop_eq_str : binop .eq (.str s) (.str t) = .ok (.bool (decide (s = t))) := id rfl
theorem binop_ne_int : binop .ne (.int a) (.int b) = .ok (.bool (decide (a ≠ b))) := id rfl
theorem binop_ne_bool : binop .ne (.bool p) (.bool q) = .ok (.bool (decide (p ≠ q))) := id rfl
theorem binop_ne_str : binop .ne (.str s) (.str t) = .ok (.bool (decide (s ≠ t))) := id rfl
end

theorem fit_ok {x : Int} (h1 : intMin ≤ x) (h2 : x ≤ intMax) : fit x = .ok (.int x) :=
  if_pos ⟨h1, h2⟩

/-- `execs` with the rest of the block as a function of how the first statement ended. -/
def andThen (r : SR) (k : Env → Heap → SR) : SR := do
  let (fl, env, h) ← r
  match fl with
  | .next => k env h
  | _ => .ok (fl, env, h)

theorem andThen_next (env : Env) (h : Heap) (k) : andThen (.ok (.next, env, h)) k = k env h := id rfl
theorem andThen_ret (v : Val) (env : Env) (h : Heap) (k) :
    andThen (.ok (.ret v, env, h)) k = .ok (.ret v, env, h) := id rfl
theorem andThen_brk (env : Env) (h : Heap) (k) :
    andThen (.ok (.brk, env, h)) k = .ok (.brk, env, h) := id rfl
theorem andThen_cont (env : Env) (h : Heap) (k) :
    andThen (.ok (.cont, env, h)) k = .ok (.cont, env, h) := id rfl
theorem andThen_error (e : Err) (k) : andThen (.error e) k = .error e := id rfl
theorem andThen_ite (c : Prop) [Decidable c] (a b : SR) (k) :
    andThen (if c then a else b) k = if c then andThen a k else andThen b k := by split <;> rfl

theorem leave_ok (env env' : Env) (fl : Flow) (h : Heap) :
    leave env (.ok (fl, env', h)) = .ok (fl, env'.drop (env'.length - env.length), h) := id rfl
theorem leave_error (env : Env) (e : Err) : leave env (.error e) = .error e := id rfl
theorem leave_ite (env : Env) (c : Prop) [Decidable c] (a b : SR) :
    leave env (if c then a else b) = if c then leave env a else leave env b := by split <;> rfl

section
variable (glob : String → R Val) (call : String → List Val → Heap → R (Val × Heap)) (fuel : Nat)

theorem execs_nil (env : Env) (h : Heap) : execs glob call fuel [] env h = .ok (.next, env, h) := by
  simp only [execs]

theorem execs_cons (s : Stmt) (ss : List Stmt) (env : Env) (h : Heap) :
    execs glob call fuel (s :: ss) env h =
      andThen (exec glob call fuel s env h) (execs glob call fuel ss) := by
  simp only [execs, andThen]; rfl
end

/-! ### Statements, one rule each -/

/-- A loop with `n` iterations left. -/
def loopN (glob : String → R Val) (call : String → List Val → Heap → R (Val × Heap)) (fuel : Nat)
    (c : Expr) (body step : List Stmt) (n : Nat) (env : Env) (h : Heap) : SR :=
  iter (fun env h => do
      let (v, h) ← evalE glob call env c h
      let b ← asBool v
      .ok (b, h))
    (fun env h => leave env (execs glob call fuel body env h))
    (fun env h => execs glob call fuel step env h) n env h

section
variable (glob : String → R Val) (call : String → List Val → Heap → R (Val × Heap)) (fuel : Nat)
variable (env : Env) (h : Heap)

theorem exec_decl (x : String) (e : Expr) : exec glob call fuel (.decl x e) env h =
    (do let (v, h) ← evalE glob call env e h; .ok (.next, (x, v) :: env, h)) := by simp only [exec]
theorem exec_assign_var (x : String) (e : Expr) : exec glob call fuel (.assign (.var x) e) env h =
    (do let (v, h) ← evalE glob call env e h
        let env ← orStuck (set env x v)
        .ok (.next, env, h)) := by simp only [exec]
theorem exec_assign_field (o : Expr) (f : String) (e : Expr) :
    exec glob call fuel (.assign (.field o f) e) env h =
    (do let (a, h) ← evalE glob call env o h
        let (v, h) ← evalE glob call env e h
        let h ← setField h a f v
        .ok (.next, env, h)) := by simp only [exec]
theorem exec_assign_index (o i e : Expr) : exec glob call fuel (.assign (.index o i) e) env h =
    (do let (a, h) ← evalE glob call env o h
        let (i, h) ← evalE glob call env i h
        let (v, h) ← evalE glob call env e h
        let h ← setIndex h a i v
        .ok (.next, env, h)) := by simp only [exec]
theorem exec_update_var (x : String) (op : BinOp) (e : Expr) :
    exec glob call fuel (.update (.var x) op e) env h =
    (do let a ← orStuck (get env x)
        let (b, h) ← evalE glob call env e h
        let v ← binop op a b
        let env ← orStuck (set env x v)
        .ok (.next, env, h)) := by simp only [exec]
theorem exec_update_field (o : Expr) (f : String) (op : BinOp) (e : Expr) :
    exec glob call fuel (.update (.field o f) op e) env h =
    (do let (r, h) ← evalE glob call env o h
        let a ← getField h r f
        let (b, h) ← evalE glob call env e h
        let v ← binop op a b
        let h ← setField h r f v
        .ok (.next, env, h)) := by simp only [exec]
theorem exec_expr (e : Expr) : exec glob call fuel (.expr e) env h =
    (do let (_, h) ← evalE glob call env e h; .ok (.next, env, h)) := by simp only [exec]
theorem exec_ite (c : Expr) (a b : List Stmt) : exec glob call fuel (.ite c a b) env h =
    (do let (v, h) ← evalE glob call env c h
        if ← asBool v then leave env (execs glob call fuel a env h)
        else leave env (execs glob call fuel b env h)) := by simp only [exec]
theorem exec_block (b : List Stmt) : exec glob call fuel (.block b) env h =
    leave env (execs glob call fuel b env h) := by simp only [exec]
theorem exec_loop (c : Expr) (body step : List Stmt) : exec glob call fuel (.loop c body step) env h =
    loopN glob call fuel c body step fuel env h := by simp only [exec, loopN]
theorem exec_ret (e : Expr) : exec glob call fuel (.ret e) env h =
    (do let (v, h) ← evalE glob call env e h; .ok (.ret v, env, h)) := by simp only [exec]
theorem exec_retVoid : exec glob call fuel .retVoid env h = .ok (.ret .unit, env, h) := by
  simp only [exec]

/-! ### Loops -/

variable {glob call fuel env h} {c : Expr} {body step : List Stmt}

theorem loop_done {h' : Heap} (hc : evalE glob call env c h = .ok (.bool false, h')) (n : Nat) :
    loopN glob call fuel c body step (n + 1) env h = .ok (.next, env, h') := by
  simp [loopN, iter, hc, asBool, bind, Except.bind]

theorem loop_ret {h' h'' : Heap} {env' : Env} {v : Val}
    (hc : evalE glob call env c h = .ok (.bool true, h'))
    (hb : leave env (execs glob call fuel body env h') = .ok (.ret v, env', h'')) (n : Nat) :
    loopN glob call fuel c body step (n + 1) env h = .ok (.ret v, env', h'') := by
  simp [loopN, iter, hc, hb, asBool, bind, Except.bind]

theorem loop_once {h' h1 h2 : Heap} {e1 e2 : Env}
    (hc : evalE glob call env c h = .ok (.bool true, h'))
    (hb : leave env (execs glob call fuel body env h') = .ok (.next, e1, h1))
    (hs : execs glob call fuel step e1 h1 = .ok (.next, e2, h2)) (n : Nat) :
    loopN glob call fuel c body step (n + 1) env h = loopN glob call fuel c body step n e2 h2 := by
  simp [loopN, iter, hc, hb, hs, asBool, bind, Except.bind]

/-- A loop whose first `k` iterations take the states `E i`, `H i` through to the next. -/
theorem loop_steps {env0 : Env} {h0 : Heap} {m : Nat} (E : Nat → Env) (H : Nat → Heap) (k n : Nat)
    (hm : m = n + k) (he : env0 = E 0) (hh : h0 = H 0)
    (hi : ∀ i, i < k → ∀ n, loopN glob call fuel c body step (n + 1) (E i) (H i) =
      loopN glob call fuel c body step n (E (i + 1)) (H (i + 1))) :
    loopN glob call fuel c body step m env0 h0 = loopN glob call fuel c body step n (E k) (H k) := by
  subst hm he hh
  induction k generalizing n with
  | zero => rfl
  | succ k ih =>
    rw [show n + (k + 1) = (n + 1) + k by omega, ih _ (fun i h => hi i (by omega)),
      hi k (by omega)]

/-- A loop that takes a heap in `Inv i` to one in `Inv (i + 1)`, for the first `k` iterations. -/
theorem loop_inv {env0 : Env} {h0 : Heap} (E : Nat → Env) (Inv : Nat → Heap → Prop) (k : Nat)
    (he : env0 = E 0) (hh : Inv 0 h0)
    (hi : ∀ i, i < k → ∀ h, Inv i h → ∃ h', Inv (i + 1) h' ∧ ∀ n,
      loopN glob call fuel c body step (n + 1) (E i) h = loopN glob call fuel c body step n (E (i + 1)) h') :
    ∃ h', Inv k h' ∧ ∀ n, loopN glob call fuel c body step (n + k) env0 h0 =
      loopN glob call fuel c body step n (E k) h' := by
  subst he
  induction k with
  | zero => exact ⟨h0, hh, fun _ => rfl⟩
  | succ k ih =>
    obtain ⟨h1, i1, e1⟩ := ih fun i h => hi i (by omega)
    obtain ⟨h2, i2, e2⟩ := hi k (by omega) h1 i1
    exact ⟨h2, i2, fun n => by rw [show n + (k + 1) = (n + 1) + k by omega, e1, e2]⟩
end

/-- What a function leaves when its body ends. -/
def result (r : SR) : R (Val × Heap) := do
  let (fl, _, h) ← r
  match fl with
  | .ret v => .ok (v, h)
  | .next => .ok (.unit, h)
  | _ => .error .stuck

theorem result_ret (v : Val) (env : Env) (h : Heap) : result (.ok (.ret v, env, h)) = .ok (v, h) := id rfl
theorem result_next (env : Env) (h : Heap) : result (.ok (.next, env, h)) = .ok (.unit, h) := id rfl
theorem result_error (e : Err) : result (.error e) = .error e := id rfl
theorem result_ite (c : Prop) [Decidable c] (a b : SR) :
    result (if c then a else b) = if c then result a else result b := by split <;> rfl

theorem callN_eq (P : Program) (n : Nat) (f : String) (g : Func) (vs : List Val) (h : Heap)
    (hf : P.func f = some g) (hl : g.params.length = vs.length) :
    callN P (n + 1) f vs h =
      result (execs (globVal P n) (callN P n) n g.body (g.params.zip vs) h) := by
  simp only [callN, hf, orStuck_some, ok_bind, hl, if_true, result]; rfl

/-! ### The heap -/

/-- Field `f` of what an address holds. -/
def fieldOf : Option Obj → String → R Val
  | some (.struct _ fs), f => orStuck (get fs f)
  | _, _ => .error .stuck

def listOf : Option Obj → R (List Val)
  | some (.list xs) => .ok xs
  | _ => .error .stuck

/-- What an address holds after field `f` is set. -/
def withField : Option Obj → String → Val → R Obj
  | some (.struct n fs), f, v => do
      let fs ← orStuck (set fs f v)
      .ok (.struct n fs)
  | _, _, _ => .error .stuck

theorem getField_ref (h : Heap) (a : Nat) (f : String) : getField h (.ref a) f = fieldOf h[a]? f := by
  simp only [getField, fieldOf]
  cases h[a]? with
  | none => rfl
  | some o => cases o <;> rfl

theorem setField_ref (h : Heap) (a : Nat) (f : String) (v : Val) :
    setField h (.ref a) f v = (do let o ← withField h[a]? f v; .ok (h.set a o)) := by
  simp only [setField, withField]
  cases h[a]? with
  | none => rfl
  | some o => cases o with
    | list | map => rfl
    | struct n fs => simp only []; cases set fs f v <;> rfl

theorem getList_ref (h : Heap) (a : Nat) : getList h (.ref a) = listOf h[a]? := by
  simp only [getList, listOf]
  cases h[a]? with
  | none => rfl
  | some o => cases o <;> rfl

theorem lenOf_ref (h : Heap) (a : Nat) :
    lenOf h (.ref a) = (do let xs ← listOf h[a]?; .ok xs.length) := by
  simp only [lenOf, getList_ref]

theorem lenOf_str (h : Heap) (s : String) : lenOf h (.str s) = .ok s.length := id rfl

theorem setList_ref (h : Heap) (a : Nat) (xs : List Val) :
    setList h (.ref a) xs = (do let _ ← listOf h[a]?; .ok (h.set a (.list xs))) := by
  simp only [setList, listOf]
  cases h[a]? with
  | none => rfl
  | some o => cases o <;> rfl

theorem fieldOf_struct (n : String) (fs : List (String × Val)) (f : String) :
    fieldOf (some (.struct n fs)) f = orStuck (get fs f) := id rfl
theorem listOf_list (xs : List Val) : listOf (some (.list xs)) = .ok xs := id rfl
theorem withField_struct (n : String) (fs : List (String × Val)) (f : String) (v : Val) :
    withField (some (.struct n fs)) f v = (do let fs ← orStuck (set fs f v); .ok (.struct n fs)) := id rfl

theorem lt_of_holds {h : Heap} {a : Nat} {o : Obj} (e : h[a]? = some o) : a < h.length :=
  (List.getElem?_eq_some_iff.1 e).1

/-- An object stays when the heap grows. -/
theorem holds_append {h : Heap} {a : Nat} {o : Obj} (e : h[a]? = some o) (l : Heap) :
    (h ++ l)[a]? = some o := by
  rw [List.getElem?_append_left (lt_of_holds e)]; exact e

theorem holds_new (h : Heap) (o : Obj) (l : Heap) : (h ++ o :: l)[h.length]? = some o := by simp

theorem holds_set_ne {h : Heap} {a b : Nat} {o o' : Obj} (e : h[a]? = some o) (n : b ≠ a) :
    (h.set b o')[a]? = some o := by
  rw [List.getElem?_set_ne n]; exact e

theorem holds_set {h : Heap} {a : Nat} {o : Obj} (e : h[a]? = some o) (o' : Obj) :
    (h.set a o')[a]? = some o' := by simp [lt_of_holds e]

/-- Storing what is already there changes nothing. -/
theorem set_same {h : Heap} {a : Nat} {o : Obj} (e : h[a]? = some o) : h.set a o = h := by
  apply List.ext_getElem? fun i => ?_
  by_cases hi : a = i
  · subst hi; rw [holds_set e, e]
  · rw [List.getElem?_set_ne hi]

theorem zero_cast : ((0 : Nat) : Int) = 0 := id rfl

theorem Returns.of_add {P : Program} {f : String} {vs : List Val} {h h' : Heap} {v : Val} (k : Nat)
    (H : ∀ n, callN P (n + k) f vs h = .ok (v, h')) : Returns P f vs h v h' :=
  ⟨k, fun m hm => by have := H (m - k); rwa [Nat.sub_add_cancel hm] at this⟩

syntax "run_source" "[" Lean.Parser.Tactic.simpLemma,* "]" : tactic

macro_rules
  | `(tactic| run_source [$ls,*]) => `(tactic| simp only [execs_cons, execs_nil, exec_decl, exec_assign_var, exec_assign_field,
      exec_assign_index, exec_update_var, exec_update_field, exec_expr, exec_ite, exec_block, exec_loop, exec_ret,
      exec_retVoid, evalE, evalArgs,
      evalInits, get, set, Option.map, ok_bind, error_bind, ite_bind, asBool_bool, orStuck_some, binop_add,
      binop_sub, binop_mul, binop_div, binop_rem, binop_bitAnd, binop_lt, binop_le, binop_gt, binop_ge,
      binop_eq_int, binop_eq_bool, binop_eq_str, binop_ne_int, binop_ne_bool, binop_ne_str,
      andThen_next, andThen_ret, andThen_brk, andThen_cont, andThen_error, andThen_ite,
      leave_ok, leave_error, leave_ite, result_ret, result_next, result_error, result_ite,
      List.length_cons, List.length_nil, List.zip_cons_cons, List.zip_nil_right, List.drop_zero,
      List.drop_succ_cons, Nat.reduceAdd, Nat.reduceSub, Int.reduceEq, Bool.not_false, Bool.not_true, Bool.false_eq_true,
      Nat.sub_self, getField_ref, setField_ref, getList_ref, lenOf_ref, lenOf_str, setList_ref, fieldOf_struct,
      listOf_list, withField_struct, List.set_set, decide_eq_true_eq, String.reduceEq, ne_eq, reduceCtorEq,
      if_true, if_false, gt_iff_lt, ge_iff_le, not_false_eq_true, not_true_eq_false, $ls,*])

end CapstanVerification.Source
