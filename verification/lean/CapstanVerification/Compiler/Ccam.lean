import CapstanVerification.Core

/-!
CCAM v0.1, whole programs: functions, calls, every trap, and the step and depth limits.

Written from `docs/architecture/CCAM.md` sections 2 to 7, independently of the HOL model
`lib/hol/ccam.cap` (RFC section 22, decision D4). It is the source language of the compiler
theorem in `Correct.lean`.

The machine is dynamically checked, as section 6 asks: an invalid register, a type mismatch or an
invalid program counter is a trap, not a missing case. `Valid` is the structural validation of
section 3.1, stated separately.

Two differences of form from the document:
* a call names its callee by its index in the function table, not by its string name (the JSON
  decoder resolves names; `Valid` keeps the rule that names are unique);
* the byte output instruction of `CCAM-IO.md` is not part of v0.1 and is not here.
-/

namespace CapstanVerification.Compiler.Ccam

open CapstanVerification (Ty Val)

/-- The signed 64-bit range of section 2. -/
def InRange (x : Int) : Prop := -9223372036854775808 ≤ x ∧ x ≤ 9223372036854775807

instance (x : Int) : Decidable (InRange x) := by unfold InRange; infer_instance

/-- A value of the declared type. Booleans are not integers. -/
def ValOk : Val → Ty → Prop
  | .int x, .int => InRange x
  | .bool _, .bool => True
  | _, _ => False

instance : (v : Val) → (t : Ty) → Decidable (ValOk v t)
  | .int x, .int => inferInstanceAs (Decidable (InRange x))
  | .bool _, .bool => inferInstanceAs (Decidable True)
  | .int _, .bool => inferInstanceAs (Decidable False)
  | .bool _, .int => inferInstanceAs (Decidable False)

inductive ArithOp where
  | add | sub | mul | div | rem
  deriving DecidableEq, Repr

inductive CmpOp where
  | eq | lt
  deriving DecidableEq, Repr

/-- The instruction set of section 3. -/
inductive Instr where
  | constI (dst : Nat) (value : Int)
  | constB (dst : Nat) (value : Bool)
  | move (dst src : Nat)
  | arith (op : ArithOp) (dst lhs rhs : Nat)
  | cmp (op : CmpOp) (dst lhs rhs : Nat)
  | notB (dst src : Nat)
  | jump (target : Nat)
  | branch (cond ifTrue ifFalse : Nat)
  | call (dst : Option Nat) (callee : Nat) (args : List Nat)
  | ret (src : Nat)
  | retVoid
  | trap (reason : String)
  deriving Repr

structure Func where
  name : String
  regTypes : List Ty
  paramCount : Nat
  /-- `none` is `void`. -/
  retType : Option Ty
  code : List Instr
  deriving Repr

structure Program where
  funcs : List Func
  entry : Nat
  deriving Repr

/-- Execution configuration (section 5), not part of the program. -/
structure Limits where
  maxSteps : Nat
  maxDepth : Nat
  deriving Repr

/-- The dynamic trap codes of section 6, and the rejection of an invalid program counter that
invariant 1 of section 8 asks for. -/
inductive TrapCode where
  | integerOverflow
  | divisionByZero
  | uninitialisedRegister
  | invalidRegister
  | registerTypeMismatch
  | stepLimitExceeded
  | callDepthExceeded
  | explicitTrap (reason : String)
  | invalidProgramCounter
  deriving DecidableEq, Repr

inductive Outcome where
  | halt (value : Val)
  | haltVoid
  | trap (code : TrapCode) (function pc : Nat)
  deriving DecidableEq, Repr

abbrev RegFile := Nat → Option Val

structure Frame where
  fn : Nat
  pc : Nat
  regs : RegFile
  /-- The caller's destination register for this frame's result. -/
  dst : Option Nat

/-- The active frame, the frames below it (nearest caller first), and the step counter. -/
structure State where
  top : Frame
  rest : List Frame
  steps : Nat

inductive Next where
  | cont (state : State)
  | done (outcome : Outcome)

/-! ### Registers -/

def setReg (regs : RegFile) (d : Nat) (v : Val) : RegFile :=
  fun r => if r = d then some v else regs r

/-- Read a register: index, then initialised. -/
def readReg (f : Func) (regs : RegFile) (r : Nat) : Except TrapCode Val :=
  if r < f.regTypes.length then
    match regs r with
    | some v => .ok v
    | none => .error .uninitialisedRegister
  else .error .invalidRegister

def readInt (f : Func) (regs : RegFile) (r : Nat) : Except TrapCode Int :=
  match readReg f regs r with
  | .ok (.int x) => .ok x
  | .ok (.bool _) => .error .registerTypeMismatch
  | .error t => .error t

def readBool (f : Func) (regs : RegFile) (r : Nat) : Except TrapCode Bool :=
  match readReg f regs r with
  | .ok (.bool b) => .ok b
  | .ok (.int _) => .error .registerTypeMismatch
  | .error t => .error t

/-- Write a register: index, then type. -/
def writeReg (f : Func) (regs : RegFile) (d : Nat) (v : Val) : Except TrapCode RegFile :=
  match f.regTypes[d]? with
  | none => .error .invalidRegister
  | some t => if ValOk v t then .ok (setReg regs d v) else .error .registerTypeMismatch

/-! ### Arithmetic (section 4) -/

def checked (x : Int) : Except TrapCode Int :=
  if InRange x then .ok x else .error .integerOverflow

/-- `tdiv` and `tmod` truncate toward zero: `a = q*b + r`, `|r| < |b|`, and a nonzero remainder has
the sign of the dividend. The quotient of `MIN / -1` is `2^63`, which `checked` refuses, and the
remainder of `MIN % -1` is 0, so neither needs a special case here. -/
def evalArith : ArithOp → Int → Int → Except TrapCode Int
  | .add, a, b => checked (a + b)
  | .sub, a, b => checked (a - b)
  | .mul, a, b => checked (a * b)
  | .div, a, b => if b = 0 then .error .divisionByZero else checked (a.tdiv b)
  | .rem, a, b => if b = 0 then .error .divisionByZero else .ok (a.tmod b)

def evalCmp : CmpOp → Int → Int → Bool
  | .eq, a, b => decide (a = b)
  | .lt, a, b => decide (a < b)

/-! ### One transition (section 5) -/

/-- Read and check argument registers left to right. -/
def readArgs (f : Func) (regs : RegFile) : List Nat → List Ty → Except TrapCode (List Val)
  | [], [] => .ok []
  | a :: as, t :: ts =>
      match readReg f regs a with
      | .error e => .error e
      | .ok v =>
          if ValOk v t then
            match readArgs f regs as ts with
            | .error e => .error e
            | .ok vs => .ok (v :: vs)
          else .error .registerTypeMismatch
  | _, _ => .error .registerTypeMismatch

/-- Continue in the active frame at the next instruction with a register written. -/
def writeNext (f : Func) (s : State) (d : Nat) (v : Val) : Except TrapCode Next :=
  match writeReg f s.top.regs d v with
  | .error e => .error e
  | .ok regs => .ok (.cont { s with top := { s.top with pc := s.top.pc + 1, regs := regs } })

def goto (s : State) (target : Nat) : Next :=
  .cont { s with top := { s.top with pc := target } }

/-- Return `v` (or nothing) from the active frame. The caller frame and its destination are
checked before the stack changes; the pop and the write are one transition. -/
def doReturn (P : Program) (s : State) (v : Option Val) : Except TrapCode Next :=
  match s.rest with
  | [] =>
      match v with
      | some v => .ok (.done (.halt v))
      | none => .ok (.done .haltVoid)
  | caller :: rest =>
      match s.top.dst, v with
      | none, none => .ok (.cont { s with top := caller, rest := rest })
      | some d, some v =>
          match P.funcs[caller.fn]? with
          | none => .error .invalidProgramCounter
          | some g =>
              match writeReg g caller.regs d v with
              | .error e => .error e
              | .ok regs => .ok (.cont { s with top := { caller with regs := regs }, rest := rest })
      | _, _ => .error .registerTypeMismatch

def exec (P : Program) (lim : Limits) (f : Func) (s : State) : Instr → Except TrapCode Next
  | .constI d x => writeNext f s d (.int x)
  | .constB d b => writeNext f s d (.bool b)
  | .move d r =>
      match readReg f s.top.regs r with
      | .error e => .error e
      | .ok v => writeNext f s d v
  | .arith op d l r =>
      match readInt f s.top.regs l with
      | .error e => .error e
      | .ok a =>
          match readInt f s.top.regs r with
          | .error e => .error e
          | .ok b =>
              match evalArith op a b with
              | .error e => .error e
              | .ok x => writeNext f s d (.int x)
  | .cmp op d l r =>
      match readInt f s.top.regs l with
      | .error e => .error e
      | .ok a =>
          match readInt f s.top.regs r with
          | .error e => .error e
          | .ok b => writeNext f s d (.bool (evalCmp op a b))
  | .notB d r =>
      match readBool f s.top.regs r with
      | .error e => .error e
      | .ok b => writeNext f s d (.bool (!b))
  | .jump t => .ok (goto s t)
  | .branch c t e =>
      match readBool f s.top.regs c with
      | .error e => .error e
      | .ok b => .ok (goto s (if b then t else e))
  | .call dst callee args =>
      match P.funcs[callee]? with
      | none => .error .invalidProgramCounter
      | some g =>
          match readArgs f s.top.regs args (g.regTypes.take g.paramCount) with
          | .error e => .error e
          | .ok vs =>
              if s.rest.length + 1 < lim.maxDepth then
                .ok (.cont { s with
                  top := { fn := callee, pc := 0, regs := fun r => vs[r]?, dst := dst }
                  rest := { s.top with pc := s.top.pc + 1 } :: s.rest })
              else .error .callDepthExceeded
  | .ret r =>
      match readReg f s.top.regs r with
      | .error e => .error e
      | .ok v => doReturn P s (some v)
  | .retVoid => doReturn P s none
  | .trap reason => .error (.explicitTrap reason)

/-- One transition. The step limit is checked before the instruction runs; an instruction that
traps has still been counted. -/
def step (P : Program) (lim : Limits) (s : State) : Next :=
  if s.steps < lim.maxSteps then
    match P.funcs[s.top.fn]? with
    | none => .done (.trap .invalidProgramCounter s.top.fn s.top.pc)
    | some f =>
        match f.code[s.top.pc]? with
        | none => .done (.trap .invalidProgramCounter s.top.fn s.top.pc)
        | some i =>
            match exec P lim f { s with steps := s.steps + 1 } i with
            | .ok n => n
            | .error t => .done (.trap t s.top.fn s.top.pc)
  else .done (.trap .stepLimitExceeded s.top.fn s.top.pc)

/-- Run at most `fuel` transitions. -/
def run (P : Program) (lim : Limits) : Nat → State → Option Outcome
  | 0, _ => none
  | fuel + 1, s =>
      match step P lim s with
      | .done o => some o
      | .cont s' => run P lim fuel s'

/-- The entry frame: every register uninitialised, no caller. -/
def init (P : Program) : State :=
  { top := { fn := P.entry, pc := 0, regs := fun _ => none, dst := none }, rest := [], steps := 0 }

/-- `P` run under `lim` ends with outcome `o`. -/
def Runs (P : Program) (lim : Limits) (o : Outcome) : Prop := ∃ n, run P lim n (init P) = some o

/-! ### Every run ends, with one outcome -/

theorem exec_steps {P lim f s i s'} (h : exec P lim f s i = .ok (.cont s')) :
    s'.steps = s.steps := by
  cases i <;> simp only [exec, writeNext, goto, doReturn] at h <;>
    (repeat' split at h) <;> simp_all <;> (try (subst h; rfl)) <;> (try (rw [← h]))

theorem step_steps {P lim s s'} (h : step P lim s = .cont s') :
    s'.steps = s.steps + 1 ∧ s.steps < lim.maxSteps := by
  unfold step at h
  split at h
  · rename_i hlt
    split at h
    · simp at h
    · split at h
      · simp at h
      · split at h
        · rename_i he
          subst h
          exact ⟨exec_steps he, hlt⟩
        · simp at h
  · simp at h

theorem run_ends (P : Program) (lim : Limits) :
    ∀ (n : Nat) (s : State), lim.maxSteps - s.steps < n → ∃ o, run P lim n s = some o := by
  intro n
  induction n with
  | zero => intro s h; omega
  | succ n ih =>
      intro s h
      unfold run
      cases hs : step P lim s with
      | done o => exact ⟨o, rfl⟩
      | cont s' =>
          have := step_steps hs
          exact ih s' (by omega)

/-- The step limit bounds every run, so every program has an outcome. -/
theorem runs_total (P : Program) (lim : Limits) : ∃ o, Runs P lim o := by
  obtain ⟨o, h⟩ := run_ends P lim (lim.maxSteps + 1) (init P) (by simp [init])
  exact ⟨o, _, h⟩

theorem run_mono {P lim o} : ∀ {n s}, run P lim n s = some o → ∀ k, run P lim (n + k) s = some o := by
  intro n
  induction n with
  | zero => intro s h; simp [run] at h
  | succ n ih =>
      intro s h k
      rw [Nat.succ_add]
      unfold run at h ⊢
      cases hs : step P lim s with
      | done o' => simpa [hs] using h
      | cont s' => simp only [hs] at h ⊢; exact ih h k

/-- Section 7: a program under fixed limits has exactly one outcome. -/
theorem runs_deterministic {P lim o o'} (h : Runs P lim o) (h' : Runs P lim o') : o = o' := by
  obtain ⟨n, h⟩ := h
  obtain ⟨m, h'⟩ := h'
  have a := run_mono h m
  have b := run_mono h' n
  rw [Nat.add_comm] at b
  rw [a] at b
  exact Option.some.inj b

/-! ### Structural validation (section 3.1) -/

/-- The explicit-trap grammar `[a-z][a-z0-9_]{0,63}`. -/
def reasonOk (reason : String) : Bool :=
  match reason.toList with
  | [] => false
  | c :: cs =>
      ('a' ≤ c ∧ c ≤ 'z') && decide (cs.length ≤ 63) &&
        cs.all fun c => ('a' ≤ c ∧ c ≤ 'z') || ('0' ≤ c ∧ c ≤ '9') || c == '_'

/-- A call's destination against the callee's return type: absent exactly for `void`. -/
def DstOk (f : Func) (dst : Option Nat) (ret : Option Ty) : Prop :=
  match dst, ret with
  | none, none => True
  | some d, some t => f.regTypes[d]? = some t
  | _, _ => False

/-- The closed static constraints of one instruction of `f`. -/
def InstrOk (P : Program) (f : Func) : Instr → Prop
  | .constI d x => f.regTypes[d]? = some .int ∧ InRange x
  | .constB d _ => f.regTypes[d]? = some .bool
  | .move d r => ∃ t, f.regTypes[d]? = some t ∧ f.regTypes[r]? = some t
  | .arith _ d l r =>
      f.regTypes[d]? = some .int ∧ f.regTypes[l]? = some .int ∧ f.regTypes[r]? = some .int
  | .cmp _ d l r =>
      f.regTypes[d]? = some .bool ∧ f.regTypes[l]? = some .int ∧ f.regTypes[r]? = some .int
  | .notB d r => f.regTypes[d]? = some .bool ∧ f.regTypes[r]? = some .bool
  | .jump t => t < f.code.length
  | .branch c t e => f.regTypes[c]? = some .bool ∧ t < f.code.length ∧ e < f.code.length
  | .call dst callee args =>
      ∃ g, P.funcs[callee]? = some g ∧ DstOk f dst g.retType ∧
        args.map (fun a => f.regTypes[a]?) = (g.regTypes.take g.paramCount).map some
  | .ret r => ∃ t, f.retType = some t ∧ f.regTypes[r]? = some t
  | .retVoid => f.retType = none
  | .trap reason => reasonOk reason = true

/-- Where control can go inside the function after an instruction at `pc`. -/
def succs (pc : Nat) : Instr → List Nat
  | .jump t => [t]
  | .branch _ t e => [t, e]
  | .ret _ | .retVoid | .trap _ => []
  | _ => [pc + 1]

/-- Control-flow reachability from instruction 0. -/
inductive Reach (f : Func) : Nat → Prop where
  | entry : Reach f 0
  | next {pc : Nat} {i : Instr} {pc' : Nat} : Reach f pc → f.code[pc]? = some i → pc' ∈ succs pc i → Reach f pc'

structure FuncOk (P : Program) (f : Func) : Prop where
  params : f.paramCount ≤ f.regTypes.length
  instrs : ∀ (pc : Nat) (i : Instr), f.code[pc]? = some i → InstrOk P f i
  /-- No reachable path falls off the function; in particular it is not empty. -/
  flow : ∀ pc, Reach f pc → pc < f.code.length

structure Valid (P : Program) : Prop where
  names : (P.funcs.map Func.name).Nodup ∧ ∀ f ∈ P.funcs, f.name ≠ ""
  funcs : ∀ f ∈ P.funcs, FuncOk P f
  entry : ∃ f, P.funcs[P.entry]? = some f ∧ f.paramCount = 0 ∧ f.retType ≠ some .bool

end CapstanVerification.Compiler.Ccam
