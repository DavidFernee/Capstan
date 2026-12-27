import CapstanVerification.Compiler.Exec
import CapstanVerification.Compiler.Direct.Emit

/-!
What the direct backend asks of a program, and what its program file must do.
-/

namespace CapstanVerification.Compiler.Direct

open X64 (Word)
open Ccam (Program Func Limits Outcome TrapCode)

/-! ### Outcomes with their steps -/

/-- `Ccam.run`, also giving the number of steps charged. -/
def runSteps (P : Program) (lim : Limits) : Nat → Ccam.State → Option (Outcome × Nat)
  | 0, _ => none
  | n + 1, s =>
      match Ccam.step P lim s with
      | .done o => some (o, if s.steps < lim.maxSteps then s.steps + 1 else s.steps)
      | .cont s' => runSteps P lim n s'

theorem runSteps_run (P : Program) (lim : Limits) :
    ∀ n s, (runSteps P lim n s).map Prod.fst = Ccam.run P lim n s := by
  intro n
  induction n with
  | zero => intro s; rfl
  | succ n ih =>
      intro s
      unfold runSteps Ccam.run
      cases Ccam.step P lim s with
      | done o => rfl
      | cont s' => exact ih s'

/-- `P` under `lim` ends with `o` after `n` steps. -/
def Ends (P : Program) (lim : Limits) (o : Outcome) (n : Nat) : Prop :=
  ∃ fuel, runSteps P lim fuel (Ccam.init P) = some (o, n)

/-! ### What the process shows -/

/-- The trap number in a record, and the exit status without one. -/
def trapCode : TrapCode → Option (Nat × Nat)
  | .integerOverflow => some (1, 70)
  | .divisionByZero => some (2, 71)
  | .stepLimitExceeded => some (6, 73)
  | .callDepthExceeded => some (7, 74)
  | .explicitTrap _ => some (8, 72)
  | _ => none

def detail : TrapCode → String
  | .explicitTrap reason => reason
  | _ => ""

def nameOf (P : Program) (k : Nat) : String := ((P.funcs[k]?).map Func.name).getD ""

/-- What is written to descriptor 3 for an outcome, and the status when all of it was written. -/
def shown (P : Program) (o : Options) (out : Outcome) (steps : Nat) : Option (List Byte × Byte) :=
  let n := BitVec.ofNat 64 steps
  match out, o.record with
  | .halt v, true => some (record 0 0 (enc v) n 4294967295 4294967295 "" "", 0)
  | .haltVoid, true => some (record 1 0 0 n 4294967295 4294967295 "" "", 0)
  | .trap t fn pc, true =>
      (trapCode t).map fun c => (record 2 c.1 0 n fn pc (nameOf P fn) (detail t), 0)
  | .halt v, false => some (le64 (enc v), 0)
  | .haltVoid, false => none
  | .trap t _ _, false => (trapCode t).map fun c => ([], BitVec.ofNat 8 c.2)

/-- The status that says the result could not be written. -/
def failure (o : Options) : Byte := if o.record then 76 else 77

/-- The process ended as `out` after `steps` says, or the kernel did not take the whole result and
the status says so. -/
def Shows (P : Program) (o : Options) (answer : Nat → Word) (out : Outcome) (steps : Nat)
    (status : Byte) (written : List Byte) : Prop :=
  ∃ bs st, shown P o out steps = some (bs, st) ∧
    ((bs = [] ∨ answer bs.length = BitVec.ofNat 64 bs.length) ∧ written = bs ∧ status = st ∨
     (bs ≠ [] ∧ answer bs.length ≠ BitVec.ofNat 64 bs.length) ∧ status = failure o)

/-! ### Programs the backend takes -/

/-- The registers an instruction reads. -/
def reads : CInstr → List Nat
  | .move _ r | .notB _ r | .ret r => [r]
  | .arith _ _ l r | .cmp _ _ l r => [l, r]
  | .branch c _ _ => [c]
  | .call _ _ args => args
  | _ => []

/-- The register it writes. -/
def writes : CInstr → Option Nat
  | .constI d _ | .constB d _ | .move d _ | .arith _ d _ _ | .cmp _ d _ _ | .notB d _ => some d
  | .call dst _ _ => dst
  | _ => none

/-- Register `r` may be unwritten when control is at `pc`. -/
inductive Unset (f : Func) (r : Nat) : Nat → Prop where
  | entry : Unset f r 0
  | next {pc i pc'} : Unset f r pc → f.code[pc]? = some i → writes i ≠ some r →
      pc' ∈ Ccam.succs pc i → Unset f r pc'

/-- `ccam_direct_profile`: no path reads a register before something wrote it. -/
def Initialised (f : Func) : Prop :=
  ∀ r, f.paramCount ≤ r → r < f.regTypes.length → ∀ pc i, Unset f r pc → f.code[pc]? = some i →
    r ∉ reads i

/-- What the backend asks beyond `Valid`. -/
structure Taken (P : Program) (o : Options) : Prop where
  init : ∀ f ∈ P.funcs, Initialised f
  /-- A `void` entry has no value to write, so it needs the record. -/
  ret : ∀ f, P.funcs[P.entry]? = some f → f.retType = none → o.record = true
  noEntryCall : ∀ f ∈ P.funcs, ∀ i ∈ f.code, ∀ dst args, i ≠ .call dst P.entry args
  regs : ∀ f ∈ P.funcs, f.regTypes.length ≤ if calls P then 15 else 256
  /-- `CCAM_MAX_STEPS` is below 2^31. -/
  budget : o.budget < 2 ^ 31
  code : (code P o).length ≤ 1048576
  names : ∀ f ∈ P.funcs, f.name.length ≤ 1024

end CapstanVerification.Compiler.Direct
