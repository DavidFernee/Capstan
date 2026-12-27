import CapstanVerification.Compiler.X64

/-!
A machine that runs the bytes of a program file: x86-64 as far as the direct backend uses it, two
Linux system calls, and Linux loading a static executable.

`X64.lean` runs a list of instructions and leaves the bytes to an assembler. Here an instruction is
what `decode` reads at `rip`, memory is bytes, and an address is an address. The opcodes, the ModRM
and SIB bytes and the operand sizes follow the Intel SDM, volume 2; the calls follow the x86-64
Linux system call convention. As in `X64.lean`, wherever the model says less than the processor or
the kernel it stops with `fault`:

* bytes that `decode` does not know, or that are outside the program's code;
* a read outside the code and the mapped stack, a write outside the mapped stack;
* a condition read from a flag that the last instruction left undefined;
* `idiv` by zero or with a quotient that does not fit;
* a system call other than `write` to descriptor 3 and `exit`.
-/

namespace CapstanVerification.Compiler.Direct

open X64 (Word Flags Cond upd evalCond)

abbrev Byte := BitVec 8

/-! ### Instructions -/

/-- The sixteen registers, in the order of their numbers. -/
inductive Reg where
  | rax | rcx | rdx | rbx | rsp | rbp | rsi | rdi | r8 | r9 | r10 | r11 | r12 | r13 | r14 | r15
  deriving DecidableEq, Repr

def reg : Nat → Reg
  | 0 => .rax | 1 => .rcx | 2 => .rdx | 3 => .rbx | 4 => .rsp | 5 => .rbp | 6 => .rsi | 7 => .rdi
  | 8 => .r8 | 9 => .r9 | 10 => .r10 | 11 => .r11 | 12 => .r12 | 13 => .r13 | 14 => .r14 | _ => .r15

/-- Operand size: 32 or 64 bits. A 32-bit result clears the upper half of its register. -/
inductive Size where
  | s32 | s64
  deriving DecidableEq, Repr

inductive Alu where
  | add | sub | xor | cmp | test
  deriving DecidableEq, Repr

/-- Displacements and immediates are already sign-extended to 64 bits, as the processor does. -/
inductive Instr where
  | movImm (dst : Reg) (w : Word)
  | mov (z : Size) (dst src : Reg)
  /-- `mov disp(%rsp), %dst` and `mov %src, disp(%rsp)` -/
  | load (dst : Reg) (disp : Word)
  | store (z : Size) (src : Reg) (disp : Word)
  /-- `lea disp(%rip), %dst` -/
  | lea (dst : Reg) (disp : Word)
  | alu (op : Alu) (z : Size) (dst src : Reg)
  | aluImm (op : Alu) (z : Size) (dst : Reg) (w : Word)
  | inc (z : Size) (dst : Reg)
  | dec (z : Size) (dst : Reg)
  | imul (dst src : Reg)
  | cqo
  | idiv (src : Reg)
  | setcc (c : Cond) (dst : Reg)
  /-- `movzx %src8, %dst32` -/
  | movzx (dst src : Reg)
  /-- `cmovcc %src32, %dst32` -/
  | cmov (c : Cond) (dst src : Reg)
  | jcc (c : Cond) (rel : Word)
  | jmp (rel : Word)
  | call (rel : Word)
  | ret
  | push (src : Reg)
  | cld
  | repMovsb
  | syscall
  | ud2
  deriving DecidableEq, Repr

/-! ### Decoding -/

/-- The condition numbers of `jcc`, `setcc` and `cmovcc` that have a name in `Cond`. -/
def condOf : Nat → Option Cond
  | 0 => some .o
  | 3 => some .ae
  | 4 => some .e
  | 5 => some .ne
  | 12 => some .l
  | 14 => some .le
  | _ => none

/-- The operation in the `reg` field of opcodes 81 and 83. -/
def groupOne : Nat → Option Alu
  | 0 => some .add
  | 5 => some .sub
  | 6 => some .xor
  | 7 => some .cmp
  | _ => none

def imm8 : List Byte → Option Word
  | a :: _ => some (a.signExtend 64)
  | _ => none

/-- Little-endian. -/
def raw32 : List Byte → Option (BitVec 32)
  | a :: b :: c :: d :: _ => some (d ++ c ++ b ++ a)
  | _ => none

def imm32 (bs : List Byte) : Option Word := (raw32 bs).map (·.signExtend 64)

def raw64 : List Byte → Option Word
  | a :: b :: c :: d :: e :: f :: g :: h :: _ => some (h ++ g ++ f ++ e ++ d ++ c ++ b ++ a)
  | _ => none

/-- The REX prefix's four bits. -/
structure Rex where
  w : Bool
  r : Bool
  x : Bool
  b : Bool

def Rex.none : Rex := ⟨false, false, false, false⟩

def Rex.of (b : Byte) : Rex := ⟨b.getLsbD 3, b.getLsbD 2, b.getLsbD 1, b.getLsbD 0⟩

def Rex.size (x : Rex) : Size := if x.w then .s64 else .s32

/-- Register `n` of a three-bit field, extended by a REX bit. -/
def regOf (ext : Bool) (n : Nat) : Reg := reg ((if ext then 8 else 0) + n)

/-- ModRM: `mod`, `reg`, `rm`. -/
def modrm (m : Byte) : Nat × Nat × Nat := (m.toNat / 64, m.toNat / 8 % 8, m.toNat % 8)

/-- Opcodes whose ModRM names two registers. -/
def twoRegs (x : Rex) (bs : List Byte) (f : Reg → Reg → Instr) : Option (Instr × Nat) :=
  match bs with
  | m :: _ =>
      match modrm m with
      | (3, reg, rm) => some (f (regOf x.b rm) (regOf x.r reg), 1)
      | _ => none
  | _ => none

/-- Opcodes whose ModRM and SIB name `disp(%rsp)`. -/
def rspMem (x : Rex) (bs : List Byte) (f : Reg → Word → Instr) : Option (Instr × Nat) :=
  match bs with
  | m :: s :: d =>
      if s = 0x24#8 ∧ x.b = false ∧ x.x = false then
        match modrm m with
        | (1, reg, 4) => (imm8 d).map fun w => (f (regOf x.r reg) w, 3)
        | (2, reg, 4) => (imm32 d).map fun w => (f (regOf x.r reg) w, 6)
        | _ => none
      else none
  | _ => none

/-- Opcodes 81 and 83. -/
def group (x : Rex) (bs : List Byte) (imm : List Byte → Option Word) (len : Nat) :
    Option (Instr × Nat) :=
  match bs with
  | m :: d =>
      match modrm m with
      | (3, op, rm) =>
          match groupOne op, imm d with
          | some a, some w => some (.aluImm a x.size (regOf x.b rm) w, 1 + len)
          | _, _ => none
      | _ => none
  | _ => none

/-- The two-byte opcodes, after `0F`. -/
def decode0F (x : Rex) (bs : List Byte) : Option (Instr × Nat) :=
  match bs with
  | [] => none
  | op :: r =>
      let n := op.toNat
      if n = 0x05 then some (.syscall, 1)
      else if n = 0x0B then some (.ud2, 1)
      else if n = 0xAF then
        if x.w then (twoRegs x r fun rm reg => .imul reg rm).map fun (i, k) => (i, 1 + k) else none
      else if n = 0xB6 then
        -- without REX, byte registers 4 to 7 are not the low bytes of rsp to rdi
        if x.w then none else
          match r with
          | m :: _ =>
              if m.toNat % 8 < 4 ∧ x.b = false then
                (twoRegs x r fun rm reg => .movzx reg rm).map fun (i, k) => (i, 1 + k)
              else none
          | _ => none
      else if n / 16 = 4 then
        if x.w then none else
          match condOf (n % 16) with
          | some c => (twoRegs x r fun rm reg => .cmov c reg rm).map fun (i, k) => (i, 1 + k)
          | none => none
      else if n / 16 = 8 then
        match condOf (n % 16), imm32 r with
        | some c, some w => some (.jcc c w, 5)
        | _, _ => none
      else if n / 16 = 9 then
        match condOf (n % 16), r with
        | some c, m :: _ =>
            match modrm m with
            | (3, _, rm) => if rm < 4 ∧ x.b = false then some (.setcc c (regOf false rm), 2) else none
            | _ => none
        | _, _ => none
      else none

/-- After the REX prefix, if there was one. -/
def decodeOp (x : Rex) (bs : List Byte) : Option (Instr × Nat) :=
  match bs with
  | [] => none
  | op :: r =>
      let n := op.toNat
      let after : Option (Instr × Nat) → Option (Instr × Nat) := fun o => o.map fun (i, k) => (i, 1 + k)
      if n = 0x01 then after (twoRegs x r (.alu .add x.size))
      else if n = 0x29 then after (twoRegs x r (.alu .sub x.size))
      else if n = 0x31 then after (twoRegs x r (.alu .xor x.size))
      else if n = 0x39 then after (twoRegs x r (.alu .cmp x.size))
      else if n = 0x85 then after (twoRegs x r (.alu .test x.size))
      else if n = 0x3D then (imm32 r).map fun w => (.aluImm .cmp x.size .rax w, 5)
      else if n = 0x81 then after (group x r imm32 4)
      else if n = 0x83 then after (group x r imm8 1)
      else if n = 0x89 then
        after (match twoRegs x r (.mov x.size) with
          | some o => some o
          | none => rspMem x r (.store x.size))
      else if n = 0x8B then if x.w then after (rspMem x r .load) else none
      else if n = 0x8D then
        match r with
        | m :: d =>
            match modrm m with
            | (0, reg, 5) =>
                if x.w then (imm32 d).map fun w => (.lea (regOf x.r reg) w, 6) else none
            | _ => none
        | _ => none
      else if n = 0x0F then after (decode0F x r)
      else if n = 0x99 then if x.w then some (.cqo, 1) else none
      else if n = 0xC3 then some (.ret, 1)
      else if n = 0xE8 then (imm32 r).map fun w => (.call w, 5)
      else if n = 0xE9 then (imm32 r).map fun w => (.jmp w, 5)
      else if n = 0xEB then (imm8 r).map fun w => (.jmp w, 2)
      else if n = 0xFC then some (.cld, 1)
      else if n = 0xF7 then
        match r with
        | m :: _ =>
            match modrm m with
            | (3, 7, rm) => if x.w then some (.idiv (regOf x.b rm), 2) else none
            | _ => none
        | _ => none
      else if n = 0xFF then
        match r with
        | m :: _ =>
            match modrm m with
            | (3, 0, rm) => some (.inc x.size (regOf x.b rm), 2)
            | (3, 1, rm) => some (.dec x.size (regOf x.b rm), 2)
            | _ => none
        | _ => none
      else if n / 8 = 0x17 then
        if x.w then (raw64 r).map fun w => (.movImm (regOf x.b (n % 8)) w, 9)
        else (raw32 r).map fun w => (.movImm (regOf x.b (n % 8)) (w.setWidth 64), 5)
      else if n / 8 = 0x0A then some (.push (regOf x.b (n % 8)), 1)
      else if n / 16 = 7 then
        match condOf (n % 16), imm8 r with
        | some c, some w => some (.jcc c w, 2)
        | _, _ => none
      else none

/-- The instruction at the start of `bs` and its length. -/
def decode (bs : List Byte) : Option (Instr × Nat) :=
  match bs with
  | [] => none
  | b :: r =>
      if b = 0xF3#8 then
        match r with
        | c :: _ => if c = 0xA4#8 then some (.repMovsb, 2) else none
        | [] => none
      else if b.toNat / 16 = 4 then (decodeOp (Rex.of b) r).map fun (i, k) => (i, 1 + k)
      else decodeOp Rex.none (b :: r)

/-! ### State -/

structure State where
  regs : Reg → Word
  mem : Nat → Byte
  flags : Flags
  /-- The direction flag. -/
  df : Bool
  rip : Nat
  /-- What has been written to descriptor 3. -/
  out : List Byte

/-- The program's code in memory, the mapped stack, and what the outside answers. -/
structure Env where
  base : Nat
  image : List Byte
  lo : Nat
  hi : Nat
  /-- What `write` returns when it is asked for this many bytes. -/
  answer : Nat → Word
  /-- What `syscall` leaves in `r11`. -/
  junk : Word

inductive Result where
  | next (s : State)
  /-- The process has ended with this status, having written `out` to descriptor 3. -/
  | exit (status : Byte) (out : List Byte)
  | fault

def inImage (E : Env) (a : Nat) : Prop := E.base ≤ a ∧ a < E.base + E.image.length

/-- `n` bytes from `a` are in the mapped stack. -/
def inStack (E : Env) (a n : Nat) : Prop := E.lo ≤ a ∧ a + n ≤ E.hi

instance (E a) : Decidable (inImage E a) := by unfold inImage; infer_instance
instance (E a n) : Decidable (inStack E a n) := by unfold inStack; infer_instance

/-- Read a byte of the program (which no write can change) or of the stack. -/
def readByte (E : Env) (s : State) (a : Nat) : Option Byte :=
  if inImage E a then E.image[a - E.base]?
  else if inStack E a 1 then some (s.mem a)
  else none

def readBytes (E : Env) (s : State) (a : Nat) : Nat → Option (List Byte)
  | 0 => some []
  | n + 1 =>
      match readByte E s a, readBytes E s (a + 1) n with
      | some b, some bs => some (b :: bs)
      | _, _ => none

def rd64 (m : Nat → Byte) (a : Nat) : Word :=
  m (a + 7) ++ m (a + 6) ++ m (a + 5) ++ m (a + 4) ++ m (a + 3) ++ m (a + 2) ++ m (a + 1) ++ m a

/-- Write the low `n` bytes of `w`, lowest first. -/
def wr (m : Nat → Byte) (a n : Nat) (w : Word) : Nat → Byte :=
  fun x => if a ≤ x ∧ x < a + n then w.extractLsb' (8 * (x - a)) 8 else m x

def setReg (s : State) (r : Reg) (w : Word) : State := { s with regs := upd s.regs r w }

/-- Write a result of the operand size. -/
def low (z : Size) (w : Word) : Word :=
  match z with
  | .s64 => w
  | .s32 => (w.setWidth 32).setWidth 64

/-! ### Flags at either size -/

def ovf {n : Nat} (exact : Int) (r : BitVec n) : Bool := decide (r.toInt ≠ exact)

def fAdd {n : Nat} (a b : BitVec n) : Flags :=
  ⟨some (ovf (a.toInt + b.toInt) (a + b)), some (decide ((a + b).toInt < 0)),
   some (decide (a + b = 0)), some (decide (2 ^ n ≤ a.toNat + b.toNat))⟩

def fSub {n : Nat} (a b : BitVec n) : Flags :=
  ⟨some (ovf (a.toInt - b.toInt) (a - b)), some (decide ((a - b).toInt < 0)),
   some (decide (a - b = 0)), some (decide (a.toNat < b.toNat))⟩

def fLogic {n : Nat} (r : BitVec n) : Flags :=
  ⟨some false, some (decide (r.toInt < 0)), some (decide (r = 0)), some false⟩

/-- The result (`none` when only flags are set) and the flags. -/
def eval {n : Nat} : Alu → BitVec n → BitVec n → Option (BitVec n) × Flags
  | .add, a, b => (some (a + b), fAdd a b)
  | .sub, a, b => (some (a - b), fSub a b)
  | .xor, a, b => (some (a ^^^ b), fLogic (a ^^^ b))
  | .cmp, a, b => (none, fSub a b)
  | .test, a, b => (none, fLogic (a &&& b))

def evalSize (z : Size) (op : Alu) (a b : Word) : Option Word × Flags :=
  match z with
  | .s64 => eval op a b
  | .s32 =>
      let (r, f) := eval op (a.setWidth 32) (b.setWidth 32)
      (r.map (·.setWidth 64), f)

/-! ### Execution -/

def spAddr (s : State) (disp : Word) : Nat := (s.regs .rsp + disp).toNat

/-- The address `rel` bytes from `next`. -/
def relAddr (next : Nat) (rel : Word) : Nat := (BitVec.ofNat 64 next + rel).toNat

def pushTo (E : Env) (s : State) (w : Word) (rip : Nat) : Result :=
  let sp := s.regs .rsp - 8
  if inStack E sp.toNat 8 then
    .next { s with regs := upd s.regs .rsp sp, mem := wr s.mem sp.toNat 8 w, rip := rip }
  else .fault

/-- `write(3, buf, len)` and `exit(status)`. The kernel may write less than it was asked to, or
refuse: `answer` says what it returns, and that many bytes have then been written. -/
def syscall (E : Env) (s : State) (next : Nat) : Result :=
  if s.regs .rax = 60 then .exit ((s.regs .rdi).setWidth 8) s.out
  else if s.regs .rax = 1 ∧ (s.regs .rdi).setWidth 32 = 3#32 then
    match readBytes E s (s.regs .rsi).toNat (s.regs .rdx).toNat with
    | none => .fault
    | some bs =>
        let a := E.answer (s.regs .rdx).toNat
        .next { s with
          regs := upd (upd (upd s.regs .rax a) .rcx (BitVec.ofNat 64 next)) .r11 E.junk
          out := s.out ++ (if 0 ≤ a.toInt then bs.take a.toNat else [])
          rip := next }
  else .fault

def exec (E : Env) (s : State) (next : Nat) : Instr → Result
  | .movImm d w => .next { setReg s d w with rip := next }
  | .mov z d r => .next { setReg s d (low z (s.regs r)) with rip := next }
  | .load d disp =>
      if inStack E (spAddr s disp) 8 then
        .next { setReg s d (rd64 s.mem (spAddr s disp)) with rip := next }
      else .fault
  | .store z r disp =>
      let n := match z with | .s64 => 8 | .s32 => 4
      if inStack E (spAddr s disp) n then
        .next { s with mem := wr s.mem (spAddr s disp) n (s.regs r), rip := next }
      else .fault
  | .lea d disp => .next { setReg s d (BitVec.ofNat 64 next + disp) with rip := next }
  | .alu op z d r =>
      match evalSize z op (s.regs d) (s.regs r) with
      | (some w, f) => .next { setReg s d w with flags := f, rip := next }
      | (none, f) => .next { s with flags := f, rip := next }
  | .aluImm op z d w =>
      match evalSize z op (s.regs d) w with
      | (some w, f) => .next { setReg s d w with flags := f, rip := next }
      | (none, f) => .next { s with flags := f, rip := next }
  -- `inc` and `dec` leave the carry flag as it was
  | .inc z d =>
      match evalSize z .add (s.regs d) 1 with
      | (some w, f) => .next { setReg s d w with flags := { f with c := s.flags.c }, rip := next }
      | _ => .fault
  | .dec z d =>
      match evalSize z .sub (s.regs d) 1 with
      | (some w, f) => .next { setReg s d w with flags := { f with c := s.flags.c }, rip := next }
      | _ => .fault
  | .imul d r =>
      .next { setReg s d (s.regs d * s.regs r) with
        flags := X64.flagsMul (s.regs d) (s.regs r), rip := next }
  | .cqo =>
      .next { setReg s .rdx (if (s.regs .rax).toInt < 0 then BitVec.allOnes 64 else 0) with
        rip := next }
  | .idiv r =>
      let n : Int := (s.regs .rdx).toInt * 2 ^ 64 + (s.regs .rax).toNat
      let d : Int := (s.regs r).toInt
      if d ≠ 0 ∧ -(2 ^ 63) ≤ n.tdiv d ∧ n.tdiv d < 2 ^ 63 then
        .next { s with
          regs := upd (upd s.regs .rax (BitVec.ofInt 64 (n.tdiv d))) .rdx (BitVec.ofInt 64 (n.tmod d))
          flags := X64.undef, rip := next }
      else .fault
  | .setcc c d =>
      match evalCond s.flags c with
      | none => .fault
      | some b => .next { setReg s d (X64.setAl (s.regs d) b) with rip := next }
  | .movzx d r =>
      .next { setReg s d ((BitVec.extractLsb' 0 8 (s.regs r)).setWidth 64) with rip := next }
  | .cmov c d r =>
      match evalCond s.flags c with
      | none => .fault
      | some b => .next { setReg s d (low .s32 (s.regs (if b then r else d))) with rip := next }
  | .jcc c rel =>
      match evalCond s.flags c with
      | none => .fault
      | some b => .next { s with rip := if b then relAddr next rel else next }
  | .jmp rel => .next { s with rip := relAddr next rel }
  | .call rel => pushTo E s (BitVec.ofNat 64 next) (relAddr next rel)
  | .ret =>
      let sp := s.regs .rsp
      if inStack E sp.toNat 8 then
        .next { setReg s .rsp (sp + 8) with rip := (rd64 s.mem sp.toNat).toNat }
      else .fault
  | .push r => pushTo E s (s.regs r) next
  | .cld => .next { s with df := false, rip := next }
  -- one byte at a time, as the processor describes it; `rip` stays until `rcx` is 0
  | .repMovsb =>
      if s.df then .fault
      else if s.regs .rcx = 0 then .next { s with rip := next }
      else
        match readByte E s (s.regs .rsi).toNat with
        | none => .fault
        | some b =>
            if inStack E (s.regs .rdi).toNat 1 then
              .next { s with
                regs := upd (upd (upd s.regs .rcx (s.regs .rcx - 1)) .rsi (s.regs .rsi + 1))
                  .rdi (s.regs .rdi + 1)
                mem := upd s.mem (s.regs .rdi).toNat b }
            else .fault
  | .syscall => syscall E s next
  | .ud2 => .fault

/-- Fetch, decode, execute. The whole instruction must be inside the program's code. -/
def step (E : Env) (s : State) : Result :=
  if inImage E s.rip then
    match decode (E.image.drop (s.rip - E.base)) with
    | none => .fault
    | some (i, k) => exec E s (s.rip + k) i
  else .fault

/-- Run at most `fuel` steps; `none` is out of fuel. -/
def run (E : Env) : Nat → State → Option Result
  | 0, _ => none
  | n + 1, s =>
      match step E s with
      | .next s' => run E n s'
      | r => some r

/-! ### Loading the file

Linux maps the one `PT_LOAD` segment, takes the stack's protection from `PT_GNU_STACK`, and starts
at `e_entry`. The model accepts a file only in this shape: a 64-bit little-endian static executable
for x86-64, whose one loadable segment is readable and executable, not writable, and holds the whole
file, and whose stack is not executable. -/

def field (n off : Nat) (bs : List Byte) : Nat :=
  ((bs.drop off).take n).foldr (fun b acc => b.toNat + 256 * acc) 0

/-- `p_type, p_flags, p_offset, p_vaddr, p_filesz, p_memsz, p_align` -/
structure Segment where
  type : Nat
  flags : Nat
  offset : Nat
  vaddr : Nat
  filesz : Nat
  memsz : Nat
  align : Nat
  deriving DecidableEq, Repr

def segment (bs : List Byte) (at_ : Nat) : Segment :=
  { type := field 4 at_ bs, flags := field 4 (at_ + 4) bs, offset := field 8 (at_ + 8) bs
    vaddr := field 8 (at_ + 16) bs, filesz := field 8 (at_ + 32) bs, memsz := field 8 (at_ + 40) bs
    align := field 8 (at_ + 48) bs }

/-- `(base, entry)`: where the file is mapped and where it starts. -/
def loadElf (bs : List Byte) : Option (Nat × Nat) :=
  let ident := [0x7F#8, 0x45#8, 0x4C#8, 0x46#8, 2#8, 1#8, 1#8]
  let t := segment bs 64
  let k := segment bs 120
  if bs.take 7 = ident ∧ field 2 16 bs = 2 ∧ field 2 18 bs = 62 ∧ field 4 20 bs = 1 ∧
      field 8 32 bs = 64 ∧ field 2 52 bs = 64 ∧ field 2 54 bs = 56 ∧ field 2 56 bs = 2 ∧
      t.type = 1 ∧ t.flags = 5 ∧ t.offset = 0 ∧ t.filesz = bs.length ∧ t.memsz = bs.length ∧
      t.align = 4096 ∧ t.vaddr % 4096 = 0 ∧ 0 < t.vaddr ∧ t.vaddr + bs.length < 2 ^ 47 ∧
      k.type = 0x6474E551 ∧ k.flags = 6 ∧
      t.vaddr ≤ field 8 24 bs ∧ field 8 24 bs < t.vaddr + bs.length then
    some (t.vaddr, field 8 24 bs)
  else none

/-- What the kernel gives the process when it starts `bs`: the file in memory, `room` bytes free
below the stack pointer, and nothing written yet. The other registers, the flags and the contents
of the stack may be anything. -/
structure Started (bs : List Byte) (room : Nat) (E : Env) (s : State) : Prop where
  load : loadElf bs = some (E.base, s.rip)
  image : E.image = bs
  low : E.lo + room ≤ (s.regs .rsp).toNat
  high : (s.regs .rsp).toNat ≤ E.hi
  small : E.hi < 2 ^ 64
  apart : E.base + bs.length ≤ E.lo ∨ E.hi ≤ E.base
  fresh : s.out = []

end CapstanVerification.Compiler.Direct
