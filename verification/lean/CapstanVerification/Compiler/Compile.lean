import CapstanVerification.Compiler.Ccam
import CapstanVerification.Compiler.X64

/-!
The compiler from CCAM v0.1 to x86-64, as a Lean function.

It follows `verification/ccam_native_x64.cap` instruction by instruction: every CCAM register has an
8-byte value slot and an 8-byte initialised flag in the frame, every instruction first charges one
step, and every read first checks the flag. `ccam_x64_emit_instruction` and
`ccam_x64_emit_function` are the functions of that file each definition below mirrors.

Labels are resolved to indices into the instruction list. The exit stubs come first here and last
in the emitter; nothing depends on where they are.
-/

namespace CapstanVerification.Compiler

open X64 (Reg Operand Alu Cond Stop Word Glob)
open Ccam (Program Func ArithOp CmpOp)

abbrev XInstr := X64.Instr
abbrev CInstr := Ccam.Instr

/-- `ccam_x64_slot`: register `r`'s value is at `-8(r+1)(%rbp)`. -/
def valDisp (r : Nat) : Nat := 8 * (r + 1)

/-- `ccam_x64_init_slot`: its initialised flag is at `-8(n+r+1)(%rbp)`. -/
def flagDisp (n r : Nat) : Nat := 8 * (n + r + 1)

def rax : Operand := .reg .rax
def valSlot (r : Nat) : Operand := .slot (valDisp r)
def flagSlot (n r : Nat) : Operand := .slot (flagDisp n r)

/-! ### Fixed positions -/

def pcHalt : Nat := 1
def pcOverflow : Nat := 2
def pcDivZero : Nat := 3
def pcExplicit : Nat := 4
def pcUninitialised : Nat := 5
def pcStepLimit : Nat := 6
def pcCallDepth : Nat := 7

/-! ### Pieces -/

/-- `ccam_x64_check_initialized` -/
def check (n r : Nat) : List XInstr :=
  [.alu .cmp (flagSlot n r) (.imm 0), .jcc .e pcUninitialised]

/-- Store `rax` in register `d` and mark it initialised. -/
def finish (n d : Nat) : List XInstr :=
  [.mov (valSlot d) rax, .mov (flagSlot n d) (.imm 1)]

/-- The step charge before every instruction. -/
def charge : List XInstr :=
  [.mov rax (.glob .steps), .alu .cmp rax (.glob .maxSteps), .jcc .ae pcStepLimit,
   .alu .add rax (.imm 1), .mov (.glob .steps) rax]

/-- The System V integer argument registers. -/
def argReg : Nat → Reg
  | 0 => .rdi | 1 => .rsi | 2 => .rdx | 3 => .rcx | 4 => .r8 | _ => .r9

def loadArgs (n : Nat) : Nat → List Nat → List XInstr
  | _, [] => []
  | k, a :: as =>
      check n a ++ (.mov (.reg (argReg k)) (valSlot a) :: loadArgs n (k + 1) as)

/-- What follows a call: store the result, if there is one. -/
def storeResult (n : Nat) : Option Nat → List XInstr
  | none => []
  | some d => finish n d

def aluOf : ArithOp → Alu
  | .sub => .sub
  | .mul => .imul
  | _ => .add

def condOf : CmpOp → Cond
  | .eq => .e
  | .lt => .l

def boolWord (b : Bool) : Word := if b then 1#64 else 0#64

/-- `%rcx` holds a divisor that is not zero; if it is -1 and `%rax` is `MIN`, go to `special`. -/
def divGuard (special safe : Nat) : List XInstr :=
  [.alu .test (.reg .rcx) (.reg .rcx), .jcc .e pcDivZero,
   .alu .cmp (.reg .rcx) (.imm (BitVec.ofInt 64 (-1))), .jcc .ne safe,
   .mov (.reg .rdx) (.imm (BitVec.ofInt 64 (-9223372036854775808))),
   .alu .cmp rax (.reg .rdx), .jcc .e special]

/-- `ccam_x64_emit_instruction` after the step charge. `n` is the number of registers of the
function, `here` the position of the instruction (its step charge included), `tgt` the position of
each instruction of the function and `fn` that of each function. -/
def body (n here : Nat) (tgt fn : Nat → Nat) : CInstr → List XInstr
  | .constI d x => .mov rax (.imm (BitVec.ofInt 64 x)) :: finish n d
  | .constB d b => .mov rax (.imm (boolWord b)) :: finish n d
  | .move d r => check n r ++ (.mov rax (valSlot r) :: finish n d)
  | .arith .div d l r =>
      check n l ++ check n r ++ [.mov rax (valSlot l), .mov (.reg .rcx) (valSlot r)] ++
        divGuard pcOverflow (here + 18) ++ [.cqo, .idiv .rcx] ++ finish n d
  | .arith .rem d l r =>
      check n l ++ check n r ++ [.mov rax (valSlot l), .mov (.reg .rcx) (valSlot r)] ++
        divGuard (here + 23) (here + 18) ++
        [.cqo, .idiv .rcx, .mov rax (.reg .rdx), .mov (valSlot d) rax, .jmp (here + 25),
         .alu .xor rax rax, .mov (valSlot d) rax, .mov (flagSlot n d) (.imm 1)]
  | .arith op d l r =>
      check n l ++ check n r ++
        ([.mov rax (valSlot l), .alu (aluOf op) rax (valSlot r), .jcc .o pcOverflow] ++ finish n d)
  | .cmp op d l r =>
      check n l ++ check n r ++
        ([.mov rax (valSlot l), .alu .cmp rax (valSlot r), .setcc (condOf op), .movzx] ++ finish n d)
  | .notB d r =>
      check n r ++ ([.alu .cmp (valSlot r) (.imm 0), .setcc .e, .movzx] ++ finish n d)
  | .jump t => [.jmp (tgt t)]
  | .branch c t e =>
      check n c ++ [.alu .cmp (valSlot c) (.imm 0), .jcc .ne (tgt t), .jmp (tgt e)]
  | .call dst callee args =>
      loadArgs n 0 args ++
        ([.mov rax (.glob .depth), .alu .cmp rax (.glob .maxDepth), .jcc .ae pcCallDepth,
          .alu .add rax (.imm 1), .mov (.glob .depth) rax, .call (fn callee)] ++ storeResult n dst)
  | .ret r =>
      check n r ++ [.mov rax (valSlot r), .alu .sub (.glob .depth) (.imm 1), .leave, .ret]
  | .retVoid => [.alu .xor rax rax, .alu .sub (.glob .depth) (.imm 1), .leave, .ret]
  | .trap _ => [.jmp pcExplicit]

def instrCode (n here : Nat) (tgt fn : Nat → Nat) (i : CInstr) : List XInstr :=
  charge ++ body n here tgt fn i

/-- Clear the initialised flags of registers `r` to `r + m - 1`. -/
def clearFlags (n : Nat) : Nat → Nat → List XInstr
  | _, 0 => []
  | r, m + 1 => .mov (flagSlot n r) (.imm 0) :: clearFlags n (r + 1) m

/-- Copy the arguments `k` to `k + m - 1` into their registers. -/
def storeParams (n : Nat) : Nat → Nat → List XInstr
  | _, 0 => []
  | k, m + 1 => .mov rax (.reg (argReg k)) :: (finish n k ++ storeParams n (k + 1) m)

/-- `ccam_x64_emit_function` before the first instruction. -/
def prologue (f : Func) : List XInstr :=
  let n := f.regTypes.length
  [.push .rbp, .mov (.reg .rbp) (.reg .rsp)] ++
    (if 0 < 16 * n then [.alu .sub (.reg .rsp) (.imm (BitVec.ofNat 64 (16 * n)))] else []) ++
    clearFlags n 0 n ++ storeParams n 0 f.paramCount

/-! ### Layout -/

/-- The length of an instruction's code does not depend on where anything is. -/
def instrLen (n : Nat) (i : CInstr) : Nat := (instrCode n 0 (fun _ => 0) (fun _ => 0) i).length

def funcLen (f : Func) : Nat :=
  (prologue f).length + (f.code.map (instrLen f.regTypes.length)).sum

def startCode (entry : Nat) : List XInstr :=
  [.call entry, .stop .halt, .stop .overflow, .stop .divZero, .stop .explicit,
   .stop .uninitialised, .stop .stepLimit, .stop .callDepth]

/-- Where function `k` starts. -/
def funcPos (P : Program) (k : Nat) : Nat := 8 + ((P.funcs.take k).map funcLen).sum

/-- Where instruction `i` of function `k` (which is `f`) starts. -/
def instrPos (P : Program) (k : Nat) (f : Func) (i : Nat) : Nat :=
  funcPos P k + ((prologue f).length + ((f.code.take i).map (instrLen f.regTypes.length)).sum)

def funcCode (P : Program) (k : Nat) (f : Func) : List XInstr :=
  prologue f ++ f.code.zipIdx.flatMap fun (i, pc) =>
    instrCode f.regTypes.length (instrPos P k f pc) (instrPos P k f) (funcPos P) i

def compile (P : Program) : List XInstr :=
  startCode (funcPos P P.entry) ++ P.funcs.zipIdx.flatMap fun (f, k) => funcCode P k f

/-! ### The code of each instruction is where the layout says -/

/-- `l` is in the code from position `p`. -/
def At (code : List XInstr) (p : Nat) (l : List XInstr) : Prop :=
  ∀ (j : Nat) (i : XInstr), l[j]? = some i → code[p + j]? = some i

theorem At.left {code p a b} (h : At code p (a ++ b)) : At code p a := by
  intro j i hj
  apply h
  rw [List.getElem?_append_left (List.getElem?_eq_some_iff.mp hj).1]
  exact hj

theorem At.right {code p a b} (h : At code p (a ++ b)) : At code (p + a.length) b := by
  intro j i hj
  rw [Nat.add_assoc]
  apply h
  rw [List.getElem?_append_right (Nat.le_add_right _ _), Nat.add_sub_cancel_left]
  exact hj

theorem At.head {code p i l} (h : At code p (i :: l)) : code[p]? = some i := h 0 i rfl

theorem At.tail {code p i l} (h : At code p (i :: l)) : At code (p + 1) l := by
  intro j x hj
  have := h (j + 1) x (by simpa using hj)
  rw [← this]; congr 1; omega

theorem flat_at {α : Type} (g : α → Nat → List XInstr) (len : α → Nat)
    (hlen : ∀ a i, (g a i).length = len a) :
    ∀ (l : List α) (m k : Nat) (a : α), l[k]? = some a →
      At ((l.zipIdx m).flatMap fun (x, i) => g x i) ((l.take k).map len).sum (g a (m + k)) := by
  intro l
  induction l with
  | nil => intro m k a h; simp at h
  | cons x xs ih =>
      intro m k a h j i hj
      cases k with
      | zero =>
          simp only [List.getElem?_cons_zero, Option.some.injEq] at h
          subst h
          rw [Nat.add_zero] at hj
          simp only [List.zipIdx_cons, List.flatMap_cons, List.take_zero, List.map_nil,
            List.sum_nil, Nat.zero_add]
          rw [List.getElem?_append_left (List.getElem?_eq_some_iff.mp hj).1]
          exact hj
      | succ k =>
          simp only [List.getElem?_cons_succ] at h
          have := ih (m + 1) k a h j i (by rw [show m + 1 + k = m + (k + 1) by omega]; exact hj)
          simp only [List.zipIdx_cons, List.flatMap_cons, List.take_succ_cons, List.map_cons,
            List.sum_cons]
          rw [List.getElem?_append_right (by rw [hlen]; omega), hlen, ← this]
          congr 1; omega

theorem instrCode_length (n here tgt fn i) : (instrCode n here tgt fn i).length = instrLen n i := by
  unfold instrLen
  cases i with
  | arith op d l r => cases op <;> rfl
  | call dst callee args => simp [instrCode, body]
  | _ => rfl

theorem funcCode_length (P k f) : (funcCode P k f).length = funcLen f := by
  unfold funcCode funcLen
  rw [List.length_append]
  congr 1
  generalize f.code = l
  have : ∀ (l : List CInstr) (m : Nat), ((l.zipIdx m).flatMap fun (i, pc) =>
      instrCode f.regTypes.length (instrPos P k f pc) (instrPos P k f) (funcPos P) i).length =
      (l.map (instrLen f.regTypes.length)).sum := by
    intro l
    induction l with
    | nil => intro m; rfl
    | cons x xs ih =>
        intro m
        simp only [List.zipIdx_cons, List.flatMap_cons, List.length_append, List.map_cons,
          List.sum_cons, instrCode_length]
        rw [ih]
  exact this l 0

theorem at_shift {pre l : List XInstr} {p : Nat} {b : List XInstr} (h : At l p b) :
    At (pre ++ l) (pre.length + p) b := by
  intro j i hj
  rw [Nat.add_assoc, List.getElem?_append_right (Nat.le_add_right _ _), Nat.add_sub_cancel_left]
  exact h j i hj

theorem at_trans {code l b : List XInstr} {p q : Nat} (h : At code p l) (h' : At l q b) :
    At code (p + q) b := by
  intro j i hj
  rw [Nat.add_assoc]
  exact h _ _ (h' j i hj)

theorem at_func {P : Program} {k f} (h : P.funcs[k]? = some f) :
    At (compile P) (funcPos P k) (funcCode P k f) := by
  have := flat_at (fun f k => funcCode P k f) funcLen (fun a i => funcCode_length P i a)
    P.funcs 0 k f h
  rw [Nat.zero_add] at this
  exact at_shift (pre := startCode (funcPos P P.entry)) this

theorem at_prologue {P : Program} {k f} (h : P.funcs[k]? = some f) :
    At (compile P) (funcPos P k) (prologue f) := (at_func h).left

theorem at_instr {P : Program} {k f pc i} (h : P.funcs[k]? = some f) (hi : f.code[pc]? = some i) :
    At (compile P) (instrPos P k f pc)
      (instrCode f.regTypes.length (instrPos P k f pc) (instrPos P k f) (funcPos P) i) := by
  have := flat_at (fun i pc => instrCode f.regTypes.length (instrPos P k f pc) (instrPos P k f)
    (funcPos P) i) (instrLen f.regTypes.length) (fun a i => instrCode_length ..) f.code 0 pc i hi
  rw [Nat.zero_add] at this
  exact at_trans (at_func h) (at_shift (pre := prologue f) this)

theorem instrPos_zero (P k f) : instrPos P k f 0 = funcPos P k + (prologue f).length := by
  simp [instrPos]

theorem sum_append : ∀ (a b : List Nat), (a ++ b).sum = a.sum + b.sum
  | [], b => by simp
  | x :: a, b => by simp [sum_append a b, Nat.add_assoc]

theorem instrPos_succ {P : Program} {k : Nat} {f : Func} {pc : Nat} {i : CInstr}
    (hi : f.code[pc]? = some i) :
    instrPos P k f (pc + 1) = instrPos P k f pc + instrLen f.regTypes.length i := by
  unfold instrPos
  rw [List.take_succ, hi]
  simp only [Option.toList_some, List.map_append, sum_append, List.map_cons, List.map_nil,
    List.sum_cons, List.sum_nil, Nat.add_zero, Nat.add_assoc]

theorem at_start (P : Program) : At (compile P) 0 (startCode (funcPos P P.entry)) := by
  intro j i hj
  unfold compile
  rw [Nat.zero_add, List.getElem?_append_left (List.getElem?_eq_some_iff.mp hj).1]
  exact hj

end CapstanVerification.Compiler
