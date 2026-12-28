import CapstanVerification.Compiler.Direct.Spec
import CapstanVerification.Compiler.Example
import CapstanVerification.Source.Create
import CapstanVerification.Source.Emitter

/-!
Compare what the Lean theorems are about with things that are outside the proofs. `capstan` and
`hardware` are about the compiler of `CapstanVerification/Compiler/Compile.lean`, and
`check_compiler_output.py` runs them. `evaluator` is about the evaluator's source as Lean reads it, and
`check_evaluator_source.py` runs it.

* `capstan COUNT SEED` prints a Capstan test, to put beside `verification/ccam_native_x64.cap`.
  It builds each CCAM program, runs the real emitter on it and compares the whole assembly file, byte for
  byte, with `fileText`, which `emitter_correct` is about. The same file must come from `callN`, the meaning
  that Lean gives the emitter's source.
* `hardware COUNT SEED DIR` writes each compiled program as an assembly file in `DIR`, and prints
  for each the exit stub and the `rax` that the Lean x86-64 model ends with. Running the files
  compares the model with a processor.
* `evaluator COUNT SEED` prints a Capstan test, to put beside `verification/ccam_calls.cap`. For each
  program it compares the machine that `ccam_call_machine_create` makes, and the machine after a whole
  run, with what `callN` makes of the evaluator's source, and with `layout`. For each program with a
  fault put in, it compares the error that the validator gives.
* `direct COUNT SEED` prints a Capstan test, to put beside `verification/ccam_direct_elf.cap`. It compares the
  bytes of the program file, or the refusal, with `Direct.elf` of `CapstanVerification/Compiler/Direct/Emit.lean`.
* `direct-files COUNT SEED DIR` writes the program files of `Direct.elf` in `DIR`, and prints for each the
  status and the bytes on descriptor 3 that the Lean machine ends with. `check_compiler_output.py` runs both.

`COUNT` is the number of random programs added to the fixed ones; `evaluator` adds four times as many
with a fault.
-/

open CapstanVerification (Ty Val)
open CapstanVerification.Compiler
open X64 (Operand Alu Cond Stop Glob Reg)
open Ccam (Program Func ArithOp CmpOp)

/-! ### Programs -/

def one (types : List Ty) (code : List CInstr) (ret : Option Ty := some .int) : Program :=
  { entry := 0, funcs := [{ name := "main", regTypes := types, paramCount := 0, retType := ret, code := code }] }

def edge : Array Int := #[0, 1, -1, 2, -2, 3, 7, -7, 63, 64, 255, 256, 65535, 2147483647,
  -2147483648, 4294967296, 4611686018427387904, -4611686018427387904, 9223372036854775807,
  -9223372036854775807, -9223372036854775808, 3037000499, -3037000499, 3037000500, 1000000007]

def six : Program :=
  { entry := 1, funcs := [
    { name := "weigh", regTypes := [.int, .int, .int, .int, .int, .int, .int], paramCount := 6
      retType := some .int
      code := [.constI 6 10, .arith .mul 0 0 6, .arith .add 0 0 1, .arith .mul 0 0 6,
        .arith .add 0 0 2, .arith .mul 0 0 6, .arith .add 0 0 3, .arith .mul 0 0 6,
        .arith .add 0 0 4, .arith .mul 0 0 6, .arith .add 0 0 5, .ret 0] },
    { name := "main", regTypes := [.int, .int, .int, .int, .int, .int, .int], paramCount := 0
      retType := some .int
      code := [.constI 0 1, .constI 1 2, .constI 2 3, .constI 3 4, .constI 4 5, .constI 5 6,
        .call none 2 [], .call (some 6) 0 [0, 1, 2, 3, 4, 5], .ret 6] },
    { name := "nothing", regTypes := [], paramCount := 0, retType := none, code := [.retVoid] }] }

/-- Every instruction, every trap, and the pairs of edge values for each arithmetic operator. -/
def fixed : List (Program × Ccam.Limits) :=
  [(factorial, ⟨1000, 16⟩), (factorial, ⟨1000, 3⟩), (factorial, ⟨20, 16⟩), (factorial, ⟨0, 16⟩),
   (six, ⟨1000, 2⟩), (six, ⟨1000, 1⟩),
   (one [.bool, .bool, .int] [.constB 0 true, .notB 1 0, .branch 1 3 5, .constI 2 1, .ret 2,
      .constB 1 false, .move 0 1, .branch 0 3 8, .trap "chosen"], ⟨100, 1⟩),
   (one [.int] [.ret 0], ⟨100, 1⟩),
   (one [] [.jump 0] none, ⟨50, 1⟩),
   (one [] [.retVoid] none, ⟨50, 1⟩)]

def edges : List (Program × Ccam.Limits) :=
  [ArithOp.add, .sub, .mul, .div, .rem].flatMap fun op =>
    edge.toList.flatMap fun a => edge.toList.map fun b =>
      (one [.int, .int, .int] [.constI 0 a, .constI 1 b, .arith op 2 0 1, .ret 2], ⟨10, 1⟩)

def compares : List (Program × Ccam.Limits) :=
  [CmpOp.eq, .lt].flatMap fun op =>
    edge.toList.flatMap fun a => edge.toList.map fun b =>
      (one [.int, .int, .bool] [.constI 0 a, .constI 1 b, .cmp op 2 0 1, .branch 2 4 5, .ret 0,
        .ret 1], ⟨10, 1⟩)

/-! ### Random valid programs -/

abbrev Rand := StateM Nat

def below (n : Nat) : Rand Nat := do
  let s := ((← get) * 6364136223846793005 + 1442695040888963407) % 2 ^ 64
  set s
  return (s / 2 ^ 33) % n

def pick {α} (l : List α) (h : α) : Rand α := do
  return l.getD (← below l.length) h

def randInt : Rand Int := do
  let i ← below (2 * edge.size)
  if i < edge.size then return edge.getD i 0
  return Int.ofNat (← below 41) - 20

def ofType (types : List Ty) (t : Ty) : List Nat :=
  (List.range types.length).filter fun r => types[r]? = some t

/-- The signature of a function: register types, parameters, result. The first six registers hold
both types, so every instruction has operands to choose from. -/
abbrev Sig := List Ty × Nat × Option Ty

def randSig (main : Bool) : Rand Sig := do
  let extra ← (List.range (← below 4)).mapM fun _ => pick [Ty.int, .bool] .int
  let ret ← pick (if main then [some Ty.int, none] else [some .int, some .bool, none]) none
  let params ← below 7
  return ([.int, .bool, .int, .int, .bool, .int] ++ extra, if main then 0 else params, ret)

def randInstr (sigs : List Sig) (sig : Sig) (len pc : Nat) : Rand CInstr := do
  let reg (t : Ty) := pick (ofType sig.1 t) 0
  -- Mostly forward, so that few runs are spent in a loop.
  let target : Rand Nat := do
    if (← below 4) = 0 then below len else return pc + 1 + (← below (len - pc - 1))
  match ← below 20 with
  | 0 | 1 => return .constI (← reg .int) (← randInt)
  | 2 => return .constB (← reg .bool) ((← below 2) = 0)
  | 3 => let t ← pick [Ty.int, .bool] .int; return .move (← reg t) (← reg t)
  | 4 | 5 | 6 | 7 | 8 | 9 =>
      return .arith (← pick [.add, .add, .sub, .sub, .mul, .div, .rem] .add) (← reg .int)
        (← reg .int) (← reg .int)
  | 10 | 11 => return .cmp (← pick [.eq, .lt] .eq) (← reg .bool) (← reg .int) (← reg .int)
  | 12 => return .notB (← reg .bool) (← reg .bool)
  | 13 => return .jump (← target)
  | 14 | 15 | 16 => return .branch (← reg .bool) (← target) (← target)
  | 17 | 18 =>
      let k ← below sigs.length
      let (types, count, ret) := sigs.getD k ([], 0, none)
      let args ← (types.take count).mapM reg
      return .call (← ret.mapM reg) k args
  | _ =>
      if (← below 6) = 0 then return .trap "chosen"
      return .constI (← reg .int) (← randInt)

def randFunc (sigs : List Sig) (k : Nat) : Rand Func := do
  let sig := sigs.getD k ([], 0, none)
  let (types, count, ret) := sig
  -- Usually initialise every register that is not a parameter, so that runs get further.
  let skip ← below 40
  let first ← (List.range types.length).filterMapM fun r => do
    if r < count || r = skip then return none
    match types[r]? with
    | some .int => return some (Ccam.Instr.constI r (← randInt))
    | _ => return some (Ccam.Instr.constB r ((← below 2) = 0))
  let n := 4 + (← below 12)
  let len := first.length + n + 1
  let mid ← (List.range n).mapM fun i => randInstr sigs sig len (first.length + i)
  let last ← match ret with
    | some t => Ccam.Instr.ret <$> pick (ofType types t) 0
    | none => pure Ccam.Instr.retVoid
  return { name := s!"f{k}", regTypes := types, paramCount := count, retType := ret
           code := first ++ mid ++ [last] }

def randProgram : Rand (Program × Ccam.Limits) := do
  let n := 1 + (← below 3)
  let entry ← below n
  let sigs ← (List.range n).mapM fun k => randSig (k = entry)
  let funcs ← (List.range n).mapM (randFunc sigs)
  return (⟨funcs, entry⟩, ⟨20 + (← below 180), 1 + (← below 6)⟩)

def randomPrograms (count seed : Nat) : List (Program × Ccam.Limits) :=
  ((List.range count).mapM fun _ => randProgram).run' seed

/-! ### Assembly text -/

def regName (r : Reg) : String := "%" ++ ((toString (repr r)).splitOn ".").getLast!

def globName : Glob → String
  | .steps => "cap_steps" | .maxSteps => "cap_max_steps"
  | .depth => "cap_depth" | .maxDepth => "cap_max_depth"

def operand : Operand → String
  | .reg r => regName r
  | .imm w => s!"${w.toInt}"
  | .slot d => s!"-{d}(%rbp)"
  | .glob g => globName g ++ "(%rip)"

def aluName : Alu → String
  | .add => "addq" | .sub => "subq" | .imul => "imulq" | .xor => "xorq" | .cmp => "cmpq"
  | .test => "testq"

def condName : Cond → String
  | .o => "o" | .e => "e" | .ne => "ne" | .l => "l" | .le => "le" | .ae => "ae"

def instrText (label : Nat → String) : XInstr → String
  | .mov d s => s!"movq {operand s}, {operand d}"
  | .alu op d s => s!"{aluName op} {operand s}, {operand d}"
  | .setcc c => s!"set{condName c} %al"
  | .movzx => "movzbq %al, %rax"
  | .cqo => "cqo"
  | .idiv r => s!"idivq {regName r}"
  | .jcc c t => s!"j{condName c} {label t}"
  | .jmp t => s!"jmp {label t}"
  | .call t => s!"call {label t}"
  | .push r => s!"pushq {regName r}"
  | .leave => "leave"
  | .ret => "ret"
  | .stop _ => "stop"

/-- The emitter's label for each position that has one. -/
def labels (P : Program) : List (Nat × String) :=
  [(pcOverflow, ".Lcap_trap_overflow"), (pcDivZero, ".Lcap_trap_divzero"),
   (pcExplicit, ".Lcap_trap_explicit"), (pcUninitialised, ".Lcap_trap_uninitialised"),
   (pcStepLimit, ".Lcap_trap_step_limit"), (pcCallDepth, ".Lcap_trap_call_depth")] ++
  P.funcs.zipIdx.flatMap fun (f, k) => (funcPos P k, s!"cap_fn_{k}") ::
    f.code.zipIdx.flatMap fun (i, pc) =>
      let here := instrPos P k f pc
      (here, s!".Lcap_f{k}_i{pc}") :: match i with
        | .arith .div .. => [(here + 18, s!".Lcap_f{k}_divsafe{pc}")]
        | .arith .rem .. => [(here + 18, s!".Lcap_f{k}_divsafe{pc}"),
            (here + 23, s!".Lcap_f{k}_remmin{pc}"), (here + 25, s!".Lcap_f{k}_remdone{pc}")]
        | _ => []

/-- The text of the functions, from the compiled code alone and the names of its positions. -/
def text (P : Program) : List String :=
  let ls := labels P
  let label t := (ls.lookup t).getD s!"unknown_{t}"
  ((compile P).zipIdx.drop 8).flatMap fun (i, p) =>
    let here := match ls.lookup p with
      | some l => if l.startsWith "cap_fn" then [s!".type {l}, @function", l ++ ":"] else [l ++ ":"]
      | none => []
    here ++ ["    " ++ instrText label i]

/-! ### The Capstan test -/

def cNat (l : List Nat) : String := "[" ++ ", ".intercalate (l.map toString) ++ "]"

def tyName : Ty → String
  | .int => "CCAM_TYPE_INT" | .bool => "CCAM_TYPE_BOOL"

def retName : Option Ty → String
  | some .int => "CCAM_RETURN_INT" | some .bool => "CCAM_RETURN_BOOL" | none => "CCAM_RETURN_VOID"

def opName : ArithOp → String
  | .add => "ADD_I" | .sub => "SUB_I" | .mul => "MUL_I" | .div => "DIV_I" | .rem => "REM_I"

/-- Capstan has no literal for the least integer. -/
def cInt (x : Int) : String :=
  if x = -9223372036854775808 then "-9223372036854775807 - 1" else toString x

/-- `op(code, opcode, dst, lhs, rhs, src, target, if_true, if_false)` returns the instruction. -/
def instrCap (pc : Nat) : CInstr → List String
  | .constI d x => [op "CONST_I" d 0 0 0 0 0 0 ++ s!".int_value = {cInt x};"]
  | .constB d b => [op "CONST_B" d 0 0 0 0 0 0 ++ s!".bool_value = {b};"]
  | .move d r => [op "MOVE" d 0 0 r 0 0 0 ++ ";"]
  | .arith o d l r => [op (opName o) d l r 0 0 0 0 ++ ";"]
  | .cmp o d l r => [op (if o = .eq then "EQ_I" else "LT_I") d l r 0 0 0 0 ++ ";"]
  | .notB d r => [op "NOT_B" d r 0 0 0 0 0 ++ ";"]
  | .jump t => [op "JUMP" 0 0 0 0 t 0 0 ++ ";"]
  | .branch c t e => [op "BRANCH" 0 c 0 0 0 t e ++ ";"]
  | .call dst callee args =>
      [op "CALL" 0 0 0 0 0 0 0 ++ ";",
       s!"call_site(f, {pc}, {callee}, {dst.getD 0}, {dst.isSome});"] ++
        args.map fun a => s!"argument(f, {a});"
  | .ret r => [op "RET" 0 r 0 0 0 0 0 ++ ";"]
  | .retVoid => [op "RET_VOID" 0 0 0 0 0 0 0 ++ ";"]
  | .trap reason => [op "TRAP" 0 0 0 0 0 0 0 ++ s!".reason = \"{reason}\";"]
where
  op (name : String) (d l r s t a b : Nat) : String :=
    s!"op(f, CCAM_OP_{name}, {d}, {l}, {r}, {s}, {t}, {a}, {b})"

/-- Start a new group at each label. -/
def paragraphs (l : List String) : List (List String) :=
  l.foldr (fun x acc => match acc with
    | g :: gs => if x.startsWith " " then (x :: g) :: gs else [] :: (x :: g) :: gs
    | [] => [[x]]) [] |>.filter (! ·.isEmpty)

/-- The Capstan code that builds `P` as the list `fns`. -/
def buildCap (P : Program) : List String :=
  ["    List<CCAMFunction> fns = new List<CCAMFunction>();"] ++
  P.funcs.flatMap (fun f =>
    ["    {",
     s!"        CCAMFunction f = add_function(fns, \"{f.name}\", {f.paramCount}, {retName f.retType});"] ++
    f.regTypes.map (fun t => s!"        f.register_types.push({tyName t});") ++
    (f.code.zipIdx.flatMap fun (i, pc) => (instrCap pc i).map ("        " ++ ·)) ++ ["    }"])

/-- The answer of `ccam_x64_emit_linux_elf` by the meaning that Lean gives its source, on the records of `P`. -/
def emitRead (P : Program) (lim : Ccam.Limits) : Option String :=
  open CapstanVerification.Source in
  let (start, fas, _) := putFuncs P.funcs [.list []]
  match callN Evaluator.program 1100 "ccam_x64_emit_linux_elf"
      [.ref start.length, .int P.entry, .int lim.maxSteps, .int lim.maxDepth] (start ++ [.list (fas.map .ref)]) with
  | .ok (r, h) => match getField h r "ok", getField h r "assembly" with
    | .ok (.bool true), .ok (.str s) => some s
    | _, _ => none
  | .error _ => none

/-- The lines of the file that `emitter_correct` describes, without their line feeds. -/
def fileLines (P : Program) (lim : Ccam.Limits) : List String :=
  open CapstanVerification.Source in
  let frame := 16 * (P.funcs.map (·.regTypes.length)).foldl max 0
  (fileText P (entryInt P) lim.maxSteps lim.maxDepth (stackBytes frame lim.maxDepth)).map (·.dropRight 1)

def escape (s : String) : String := (s.replace "\\" "\\\\").replace "\"" "\\\""

def testCap (n : Nat) (P : Program) (lim : Ccam.Limits) : List String :=
  let file := fileLines P lim
  let file := if emitRead P lim = some (String.join (file.map (· ++ "\n"))) then file else ["the reading of the source differs"]
  [s!"test \"Lean compiler output, program {n}\" " ++ "{"] ++ buildCap P ++
  ["    List<string> want = new List<string>();"] ++
  (paragraphs file).map (fun l => s!"    want.push(\"{"\\n".intercalate (l.map escape)}\");") ++
  [s!"    assert(same_file(fns, {P.entry}, {lim.maxSteps}, {lim.maxDepth}, want));", "}"]

def compilerHeader : String := r#"// Generated by verification/lean/CompilerOutputCheck.lean. Do not edit.
//
// Each test builds a CCAM program, compiles it with ccam_x64_emit_linux_elf, and compares the
// whole assembly file with the one that the Lean theorem emitter_correct is about.
import "ccam_native_x64.cap";
"#

/-- The Capstan functions that build a program. -/
def builders : String := r#"
CCAMFunction add_function(List<CCAMFunction> fns, string name, int parameters, int result) {
    CCAMFunction f = new CCAMFunction{
        name: name, register_types: new List<int>(), parameter_count: parameters,
        return_type: result, instructions: new List<CCAMInstruction>(),
        call_sites: new List<CCAMCallSite>()
    };
    fns.push(f);
    return f;
}

CCAMInstruction op(CCAMFunction f, int code, int dst, int lhs, int rhs, int src, int target,
                   int if_true, int if_false) {
    CCAMInstruction i = ccam_instruction(code);
    i.dst = dst;
    i.lhs = lhs;
    i.rhs = rhs;
    i.src = src;
    i.target = target;
    i.if_true = if_true;
    i.if_false = if_false;
    f.instructions.push(i);
    return i;
}

void call_site(CCAMFunction f, int pc, int callee, int dst, bool has_dst) {
    f.call_sites.push(new CCAMCallSite{
        instruction_index: pc, callee_index: callee, argument_registers: new List<int>(),
        destination_register: dst, has_destination: has_dst
    });
}

void argument(CCAMFunction f, int register) {
    f.call_sites[f.call_sites.len() - 1].argument_registers.push(register);
}
"#

def compilerHelpers : String := r#"
List<string> lines_of(string text) {
    List<string> lines = new List<string>();
    int start = 0;
    for (int i = 0; i < text.len(); i += 1) {
        if (text.at(i) == 10) {
            lines.push(text.slice(start, i));
            start = i + 1;
        }
    }
    if (start < text.len()) { lines.push(text.slice(start, text.len())); }
    return lines;
}

bool same_file(List<CCAMFunction> fns, int entry, int max_steps, int max_depth, List<string> blocks) {
    CCAMNativeResult native = ccam_x64_emit_linux_elf(fns, entry, max_steps, max_depth);
    if (!native.ok) {
        print(native.error);
        return false;
    }
    string file = join(blocks, "\n") + "\n";
    if (native.assembly == file) { return true; }
    List<string> want = lines_of(file);
    List<string> lines = lines_of(native.assembly);
    for (int i = 0; i < want.len() && i < lines.len(); i += 1) {
        if (lines[i] != want[i]) {
            print("line " + int_to_str(i) + ": Lean has " + want[i]);
            return false;
        }
    }
    print("one file is longer");
    return false;
}
"#

/-! ### The evaluator test -/

section
open CapstanVerification.Source (layout putFuncs Heap callN getField getIndex setField)

/-- An object and everything it holds, as text: a list as `[..]`, a struct's fields in order as `{..}`. -/
def dump (h : Heap) : Nat → CapstanVerification.Source.Val → String
  | _, .unit => "unit"
  | _, .int x => toString x
  | _, .bool b => toString b
  | _, .str s => "'" ++ s ++ "'"
  | 0, .ref _ => "too deep"
  | n + 1, .ref a => match h[a]? with
    | none => "nothing"
    | some (.list xs) => "[" ++ ",".intercalate (xs.map (dump h n)) ++ "]"
    | some (.map _) => "a map"
    | some (.struct _ fs) => "{" ++ ",".intercalate (fs.map fun f => dump h n f.2) ++ "}"

/-- The machine at `m`: its program and call sites, and the rest of it. -/
def dumpMachine (h : Heap) (m : Nat) : String × String :=
  match h[m]? with
  | some (.struct _ fs) =>
      let program := fun (f : String × CapstanVerification.Source.Val) => f.1 = "functions" || f.1 = "call_site_lookup"
      let show' := fun fs : List (String × CapstanVerification.Source.Val) => ",".intercalate (fs.map fun f => dump h 9 f.2)
      (show' (fs.filter program), show' (fs.filter (!program ·)))
  | _ => ("no machine", "no machine")

/-- `while (!machine.halted) { ccam_call_machine_step(machine); }` by the meaning that Lean gives the
evaluator's source. -/
def drive (F m : Nat) : Nat → Heap → Option Heap
  | 0, _ => none
  | n + 1, h => match getField h (.ref m) "halted" with
    | .ok (.bool true) => some h
    | .ok (.bool false) => match callN CapstanVerification.Source.Evaluator.program F "ccam_call_machine_step" [.ref m] h with
      | .ok (_, h) => drive F m n h
      | .error _ => none
    | _ => none

/-- One field of one record, changed after the program is built. `index` counts the instructions or the call
sites of the function. -/
structure Patch where
  func : Nat
  list : String
  index : Nat
  field : String
  value : Int

def Patch.cap (p : Patch) : String :=
  s!"    fns[{p.func}].{p.list}[{p.index}].{p.field} = {p.value};"

/-- `ccam_call_machine_create` by the meaning that Lean gives its source, on the records of `P`: the heap,
the machine and the error, which is empty if the program is accepted. The bound on iterations is more than
the validator needs for a name of the greatest length, 1024. -/
def create (P : Program) (steps depth : Int) (patches : List Patch) : Option (Heap × Nat × String) := do
  let (start, fas, _) := putFuncs P.funcs [.list []]
  let fl := start.length
  let mut h : Heap := start ++ [.list (fas.map .ref)]
  for p in patches do
    let row := do getField h (← getIndex h (.ref fl) (.int p.func)) p.list
    match do setField h (← getIndex h (← row) (.int p.index)) p.field (.int p.value) with
    | .ok h' => h := h'
    | .error _ => none
  match callN CapstanVerification.Source.Evaluator.program 1100 "ccam_call_machine_create"
      [.ref fl, .int P.entry, .int steps, .int depth] h with
  | .ok (r, end') => match getField end' r "machine", getField end' r "ok", getField end' r "error" with
    | .ok (.ref m), .ok (.bool ok), .ok (.str e) => if ok = (e = "") then some (end', m, e) else none
    | _, _, _ => none
  | .error _ => none

def evaluatorCap (n : Nat) (P : Program) (lim : Ccam.Limits) : List String :=
  let none' := ("no result", "no result")
  let F := (P.funcs.map (·.regTypes.length)).foldl max lim.maxDepth + 6
  let (first, last) := match create P lim.maxSteps lim.maxDepth [] with
    | some (h, m, "") => (dumpMachine h m, match drive F m (lim.maxSteps + 2) h with
        | some h => dumpMachine h m
        | none => none')
    | _ => (none', none')
  let (h, m) := layout P lim
  let first := if dumpMachine h m = first then first else ("layout differs", first.2)
  [s!"test \"Lean reading of the evaluator, program {n}\" " ++ "{"] ++ buildCap P ++
  [s!"    assert(same_run(fns, {P.entry}, {lim.maxSteps}, {lim.maxDepth},",
   s!"        \"{first.1}\",", s!"        \"{first.2}\",",
   s!"        {if last.1 = first.1 then "true" else "false"}, \"{last.2}\"));", "}"]

/-! Programs with a fault, which the validator should notice. -/

structure Faulty where
  program : Program
  steps : Int
  depth : Int
  patches : List Patch

def randFault (P : Program) (lim : Ccam.Limits) : Rand Faulty := do
  let k ← below P.funcs.length
  let f := P.funcs.getD k { name := "", regTypes := [], paramCount := 0, retType := none, code := [] }
  let pc ← below f.code.length
  let set (g : Func) : Faulty := ⟨{ P with funcs := P.funcs.set k g }, lim.maxSteps, lim.maxDepth, []⟩
  let whole : Faulty := ⟨P, lim.maxSteps, lim.maxDepth, []⟩
  let sites := f.code.filter fun | .call .. => true | _ => false
  match ← below 12 with
  | 0 | 1 | 2 =>
      let i ← pick (α := CInstr) [.arith .add 99 0 0, .arith .sub 0 0 1, .cmp .eq 0 0 0, .notB 0 1, .move 0 1, .constI 1 5,
        .constB 0 true, .jump 999, .branch 0 0 0, .branch 1 0 999, .trap "Bad", .trap "", .trap "9a", .trap "a_b-c",
        .trap ("".pushn 'a' 64), .trap ("".pushn 'a' 65), .ret 0, .ret 1, .ret 99, .retVoid, .call none 99 [],
        .call none k [], .call (some 0) k [], .call (some 1) 0 [0, 1, 2, 3, 4, 5], .call (some 0) 0 [99]] .retVoid
      return set { f with code := f.code.set pc i }
  | 3 => return set { f with regTypes := f.regTypes.take (← below 6) }
  | 4 => return set { f with paramCount := ← pick [1, f.regTypes.length, f.regTypes.length + 1] 0 }
  | 5 => return set { f with name := ← pick ["", "f0", "f1", "".pushn 'n' 1024, "".pushn 'n' 1025] "" }
  | 6 => return set { f with code := f.code.dropLast }
  | 7 => return set { f with code := [] }
  | 8 => return { whole with program := { P with entry := ← below (P.funcs.length + 2) } }
  | 9 => return { whole with
      steps := ← pick [-1, 0, 10000000, 10000001] 0, depth := ← pick [-1, 0, 1, 256, 257] 1 }
  | 10 =>
      let field ← pick ["op", "dst", "lhs", "rhs", "src", "target", "if_true", "if_false"] "op"
      let value ← pick [-9223372036854775807, -1, 0, 1, 12, 14, 17, 19, 9223372036854775807] 0
      return { whole with patches := [⟨k, "instructions", pc, field, value⟩] }
  | _ =>
      if sites.isEmpty then return whole
      let field ← pick ["instruction_index", "callee_index", "destination_register"] ""
      return { whole with patches := [⟨k, "call_sites", ← below sites.length, field, ← pick [-1, 0, 1, (pc : Int), 7, 99] 0⟩] }

def faulty (count seed : Nat) : List Faulty :=
  ((List.range count).mapM fun _ => do let (P, lim) ← randProgram; randFault P lim).run' seed

def refusedCap (n : Nat) (f : Faulty) : List String :=
  let error := match create f.program f.steps f.depth f.patches with
    | some (_, _, e) => e
    | none => "no result"
  [s!"test \"Lean reading of the validator, program {n}\" " ++ "{"] ++ buildCap f.program ++ f.patches.map Patch.cap ++
  [s!"    assert(same_error(fns, {f.program.entry}, {f.steps}, {f.depth}, \"{error}\"));", "}"]

end

def evaluatorHeader : String := r#"// Generated by verification/lean/CompilerOutputCheck.lean. Do not edit.
//
// Each test builds a CCAM program. Most create a machine for it and run the machine until it halts. They
// compare the machine, before and after, with what the evaluator's source gives by the meaning that
// Lean gives it, and the first machine with the heap that the theorems describe. The others put a
// fault in the program and compare what the validator says.
import "ccam_calls.cap";
"#

def evaluatorHelpers : String := r#"
string braces(List<string> parts) { return "{" + join(parts, ",") + "}"; }
string brackets(List<string> parts) { return "[" + join(parts, ",") + "]"; }
string flag(bool b) { if (b) { return "true"; } return "false"; }
string quoted(string s) { return "'" + s + "'"; }

string ints(List<int> xs) {
    List<string> out = new List<string>();
    for (int i = 0; i < xs.len(); i += 1) { out.push(int_to_str(xs[i])); }
    return brackets(out);
}

string instruction_text(CCAMInstruction i) {
    List<string> out = new List<string>();
    out.push(int_to_str(i.op));
    out.push(int_to_str(i.dst));
    out.push(int_to_str(i.lhs));
    out.push(int_to_str(i.rhs));
    out.push(int_to_str(i.src));
    out.push(int_to_str(i.target));
    out.push(int_to_str(i.if_true));
    out.push(int_to_str(i.if_false));
    out.push(int_to_str(i.int_value));
    out.push(flag(i.bool_value));
    out.push(quoted(i.reason));
    out.push(ints(i.byte_data));
    return braces(out);
}

string site_text(CCAMCallSite s) {
    List<string> out = new List<string>();
    out.push(int_to_str(s.instruction_index));
    out.push(int_to_str(s.callee_index));
    out.push(ints(s.argument_registers));
    out.push(int_to_str(s.destination_register));
    out.push(flag(s.has_destination));
    return braces(out);
}

string function_text(CCAMFunction f) {
    List<string> code = new List<string>();
    for (int i = 0; i < f.instructions.len(); i += 1) { code.push(instruction_text(f.instructions[i])); }
    List<string> sites = new List<string>();
    for (int i = 0; i < f.call_sites.len(); i += 1) { sites.push(site_text(f.call_sites[i])); }
    List<string> out = new List<string>();
    out.push(quoted(f.name));
    out.push(ints(f.register_types));
    out.push(int_to_str(f.parameter_count));
    out.push(int_to_str(f.return_type));
    out.push(brackets(code));
    out.push(brackets(sites));
    return braces(out);
}

string register_text(CCAMRegister r) {
    List<string> out = new List<string>();
    out.push(int_to_str(r.declared_type));
    out.push(flag(r.initialized));
    out.push(int_to_str(r.int_value));
    out.push(flag(r.bool_value));
    return braces(out);
}

string frame_text(CCAMFrame f) {
    List<string> registers = new List<string>();
    for (int i = 0; i < f.registers.len(); i += 1) { registers.push(register_text(f.registers[i])); }
    List<string> out = new List<string>();
    out.push(int_to_str(f.frame_id));
    out.push(int_to_str(f.function_index));
    out.push(int_to_str(f.pc));
    out.push(brackets(registers));
    out.push(int_to_str(f.caller_destination));
    out.push(flag(f.caller_has_destination));
    return braces(out);
}

string memory_text(CCAMMemManager m) {
    List<string> out = new List<string>();
    if (m.regions.len() == 0) { out.push("[]"); } else { out.push("[regions]"); }
    out.push(int_to_str(m.next_identity));
    out.push(int_to_str(m.live_regions));
    out.push(int_to_str(m.live_capacity));
    out.push(int_to_str(m.max_regions));
    out.push(int_to_str(m.max_capacity));
    return braces(out);
}

string program_text(CCAMCallMachine m) {
    List<string> functions = new List<string>();
    for (int i = 0; i < m.functions.len(); i += 1) { functions.push(function_text(m.functions[i])); }
    List<string> rows = new List<string>();
    for (int i = 0; i < m.call_site_lookup.len(); i += 1) { rows.push(ints(m.call_site_lookup[i])); }
    return brackets(functions) + "," + brackets(rows);
}

string state_text(CCAMCallMachine m) {
    List<string> frames = new List<string>();
    for (int i = 0; i < m.frames.len(); i += 1) { frames.push(frame_text(m.frames[i])); }
    List<string> out = new List<string>();
    out.push(brackets(frames));
    out.push(int_to_str(m.frame_depth));
    out.push(int_to_str(m.next_frame_id));
    out.push(memory_text(m.memory));
    out.push(int_to_str(m.steps));
    out.push(int_to_str(m.max_steps));
    out.push(int_to_str(m.max_depth));
    out.push(flag(m.halted));
    out.push(flag(m.halt_has_value));
    out.push(int_to_str(m.halt_value));
    out.push(flag(m.halt_bool_value));
    out.push(quoted(m.trap_code));
    out.push(quoted(m.trap_function));
    out.push(int_to_str(m.trap_pc));
    out.push(quoted(m.trap_detail));
    out.push(ints(m.output_bytes));
    out.push(int_to_str(m.max_output_bytes));
    return join(out, ",");
}

bool same_text(string what, string got, string want) {
    if (got == want) { return true; }
    print(what + "\n  Capstan: " + got + "\n  Lean:    " + want);
    return false;
}

// The error is empty for a program that is accepted.
bool same_error(List<CCAMFunction> fns, int entry, int max_steps, int max_depth, string error) {
    CCAMCallMachineCreateResult created = ccam_call_machine_create(fns, entry, max_steps, max_depth);
    return created.ok == (error == "") && same_text("error", created.error, error);
}

bool same_run(List<CCAMFunction> fns, int entry, int max_steps, int max_depth, string code, string first,
              bool code_stays, string last) {
    CCAMCallMachineCreateResult created = ccam_call_machine_create(fns, entry, max_steps, max_depth);
    if (!created.ok) {
        print(created.error);
        return false;
    }
    CCAMCallMachine machine = created.machine;
    if (!same_text("program", program_text(machine), code)) { return false; }
    if (!same_text("first state", state_text(machine), first)) { return false; }
    while (!machine.halted) { ccam_call_machine_step(machine); }
    if (!code_stays || !same_text("program at the end", program_text(machine), code)) { return false; }
    return same_text("last state", state_text(machine), last);
}
"#

/-! ### The hardware test -/

def stopName (k : Stop) : String := ((toString (repr k)).splitOn ".").getLast!

/-- Every register the code may read before writing it starts with a value that is not zero. The
exit stubs write their number and `rax` to standard output. -/
def hardware (P : Program) (lim : Ccam.Limits) : String :=
  let stubs := [(1, "overflow"), (2, "divzero"), (3, "explicit"), (4, "uninitialised"),
    (5, "step_limit"), (6, "call_depth")]
  "\n".intercalate <|
    [".text", ".globl _start", "_start:", "    andq $-16, %rsp", "    movq $1, cap_depth(%rip)"] ++
    ["rax", "rcx", "rdx", "rdi", "rsi", "r8", "r9", "rbp"].map
      (fun r => s!"    movabsq $0x5a5a5a5a5a5a5a5a, %{r}") ++
    [s!"    call cap_fn_{P.entry}", "    movq $0, %rcx", "    jmp .Lreport"] ++
    text P ++
    stubs.flatMap (fun (n, l) => [s!".Lcap_trap_{l}:", s!"    movq ${n}, %rcx", "    jmp .Lreport"]) ++
    [".Lreport:", "    pushq %rax", "    pushq %rcx", "    movq $1, %rax", "    movq $1, %rdi",
     "    movq %rsp, %rsi", "    movq $16, %rdx", "    syscall", "    movq $60, %rax",
     "    xorq %rdi, %rdi", "    syscall", ".data", ".align 8", "cap_steps: .quad 0",
     "cap_depth: .quad 0", s!"cap_max_steps: .quad {lim.maxSteps}",
     s!"cap_max_depth: .quad {lim.maxDepth}", ".section .note.GNU-stack, \"\", @progbits", ""]

def stopNumber : Stop → Nat
  | .halt => 0 | .overflow => 1 | .divZero => 2 | .explicit => 3 | .uninitialised => 4
  | .stepLimit => 5 | .callDepth => 6

/-- The model's result, and whether CCAM's own result is the one it shows. -/
def modelResult (P : Program) (lim : Ccam.Limits) : String :=
  let hi := 1048576
  let E : X64.Env := ⟨compile P, 0, hi⟩
  let s : X64.State :=
    { regs := fun r => if r = .rsp then BitVec.ofNat 64 hi else 0x5a5a5a5a5a5a5a5a
      mem := fun _ => 0x5a5a5a5a5a5a5a5a, flags := X64.undef, pc := 0
      glob := fun g => match g with
        | .steps => 0 | .depth => 1
        | .maxSteps => BitVec.ofNat 64 lim.maxSteps | .maxDepth => BitVec.ofNat 64 lim.maxDepth }
  match X64.run E 100000 s, Ccam.run P lim (lim.maxSteps + 1) (Ccam.init P) with
  | some (.stop k w), some o =>
      let same : Bool := match o with
        | .halt v => k = .halt && w = enc v
        | .haltVoid => k = .halt && w = 0
        | .trap t _ _ => stopOf t = some k
      if same then s!"{stopNumber k} {w.toNat}" else "CCAM and the model differ"
  | _, _ => "no result"

/-! ### The direct backend -/

section
open CapstanVerification.Compiler.Direct (Options elf reads writes loadElf)

/-- The instructions of `f` that control can reach while register `r` is unwritten. -/
def unsetAt (f : Func) (r : Nat) : Nat → List Nat → List Nat → List Nat
  | 0, _, seen => seen
  | _, [], seen => seen
  | n + 1, pc :: work, seen =>
      if seen.contains pc then unsetAt f r n work seen
      else match f.code[pc]? with
        | none => unsetAt f r n work seen
        | some i =>
            let more := if writes i = some r then [] else Ccam.succs pc i
            unsetAt f r n (more ++ work) (pc :: seen)

def initialised (f : Func) : Bool :=
  (List.range f.regTypes.length).all fun r => r < f.paramCount ||
    (unsetAt f r (3 * f.code.length + 3) [0] []).all fun pc =>
      match f.code[pc]? with | some i => !(reads i).contains r | none => true

/-- `Direct.Taken`, with the backend's limits on labels. -/
def taken (P : Program) (o : Options) : Bool :=
  P.funcs.all (fun f => initialised f && f.regTypes.length ≤ (if Direct.calls P then 15 else 256) &&
    f.code.length ≤ 252 && f.code.all fun i => match i with | .call _ c _ => c != P.entry | _ => true) &&
  (P.funcs.map (·.code.length + 4)).sum ≤ 256 &&
  (match P.funcs[P.entry]? with
    | some f => (f.retType = some .int && 0 < f.regTypes.length) || (f.retType = none && o.record)
    | none => false)

def hex (bs : List Direct.Byte) : String :=
  String.join (bs.map fun b => String.mk [Nat.digitChar (b.toNat / 16), Nat.digitChar (b.toNat % 16)])

/-- A call of the entry function is refused, so most of them become something else. -/
def lessRefused (n : Nat) (P : Program) : Program :=
  if n % 8 = 0 then P else
    { P with funcs := P.funcs.map fun f => { f with code := f.code.map fun i => match i with
        | .call _ c _ => if c = P.entry then .trap "again" else i
        | _ => i } }

/-- The bytes that `ccam_direct_elf_with_record` answers by the meaning that Lean gives its source, on the records of
`P`. The outer `none` stands for a stop without an answer. -/
def directRead (P : Program) (o : Options) : Option (Option (List Int)) :=
  open CapstanVerification.Source in
  let (start, fas, _) := putFuncs P.funcs [.list []]
  match callN Evaluator.program 100000 "ccam_direct_elf_with_record"
      [.ref start.length, .int P.entry, .int o.budget, .bool o.record] (start ++ [.list (fas.map .ref)]) with
  | .ok (r, h) => match getField h r "ok", getField h r "bytes" with
    | .ok (.bool true), .ok l => match getList h l with
      | .ok bs => some (some (bs.map fun v => match v with | .int b => b | _ => -1))
      | .error _ => none
    | .ok (.bool false), _ => some none
    | _, _ => none
  | .error _ => none

def directCap (n : Nat) (P : Program) (o : Options) : List String :=
  let file := if taken P o then some (elf P o) else none
  let want := if directRead P o = some (file.map fun bs => bs.map fun b => (b.toNat : Int)) then (file.map hex).getD ""
    else "the reading of the source differs"
  let rec chunks (fuel : Nat) (l : List Char) : List String := match fuel, l with
    | 0, _ | _, [] => []
    | k + 1, l => String.mk (l.take 100) :: chunks k (l.drop 100)
  [s!"test \"Lean direct output, program {n}\" " ++ "{"] ++ buildCap P ++
  ["    List<string> want = new List<string>();"] ++
  (chunks want.length want.toList).map (fun l => s!"    want.push(\"{l}\");") ++
  [s!"    assert(same_image(fns, {P.entry}, {o.budget}, {o.record}, want));", "}"]

def directHeader : String := r#"// Generated by verification/lean/CompilerOutputCheck.lean. Do not edit.
//
// Each test builds a CCAM program, gives it to ccam_direct_elf_with_record, and compares the bytes
// of the program file with the ones that the Lean theorem about the direct backend is about. An
// empty list stands for a program that the backend refuses.
import "ccam_direct_elf.cap";
"#

def directHelpers : String := r#"
bool same_image(List<CCAMFunction> fns, int entry, int max_steps, bool record, List<string> want) {
    CCAMDirectResult image = ccam_direct_elf_with_record(fns, entry, max_steps, record);
    if (want.len() == 0) { return !image.ok; }
    if (!image.ok) {
        print(image.error);
        return false;
    }
    string digits = "0123456789abcdef";
    List<string> parts = new List<string>();
    for (int i = 0; i < image.bytes.len(); i += 1) {
        parts.push(char_str(digits.at(image.bytes[i] / 16)));
        parts.push(char_str(digits.at(image.bytes[i] % 16)));
    }
    return join(parts, "") == join(want, "");
}
"#

/-- `down n` calls itself `n` times, so it needs `n + 2` frames with its caller's. -/
def deep (n : Int) : Program :=
  { entry := 1, funcs := [
    { name := "down", regTypes := [.int, .int, .bool], paramCount := 1, retType := some .int
      code := [.constI 1 0, .cmp .eq 2 0 1, .branch 2 3 4, .ret 0, .constI 1 1, .arith .sub 0 0 1,
        .call (some 0) 0 [0], .arith .add 0 0 1, .ret 0] },
    { name := "main", regTypes := [.int], paramCount := 0, retType := some .int
      code := [.constI 0 n, .call (some 0) 0 [0], .ret 0] }] }

/-- Every ending in both modes, then the others, two in three with a record. -/
def directPrograms (all : List (Program × Ccam.Limits)) : List (Program × Options) :=
  let ends : List (Program × Ccam.Limits) := fixed ++ [(deep 14, ⟨1000, 16⟩), (deep 15, ⟨1000, 16⟩)]
  (ends.flatMap fun (P, lim) =>
    [true, false].map fun record => (P, ⟨record, lim.maxSteps⟩)) ++
  all.zipIdx.map fun ((P, lim), n) => (lessRefused n P, ⟨n % 3 != 1, lim.maxSteps⟩)

/-- The status and the bytes the machine ends with, if they are what CCAM's outcome shows. -/
def directResult (P : Program) (o : Options) : String :=
  let bs := elf P o
  match loadElf bs with
  | none => "the file does not load"
  | some (base, entry) =>
      let hi := 140737488355328
      let E : Direct.Env := ⟨base, bs, hi - 4096, hi, BitVec.ofNat 64, 0x5a5a5a5a5a5a5a5a⟩
      let s : Direct.State :=
        { regs := fun r => if r = .rsp then BitVec.ofNat 64 (hi - 8) else 0x5a5a5a5a5a5a5a5a
          mem := fun _ => 0x5a, flags := X64.undef, df := true, rip := entry, out := [] }
      let lim : Ccam.Limits := ⟨o.budget, 16⟩
      match Direct.run E 100000 s, Direct.runSteps P lim (o.budget + 1) (Ccam.init P) with
      | some (.exit status out), some (r, steps) =>
          if Direct.shown P o r steps = some (out, status) then s!"{status.toNat} {hex out}"
          else "CCAM and the machine differ"
      | some .fault, _ => "fault"
      | _, _ => "no result"
end

def main (args : List String) : IO UInt32 := do
  let count := (args[1]?.bind String.toNat?).getD 0
  let seed := (args[2]?.bind String.toNat?).getD 1
  let random := randomPrograms count seed
  let bad := (fixed ++ edges ++ compares ++ random).filter fun (P, _) => !validate P
  unless bad.isEmpty do
    IO.eprintln s!"{bad.length} programs are not valid CCAM"
    return 1
  match args[0]? with
  | some "capstan" =>
      -- The constants only change one immediate each, so one pair for each operator is enough here.
      let n := edge.size * edge.size
      let some' := ((edges ++ compares).zipIdx.filter fun (_, i) => i % n = n - 5).map (·.1)
      IO.print (compilerHeader ++ builders ++ compilerHelpers)
      for ((P, lim), n) in (fixed ++ some' ++ random).zipIdx do
        IO.println ""
        for l in testCap n P lim do IO.println l
      return 0
  | some "evaluator" =>
      let n := edge.size * edge.size
      let some' := ((edges ++ compares).zipIdx.filter fun (_, i) => i % n = n - 5).map (·.1)
      IO.print (evaluatorHeader ++ builders ++ evaluatorHelpers)
      for ((P, lim), n) in (fixed ++ some' ++ random).zipIdx do
        IO.println ""
        for l in evaluatorCap n P lim do IO.println l
      for (f, n) in (faulty (4 * count) seed).zipIdx do
        IO.println ""
        for l in refusedCap n f do IO.println l
      return 0
  | some "hardware" =>
      let dir : System.FilePath := args.getD 3 "."
      for ((P, lim), n) in (fixed ++ edges ++ compares ++ random).zipIdx do
        IO.FS.writeFile (dir / s!"{n}.s") (hardware P lim)
        IO.println (modelResult P lim)
      return 0
  | some "direct" =>
      let n := edge.size * edge.size
      let some' := ((edges ++ compares).zipIdx.filter fun (_, i) => i % n = n - 5).map (·.1)
      IO.print (directHeader ++ builders ++ directHelpers)
      for ((P, o), n) in (directPrograms (some' ++ random)).zipIdx do
        IO.println ""
        for l in directCap n P o do IO.println l
      return 0
  | some "direct-files" =>
      let dir : System.FilePath := args.getD 3 "."
      for ((P, o), n) in ((directPrograms (edges ++ compares ++ random)).filter
          fun (P, o) => taken P o).zipIdx do
        IO.FS.writeBinFile (dir / s!"{n}") ⟨((Direct.elf P o).map fun b => UInt8.ofNat b.toNat).toArray⟩
        IO.println (directResult P o)
      return 0
  | _ =>
      IO.eprintln "usage: CompilerOutputCheck (capstan | evaluator | direct) COUNT SEED, or (hardware | direct-files) COUNT SEED DIR"
      return 2
