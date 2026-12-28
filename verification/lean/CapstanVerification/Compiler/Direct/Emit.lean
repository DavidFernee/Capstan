import CapstanVerification.Compiler.Ccam
import CapstanVerification.Compiler.Direct.Machine

/-!
The direct backend, as a Lean function from a CCAM program to the bytes of a Linux program file.

It follows `verification/ccam_direct_elf.cap` byte for byte; each definition names the function it
mirrors. Every register has one 8-byte slot in a frame of the same size for every function. `r9d`
holds the steps that are left, `r8d` the number of live frames, and in record mode `r10d` the
current instruction. There are no initialised flags: the backend refuses a program that could read
a register it has not written.

A piece of code is a list of `Item`s: bytes, and four-byte fields that hold the distance to a
label. `place` puts them at a position and fills the fields in.
-/

namespace CapstanVerification.Compiler.Direct

open X64 (Word)
open Ccam (Program Func ArithOp CmpOp)

abbrev CInstr := Ccam.Instr

/-- The places a jump or call can go: instruction `pc` of function `k`, or one of the four trap
exits after that function. -/
inductive Lab where
  | instr (k pc : Nat)
  | trap (k : Nat) (which : Fin 4)
  deriving DecidableEq, Repr

inductive Item where
  | raw (bs : List Byte)
  | rel (l : Lab)
  deriving Repr

def Item.size : Item → Nat
  | .raw bs => bs.length
  | .rel _ => 4

def size (l : List Item) : Nat := (l.map Item.size).sum

def bytes (l : List Nat) : List Byte := l.map (BitVec.ofNat 8)

def le16 (n : Nat) : List Byte := bytes [n, n / 256]

/-- `native_elf_field(_, n, 4)` -/
def le32 (w : BitVec 32) : List Byte :=
  [w.extractLsb' 0 8, w.extractLsb' 8 8, w.extractLsb' 16 8, w.extractLsb' 24 8]

def le64 (w : Word) : List Byte :=
  [w.extractLsb' 0 8, w.extractLsb' 8 8, w.extractLsb' 16 8, w.extractLsb' 24 8,
   w.extractLsb' 32 8, w.extractLsb' 40 8, w.extractLsb' 48 8, w.extractLsb' 56 8]

def n32 (n : Nat) : List Byte := le32 (BitVec.ofNat 32 n)

/-- `native_rel32_encode(next, target)` -/
def rel32 (next target : Nat) : List Byte := le32 (BitVec.ofInt 32 (target - next))

/-- The bytes of `items` at position `pos`, with labels at `sym`. -/
def place (sym : Lab → Nat) : Nat → List Item → List Byte
  | _, [] => []
  | pos, .raw bs :: r => bs ++ place sym (pos + bs.length) r
  | pos, .rel l :: r => rel32 (pos + 4) (sym l) ++ place sym (pos + 4) r

/-! ### Pieces -/

/-- `ccam_direct_movabs(_, 0, w)` and `(_, 2, w)`: `movabs $w, %rax` and `%rdx`. -/
def movabs (reg : Nat) (w : Word) : List Byte := bytes [72, 184 + reg] ++ le64 w

/-- `ccam_direct_slot`: move between register `reg` and slot `n` of the frame. -/
def slot (load : Bool) (reg n : Nat) : List Byte :=
  bytes [72, if load then 139 else 137, 132 + reg * 8, 36] ++ n32 (n * 8)

/-- `ccam_direct_fixup`: a conditional jump. -/
def jcc (cond : Nat) (l : Lab) : List Item := [.raw (bytes [15, cond]), .rel l]

def jmp (l : Lab) : List Item := [.raw (bytes [233]), .rel l]

def call (l : Lab) : List Item := [.raw (bytes [232]), .rel l]

/-- `ccam_direct_exit_syscall` -/
def exitCall : List Byte := bytes [184] ++ n32 60 ++ bytes [15, 5] ++ bytes [15, 11]

/-- `ccam_direct_exit` -/
def exit (status : Nat) : List Byte := bytes [191] ++ n32 status ++ exitCall

/-- `ccam_direct_write_result`: write `length` bytes from `rsp`, then end with 0, or with
`failure` if they were not all written. -/
def writeResult (length failure : Nat) : List Byte :=
  bytes [72, 137, 230] ++ bytes [186] ++ n32 length ++ bytes [191] ++ n32 3 ++ bytes [184] ++ n32 1 ++
    bytes [15, 5] ++
    (if length ≤ 127 then bytes [72, 131, 248, length] else bytes [72, 61] ++ n32 length) ++
    bytes [191] ++ n32 failure ++ bytes [186] ++ n32 0 ++ bytes [15, 68, 250] ++ exitCall

def strBytes (s : String) : List Byte := s.toList.map fun c => BitVec.ofNat 8 c.toNat

/-- The result record, `CCAMRES` version 1. -/
def record (kind trap : Nat) (value steps : Word) (fn pc : Nat) (name detail : String) : List Byte :=
  bytes [67, 67, 65, 77, 82, 69, 83, 0] ++ le16 1 ++ le16 kind ++ n32 trap ++ le64 value ++
    le64 steps ++ n32 fn ++ n32 pc ++ n32 name.length ++ n32 detail.length ++
    strBytes name ++ strBytes detail

/-- How an ending is recorded: a returned number, a return without a value, or a trap. -/
inductive Kind where
  | value | void
  | trap (code fn : Nat) (name detail : String)

/-- The record as it is in the program, before the value, the steps and the place are filled in. -/
def template : Kind → List Byte
  | .value => record 0 0 0 0 4294967295 4294967295 "" ""
  | .void => record 1 0 0 0 4294967295 4294967295 "" ""
  | .trap code fn name detail => record 2 code 0 0 fn 0 name detail

/-- Put the value or the instruction's position into the copy. -/
def fill : Kind → List Byte
  | .value => bytes [72, 137, 68, 36, 16]
  | .void => []
  | .trap .. => bytes [68, 137, 84, 36, 36]

/-- `ccam_direct_record` -/
def writeRecord (budget : Nat) (k : Kind) : List Byte :=
  let t := template k
  bytes [72, 141, 53] ++ n32 5 ++ bytes [233] ++ n32 t.length ++ t ++
    bytes [72, 129, 236] ++ n32 t.length ++ bytes [72, 137, 231] ++ bytes [185] ++ n32 t.length ++
    bytes [252] ++ bytes [243, 164] ++ fill k ++ bytes [186] ++ n32 budget ++ bytes [68, 41, 202] ++
    bytes [72, 137, 84, 36, 24] ++ writeResult t.length 76

/-- `ccam_direct_stack_adjust` -/
def adjust (reserve : Bool) (n : Nat) : List Byte :=
  bytes [72, 129, if reserve then 236 else 196] ++ n32 n

/-! ### The program -/

/-- What the caller of the backend chooses. -/
structure Options where
  /-- Write a result record, rather than the bare value or a status. -/
  record : Bool
  budget : Nat

/-- Whether there can be a call. The backend refuses a call of the entry function, so a program
with one function has none. -/
def calls (P : Program) : Bool := decide (1 < P.funcs.length)

/-- `frame_slots`: the largest number of registers. -/
def slots (P : Program) : Nat := P.funcs.foldl (fun n f => max n f.regTypes.length) 0

/-- `slot_offset`: with calls, a frame starts with its return address. -/
def off (P : Program) : Nat := if calls P then 1 else 0

def codeOverflow : Fin 4 := 0
def codeDivZero : Fin 4 := 1
def codeFuel : Fin 4 := 2
def codeDepth : Fin 4 := 3

/-- `ccam_direct_division` -/
def division (k : Nat) (rem : Bool) : List Item :=
  .raw (bytes [72, 133, 201]) :: jcc 132 (.trap k codeDivZero) ++
    [.raw (bytes [72, 131, 249, 255])] ++
    (if rem then [.raw (bytes [117, 4] ++ bytes [49, 192] ++ bytes [235, 8])]
     else .raw (bytes [117, 19] ++ movabs 2 (BitVec.ofInt 64 (-9223372036854775808)) ++
        bytes [72, 57, 208]) :: jcc 132 (.trap k codeOverflow)) ++
    [.raw (bytes [72, 153] ++ bytes [72, 247, 249] ++ if rem then bytes [72, 137, 208] else [])]

/-- `ccam_direct_binary` for arithmetic. -/
def arith (k : Nat) : ArithOp → List Item
  | .add => .raw (bytes [72, 1, 200]) :: jcc 128 (.trap k codeOverflow)
  | .sub => .raw (bytes [72, 41, 200]) :: jcc 128 (.trap k codeOverflow)
  | .mul => .raw (bytes [72, 15, 175, 193]) :: jcc 128 (.trap k codeOverflow)
  | .div => division k false
  | .rem => division k true

/-- `ccam_direct_binary` for comparisons. -/
def compare (op : CmpOp) : List Byte :=
  bytes [72, 57, 200] ++ bytes [15, match op with | .eq => 148 | .lt => 156, 192] ++ bytes [15, 182, 192]

/-- Copy the arguments into the new frame, below its return address. -/
def passArgs (P : Program) : Nat → List Nat → List Byte
  | _, [] => []
  | i, a :: as => slot true 0 (slots P + off P + a) ++ slot false 0 i ++ passArgs P (i + 1) as

/-- How a trap ends the process. -/
def trapEnd (o : Options) (code fn status : Nat) (name detail : String) : List Byte :=
  if o.record then writeRecord o.budget (.trap code fn name detail) else exit status

/-- The code after the step charge of instruction `i` of function `k`, which is `f`. -/
def body (P : Program) (o : Options) (k : Nat) (f : Func) : CInstr → List Item
  | .constI d x => [.raw (movabs 0 (BitVec.ofInt 64 x) ++ slot false 0 (off P + d))]
  | .constB d b => [.raw (movabs 0 (if b then 1 else 0) ++ slot false 0 (off P + d))]
  | .move d r => [.raw (slot true 0 (off P + r) ++ slot false 0 (off P + d))]
  | .arith op d l r =>
      .raw (slot true 0 (off P + l) ++ slot true 1 (off P + r)) :: arith k op ++
        [.raw (slot false 0 (off P + d))]
  | .cmp op d l r =>
      [.raw (slot true 0 (off P + l) ++ slot true 1 (off P + r) ++ compare op ++
        slot false 0 (off P + d))]
  | .notB d r =>
      [.raw (slot true 0 (off P + r) ++ bytes [131, 240, 1] ++ slot false 0 (off P + d))]
  | .jump t => jmp (.instr k t)
  | .branch c t e =>
      .raw (slot true 0 (off P + c) ++ bytes [72, 133, 192]) :: jcc 133 (.instr k t) ++
        jmp (.instr k e)
  | .call dst callee args =>
      .raw (bytes [65, 131, 248, 16]) :: jcc 131 (.trap k codeDepth) ++
        [.raw (adjust true (slots P * 8) ++ passArgs P 0 args ++ bytes [65, 255, 192])] ++
        call (.instr callee 0) ++
        [.raw (bytes [65, 255, 200] ++ adjust false (slots P * 8) ++
          match dst with | some d => slot false 0 (off P + d) | none => [])]
  | .ret r =>
      [.raw (slot true 0 (off P + r) ++
        if k ≠ P.entry then bytes [195]
        else if o.record then writeRecord o.budget .value
        else bytes [80] ++ writeResult 8 77)]
  | .retVoid => [.raw (if k ≠ P.entry then bytes [195] else writeRecord o.budget .void)]
  | .trap reason => [.raw (trapEnd o 8 k 72 f.name reason)]

/-- The step charge. In record mode the position is noted first. -/
def charge (o : Options) (k pc : Nat) : List Item :=
  .raw ((if o.record then bytes [65, 186] ++ n32 pc else []) ++ bytes [69, 133, 201]) ::
    jcc 132 (.trap k codeFuel) ++ [.raw (bytes [65, 255, 201])]

def instrItems (P : Program) (o : Options) (k : Nat) (f : Func) (pc : Nat) (i : CInstr) :
    List Item := charge o k pc ++ body P o k f i

/-- The code of the four trap exits after function `k`. -/
def exitItems (o : Options) (k : Nat) (f : Func) (t : Fin 4) : List Item :=
  [.raw (match t with
    | 0 => trapEnd o 1 k 70 f.name ""
    | 1 => trapEnd o 2 k 71 f.name ""
    | 2 => trapEnd o 6 k 73 f.name ""
    | 3 => trapEnd o 7 k 74 f.name "")]

def funcItems (P : Program) (o : Options) (k : Nat) (f : Func) : List Item :=
  (f.code.zipIdx.flatMap fun (i, pc) => instrItems P o k f pc i) ++
    (exitItems o k f 0 ++ (exitItems o k f 1 ++ (exitItems o k f 2 ++ exitItems o k f 3)))

/-- Before the first function: the frame, the budget and, with calls, a call of the entry. -/
def startItems (P : Program) (o : Options) : List Item :=
  .raw (adjust true (slots P * 8) ++ bytes [65, 185] ++ n32 o.budget ++
      if calls P then bytes [65, 184] ++ n32 1 else []) ::
    if calls P then call (.instr P.entry 0) ++ [.raw (bytes [15, 11])] else []

def items (P : Program) (o : Options) : List Item :=
  startItems P o ++ P.funcs.zipIdx.flatMap fun (f, k) => funcItems P o k f

/-! ### Where the labels are -/

def funcPos (P : Program) (o : Options) (k : Nat) : Nat :=
  size (startItems P o) + size ((P.funcs.zipIdx.take k).flatMap fun (f, k) => funcItems P o k f)

def instrPos (P : Program) (o : Options) (k : Nat) (f : Func) (pc : Nat) : Nat :=
  funcPos P o k + size ((f.code.zipIdx.take pc).flatMap fun (i, pc) => instrItems P o k f pc i)

def exitPos (P : Program) (o : Options) (k : Nat) (f : Func) (t : Fin 4) : Nat :=
  instrPos P o k f f.code.length + size (((List.finRange 4).take t).flatMap (exitItems o k f))

def labelPos (P : Program) (o : Options) : Lab → Nat
  | .instr k pc => match P.funcs[k]? with | some f => instrPos P o k f pc | none => 0
  | .trap k t => match P.funcs[k]? with | some f => exitPos P o k f t | none => 0

/-! ### The file -/

/-- The machine code: `linked.bytes` in `ccam_direct_elf_with_record`. -/
def code (P : Program) (o : Options) : List Byte := place (labelPos P o) 0 (items P o)

def le64n (n : Nat) : List Byte := le64 (BitVec.ofNat 64 n)

/-- `native_elf64_image_with_stack(code, 0, true)` before the code. -/
def header (n : Nat) : List Byte :=
  bytes [127, 69, 76, 70, 2, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0] ++ le16 2 ++ le16 62 ++ n32 1 ++
    le64n (4194304 + 176) ++ le64n 64 ++ le64n 0 ++ n32 0 ++ le16 64 ++ le16 56 ++ le16 2 ++
    le16 0 ++ le16 0 ++ le16 0 ++
    n32 1 ++ n32 5 ++ le64n 0 ++ le64n 4194304 ++ le64n 4194304 ++ le64n (176 + n) ++
    le64n (176 + n) ++ le64n 4096 ++
    n32 1685382481 ++ n32 6 ++ le64n 0 ++ le64n 0 ++ le64n 0 ++ le64n 0 ++ le64n 0 ++ le64n 16

/-- The program file. -/
def elf (P : Program) (o : Options) : List Byte := header (code P o).length ++ code P o

end CapstanVerification.Compiler.Direct
