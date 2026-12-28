/-!
The part of x86-64 that the CCAM backend's code uses.

Registers and words are 64 bits. The rules follow the instruction descriptions of the Intel SDM,
volume 2. Where the model is less detailed than the processor it stops with `fault`, never with a
guess, so a theorem that code reaches a `stop` also says that none of these happened:

* a stack access that is not 8-byte aligned or not wholly inside the mapped stack `[lo, hi)`;
* a condition read from a flag that the last instruction left undefined;
* `idiv` by zero or with a quotient that does not fit (the processor's `#DE`);
* a jump, call or return to a place with no instruction.

Memory is read and written only in aligned 64-bit words, so two different addresses never overlap.
The program's four counters live in `.data`/`.bss`, outside the stack mapping, and are a separate
store (`glob`) for that reason: no stack access can reach them, because it would fault first.

Code is a list of instructions and a code address is an index into it. The bytes of each
instruction, and the assembler that produces them, are outside this model.
-/

namespace CapstanVerification.Compiler.X64

abbrev Word := BitVec 64

inductive Reg where
  | rax | rcx | rdx | rdi | rsi | r8 | r9 | rsp | rbp
  deriving DecidableEq, Repr

/-- The program's counters and limits, one 64-bit word each. -/
inductive Glob where
  | steps | maxSteps | depth | maxDepth
  deriving DecidableEq, Repr

inductive Operand where
  | reg (r : Reg)
  | imm (w : Word)
  /-- `-d(%rbp)` -/
  | slot (d : Nat)
  | glob (g : Glob)
  deriving DecidableEq, Repr

inductive Alu where
  | add | sub | imul | xor | cmp | test
  deriving DecidableEq, Repr

inductive Cond where
  /-- overflow, equal, not equal, signed less, signed less or equal, unsigned at or above -/
  | o | e | ne | l | le | ae
  deriving DecidableEq, Repr

/-- The places the program can stop. Each stands for the exit stub of that name; `halt` is the
return of the entry function to `_start`, with its result in `rax`. -/
inductive Stop where
  | halt | overflow | divZero | explicit | uninitialised | stepLimit | callDepth
  deriving DecidableEq, Repr

inductive Instr where
  | mov (dst src : Operand)
  /-- `dst := dst op src`; `cmp` and `test` only set flags. -/
  | alu (op : Alu) (dst src : Operand)
  /-- `setcc %al`: the other 56 bits of `rax` stay. -/
  | setcc (c : Cond)
  /-- `movzbq %al, %rax` -/
  | movzx
  | cqo
  | idiv (src : Reg)
  | jcc (c : Cond) (target : Nat)
  | jmp (target : Nat)
  | call (target : Nat)
  | push (r : Reg)
  | leave
  | ret
  | stop (k : Stop)
  deriving DecidableEq, Repr

/-- `none` is a flag the last instruction left undefined. -/
structure Flags where
  o : Option Bool
  s : Option Bool
  z : Option Bool
  c : Option Bool

structure State where
  regs : Reg → Word
  mem : Nat → Word
  glob : Glob → Word
  flags : Flags
  pc : Nat

/-- The code and the mapped stack. -/
structure Env where
  code : List Instr
  lo : Nat
  hi : Nat

inductive Result where
  | next (s : State)
  | stop (k : Stop) (rax : Word)
  | fault

/-! ### Flags -/

def undef : Flags := ⟨none, none, none, none⟩

/-- OF is set when the signed result does not fit; `exact` is the true integer result. -/
def overflow (exact : Int) (r : Word) : Bool := decide (r.toInt ≠ exact)

def flagsAdd (a b : Word) : Flags :=
  ⟨some (overflow (a.toInt + b.toInt) (a + b)), some (decide ((a + b).toInt < 0)),
   some (decide (a + b = 0)), some (decide (2 ^ 64 ≤ a.toNat + b.toNat))⟩

def flagsSub (a b : Word) : Flags :=
  ⟨some (overflow (a.toInt - b.toInt) (a - b)), some (decide ((a - b).toInt < 0)),
   some (decide (a - b = 0)), some (decide (a.toNat < b.toNat))⟩

/-- `imul` leaves SF and ZF undefined and sets CF as OF. -/
def flagsMul (a b : Word) : Flags :=
  let v := overflow (a.toInt * b.toInt) (a * b)
  ⟨some v, none, none, some v⟩

/-- `xor` and `test` clear OF and CF. -/
def flagsLogic (r : Word) : Flags :=
  ⟨some false, some (decide (r.toInt < 0)), some (decide (r = 0)), some false⟩

def evalCond (f : Flags) : Cond → Option Bool
  | .o => f.o
  | .e => f.z
  | .ne => f.z.map not
  | .l => match f.s, f.o with
      | some s, some o => some (s != o)
      | _, _ => none
  | .le => match f.z, f.s, f.o with
      | some z, some s, some o => some (z || s != o)
      | _, _, _ => none
  | .ae => f.c.map not

/-- The result (`none` when only flags are set) and the flags. -/
def evalAlu : Alu → Word → Word → Option Word × Flags
  | .add, a, b => (some (a + b), flagsAdd a b)
  | .sub, a, b => (some (a - b), flagsSub a b)
  | .imul, a, b => (some (a * b), flagsMul a b)
  | .xor, a, b => (some (a ^^^ b), flagsLogic (a ^^^ b))
  | .cmp, a, b => (none, flagsSub a b)
  | .test, a, b => (none, flagsLogic (a &&& b))

/-! ### State access -/

def upd {α β : Type} [DecidableEq α] (f : α → β) (a : α) (b : β) : α → β :=
  fun x => if x = a then b else f x

def okAddr (E : Env) (a : Nat) : Bool := decide (E.lo ≤ a ∧ a + 8 ≤ E.hi ∧ a % 8 = 0)

def slotAddr (s : State) (d : Nat) : Nat := (s.regs .rbp - BitVec.ofNat 64 d).toNat

def load (E : Env) (s : State) : Operand → Option Word
  | .reg r => some (s.regs r)
  | .imm w => some w
  | .slot d => if okAddr E (slotAddr s d) then some (s.mem (slotAddr s d)) else none
  | .glob g => some (s.glob g)

def store (E : Env) (s : State) (w : Word) : Operand → Option State
  | .reg r => some { s with regs := upd s.regs r w }
  | .imm _ => none
  | .slot d =>
      if okAddr E (slotAddr s d) then some { s with mem := upd s.mem (slotAddr s d) w } else none
  | .glob g => some { s with glob := upd s.glob g w }

def goto (s : State) (pc : Nat) : State := { s with pc := pc }

def next (s : State) : State := { s with pc := s.pc + 1 }

def setAl (rax : Word) (b : Bool) : Word :=
  (BitVec.extractLsb' 8 56 rax ++ (if b then 1#8 else 0#8) : BitVec (56 + 8))

def ofOption : Option State → Result
  | some s => .next s
  | none => .fault

/-- Push `w` and continue at `pc`. -/
def pushTo (E : Env) (s : State) (w : Word) (pc : Nat) : Result :=
  let sp := s.regs .rsp - 8
  if okAddr E sp.toNat then
    .next { s with regs := upd s.regs .rsp sp, mem := upd s.mem sp.toNat w, pc := pc }
  else .fault

def exec (E : Env) (s : State) : Instr → Result
  | .mov dst src =>
      match load E s src with
      | none => .fault
      | some w => ofOption ((store E s w dst).map next)
  | .alu op dst src =>
      match load E s dst, load E s src with
      | some a, some b =>
          match evalAlu op a b with
          | (none, f) => .next (next { s with flags := f })
          | (some r, f) => ofOption ((store E { s with flags := f } r dst).map next)
      | _, _ => .fault
  | .setcc c =>
      match evalCond s.flags c with
      | none => .fault
      | some b => .next (next { s with regs := upd s.regs .rax (setAl (s.regs .rax) b) })
  | .movzx =>
      .next (next { s with
        regs := upd s.regs .rax ((BitVec.extractLsb' 0 8 (s.regs .rax)).setWidth 64) })
  | .cqo =>
      .next (next { s with
        regs := upd s.regs .rdx (if (s.regs .rax).toInt < 0 then BitVec.allOnes 64 else 0) })
  | .idiv r =>
      let n : Int := (s.regs .rdx).toInt * 2 ^ 64 + (s.regs .rax).toNat
      let d : Int := (s.regs r).toInt
      if d ≠ 0 ∧ -(2 ^ 63) ≤ n.tdiv d ∧ n.tdiv d < 2 ^ 63 then
        .next (next { s with
          regs := upd (upd s.regs .rax (BitVec.ofInt 64 (n.tdiv d))) .rdx (BitVec.ofInt 64 (n.tmod d))
          flags := undef })
      else .fault
  | .jcc c t =>
      match evalCond s.flags c with
      | none => .fault
      | some true => .next (goto s t)
      | some false => .next (next s)
  | .jmp t => .next (goto s t)
  | .call t => pushTo E s (BitVec.ofNat 64 (s.pc + 1)) t
  | .push r => pushTo E s (s.regs r) (s.pc + 1)
  | .leave =>
      let bp := s.regs .rbp
      if okAddr E bp.toNat then
        .next (next { s with regs := upd (upd s.regs .rsp (bp + 8)) .rbp (s.mem bp.toNat) })
      else .fault
  | .ret =>
      let sp := s.regs .rsp
      if okAddr E sp.toNat then
        .next { s with regs := upd s.regs .rsp (sp + 8), pc := (s.mem sp.toNat).toNat }
      else .fault
  | .stop k => .stop k (s.regs .rax)

def step (E : Env) (s : State) : Result :=
  match E.code[s.pc]? with
  | none => .fault
  | some i => exec E s i

/-- Run at most `fuel` instructions; `none` is out of fuel. -/
def run (E : Env) : Nat → State → Option Result
  | 0, _ => none
  | n + 1, s =>
      match step E s with
      | .next s' => run E n s'
      | r => some r

/-- `s` reaches `s'` in some number of instructions. -/
inductive Steps (E : Env) : State → State → Prop where
  | refl (s) : Steps E s s
  | head {s m t} : step E s = .next m → Steps E m t → Steps E s t

theorem Steps.trans {E s m t} (h : Steps E s m) (h' : Steps E m t) : Steps E s t := by
  induction h with
  | refl => exact h'
  | head hs _ ih => exact .head hs (ih h')

theorem Steps.run {E s t n r} (h : Steps E s t) (hr : run E n t = some r) :
    ∃ m, X64.run E m s = some r := by
  induction h with
  | refl => exact ⟨n, hr⟩
  | head hs _ ih =>
      obtain ⟨m, hm⟩ := ih hr
      exact ⟨m + 1, by simp [X64.run, hs, hm]⟩

theorem run_mono {E r} : ∀ {n s}, run E n s = some r → ∀ k, run E (n + k) s = some r := by
  intro n
  induction n with
  | zero => intro s h; simp [run] at h
  | succ n ih =>
      intro s h k
      rw [Nat.succ_add]
      unfold run at h ⊢
      cases hs : step E s with
      | next s' => simp only [hs] at h ⊢; exact ih h k
      | stop k' w => simpa [hs] using h
      | fault => simpa [hs] using h

end CapstanVerification.Compiler.X64
