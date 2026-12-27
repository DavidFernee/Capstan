import CapstanVerification.Source.Layout

/-!
What holds *if* a function returns. `Ok r Q` says that `Q` holds of the result of `r`, if `r` has one:
a stop, or too little fuel, makes no claim. The proofs about the validator use it, because they are
about the programs that it accepts.

`run_ok [facts]` rewrites a goal `Ok (…) Q` until only the program's conditions, its calls and its
loops are left.
-/

namespace CapstanVerification.Source

open Evaluator

def Ok {α : Type} (r : R α) (Q : α → Prop) : Prop := ∀ x, r = .ok x → Q x

theorem Ok.mono {α : Type} {r : R α} {Q Q' : α → Prop} (H : Ok r Q) (h : ∀ x, Q x → Q' x) : Ok r Q' :=
  fun x e => h x (H x e)

theorem ok_ok {α : Type} (a : α) (Q : α → Prop) : Ok (.ok a) Q = Q a :=
  propext ⟨fun H => H a rfl, fun H x e => by cases e; exact H⟩

theorem ok_error {α : Type} (e : Err) (Q : α → Prop) : Ok (.error e) Q = True :=
  propext ⟨fun _ => trivial, fun _ x h => by cases h⟩

theorem ok_ite {α : Type} (c : Prop) [Decidable c] (a b : R α) (Q : α → Prop) :
    Ok (if c then a else b) Q = ((c → Ok a Q) ∧ (¬c → Ok b Q)) := by
  by_cases h : c <;> simp [h]

theorem ok_seq {α β : Type} (r : R α) (f : α → R β) (Q : β → Prop) :
    Ok (r >>= f) Q = Ok r fun x => Ok (f x) Q := by
  cases r with
  | error e => simp only [error_bind, ok_error]
  | ok a => simp only [ok_bind, ok_ok]

theorem ok_fit (x : Int) (Q : Val → Prop) : Ok (fit x) Q = (intMin ≤ x ∧ x ≤ intMax → Q (.int x)) := by
  unfold fit; split <;> rename_i h <;> simp only [ok_ok, ok_error, h, true_implies, false_implies, and_self]

theorem ok_fit_seq {β : Type} (x : Int) (f : Val → R β) (Q : β → Prop) :
    Ok (fit x >>= f) Q = (intMin ≤ x ∧ x ≤ intMax → Ok (f (.int x)) Q) := by rw [ok_seq, ok_fit]

theorem ok_orStuck {α : Type} (o : Option α) (Q : α → Prop) : Ok (orStuck o) Q = ∀ x, o = some x → Q x := by
  cases o with
  | none => simp [orStuck, ok_error]
  | some a => simp only [orStuck, ok_ok, Option.some.injEq]; exact propext ⟨fun h x e => e ▸ h, fun h => h _ rfl⟩

/-- How a statement goes on: with the rest of its block, or not. -/
def Goes (k : Env → Heap → SR) (Q : Flow × Env × Heap → Prop) : Flow × Env × Heap → Prop
  | (.next, env, h) => Ok (k env h) Q
  | (.ret v, env, h) => Q (.ret v, env, h)
  | (.brk, env, h) => Q (.brk, env, h)
  | (.cont, env, h) => Q (.cont, env, h)

theorem ok_andThen (r : SR) (k : Env → Heap → SR) (Q : Flow × Env × Heap → Prop) :
    Ok (andThen r k) Q = Ok r (Goes k Q) := by
  unfold andThen
  rw [ok_seq]
  congr; funext ⟨fl, env, h⟩
  cases fl <;> simp only [Goes, ok_ok]

/-- After a block: the variables beyond the outer `n` are gone. A definition, so that nested blocks do not
repeat the state. -/
def Left (n : Nat) (Q : Flow × Env × Heap → Prop) : Flow × Env × Heap → Prop
  | (fl, env, h) => Q (fl, env.drop (env.length - n), h)

theorem left_eq (n Q) (fl : Flow) (env : Env) (h : Heap) :
    Left n Q (fl, env, h) = Q (fl, env.drop (env.length - n), h) := id rfl

theorem ok_leave (env : Env) (r : SR) (Q : Flow × Env × Heap → Prop) :
    Ok (leave env r) Q = Ok r (Left env.length Q) := by
  unfold leave; rw [ok_seq]; congr; funext ⟨fl, env, h⟩; simp only [ok_ok, Left]

def Returned (Q : Val × Heap → Prop) : Flow × Env × Heap → Prop
  | (.ret v, _, h) => Q (v, h)
  | (.next, _, h) => Q (.unit, h)
  | _ => True

theorem ok_result (r : SR) (Q : Val × Heap → Prop) : Ok (result r) Q = Ok r (Returned Q) := by
  unfold result; rw [ok_seq]; congr; funext ⟨fl, env, h⟩
  cases fl <;> simp only [Returned, ok_ok, ok_error]

theorem goes_next (k Q) (env : Env) (h : Heap) : Goes k Q (.next, env, h) = Ok (k env h) Q := id rfl
theorem goes_ret (k Q) (v : Val) (env : Env) (h : Heap) :
    Goes k Q (.ret v, env, h) = Q (.ret v, env, h) := id rfl
theorem returned_ret (Q) (v : Val) (env : Env) (h : Heap) :
    Returned Q (.ret v, env, h) = Q (v, h) := id rfl
theorem returned_next (Q) (env : Env) (h : Heap) : Returned Q (.next, env, h) = Q (.unit, h) := id rfl

theorem callN_zero (P : Program) (f : String) (vs : List Val) (h : Heap) :
    callN P 0 f vs h = .error .fuel := by simp only [callN]

/-- A property of what a call returns, from the function's body. -/
theorem ok_call {f : String} {g : Func} {vs : List Val} {h : Heap} {Q : Val × Heap → Prop}
    (hf : program.func f = some g) (hl : g.params.length = vs.length)
    (H : ∀ n, Ok (execs (globVal program n) (callN program n) n g.body (g.params.zip vs) h) (Returned Q))
    (n : Nat) : Ok (callN program n f vs h) Q := by
  cases n with
  | zero => rw [callN_zero, ok_error]; trivial
  | succ n => rw [callN_eq program n f g vs h hf hl, ok_result]; exact H n

section
variable {glob : String → R Val} {call : String → List Val → Heap → R (Val × Heap)} {fuel : Nat}
variable {c : Expr} {body step : List Stmt}

/-- The invariant of a loop holds of each state in which its condition is evaluated. -/
theorem ok_loop (I : Env → Heap → Prop) {Q : Flow × Env × Heap → Prop}
    (H : ∀ env h, I env h → Ok (evalE glob call env c h) fun x =>
      (x.1 = .bool false → Q (.next, env, x.2)) ∧
      (x.1 = .bool true → Ok (leave env (execs glob call fuel body env x.2)) fun y =>
        match y.1 with
        | .brk => Q (.next, y.2)
        | .ret v => Q (.ret v, y.2)
        | _ => Ok (execs glob call fuel step y.2.1 y.2.2) fun z => z.1 = .next → I z.2.1 z.2.2)) :
    ∀ n env h, I env h → Ok (loopN glob call fuel c body step n env h) Q
  | 0, _, _, _ => by simp only [loopN, iter, ok_error]
  | n + 1, env, h, hi => by
    have ih := ok_loop I H n
    have H := H env h hi
    simp only [loopN, iter, ok_seq] at ih ⊢
    refine H.mono fun ⟨v, h1⟩ h2 => ?_
    cases v with
    | bool b =>
      simp only [asBool, ok_ok]
      cases b with
      | false => simpa only [Bool.false_eq_true, if_false, ok_ok] using h2.1 rfl
      | true =>
        simp only [if_true, ok_seq]
        refine (h2.2 rfl).mono fun ⟨fl, e2, h3⟩ h4 => ?_
        cases fl with
        | brk => simpa only [ok_ok] using h4
        | ret v => simpa only [ok_ok] using h4
        | next | cont =>
          simp only [ok_seq] at h4 ⊢
          refine h4.mono fun ⟨fl, e3, h5⟩ h6 => ?_
          cases fl <;> simp only [ok_error]
          exact ih _ _ (h6 rfl)
    | _ => simp only [asBool, ok_error]
end

/-! ### Reading the heap -/

theorem fieldOf_ok {o : Option Obj} {f : String} {v : Val} (h : fieldOf o f = .ok v) : ∃ x, o = some x := by
  cases o with
  | none => cases h
  | some x => exact ⟨x, rfl⟩

theorem listOf_ok {o : Option Obj} {xs : List Val} (h : listOf o = .ok xs) : o = some (.list xs) := by
  cases o with
  | none => cases h
  | some x => cases x <;> cases h; rfl

theorem Grows.refl (h : Heap) : Grows h h := fun _ _ e => e

theorem Grows.field {h h' : Heap} (G : Grows h h') {a : Nat} {f : String} {v : Val}
    (e : fieldOf h[a]? f = .ok v) : fieldOf h'[a]? f = .ok v := by
  obtain ⟨x, hx⟩ := fieldOf_ok e; rw [G _ _ hx, ← hx]; exact e

theorem Grows.list {h h' : Heap} (G : Grows h h') {a : Nat} {xs : List Val}
    (e : listOf h[a]? = .ok xs) : listOf h'[a]? = .ok xs := by
  have hx := listOf_ok e; rw [G _ _ hx]; rfl

theorem Grows.put {h h' : Heap} (G : Grows h h') (l : Heap) : Grows h (h' ++ l) :=
  G.trans fun _ _ ha => holds_append ha l

theorem Grows.size {h h' : Heap} (G : Grows h h') : h.length ≤ h'.length := by
  rcases Nat.eq_zero_or_pos h.length with e | e
  · omega
  · have := G (h.length - 1) _ (List.getElem?_eq_getElem (by omega))
    have := lt_of_holds this
    omega

/-- Changing an object that is not in the older heap. -/
theorem Grows.set {h h' : Heap} (G : Grows h h') {a : Nat} (ha : h.length ≤ a) (o : Obj) :
    Grows h (h'.set a o) := fun b x hb =>
  holds_set_ne (G b x hb) (by have := lt_of_holds hb; omega)

/-- Reading an element of a list whose elements all have one form, `c`. -/
theorem index_map {α : Type} (c : α → Val) (d : α) {h : Heap} {a : Nat} {l : List α}
    (hl : listOf h[a]? = .ok (l.map c)) (i : Int) : getIndex h (.ref a) (.int i) =
      if 0 ≤ i ∧ i < l.length then .ok (c (l.getD i.toNat d)) else .error .bounds := by
  simp only [getIndex, getList_ref, hl, ok_bind, position, List.length_map]
  split <;> rename_i hi
  · obtain ⟨k, rfl⟩ := Int.eq_ofNat_of_zero_le hi.1
    have hk : k < l.length := by omega
    simp [ok_bind, hk, orStuck]
  · rfl

theorem setIndex_ref {h : Heap} {a : Nat} {xs : List Val} (hl : listOf h[a]? = .ok xs) (i : Int) (v : Val) :
    setIndex h (.ref a) (.int i) v =
      if 0 ≤ i ∧ i < xs.length then .ok (h.set a (.list (xs.set i.toNat v))) else .error .bounds := by
  simp only [setIndex, getList_ref, setList_ref, hl, ok_bind, position]
  split <;> rfl

theorem bind_bind {α β γ : Type} (r : R α) (f : α → R β) (g : β → R γ) :
    ((r >>= f) >>= g) = r >>= fun x => f x >>= g := by cases r <;> rfl

syntax "run_ok" "[" Lean.Parser.Tactic.simpLemma,* "]" : tactic

macro_rules
  | `(tactic| run_ok [$ls,*]) => `(tactic| run_source [ok_ok, ok_error, ok_ite, ok_andThen, ok_leave, left_eq,
      goes_next, goes_ret, returned_ret, returned_next, ok_fit_seq, ok_fit, bind_bind, implies_true, and_true, true_and,
      true_implies, and_self, decide_true, decide_false, false_implies, $ls,*])

/-! ### The constants of the validator -/

theorem glob_int {x : String} {e : Int} (h : program.const x = some (.int e)) {n : Nat} (hn : 0 < n) :
    globVal program n x = .ok (.int e) := by
  cases n with
  | zero => omega
  | succ n => simp only [globVal, h, orStuck_some, ok_bind, evalE]

section
variable {n : Nat} (hn : 0 < n)
include hn
theorem g_op_call : globVal program n "CCAM_OP_CALL" = .ok (.int 17) := glob_int rfl hn
theorem g_type_int : globVal program n "CCAM_TYPE_INT" = .ok (.int 1) := glob_int rfl hn
theorem g_type_bool : globVal program n "CCAM_TYPE_BOOL" = .ok (.int 2) := glob_int rfl hn
theorem g_op_ret : globVal program n "CCAM_OP_RET" = .ok (.int 13) := glob_int rfl hn
theorem g_op_ret_void : globVal program n "CCAM_OP_RET_VOID" = .ok (.int 14) := glob_int rfl hn
theorem g_return_int : globVal program n "CCAM_RETURN_INT" = .ok (.int 1) := glob_int rfl hn
theorem g_return_bool : globVal program n "CCAM_RETURN_BOOL" = .ok (.int 2) := glob_int rfl hn
theorem g_return_void : globVal program n "CCAM_RETURN_VOID" = .ok (.int 3) := glob_int rfl hn
theorem g_max_output_bytes : globVal program n "CCAM_MAX_OUTPUT_BYTES" = .ok (.int 1048576) := glob_int rfl hn
theorem g_op_emit_bytes : globVal program n "CCAM_OP_EMIT_BYTES" = .ok (.int 18) := glob_int rfl hn
theorem g_op_move : globVal program n "CCAM_OP_MOVE" = .ok (.int 16) := glob_int rfl hn
theorem g_op_const_i : globVal program n "CCAM_OP_CONST_I" = .ok (.int 1) := glob_int rfl hn
theorem g_op_const_b : globVal program n "CCAM_OP_CONST_B" = .ok (.int 2) := glob_int rfl hn
theorem g_op_add_i : globVal program n "CCAM_OP_ADD_I" = .ok (.int 3) := glob_int rfl hn
theorem g_op_sub_i : globVal program n "CCAM_OP_SUB_I" = .ok (.int 4) := glob_int rfl hn
theorem g_op_mul_i : globVal program n "CCAM_OP_MUL_I" = .ok (.int 5) := glob_int rfl hn
theorem g_op_div_i : globVal program n "CCAM_OP_DIV_I" = .ok (.int 6) := glob_int rfl hn
theorem g_op_rem_i : globVal program n "CCAM_OP_REM_I" = .ok (.int 7) := glob_int rfl hn
theorem g_op_eq_i : globVal program n "CCAM_OP_EQ_I" = .ok (.int 8) := glob_int rfl hn
theorem g_op_lt_i : globVal program n "CCAM_OP_LT_I" = .ok (.int 9) := glob_int rfl hn
theorem g_op_not_b : globVal program n "CCAM_OP_NOT_B" = .ok (.int 10) := glob_int rfl hn
theorem g_op_jump : globVal program n "CCAM_OP_JUMP" = .ok (.int 11) := glob_int rfl hn
theorem g_op_branch : globVal program n "CCAM_OP_BRANCH" = .ok (.int 12) := glob_int rfl hn
theorem g_op_trap : globVal program n "CCAM_OP_TRAP" = .ok (.int 15) := glob_int rfl hn
theorem g_max_steps : globVal program n "CCAM_MAX_STEPS" = .ok (.int 10000000) := glob_int rfl hn
theorem g_max_call_depth : globVal program n "CCAM_MAX_CALL_DEPTH" = .ok (.int 256) := glob_int rfl hn
theorem g_max_functions : globVal program n "CCAM_MAX_FUNCTIONS" = .ok (.int 4096) := glob_int rfl hn
theorem g_max_function_name_bytes : globVal program n "CCAM_MAX_FUNCTION_NAME_BYTES" = .ok (.int 1024) := glob_int rfl hn
theorem g_max_total_function_name_bytes : globVal program n "CCAM_MAX_TOTAL_FUNCTION_NAME_BYTES" = .ok (.int 262144) := glob_int rfl hn
theorem g_max_registers : globVal program n "CCAM_MAX_REGISTERS" = .ok (.int 4096) := glob_int rfl hn
theorem g_max_total_registers : globVal program n "CCAM_MAX_TOTAL_REGISTERS" = .ok (.int 262144) := glob_int rfl hn
theorem g_max_instructions : globVal program n "CCAM_MAX_INSTRUCTIONS" = .ok (.int 65536) := glob_int rfl hn
theorem g_max_call_arguments : globVal program n "CCAM_MAX_CALL_ARGUMENTS" = .ok (.int 262144) := glob_int rfl hn
end

end CapstanVerification.Source
