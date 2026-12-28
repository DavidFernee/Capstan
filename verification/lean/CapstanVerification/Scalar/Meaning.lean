import CapstanVerification.Compiler.Ccam

/-!
# The meaning of scalar Capstan

The part of the language that `verification/ccam_lowering.cap` translates to CCAM v0.1: whole numbers, `bool`, local
variables, calls, `if`, `while`, `for`, `break`, `continue` and `return`. Output is left out, because v0.1 has none.

The rules say what a program does, not how a machine does it: there are no registers, no instructions and no limits. A
variable is its binding identity, the number that the checker gives to a declaration, so two variables with one name
are two variables. A program that never ends has no result under these rules.

This is the specification for step 4 of the route (`docs/architecture/COMPILER-CORRECTNESS-ROUTE.md`). It does not mention
the lowering.
-/

namespace CapstanVerification.Scalar

open Compiler.Ccam (InRange TrapCode ArithOp evalArith)
open CapstanVerification (Ty Val)

inductive BinOp where
  | arith (op : ArithOp)
  | eq | ne | lt | gt | le | ge
  deriving DecidableEq, Repr

mutual
inductive Exp where
  | int (n : Int)
  | bool (b : Bool)
  | var (x : Nat)
  | neg (e : Exp)
  | not (e : Exp)
  | bin (op : BinOp) (a b : Exp)
  | and (a b : Exp)
  | or (a b : Exp)
  | call (f : Nat) (args : Args)
inductive Args where
  | nil
  | cons (e : Exp) (rest : Args)
end

inductive Stmt where
  | skip
  | seq (s t : Stmt)
  | decl (x : Nat) (e : Exp)
  | assign (x : Nat) (e : Exp)
  /-- `x += e`, or `x -= e`: the old value is read before `e`. -/
  | update (op : ArithOp) (x : Nat) (e : Exp)
  | call (f : Nat) (args : Args)
  | ret (e : Exp)
  | retVoid
  | while (c : Exp) (body : Stmt)
  | for (init : Stmt) (c : Exp) (step body : Stmt)
  | brk
  | cont
  | ite (c : Exp) (a b : Stmt)

structure Fn where
  params : List (Nat × Ty)
  /-- `none` is `void`. -/
  ret : Option Ty
  body : Stmt

abbrev Env := Nat → Option Val

def bind (env : Env) (x : Nat) (v : Val) : Env := fun y => if y = x then some v else env y

/-- The parameters hold the arguments; nothing else has a value. -/
def enter : List (Nat × Ty) → List Val → Env
  | (x, _) :: ps, v :: vs => bind (enter ps vs) x v
  | _, _ => fun _ => none

/-- An operator on two values: a value, a failed check, or nothing if the types do not fit. -/
def binary : BinOp → Val → Val → Option (Except TrapCode Val)
  | .arith op, .int a, .int b => some ((evalArith op a b).map .int)
  | .eq, .int a, .int b => some (.ok (.bool (decide (a = b))))
  | .ne, .int a, .int b => some (.ok (.bool (decide (a ≠ b))))
  | .eq, .bool a, .bool b => some (.ok (.bool (a == b)))
  | .ne, .bool a, .bool b => some (.ok (.bool (a != b)))
  | .lt, .int a, .int b => some (.ok (.bool (decide (a < b))))
  | .gt, .int a, .int b => some (.ok (.bool (decide (a > b))))
  | .le, .int a, .int b => some (.ok (.bool (decide (a ≤ b))))
  | .ge, .int a, .int b => some (.ok (.bool (decide (a ≥ b))))
  | _, _, _ => none

/-- How a statement ends. -/
inductive Flow where
  | next | brk | cont
  | ret (v : Option Val)

mutual
/-- In `env`, the expression `e` gives a value, or a check in it fails. Operands go from left to right. -/
inductive Eval (P : List Fn) : Env → Exp → Except TrapCode Val → Prop
  | int {env n} : Eval P env (.int n) (.ok (.int n))
  | bool {env b} : Eval P env (.bool b) (.ok (.bool b))
  | var {env x v} : env x = some v → Eval P env (.var x) (.ok v)
  /-- The checker refuses a program that can read a variable before it has a value. -/
  | unset {env x} : env x = none → Eval P env (.var x) (.error .uninitialisedRegister)
  | neg {env e n} : Eval P env e (.ok (.int n)) → Eval P env (.neg e) ((evalArith .sub 0 n).map .int)
  | negTrap {env e t} : Eval P env e (.error t) → Eval P env (.neg e) (.error t)
  | not {env e b} : Eval P env e (.ok (.bool b)) → Eval P env (.not e) (.ok (.bool (!b)))
  | notTrap {env e t} : Eval P env e (.error t) → Eval P env (.not e) (.error t)
  | bin {env op a b v w r} : Eval P env a (.ok v) → Eval P env b (.ok w) → binary op v w = some r → Eval P env (.bin op a b) r
  | binLeft {env op a b t} : Eval P env a (.error t) → Eval P env (.bin op a b) (.error t)
  | binRight {env op a b v t} : Eval P env a (.ok v) → Eval P env b (.error t) → Eval P env (.bin op a b) (.error t)
  | andFalse {env a b} : Eval P env a (.ok (.bool false)) → Eval P env (.and a b) (.ok (.bool false))
  | andTrue {env a b r} : Eval P env a (.ok (.bool true)) → Eval P env b r → Eval P env (.and a b) r
  | andTrap {env a b t} : Eval P env a (.error t) → Eval P env (.and a b) (.error t)
  | orTrue {env a b} : Eval P env a (.ok (.bool true)) → Eval P env (.or a b) (.ok (.bool true))
  | orFalse {env a b r} : Eval P env a (.ok (.bool false)) → Eval P env b r → Eval P env (.or a b) r
  | orTrap {env a b t} : Eval P env a (.error t) → Eval P env (.or a b) (.error t)
  | call {env f args vs v} : EvalArgs P env args (.ok vs) → Call P f vs (.ok (some v)) → Eval P env (.call f args) (.ok v)
  | callTrap {env f args vs t} : EvalArgs P env args (.ok vs) → Call P f vs (.error t) → Eval P env (.call f args) (.error t)
  | argsTrap {env f args t} : EvalArgs P env args (.error t) → Eval P env (.call f args) (.error t)
inductive EvalArgs (P : List Fn) : Env → Args → Except TrapCode (List Val) → Prop
  | nil {env} : EvalArgs P env .nil (.ok [])
  | cons {env e rest v vs} : Eval P env e (.ok v) → EvalArgs P env rest (.ok vs) → EvalArgs P env (.cons e rest) (.ok (v :: vs))
  | head {env e rest t} : Eval P env e (.error t) → EvalArgs P env (.cons e rest) (.error t)
  | tail {env e rest v t} : Eval P env e (.ok v) → EvalArgs P env rest (.error t) → EvalArgs P env (.cons e rest) (.error t)
/-- Function `f`, called with `vs`, returns a value or nothing, or a check in it fails. -/
inductive Call (P : List Fn) : Nat → List Val → Except TrapCode (Option Val) → Prop
  | ret {f fn vs env v} : P[f]? = some fn → Run P (enter fn.params vs) fn.body (.ok (.ret v, env)) → Call P f vs (.ok v)
  | fall {f fn vs env} : P[f]? = some fn → fn.ret = none → Run P (enter fn.params vs) fn.body (.ok (.next, env)) → Call P f vs (.ok none)
  /-- The checker refuses a function that promises a value and can end without one. -/
  | missing {f fn vs env ty} : P[f]? = some fn → fn.ret = some ty → Run P (enter fn.params vs) fn.body (.ok (.next, env)) →
      Call P f vs (.error (.explicitTrap "lowering_fallthrough"))
  | trap {f fn vs t} : P[f]? = some fn → Run P (enter fn.params vs) fn.body (.error t) → Call P f vs (.error t)
/-- The statement ends in some way and leaves an environment, or a check in it fails. -/
inductive Run (P : List Fn) : Env → Stmt → Except TrapCode (Flow × Env) → Prop
  | skip {env} : Run P env .skip (.ok (.next, env))
  | seq {env env' s t r} : Run P env s (.ok (.next, env')) → Run P env' t r → Run P env (.seq s t) r
  | seqLeave {env env' s t fl} : Run P env s (.ok (fl, env')) → fl ≠ .next → Run P env (.seq s t) (.ok (fl, env'))
  | seqTrap {env s t e} : Run P env s (.error e) → Run P env (.seq s t) (.error e)
  | decl {env x e v} : Eval P env e (.ok v) → Run P env (.decl x e) (.ok (.next, bind env x v))
  | declTrap {env x e t} : Eval P env e (.error t) → Run P env (.decl x e) (.error t)
  | assign {env x e v} : Eval P env e (.ok v) → Run P env (.assign x e) (.ok (.next, bind env x v))
  | assignTrap {env x e t} : Eval P env e (.error t) → Run P env (.assign x e) (.error t)
  | update {env op x e a b n} : env x = some (.int a) → Eval P env e (.ok (.int b)) → evalArith op a b = .ok n →
      Run P env (.update op x e) (.ok (.next, bind env x (.int n)))
  | updateCheck {env op x e a b t} : env x = some (.int a) → Eval P env e (.ok (.int b)) → evalArith op a b = .error t →
      Run P env (.update op x e) (.error t)
  | updateTrap {env op x e v t} : env x = some v → Eval P env e (.error t) → Run P env (.update op x e) (.error t)
  | updateUnset {env op x e} : env x = none → Run P env (.update op x e) (.error .uninitialisedRegister)
  | call {env f args vs v} : EvalArgs P env args (.ok vs) → Call P f vs (.ok v) → Run P env (.call f args) (.ok (.next, env))
  | callTrap {env f args vs t} : EvalArgs P env args (.ok vs) → Call P f vs (.error t) → Run P env (.call f args) (.error t)
  | argsTrap {env f args t} : EvalArgs P env args (.error t) → Run P env (.call f args) (.error t)
  | ret {env e v} : Eval P env e (.ok v) → Run P env (.ret e) (.ok (.ret (some v), env))
  | retTrap {env e t} : Eval P env e (.error t) → Run P env (.ret e) (.error t)
  | retVoid {env} : Run P env .retVoid (.ok (.ret none, env))
  | brk {env} : Run P env .brk (.ok (.brk, env))
  | cont {env} : Run P env .cont (.ok (.cont, env))
  | iteTrue {env c a b r} : Eval P env c (.ok (.bool true)) → Run P env a r → Run P env (.ite c a b) r
  | iteFalse {env c a b r} : Eval P env c (.ok (.bool false)) → Run P env b r → Run P env (.ite c a b) r
  | iteTrap {env c a b t} : Eval P env c (.error t) → Run P env (.ite c a b) (.error t)
  | while {env c s r} : Loop P env c .skip s r → Run P env (.while c s) r
  | for {env env' i c st s r} : Run P env i (.ok (.next, env')) → Loop P env' c st s r → Run P env (.for i c st s) r
  | forTrap {env i c st s t} : Run P env i (.error t) → Run P env (.for i c st s) (.error t)
/-- A loop with condition `c`, body `s`, and `st` done after each turn, also after a `continue`. -/
inductive Loop (P : List Fn) : Env → Exp → Stmt → Stmt → Except TrapCode (Flow × Env) → Prop
  | done {env c st s} : Eval P env c (.ok (.bool false)) → Loop P env c st s (.ok (.next, env))
  | condTrap {env c st s t} : Eval P env c (.error t) → Loop P env c st s (.error t)
  | turn {env env1 env2 c st s fl r} : Eval P env c (.ok (.bool true)) → Run P env s (.ok (fl, env1)) → fl = .next ∨ fl = .cont →
      Run P env1 st (.ok (.next, env2)) → Loop P env2 c st s r → Loop P env c st s r
  | stepTrap {env env1 c st s fl t} : Eval P env c (.ok (.bool true)) → Run P env s (.ok (fl, env1)) → fl = .next ∨ fl = .cont →
      Run P env1 st (.error t) → Loop P env c st s (.error t)
  | brk {env env1 c st s} : Eval P env c (.ok (.bool true)) → Run P env s (.ok (.brk, env1)) → Loop P env c st s (.ok (.next, env1))
  | ret {env env1 c st s v} : Eval P env c (.ok (.bool true)) → Run P env s (.ok (.ret v, env1)) → Loop P env c st s (.ok (.ret v, env1))
  | bodyTrap {env c st s t} : Eval P env c (.ok (.bool true)) → Run P env s (.error t) → Loop P env c st s (.error t)
end

end CapstanVerification.Scalar
