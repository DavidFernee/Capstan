import CapstanVerification.Compiler.Compile

/-!
The compiler's output as assembly: lines with named labels, and their text.

`compile` gives instructions whose jumps name positions. `ccam_native_x64.cap` writes text whose jumps
name labels, and leaves the positions to an assembler. `lines` is what stands between them. This file
proves that putting a position for every label gives `compile`, and that those are the positions an
assembler finds. `Source/Emit.lean` proves that the emitter writes the text of `lines`.

The rule for an assembler is `Placed`: a label stands for the number of instructions before it. The six
exit stubs come last in the text and first in `compile`, so their positions are `compile`'s.
-/

namespace CapstanVerification.Compiler

open X64 (Reg Operand Alu Cond Word Glob)
open Ccam (Program Func ArithOp CmpOp)

inductive Lab where
  | func (k : Nat)
  | instr (k pc : Nat)
  | divSafe (k pc : Nat)
  | remMin (k pc : Nat)
  | remDone (k pc : Nat)
  | overflow | divZero | explicit | uninitialised | stepLimit | callDepth
  deriving DecidableEq, Repr

/-- One line of assembly. -/
inductive Line where
  /-- An instruction that names no label. -/
  | code (i : XInstr)
  /-- `movabsq`, the form of `mov` for a constant of 64 bits. -/
  | movabs (r : Reg) (w : Word)
  | jcc (c : Cond) (l : Lab)
  | jmp (l : Lab)
  | call (l : Lab)
  | label (l : Lab)
  /-- `.type cap_fn_k, @function`: no code. -/
  | type (k : Nat)
  deriving DecidableEq, Repr

/-! ### The lines of a program -/

def checkL (n r : Nat) : List Line :=
  [.code (.alu .cmp (flagSlot n r) (.imm 0)), .jcc .e .uninitialised]

def finishL (n d : Nat) : List Line := (finish n d).map .code

def chargeL : List Line :=
  [.code (.mov rax (.glob .steps)), .code (.alu .cmp rax (.glob .maxSteps)), .jcc .ae .stepLimit,
   .code (.alu .add rax (.imm 1)), .code (.mov (.glob .steps) rax)]

def loadArgsL (n : Nat) : Nat → List Nat → List Line
  | _, [] => []
  | k, a :: as => checkL n a ++ (.code (.mov (.reg (argReg k)) (valSlot a)) :: loadArgsL n (k + 1) as)

def storeResultL (n : Nat) (dst : Option Nat) : List Line := (storeResult n dst).map .code

def divGuardL (special safe : Lab) : List Line :=
  [.code (.alu .test (.reg .rcx) (.reg .rcx)), .jcc .e .divZero,
   .code (.alu .cmp (.reg .rcx) (.imm (BitVec.ofInt 64 (-1)))), .jcc .ne safe,
   .movabs .rdx (BitVec.ofInt 64 (-9223372036854775808)),
   .code (.alu .cmp rax (.reg .rdx)), .jcc .e special]

/-- The lines of instruction `pc` of function `k`, which has `n` registers, after the step charge. -/
def bodyL (n k pc : Nat) : CInstr → List Line
  | .constI d x => .movabs .rax (BitVec.ofInt 64 x) :: finishL n d
  | .constB d b => .code (.mov rax (.imm (boolWord b))) :: finishL n d
  | .move d r => checkL n r ++ (.code (.mov rax (valSlot r)) :: finishL n d)
  | .arith .div d l r =>
      checkL n l ++ checkL n r ++ [.code (.mov rax (valSlot l)), .code (.mov (.reg .rcx) (valSlot r))] ++
        divGuardL .overflow (.divSafe k pc) ++
        [.label (.divSafe k pc), .code .cqo, .code (.idiv .rcx)] ++ finishL n d
  | .arith .rem d l r =>
      checkL n l ++ checkL n r ++ [.code (.mov rax (valSlot l)), .code (.mov (.reg .rcx) (valSlot r))] ++
        divGuardL (.remMin k pc) (.divSafe k pc) ++
        [.label (.divSafe k pc), .code .cqo, .code (.idiv .rcx), .code (.mov rax (.reg .rdx)),
         .code (.mov (valSlot d) rax), .jmp (.remDone k pc), .label (.remMin k pc),
         .code (.alu .xor rax rax), .code (.mov (valSlot d) rax), .label (.remDone k pc),
         .code (.mov (flagSlot n d) (.imm 1))]
  | .arith op d l r =>
      checkL n l ++ checkL n r ++
        ([.code (.mov rax (valSlot l)), .code (.alu (aluOf op) rax (valSlot r)), .jcc .o .overflow] ++
          finishL n d)
  | .cmp op d l r =>
      checkL n l ++ checkL n r ++
        ([.code (.mov rax (valSlot l)), .code (.alu .cmp rax (valSlot r)), .code (.setcc (condOf op)),
          .code .movzx] ++ finishL n d)
  | .notB d r =>
      checkL n r ++ ([.code (.alu .cmp (valSlot r) (.imm 0)), .code (.setcc .e), .code .movzx] ++ finishL n d)
  | .jump t => [.jmp (.instr k t)]
  | .branch c t e =>
      checkL n c ++ [.code (.alu .cmp (valSlot c) (.imm 0)), .jcc .ne (.instr k t), .jmp (.instr k e)]
  | .call dst callee args =>
      loadArgsL n 0 args ++
        ([.code (.mov rax (.glob .depth)), .code (.alu .cmp rax (.glob .maxDepth)), .jcc .ae .callDepth,
          .code (.alu .add rax (.imm 1)), .code (.mov (.glob .depth) rax), .call (.func callee)] ++
          storeResultL n dst)
  | .ret r =>
      checkL n r ++ [.code (.mov rax (valSlot r)), .code (.alu .sub (.glob .depth) (.imm 1)),
        .code .leave, .code .ret]
  | .retVoid => [.code (.alu .xor rax rax), .code (.alu .sub (.glob .depth) (.imm 1)), .code .leave, .code .ret]
  | .trap _ => [.jmp .explicit]

def instrL (n k pc : Nat) (i : CInstr) : List Line :=
  .label (.instr k pc) :: (chargeL ++ bodyL n k pc i)

def funcL (k : Nat) (f : Func) : List Line :=
  .type k :: .label (.func k) :: ((prologue f).map .code ++
    f.code.zipIdx.flatMap fun (i, pc) => instrL f.regTypes.length k pc i)

/-- The lines of all functions, in order. -/
def lines (P : Program) : List Line := P.funcs.zipIdx.flatMap fun (f, k) => funcL k f

/-! ### Text -/

def regText : Reg → String
  | .rax => "%rax" | .rcx => "%rcx" | .rdx => "%rdx" | .rdi => "%rdi" | .rsi => "%rsi"
  | .r8 => "%r8" | .r9 => "%r9" | .rsp => "%rsp" | .rbp => "%rbp"

def globText : Glob → String
  | .steps => "cap_steps" | .maxSteps => "cap_max_steps" | .depth => "cap_depth" | .maxDepth => "cap_max_depth"

def operandText : Operand → String
  | .reg r => regText r
  | .imm w => "$" ++ toString w.toInt
  | .slot d => "-" ++ toString d ++ "(%rbp)"
  | .glob g => globText g ++ "(%rip)"

def aluText : Alu → String
  | .add => "addq" | .sub => "subq" | .imul => "imulq" | .xor => "xorq" | .cmp => "cmpq" | .test => "testq"

def condText : Cond → String
  | .o => "o" | .e => "e" | .ne => "ne" | .l => "l" | .le => "le" | .ae => "ae"

def Lab.text : Lab → String
  | .func k => "cap_fn_" ++ toString k
  | .instr k pc => ".Lcap_f" ++ toString k ++ "_i" ++ toString pc
  | .divSafe k pc => ".Lcap_f" ++ toString k ++ "_divsafe" ++ toString pc
  | .remMin k pc => ".Lcap_f" ++ toString k ++ "_remmin" ++ toString pc
  | .remDone k pc => ".Lcap_f" ++ toString k ++ "_remdone" ++ toString pc
  | .overflow => ".Lcap_trap_overflow"
  | .divZero => ".Lcap_trap_divzero"
  | .explicit => ".Lcap_trap_explicit"
  | .uninitialised => ".Lcap_trap_uninitialised"
  | .stepLimit => ".Lcap_trap_step_limit"
  | .callDepth => ".Lcap_trap_call_depth"

/-- An instruction that names no label. Those that name a position have no text: `lines` writes them as
`Line.jcc`, `Line.jmp` and `Line.call`. -/
def codeText : XInstr → String
  | .mov d s => "    movq " ++ operandText s ++ ", " ++ operandText d
  | .alu op d s => "    " ++ aluText op ++ " " ++ operandText s ++ ", " ++ operandText d
  | .setcc c => "    set" ++ condText c ++ " %al"
  | .movzx => "    movzbq %al, %rax"
  | .cqo => "    cqo"
  | .idiv r => "    idivq " ++ regText r
  | .push r => "    pushq " ++ regText r
  | .leave => "    leave"
  | .ret => "    ret"
  | .jcc _ _ | .jmp _ | .call _ | .stop _ => ""

/-- The text of a line, in the GNU assembler's syntax, with its line feed. -/
def Line.text : Line → String
  | .code i => codeText i ++ "\n"
  | .movabs r w => "    movabsq $" ++ toString w.toInt ++ ", " ++ regText r ++ "\n"
  | .jcc c l => "    j" ++ condText c ++ " " ++ l.text ++ "\n"
  | .jmp l => "    jmp " ++ l.text ++ "\n"
  | .call l => "    call " ++ l.text ++ "\n"
  | .label l => l.text ++ ":\n"
  | .type k => ".type cap_fn_" ++ toString k ++ ", @function\n"

/-! ### Labels to positions -/

/-- The instructions of a line, when each label stands for the position `pos` gives. -/
def resolve (pos : Lab → Nat) : Line → List XInstr
  | .code i => [i]
  | .movabs r w => [.mov (.reg r) (.imm w)]
  | .jcc c l => [.jcc c (pos l)]
  | .jmp l => [.jmp (pos l)]
  | .call l => [.call (pos l)]
  | .label _ => []
  | .type _ => []

/-- How many instructions a line has. -/
def Line.size : Line → Nat
  | .label _ | .type _ => 0
  | _ => 1

def sizes (l : List Line) : Nat := (l.map Line.size).sum

/-- What an assembler does: with `p` instructions before `l`, each label in `l` stands for the number of
instructions before it. -/
def Placed (pos : Lab → Nat) : Nat → List Line → Prop
  | _, [] => True
  | p, .label l :: r => pos l = p ∧ Placed pos p r
  | p, s :: r => Placed pos (p + s.size) r

/-- Where `compile` puts each label. -/
def position (P : Program) : Lab → Nat
  | .func k => funcPos P k
  | .instr k pc => at' k pc
  | .divSafe k pc => at' k pc + 18
  | .remMin k pc => at' k pc + 23
  | .remDone k pc => at' k pc + 25
  | .overflow => pcOverflow
  | .divZero => pcDivZero
  | .explicit => pcExplicit
  | .uninitialised => pcUninitialised
  | .stepLimit => pcStepLimit
  | .callDepth => pcCallDepth
where at' (k pc : Nat) : Nat := match P.funcs[k]? with
  | some f => instrPos P k f pc
  | none => 0

theorem resolve_code (pos : Lab → Nat) (l : List XInstr) : (l.map Line.code).flatMap (resolve pos) = l := by
  induction l with
  | nil => rfl
  | cons x xs ih => simp only [List.map_cons, List.flatMap_cons, ih]; rfl

theorem resolve_loadArgs (P : Program) (n : Nat) : ∀ (as : List Nat) (k : Nat),
    (loadArgsL n k as).flatMap (resolve (position P)) = loadArgs n k as
  | [], _ => rfl
  | a :: as, k => by
    simp only [loadArgsL, loadArgs, List.flatMap_append, List.flatMap_cons, resolve_loadArgs P n as (k + 1)]; rfl

theorem resolve_instr {P : Program} {k : Nat} {f : Func} (hf : P.funcs[k]? = some f) (pc : Nat) (i : CInstr) :
    (instrL f.regTypes.length k pc i).flatMap (resolve (position P)) =
      instrCode f.regTypes.length (instrPos P k f pc) (instrPos P k f) (funcPos P) i := by
  have h : ∀ t, position P (.instr k t) = instrPos P k f t := fun t => by simp only [position, position.at', hf]
  have h1 : ∀ t, position P (.divSafe k t) = instrPos P k f t + 18 := fun t => by simp only [position, position.at', hf]
  have h2 : ∀ t, position P (.remMin k t) = instrPos P k f t + 23 := fun t => by simp only [position, position.at', hf]
  have h3 : ∀ t, position P (.remDone k t) = instrPos P k f t + 25 := fun t => by simp only [position, position.at', hf]
  cases i with
  | arith op d l r =>
    cases op <;> simp only [instrL, bodyL, divGuardL, List.cons_append, List.nil_append, checkL, chargeL, finishL,
      finish, List.map_cons, List.map_nil, List.append_assoc, List.flatMap_cons, List.flatMap_nil, resolve, h1, h2, h3] <;> rfl
  | call dst callee args =>
    simp only [instrL, bodyL, chargeL, storeResultL, List.flatMap_cons, List.flatMap_append, resolve_loadArgs,
      resolve_code]; rfl
  | jump t => simp only [instrL, bodyL, chargeL, List.cons_append, List.nil_append, List.flatMap_cons, List.flatMap_nil, resolve, h]; rfl
  | branch c t e =>
    simp only [instrL, bodyL, chargeL, checkL, List.cons_append, List.nil_append, List.flatMap_cons, List.flatMap_nil, resolve, h]; rfl
  | _ => rfl

theorem flatMap_zipIdx_congr {α β γ : Type} (g : α × Nat → List β) (r : β → List γ) (g' : α × Nat → List γ) :
    ∀ (l : List α) (m : Nat), (∀ a j, l[j]? = some a → (g (a, m + j)).flatMap r = g' (a, m + j)) →
      ((l.zipIdx m).flatMap g).flatMap r = (l.zipIdx m).flatMap g' := by
  intro l
  induction l with
  | nil => intro m _; rfl
  | cons x xs ih =>
    intro m h
    simp only [List.zipIdx_cons, List.flatMap_cons, List.flatMap_append]
    rw [show (g (x, m)).flatMap r = _ from h x 0 rfl, ih (m + 1) fun a j hj => by
      have := h a (j + 1) hj
      rwa [show m + (j + 1) = m + 1 + j by omega] at this]
    rfl

theorem resolve_func {P : Program} {k : Nat} {f : Func} (hf : P.funcs[k]? = some f) :
    (funcL k f).flatMap (resolve (position P)) = funcCode P k f := by
  simp only [funcL, funcCode, List.flatMap_cons, List.flatMap_append, resolve_code]
  show prologue f ++ _ = _
  congr 1
  exact flatMap_zipIdx_congr _ _ _ f.code 0 fun i pc _ => resolve_instr hf _ i

/-- With `compile`'s positions for the labels, the lines are `compile`'s code after its first eight
instructions, the entry call and the exit stubs. -/
theorem resolve_lines (P : Program) : (lines P).flatMap (resolve (position P)) = (compile P).drop 8 := by
  have h : (startCode (funcPos P P.entry)).length = 8 := rfl
  rw [compile, List.drop_append_of_le_length (by omega), List.drop_of_length_le (by omega), List.nil_append]
  exact flatMap_zipIdx_congr _ _ _ P.funcs 0 fun f k hk => by
    rw [Nat.zero_add]; exact resolve_func hk

/-! ### Those are the positions an assembler finds -/

theorem size_resolve (pos : Lab → Nat) (l : List Line) : (l.flatMap (resolve pos)).length = sizes l := by
  induction l with
  | nil => rfl
  | cons x xs ih =>
    simp only [List.flatMap_cons, List.length_append, ih, sizes, List.map_cons, List.sum_cons]
    cases x <;> rfl

theorem placed_append {pos : Lab → Nat} {b : List Line} : ∀ {a : List Line} {p : Nat},
    Placed pos p a → Placed pos (p + sizes a) b → Placed pos p (a ++ b)
  | [], _, _, h => h
  | x :: xs, p, h1, h2 => by
    have h3 : p + sizes (x :: xs) = p + x.size + sizes xs := by simp [sizes, Nat.add_assoc]
    rw [h3] at h2
    cases x with
    | label l => exact ⟨h1.1, placed_append h1.2 h2⟩
    | _ => exact placed_append (a := xs) h1 h2

/-- Lines without a label are placed anywhere. -/
theorem placed_free (pos : Lab → Nat) : ∀ (l : List Line) (p : Nat), (∀ s ∈ l, ∀ x, s ≠ .label x) → Placed pos p l
  | [], _, _ => trivial
  | x :: xs, p, h => by
    have ih := placed_free pos xs (p + x.size) fun s hs => h s (List.mem_cons_of_mem _ hs)
    cases x with
    | label l => exact absurd rfl (h _ (List.mem_cons_self ..) l)
    | _ => exact ih

theorem free_code (l : List XInstr) : ∀ s ∈ l.map Line.code, ∀ x, s ≠ .label x := by
  intro s hs x e
  obtain ⟨i, -, rfl⟩ := List.mem_map.1 hs
  cases e

theorem free_loadArgs (n : Nat) : ∀ (as : List Nat) (k : Nat), ∀ s ∈ loadArgsL n k as, ∀ x, s ≠ .label x
  | [], _ => by simp [loadArgsL]
  | a :: as, k => by
    have := free_loadArgs n as (k + 1)
    simp only [loadArgsL, checkL, List.cons_append, List.nil_append, List.mem_cons]
    rintro s (rfl | rfl | rfl | h) x e
    · cases e
    · cases e
    · cases e
    · exact this s h x e

theorem placed_instr {P : Program} {k : Nat} {f : Func} (hf : P.funcs[k]? = some f) (pc : Nat) (i : CInstr) :
    Placed (position P) (instrPos P k f pc) (instrL f.regTypes.length k pc i) := by
  have h : position P (.instr k pc) = instrPos P k f pc := by simp only [position, position.at', hf]
  have h1 : position P (.divSafe k pc) = instrPos P k f pc + 18 := by simp only [position, position.at', hf]
  have h2 : position P (.remMin k pc) = instrPos P k f pc + 23 := by simp only [position, position.at', hf]
  have h3 : position P (.remDone k pc) = instrPos P k f pc + 25 := by simp only [position, position.at', hf]
  refine ⟨h, ?_⟩
  cases i with
  | arith op d l r =>
    cases op
    case div => exact ⟨h1, trivial⟩
    case rem => exact ⟨h1, h2, h3, trivial⟩
    all_goals exact trivial
  | call dst callee args =>
    refine placed_free _ _ _ ?_
    intro s hs x e
    subst e
    simp only [chargeL, bodyL, storeResultL, List.mem_append, List.mem_cons, List.mem_map, reduceCtorEq, false_or, or_false, and_false, exists_false, List.not_mem_nil] at hs
    exact free_loadArgs _ _ _ _ hs x rfl
  | _ => exact trivial

theorem placed_flatMap {α : Type} {pos : Lab → Nat} (g : α × Nat → List Line) (len : α → Nat) :
    ∀ (l : List α) (m p : Nat), (∀ a j, sizes (g (a, j)) = len a) →
      (∀ a j, l[j]? = some a → Placed pos (p + ((l.take j).map len).sum) (g (a, m + j))) →
      Placed pos p ((l.zipIdx m).flatMap g) := by
  intro l
  induction l with
  | nil => intro m p _ _; trivial
  | cons x xs ih =>
    intro m p hl h
    simp only [List.zipIdx_cons, List.flatMap_cons]
    refine placed_append (by simpa using h x 0 rfl) (ih (m + 1) _ hl fun a j hj => ?_)
    have := h a (j + 1) hj
    rw [hl, show m + 1 + j = m + (j + 1) by omega]
    simpa [Nat.add_assoc] using this

theorem sizes_instr (n k pc : Nat) (i : CInstr) : sizes (instrL n k pc i) = instrLen n i := by
  have H : ∀ (P : Program) (f : Func), P.funcs[k]? = some f → f.regTypes.length = n →
      sizes (instrL n k pc i) = instrLen n i := fun P f hf hn => by
    rw [← size_resolve (position P), ← hn, resolve_instr hf, instrCode_length]
  let f : Func := { name := "", regTypes := List.replicate n .int, paramCount := 0, retType := none, code := [] }
  exact H ⟨List.replicate (k + 1) f, 0⟩ f (by simp) (by simp [f])

theorem sizes_append (a b : List Line) : sizes (a ++ b) = sizes a + sizes b := by
  simp only [sizes, List.map_append, sum_append]

theorem sizes_code (l : List XInstr) : sizes (l.map .code) = l.length := by
  rw [← size_resolve (fun _ => 0), resolve_code]

theorem sizes_func (k : Nat) (f : Func) : sizes (funcL k f) = funcLen f := by
  let P : Program := ⟨List.replicate (k + 1) f, 0⟩
  rw [← size_resolve (position P), resolve_func (P := P) (by simp [P]), funcCode_length]

theorem placed_func {P : Program} {k : Nat} {f : Func} (hf : P.funcs[k]? = some f) :
    Placed (position P) (funcPos P k) (funcL k f) := by
  refine ⟨rfl, placed_append (placed_free _ _ _ (free_code _)) ?_⟩
  refine placed_flatMap _ (instrLen f.regTypes.length) f.code 0 _ (fun i pc => sizes_instr _ _ _ _) fun i pc _ => ?_
  have := placed_instr hf pc i
  rw [instrPos, ← Nat.add_assoc] at this
  rw [Nat.zero_add, sizes_code]
  exact this

/-- After the eight instructions that `compile` puts first, every label stands where an assembler puts
it: at the number of instructions before it. -/
theorem lines_placed (P : Program) : Placed (position P) 8 (lines P) :=
  placed_flatMap _ funcLen P.funcs 0 8 (fun f k => sizes_func k f) fun f k hk => by
    rw [Nat.zero_add]; exact placed_func hk

/-! ### Every label is defined once -/

def Line.defines : Line → Option Lab
  | .label l => some l
  | _ => none

def Line.uses : Line → Option Lab
  | .jcc _ l | .jmp l | .call l => some l
  | _ => none

/-- The function and the instruction a label belongs to. -/
def Lab.home : Lab → Nat × Nat
  | .func k => (k, 0)
  | .instr k pc | .divSafe k pc | .remMin k pc | .remDone k pc => (k, pc + 1)
  | _ => (0, 0)

theorem defines_code (l : List XInstr) : (l.map Line.code).filterMap Line.defines = [] := by
  induction l with
  | nil => rfl
  | cons x xs ih => simp only [List.map_cons, List.filterMap_cons, Line.defines, ih]

theorem defines_loadArgs (n : Nat) : ∀ (as : List Nat) (k : Nat), (loadArgsL n k as).filterMap Line.defines = []
  | [], _ => rfl
  | a :: as, k => by
    have := defines_loadArgs n as (k + 1)
    simp [loadArgsL, checkL, Line.defines, this]

theorem defines_instr (n k pc : Nat) (i : CInstr) : ∃ l : List Lab,
    (instrL n k pc i).filterMap Line.defines = l ∧ l.Nodup ∧ ∀ x ∈ l, x.home = (k, pc + 1) := by
  refine ⟨_, rfl, ?_⟩
  cases i with
  | arith op d l r =>
    cases op <;> simp [instrL, bodyL, chargeL, checkL, finishL, finish, divGuardL, Line.defines, Lab.home]
  | call dst callee args =>
    simp only [instrL, bodyL, chargeL, storeResultL, List.filterMap_cons, List.filterMap_append, defines_code, defines_loadArgs, Line.defines,
      List.filterMap_nil, List.append_nil, List.nil_append]
    simp [Lab.home]
  | _ => simp [instrL, bodyL, chargeL, checkL, finishL, finish, Line.defines, Lab.home]

theorem nodup_flatMap {α : Type} (g : α × Nat → List Line) (key : Lab → Nat)
    (hg : ∀ a j, ((g (a, j)).filterMap Line.defines).Nodup ∧ ∀ x ∈ (g (a, j)).filterMap Line.defines, key x = j) :
    ∀ (l : List α) (m : Nat), (((l.zipIdx m).flatMap g).filterMap Line.defines).Nodup ∧
      ∀ x ∈ ((l.zipIdx m).flatMap g).filterMap Line.defines, m ≤ key x := by
  intro l
  induction l with
  | nil => intro m; simp
  | cons a l ih =>
    intro m
    obtain ⟨h1, h2⟩ := hg a m
    obtain ⟨h3, h4⟩ := ih (m + 1)
    simp only [List.zipIdx_cons, List.flatMap_cons, List.filterMap_append]
    refine ⟨List.pairwise_append.2 ⟨h1, h3, fun x hx y hy e => ?_⟩, fun x hx => ?_⟩
    · subst e; have := h2 x hx; have := h4 x hy; omega
    · rcases List.mem_append.1 hx with hx | hx
      · exact Nat.le_of_eq (h2 x hx).symm
      · have := h4 x hx; omega

theorem labels_once (P : Program) : ((lines P).filterMap Line.defines).Nodup := by
  refine (nodup_flatMap _ (fun x => x.home.1) (fun f k => ?_) P.funcs 0).1
  have H := nodup_flatMap (fun (i, pc) => instrL f.regTypes.length k pc i) (fun x => x.home.2 - 1) (fun i pc => by
    obtain ⟨l, rfl, h1, h2⟩ := defines_instr f.regTypes.length k pc i
    exact ⟨h1, fun x hx => by simp only [h2 x hx, Nat.add_sub_cancel]⟩) f.code 0
  have K : ∀ x ∈ ((f.code.zipIdx 0).flatMap fun (i, pc) => instrL f.regTypes.length k pc i).filterMap Line.defines,
      x.home.1 = k ∧ 0 < x.home.2 := fun x hx => by
    obtain ⟨s, hs, hx⟩ := List.mem_filterMap.1 hx
    obtain ⟨⟨i, pc⟩, -, hs⟩ := List.mem_flatMap.1 hs
    obtain ⟨l, rfl, -, h2⟩ := defines_instr f.regTypes.length k pc i
    rw [h2 x (List.mem_filterMap.2 ⟨s, hs, hx⟩)]
    exact ⟨rfl, by simp⟩
  simp only [funcL, List.filterMap_cons, Line.defines, List.filterMap_append, defines_code, List.nil_append]
  refine ⟨List.nodup_cons.2 ⟨fun h => ?_, H.1⟩, fun x hx => ?_⟩
  · have := (K _ h).2; simp [Lab.home] at this
  · rcases List.mem_cons.1 hx with rfl | hx
    · rfl
    · exact (K x hx).1

end CapstanVerification.Compiler
