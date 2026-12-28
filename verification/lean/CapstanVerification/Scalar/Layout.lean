import CapstanVerification.Scalar.Meaning

/-!
# Which instructions belong to which piece of source

`Exp.At` says that the instructions from `k` up to `k'` are the translation of an expression, as
`verification/ccam_lowering.cap` makes it, with its registers from `r` up to `r'` and its value in `d`; `Stmt.At` says it
of a statement and `Fn.At` of a function. They describe finished code, in which every jump has its target.
-/

namespace CapstanVerification.Scalar

open Compiler.Ccam (InRange ArithOp CmpOp Instr Func Program)
open CapstanVerification (Ty Val)

/-- A function's code and register types, the register of each variable, what the function returns, and the functions
that it may call. -/
structure Ctx where
  code : Nat → Option Instr
  tys : Nat → Option Ty
  reg : Nat → Option Nat
  ret : Option Ty
  fns : List Fn

/-- Register `r` has type `t` and holds no variable. -/
def Ctx.Temp (C : Ctx) (r : Nat) (t : Ty) : Prop := C.tys r = some t ∧ ∀ x, C.reg x ≠ some r

/-- How a comparison of whole numbers is made: the instruction, whether its operands change places, and whether its
answer is turned round. -/
def comparison : BinOp → Option (CmpOp × Bool × Bool)
  | .eq => some (.eq, false, false)
  | .ne => some (.eq, false, true)
  | .lt => some (.lt, false, false)
  | .gt => some (.lt, true, false)
  | .le => some (.lt, true, true)
  | .ge => some (.lt, false, true)
  | .arith _ => none

/-- The instructions after the two operands, which are in `a` and `b`. -/
inductive BinAt (C : Ctx) : BinOp → Ty → Ty → Nat → Nat → Nat → Nat → Nat → Nat → Nat → Prop
  | arith {op k r a b} : C.Temp r .int → C.code k = some (.arith op r a b) → BinAt C (.arith op) .int .int a b k r (k + 1) (r + 1) r
  | compare {op cmp swap k r a b} : comparison op = some (cmp, swap, false) → C.Temp r .bool →
      C.code k = some (.cmp cmp r (if swap then b else a) (if swap then a else b)) → BinAt C op .int .bool a b k r (k + 1) (r + 1) r
  | compareNot {op cmp swap k r a b} : comparison op = some (cmp, swap, true) → C.Temp r .bool → C.Temp (r + 1) .bool →
      C.code k = some (.cmp cmp r (if swap then b else a) (if swap then a else b)) → C.code (k + 1) = some (.notB (r + 1) r) →
      BinAt C op .int .bool a b k r (k + 2) (r + 2) (r + 1)
  | eqBool {k r a b} : C.Temp r .bool → C.code k = some (.branch a (k + 1) (k + 3)) → C.code (k + 1) = some (.move r b) →
      C.code (k + 2) = some (.jump (k + 4)) → C.code (k + 3) = some (.notB r b) → BinAt C .eq .bool .bool a b k r (k + 4) (r + 1) r
  | neBool {k r a b} : C.Temp r .bool → C.code k = some (.branch a (k + 3) (k + 1)) → C.code (k + 1) = some (.move r b) →
      C.code (k + 2) = some (.jump (k + 4)) → C.code (k + 3) = some (.notB r b) → BinAt C .ne .bool .bool a b k r (k + 4) (r + 1) r

mutual
def Exp.At (C : Ctx) : Exp → Ty → Nat → Nat → Nat → Nat → Nat → Prop
  | .int n, t, k, r, k', r', d => t = .int ∧ InRange n ∧ C.Temp r .int ∧ C.code k = some (.constI r n) ∧ k' = k + 1 ∧ r' = r + 1 ∧ d = r
  | .bool b, t, k, r, k', r', d => t = .bool ∧ C.Temp r .bool ∧ C.code k = some (.constB r b) ∧ k' = k + 1 ∧ r' = r + 1 ∧ d = r
  | .var x, t, k, r, k', r', d => ∃ q, C.reg x = some q ∧ C.tys q = some t ∧ C.Temp r t ∧ C.code k = some (.move r q) ∧ k' = k + 1 ∧ r' = r + 1 ∧ d = r
  | .neg e, t, k, r, k', r', d => ∃ k1 r1 d1, t = .int ∧ e.At C .int k r k1 r1 d1 ∧ C.Temp r1 .int ∧ C.Temp (r1 + 1) .int ∧
      C.code k1 = some (.constI r1 0) ∧ C.code (k1 + 1) = some (.arith .sub (r1 + 1) r1 d1) ∧ k' = k1 + 2 ∧ r' = r1 + 2 ∧ d = r1 + 1
  | .not e, t, k, r, k', r', d => ∃ k1 r1 d1, t = .bool ∧ e.At C .bool k r k1 r1 d1 ∧ C.Temp r1 .bool ∧
      C.code k1 = some (.notB r1 d1) ∧ k' = k1 + 1 ∧ r' = r1 + 1 ∧ d = r1
  | .bin op a b, t, k, r, k', r', d => ∃ u k1 r1 d1 k2 r2 d2, a.At C u k r k1 r1 d1 ∧ b.At C u k1 r1 k2 r2 d2 ∧ BinAt C op u t d1 d2 k2 r2 k' r' d
  | .and a b, t, k, r, k', r', d => ∃ k1 r1 d1 k2 d2, t = .bool ∧ a.At C .bool k r k1 r1 d1 ∧ C.Temp r1 .bool ∧ C.Temp (r1 + 1) .bool ∧
      C.code k1 = some (.branch d1 (k1 + 4) (k1 + 1)) ∧ C.code (k1 + 1) = some (.constB (r1 + 1) false) ∧ C.code (k1 + 2) = some (.move r1 (r1 + 1)) ∧
      C.code (k1 + 3) = some (.jump k') ∧ b.At C .bool (k1 + 4) (r1 + 2) k2 r' d2 ∧ C.code k2 = some (.move r1 d2) ∧ k' = k2 + 1 ∧ d = r1
  | .or a b, t, k, r, k', r', d => ∃ k1 r1 d1 k2 d2, t = .bool ∧ a.At C .bool k r k1 r1 d1 ∧ C.Temp r1 .bool ∧ C.Temp (r1 + 1) .bool ∧
      C.code k1 = some (.branch d1 (k1 + 1) (k1 + 4)) ∧ C.code (k1 + 1) = some (.constB (r1 + 1) true) ∧ C.code (k1 + 2) = some (.move r1 (r1 + 1)) ∧
      C.code (k1 + 3) = some (.jump k') ∧ b.At C .bool (k1 + 4) (r1 + 2) k2 r' d2 ∧ C.code k2 = some (.move r1 d2) ∧ k' = k2 + 1 ∧ d = r1
  | .call f args, t, k, r, k', r', d => ∃ fn k1 r1 ds, C.fns[f]? = some fn ∧ fn.ret = some t ∧ args.At C (fn.params.map Prod.snd) k r k1 r1 ds ∧
      C.Temp r1 t ∧ C.code k1 = some (.call (some r1) f ds) ∧ k' = k1 + 1 ∧ r' = r1 + 1 ∧ d = r1
def Args.At (C : Ctx) : Args → List Ty → Nat → Nat → Nat → Nat → List Nat → Prop
  | .nil, ts, k, r, k', r', ds => ts = [] ∧ k' = k ∧ r' = r ∧ ds = []
  | .cons e rest, ts, k, r, k', r', ds => ∃ t ts' k1 r1 d ds', ts = t :: ts' ∧ ds = d :: ds' ∧ e.At C t k r k1 r1 d ∧ rest.At C ts' k1 r1 k' r' ds'
end

/-- What may stand before the condition of a `for`, or after its turn. -/
def Stmt.Simple : Stmt → Prop
  | .skip | .decl _ _ | .assign _ _ | .update _ _ _ | .call _ _ => True
  | _ => False

/-- The instructions from `k` up to `k'` are the statement. A `break` goes to `b`, a `continue` to `c`. -/
def Stmt.At (C : Ctx) : Stmt → Option Nat → Option Nat → Nat → Nat → Prop
  | .skip, _, _, k, k' => k' = k
  | .seq s t, b, c, k, k' => ∃ k1, s.At C b c k k1 ∧ t.At C b c k1 k'
  | .decl x e, _, _, k, k' => ∃ q t r k1 r1 d, e.At C t k r k1 r1 d ∧ C.reg x = some q ∧ C.tys q = some t ∧ C.code k1 = some (.move q d) ∧ k' = k1 + 1
  | .assign x e, _, _, k, k' => ∃ q t r k1 r1 d, e.At C t k r k1 r1 d ∧ C.reg x = some q ∧ C.tys q = some t ∧ C.code k1 = some (.move q d) ∧ k' = k1 + 1
  | .update op x e, _, _, k, k' => ∃ q r k1 r1 d, C.reg x = some q ∧ C.tys q = some .int ∧ C.Temp r .int ∧ C.code k = some (.move r q) ∧
      e.At C .int (k + 1) (r + 1) k1 r1 d ∧ C.Temp r1 .int ∧ C.code k1 = some (.arith op r1 r d) ∧ C.code (k1 + 1) = some (.move q r1) ∧ k' = k1 + 2
  | .call f args, _, _, k, k' => ∃ fn r k1 r1 ds dst, C.fns[f]? = some fn ∧ args.At C (fn.params.map Prod.snd) k r k1 r1 ds ∧
      ((fn.ret = none ∧ dst = none) ∨ ∃ t, fn.ret = some t ∧ dst = some r1 ∧ C.Temp r1 t) ∧ C.code k1 = some (.call dst f ds) ∧ k' = k1 + 1
  | .ret e, _, _, k, k' => ∃ t r k1 r1 d, C.ret = some t ∧ e.At C t k r k1 r1 d ∧ C.code k1 = some (.ret d) ∧ k' = k1 + 1
  | .retVoid, _, _, k, k' => C.ret = none ∧ C.code k = some .retVoid ∧ k' = k + 1
  | .while e s, _, _, k, k' => ∃ r k1 r1 d k2, e.At C .bool k r k1 r1 d ∧ C.code k1 = some (.branch d (k1 + 1) k') ∧
      s.At C (some k') (some k) (k1 + 1) k2 ∧ C.code k2 = some (.jump k) ∧ k' = k2 + 1
  | .for i e st s, _, _, k, k' => ∃ k0 r k1 r1 d k2 k3, i.Simple ∧ st.Simple ∧ i.At C none none k k0 ∧ e.At C .bool k0 r k1 r1 d ∧ C.code k1 = some (.branch d (k1 + 1) k') ∧
      s.At C (some k') (some k2) (k1 + 1) k2 ∧ st.At C none none k2 k3 ∧ C.code k3 = some (.jump k0) ∧ k' = k3 + 1
  | .brk, b, _, k, k' => ∃ t, b = some t ∧ C.code k = some (.jump t) ∧ k' = k + 1
  | .cont, _, c, k, k' => ∃ t, c = some t ∧ C.code k = some (.jump t) ∧ k' = k + 1
  | .ite e s t, b, c, k, k' => ∃ r k1 r1 d k2, e.At C .bool k r k1 r1 d ∧ C.code k1 = some (.branch d (k1 + 1) (k2 + 1)) ∧
      s.At C b c (k1 + 1) k2 ∧ C.code k2 = some (.jump k') ∧ t.At C b c (k2 + 1) k'

def ctx (g : Func) (reg : Nat → Option Nat) (fns : List Fn) : Ctx := ⟨fun k => g.code[k]?, fun r => g.regTypes[r]?, reg, g.retType, fns⟩

/-- The CCAM function `g` is the translation of `fn`. The parameters are in the first registers. No two variables share
a register. -/
def Fn.At (fns : List Fn) (fn : Fn) (g : Func) : Prop := ∃ (reg : Nat → Option Nat) (k : Nat),
  g.paramCount = fn.params.length ∧ g.retType = fn.ret ∧ (∀ i : Nat, i < fn.params.length → g.regTypes[i]? = (fn.params[i]?).map Prod.snd) ∧
  (∀ (i : Nat) x t, fn.params[i]? = some (x, t) → reg x = some i) ∧ (∀ x q, reg x = some q → q < fn.params.length → (fn.params[q]?).map Prod.fst = some x) ∧
  (∀ x y q, reg x = some q → reg y = some q → x = y) ∧
  fn.body.At (ctx g reg fns) none none 0 k ∧ g.code[k]? = some (match fn.ret with | none => .retVoid | some _ => .trap "lowering_fallthrough")

/-- The CCAM program `P` is the translation of the functions `fns`. -/
def ProgramAt (fns : List Fn) (P : Program) : Prop := P.funcs.length = fns.length ∧
  ∀ (i : Nat) fn g, fns[i]? = some fn → P.funcs[i]? = some g → fn.At fns g

end CapstanVerification.Scalar
