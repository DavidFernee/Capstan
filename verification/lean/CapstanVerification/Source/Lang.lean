/-!
# The part of Capstan that the CCAM evaluator and its two scalar emitters are written in

Syntax trees and their meaning. `Source/EvaluatorSource.lean` holds the trees of their own
functions, written by `source_export.cap` with the compiler's own lexer and parser. The meaning
follows `spec/`: sections 12.3 and 13.2 (left to right, each operand once), 13.6 (arithmetic is
exact, and stops outside 64 bits), 13.8, 13.9 and 15.3. Structs, lists and maps are references.

`Err.stuck` stands for what the checker rules out (an unknown name, an operand of the wrong type).
A theorem that a function returns a value therefore also says that none of this happens.

A Capstan string is a string of bytes. Here it is a `String` with one character, U+0000 to U+00FF,
for each byte; the exporter refuses literals that are not ASCII.

What is left out: memory exhaustion and the stack limit. `len` is an unbounded natural number; every list a program can build is
shorter than 2^63.
-/

namespace CapstanVerification.Source

/-! ### Syntax -/

inductive BinOp where
  | add | sub | mul | div | rem | eq | ne | lt | le | gt | ge | and | or
  /-- `a & b` of the 64 bits (two's complement). -/
  | bitAnd
deriving DecidableEq, Repr

/-- Built-in operations on strings and maps. The receiver of a method is the first argument. -/
inductive Prim where
  /-- `s.at(i)` of a string: the byte. -/
  | at
  /-- `s.slice(a, b)` of a string. -/
  | slice
  /-- `char_str(c)` -/
  | charStr
  /-- `int_to_str(n)`: decimal, with a minus sign and no leading zeros. -/
  | intToStr
  /-- `join(l, sep)` of a list of strings. -/
  | join
  /-- `new Map<T>()` -/
  | newMap
  /-- `m.has(k)` -/
  | has
  /-- `m.set(k, v)` -/
  | put
deriving DecidableEq, Repr

inductive Expr where
  | int (n : Int)
  | bool (b : Bool)
  | str (s : String)
  /-- A variable or parameter. -/
  | var (x : String)
  /-- A top-level constant. -/
  | glob (x : String)
  | bin (op : BinOp) (l r : Expr)
  | not (e : Expr)
  | neg (e : Expr)
  | field (e : Expr) (f : String)
  | index (e i : Expr)
  | len (e : Expr)
  | push (l e : Expr)
  | call (f : String) (args : List Expr)
  | new (s : String) (inits : List (String × Expr))
  | newList
  | prim (p : Prim) (args : List Expr)

inductive Target where
  | var (x : String)
  | field (e : Expr) (f : String)
  | index (e i : Expr)

inductive Stmt where
  | decl (x : String) (e : Expr)
  | assign (t : Target) (e : Expr)
  /-- `t += e` and `t -= e`; the exporter allows only a variable or a field as the target. -/
  | update (t : Target) (op : BinOp) (e : Expr)
  | expr (e : Expr)
  | ite (c : Expr) (a b : List Stmt)
  | block (b : List Stmt)
  /-- `while (c) body`, and the loop of `for (init; c; step) body`. -/
  | loop (c : Expr) (body step : List Stmt)
  | ret (e : Expr)
  | retVoid
  | brk
  | cont

structure Func where
  params : List String
  body : List Stmt

structure Program where
  func : String → Option Func
  const : String → Option Expr

/-! ### Values and state -/

inductive Val where
  | int (n : Int)
  | bool (b : Bool)
  | str (s : String)
  | ref (a : Nat)
  | unit
deriving DecidableEq, Repr

inductive Obj where
  | struct (name : String) (fields : List (String × Val))
  | list (xs : List Val)
  /-- A map from strings, as its entries. -/
  | map (kvs : List (String × Val))
deriving Repr

abbrev Heap := List Obj
abbrev Env := List (String × Val)

inductive Err where
  /-- Arithmetic outside 64 bits (CWE-190, CWE-191). -/
  | overflow
  /-- CWE-369 -/
  | divByZero
  /-- An index outside its list or string (CWE-125, CWE-787). -/
  | bounds
  /-- `char_str` of a number that is not a byte (CWE-704). -/
  | badByte
  /-- Excluded by the checker. -/
  | stuck
  /-- The bound on calls and iterations given to the meaning ran out: no claim. -/
  | fuel
deriving DecidableEq, Repr

abbrev R (α : Type) := Except Err α

inductive Flow where
  | next
  | ret (v : Val)
  | brk
  | cont
deriving Repr

/-! ### Operations -/

def intMin : Int := -9223372036854775808
def intMax : Int := 9223372036854775807

def fit (x : Int) : R Val :=
  if intMin ≤ x ∧ x ≤ intMax then .ok (.int x) else .error .overflow

def binop : BinOp → Val → Val → R Val
  | .add, .int a, .int b => fit (a + b)
  | .add, .str a, .str b => .ok (.str (a ++ b))
  | .sub, .int a, .int b => fit (a - b)
  | .mul, .int a, .int b => fit (a * b)
  | .div, .int a, .int b => if b = 0 then .error .divByZero else fit (a.tdiv b)
  | .rem, .int a, .int b => if b = 0 then .error .divByZero else fit (a.tmod b)
  | .bitAnd, .int a, .int b => .ok (.int (BitVec.ofInt 64 a &&& BitVec.ofInt 64 b).toInt)
  | .lt, .int a, .int b => .ok (.bool (decide (a < b)))
  | .le, .int a, .int b => .ok (.bool (decide (a ≤ b)))
  | .gt, .int a, .int b => .ok (.bool (decide (a > b)))
  | .ge, .int a, .int b => .ok (.bool (decide (a ≥ b)))
  | .eq, .int a, .int b => .ok (.bool (decide (a = b)))
  | .eq, .bool a, .bool b => .ok (.bool (decide (a = b)))
  | .eq, .str a, .str b => .ok (.bool (decide (a = b)))
  | .ne, .int a, .int b => .ok (.bool (decide (a ≠ b)))
  | .ne, .bool a, .bool b => .ok (.bool (decide (a ≠ b)))
  | .ne, .str a, .str b => .ok (.bool (decide (a ≠ b)))
  | _, _, _ => .error .stuck

def get : List (String × Val) → String → Option Val
  | [], _ => none
  | (y, v) :: r, x => if y = x then some v else get r x

/-- Replace the first entry for `x`; `none` if there is none. -/
def set : List (String × Val) → String → Val → Option (List (String × Val))
  | [], _, _ => none
  | (y, w) :: r, x, v => if y = x then some ((y, v) :: r) else (set r x v).map ((y, w) :: ·)

def orStuck {α : Type} : Option α → R α
  | some a => .ok a
  | none => .error .stuck

def getField (h : Heap) (v : Val) (f : String) : R Val :=
  match v with
  | .ref a => match h[a]? with
    | some (.struct _ fs) => orStuck (get fs f)
    | _ => .error .stuck
  | _ => .error .stuck

def setField (h : Heap) (v : Val) (f : String) (w : Val) : R Heap :=
  match v with
  | .ref a => match h[a]? with
    | some (.struct n fs) => match set fs f w with
      | some fs' => .ok (h.set a (.struct n fs'))
      | none => .error .stuck
    | _ => .error .stuck
  | _ => .error .stuck

def getList (h : Heap) (v : Val) : R (List Val) :=
  match v with
  | .ref a => match h[a]? with
    | some (.list xs) => .ok xs
    | _ => .error .stuck
  | _ => .error .stuck

def setList (h : Heap) (v : Val) (xs : List Val) : R Heap :=
  match v with
  | .ref a => match h[a]? with
    | some (.list _) => .ok (h.set a (.list xs))
    | _ => .error .stuck
  | _ => .error .stuck

/-- The position an index names, if it is one of `xs`. -/
def position (xs : List Val) : Val → R Nat
  | .int i => if 0 ≤ i ∧ i < xs.length then .ok i.toNat else .error .bounds
  | _ => .error .stuck

def getIndex (h : Heap) (l i : Val) : R Val := do
  let xs ← getList h l
  let k ← position xs i
  orStuck xs[k]?

def setIndex (h : Heap) (l i v : Val) : R Heap := do
  let xs ← getList h l
  let k ← position xs i
  setList h l (xs.set k v)

/-- `len()` of a list or a string. -/
def lenOf (h : Heap) : Val → R Nat
  | .str s => .ok s.length
  | v => do
      let xs ← getList h v
      .ok xs.length

def mapHas : Option Obj → String → R Bool
  | some (.map kvs), k => .ok (get kvs k).isSome
  | _, _ => .error .stuck

def mapPut : Option Obj → String → Val → R Obj
  | some (.map kvs), k, v => .ok (.map ((set kvs k v).getD (kvs ++ [(k, v)])))
  | _, _, _ => .error .stuck

/-- The strings of a list of strings. -/
def strings : List Val → R (List String)
  | [] => .ok []
  | .str s :: vs => do
      let ss ← strings vs
      .ok (s :: ss)
  | _ => .error .stuck

def prim (p : Prim) (vs : List Val) (h : Heap) : R (Val × Heap) :=
  match p, vs with
  | .at, [.str s, .int i] =>
      if 0 ≤ i ∧ i < s.length then do
        let c ← orStuck s.toList[i.toNat]?
        .ok (.int c.toNat, h)
      else .error .bounds
  | .slice, [.str s, .int a, .int b] =>
      if 0 ≤ a ∧ a ≤ b ∧ b ≤ s.length then
        .ok (.str ⟨(s.toList.drop a.toNat).take (b.toNat - a.toNat)⟩, h)
      else .error .bounds
  | .charStr, [.int c] =>
      if 0 ≤ c ∧ c ≤ 255 then .ok (.str ⟨[Char.ofNat c.toNat]⟩, h) else .error .badByte
  | .intToStr, [.int n] => .ok (.str (toString n), h)
  | .join, [l, .str sep] => do
      let xs ← getList h l
      let ss ← strings xs
      .ok (.str (sep.intercalate ss), h)
  | .newMap, [] => .ok (.ref h.length, h ++ [.map []])
  | .has, [.ref a, .str k] => do
      let b ← mapHas h[a]? k
      .ok (.bool b, h)
  | .put, [.ref a, .str k, v] => do
      let o ← mapPut h[a]? k v
      .ok (.unit, h.set a o)
  | _, _ => .error .stuck

def asBool : Val → R Bool
  | .bool b => .ok b
  | _ => .error .stuck

/-! ### Meaning -/

section
variable (glob : String → R Val) (call : String → List Val → Heap → R (Val × Heap))

mutual
def evalE (env : Env) : Expr → Heap → R (Val × Heap)
  | .int n, h => .ok (.int n, h)
  | .bool b, h => .ok (.bool b, h)
  | .str s, h => .ok (.str s, h)
  | .var x, h => do let v ← orStuck (get env x); .ok (v, h)
  | .glob x, h => do let v ← glob x; .ok (v, h)
  | .bin .and l r, h => do
      let (a, h) ← evalE env l h
      if ← asBool a then
        let (b, h) ← evalE env r h
        let b ← asBool b
        .ok (.bool b, h)
      else .ok (.bool false, h)
  | .bin .or l r, h => do
      let (a, h) ← evalE env l h
      if ← asBool a then .ok (.bool true, h)
      else
        let (b, h) ← evalE env r h
        let b ← asBool b
        .ok (.bool b, h)
  | .bin op l r, h => do
      let (a, h) ← evalE env l h
      let (b, h) ← evalE env r h
      let v ← binop op a b
      .ok (v, h)
  | .not e, h => do
      let (a, h) ← evalE env e h
      let b ← asBool a
      .ok (.bool (!b), h)
  | .neg e, h => do
      let (a, h) ← evalE env e h
      let v ← binop .sub (.int 0) a
      .ok (v, h)
  | .field e f, h => do
      let (a, h) ← evalE env e h
      let v ← getField h a f
      .ok (v, h)
  | .index e i, h => do
      let (a, h) ← evalE env e h
      let (i, h) ← evalE env i h
      let v ← getIndex h a i
      .ok (v, h)
  | .len e, h => do
      let (a, h) ← evalE env e h
      let n ← lenOf h a
      .ok (.int n, h)
  | .push l e, h => do
      let (a, h) ← evalE env l h
      let (v, h) ← evalE env e h
      let xs ← getList h a
      let h ← setList h a (xs ++ [v])
      .ok (.unit, h)
  | .call f args, h => do
      let (vs, h) ← evalArgs env args h
      call f vs h
  | .new s inits, h => do
      let (fs, h) ← evalInits env inits h
      .ok (.ref h.length, h ++ [.struct s fs])
  | .newList, h => .ok (.ref h.length, h ++ [.list []])
  | .prim p args, h => do
      let (vs, h) ← evalArgs env args h
      prim p vs h

def evalArgs (env : Env) : List Expr → Heap → R (List Val × Heap)
  | [], h => .ok ([], h)
  | e :: es, h => do
      let (v, h) ← evalE env e h
      let (vs, h) ← evalArgs env es h
      .ok (v :: vs, h)

def evalInits (env : Env) : List (String × Expr) → Heap → R (List (String × Val) × Heap)
  | [], h => .ok ([], h)
  | (f, e) :: es, h => do
      let (v, h) ← evalE env e h
      let (vs, h) ← evalInits env es h
      .ok ((f, v) :: vs, h)
end

/-- What a statement leaves: how it ended, the variables and the heap. -/
abbrev SR := R (Flow × Env × Heap)

/-- A loop, with a bound on the iterations. `continue` runs the step; `break` does not. -/
def iter (cond : Env → Heap → R (Bool × Heap)) (body step : Env → Heap → SR) :
    Nat → Env → Heap → SR
  | 0, _, _ => .error .fuel
  | n + 1, env, h => do
      let (b, h) ← cond env h
      if b then
        let (fl, env, h) ← body env h
        match fl with
        | .brk => .ok (.next, env, h)
        | .ret v => .ok (.ret v, env, h)
        | .next | .cont =>
          let (fl, env, h) ← step env h
          match fl with
          | .next => iter cond body step n env h
          | _ => .error .stuck
      else .ok (.next, env, h)

/-- Leave a block: the variables declared in it go. -/
def leave (env : Env) (r : SR) : SR := do
  let (fl, env', h) ← r
  .ok (fl, env'.drop (env'.length - env.length), h)

variable (fuel : Nat)

mutual
def exec : Stmt → Env → Heap → SR
  | .decl x e, env, h => do
      let (v, h) ← evalE glob call env e h
      .ok (.next, (x, v) :: env, h)
  | .assign (.var x) e, env, h => do
      let (v, h) ← evalE glob call env e h
      let env ← orStuck (set env x v)
      .ok (.next, env, h)
  | .assign (.field o f) e, env, h => do
      let (a, h) ← evalE glob call env o h
      let (v, h) ← evalE glob call env e h
      let h ← setField h a f v
      .ok (.next, env, h)
  | .assign (.index o i) e, env, h => do
      let (a, h) ← evalE glob call env o h
      let (i, h) ← evalE glob call env i h
      let (v, h) ← evalE glob call env e h
      let h ← setIndex h a i v
      .ok (.next, env, h)
  | .update (.var x) op e, env, h => do
      let a ← orStuck (get env x)
      let (b, h) ← evalE glob call env e h
      let v ← binop op a b
      let env ← orStuck (set env x v)
      .ok (.next, env, h)
  | .update (.field o f) op e, env, h => do
      let (r, h) ← evalE glob call env o h
      let a ← getField h r f
      let (b, h) ← evalE glob call env e h
      let v ← binop op a b
      let h ← setField h r f v
      .ok (.next, env, h)
  | .update (.index _ _) _ _, _, _ => .error .stuck
  | .expr e, env, h => do
      let (_, h) ← evalE glob call env e h
      .ok (.next, env, h)
  | .ite c a b, env, h => do
      let (v, h) ← evalE glob call env c h
      if ← asBool v then leave env (execs a env h) else leave env (execs b env h)
  | .block b, env, h => leave env (execs b env h)
  | .loop c body step, env, h =>
      iter (fun env h => do
          let (v, h) ← evalE glob call env c h
          let b ← asBool v
          .ok (b, h))
        (fun env h => leave env (execs body env h)) (fun env h => execs step env h) fuel env h
  | .ret e, env, h => do
      let (v, h) ← evalE glob call env e h
      .ok (.ret v, env, h)
  | .retVoid, env, h => .ok (.ret .unit, env, h)
  | .brk, env, h => .ok (.brk, env, h)
  | .cont, env, h => .ok (.cont, env, h)

def execs : List Stmt → Env → Heap → SR
  | [], env, h => .ok (.next, env, h)
  | s :: ss, env, h => do
      let (fl, env, h) ← exec s env h
      match fl with
      | .next => execs ss env h
      | _ => .ok (fl, env, h)
end
end

/-- The value of a constant. Its initialiser may use other constants, and calls nothing. -/
def globVal (P : Program) : Nat → String → R Val
  | 0, _ => .error .fuel
  | n + 1, x => do
      let e ← orStuck (P.const x)
      let (v, _) ← evalE (globVal P n) (fun _ _ _ => .error .stuck) [] e []
      .ok v

/-- A call: the value returned and the heap it leaves. The number bounds the depth of calls and,
separately in each loop, the iterations. -/
def callN (P : Program) : Nat → String → List Val → Heap → R (Val × Heap)
  | 0, _, _, _ => .error .fuel
  | n + 1, f, vs, h => do
      let g ← orStuck (P.func f)
      if g.params.length = vs.length then
        let (fl, _, h) ← execs (globVal P n) (callN P n) n g.body (g.params.zip vs) h
        match fl with
        | .ret v => .ok (v, h)
        | .next => .ok (.unit, h)
        | _ => .error .stuck
      else .error .stuck

/-- `f(vs)`, called with heap `h`, returns `v` and leaves `h'`. -/
def Returns (P : Program) (f : String) (vs : List Val) (h : Heap) (v : Val) (h' : Heap) : Prop :=
  ∃ n, ∀ m, n ≤ m → callN P m f vs h = .ok (v, h')

end CapstanVerification.Source
