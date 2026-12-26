import CapstanVerification.Compiler.Example

/-!
Compare the Lean compiler of `CapstanVerification/Compiler/Compile.lean` with two things that are
outside the proof. `check_compiler_output.py` runs both.

* `capstan COUNT SEED` prints a Capstan test, to put beside `verification/ccam_native_x64.cap`.
  It builds each CCAM program, runs the real emitter on it and compares the assembly text of every
  function, labels included, with what the Lean compiler gives.
* `hardware COUNT SEED DIR` writes each compiled program as an assembly file in `DIR`, and prints
  for each the exit stub and the `rax` that the Lean x86-64 model ends with. Running the files
  compares the model with a processor.

`COUNT` is the number of random programs added to the fixed ones.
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

def testCap (n : Nat) (P : Program) (lim : Ccam.Limits) : List String :=
  [s!"test \"Lean compiler output, program {n}\" " ++ "{",
   "    List<CCAMFunction> fns = new List<CCAMFunction>();"] ++
  P.funcs.flatMap (fun f =>
    ["    {",
     s!"        CCAMFunction f = add_function(fns, \"{f.name}\", {f.paramCount}, {retName f.retType});"] ++
    f.regTypes.map (fun t => s!"        f.register_types.push({tyName t});") ++
    (f.code.zipIdx.flatMap fun (i, pc) => (instrCap pc i).map ("        " ++ ·)) ++ ["    }"]) ++
  ["    List<string> want = new List<string>();"] ++
  (paragraphs (text P)).map (fun l => s!"    want.push(\"{"\\n".intercalate l}\");") ++
  [s!"    assert(same_code(fns, {P.entry}, {lim.maxSteps}, {lim.maxDepth}, want));", "}"]

def helpers : String := r#"// Generated by verification/lean/CompilerOutputCheck.lean. Do not edit.
//
// Each test builds a CCAM program, compiles it with ccam_x64_emit_linux_elf, and compares the
// assembly of its functions with the output of the compiler that is proved correct in Lean.
import "ccam_native_x64.cap";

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

// The emitter writes movabsq for a constant that may need 64 bits and movq otherwise. The Lean
// model has one instruction for both, and prints movq.
string plain(string line) {
    string wide = "    movabsq ";
    if (line.len() > wide.len() && line.slice(0, wide.len()) == wide) {
        return "    movq " + line.slice(wide.len(), line.len());
    }
    return line;
}

// The functions are the lines after _start, which ends at the first jump to the exit, up to the
// first exit stub.
bool same_code(List<CCAMFunction> fns, int entry, int max_steps, int max_depth, List<string> blocks) {
    CCAMNativeResult native = ccam_x64_emit_linux_elf(fns, entry, max_steps, max_depth);
    if (!native.ok) {
        print(native.error);
        return false;
    }
    List<string> want = lines_of(join(blocks, "\n"));
    List<string> lines = lines_of(native.assembly);
    int at = 0;
    while (at < lines.len() && lines[at] != "    jmp .Lcap_exit") { at += 1; }
    if (at == lines.len() || lines[at - 1] != "    movq %rax, %rdi") { return false; }
    at += 1;
    for (int i = 0; i < want.len(); i += 1) {
        if (at + i >= lines.len() || plain(lines[at + i]) != want[i]) {
            print("line " + int_to_str(i) + ": Lean has " + want[i]);
            return false;
        }
    }
    at += want.len();
    return at + 1 < lines.len() && lines[at] == ".text" && lines[at + 1] == ".Lcap_trap_overflow:";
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
      IO.print helpers
      for ((P, lim), n) in (fixed ++ some' ++ random).zipIdx do
        IO.println ""
        for l in testCap n P lim do IO.println l
      return 0
  | some "hardware" =>
      let dir : System.FilePath := args.getD 3 "."
      for ((P, lim), n) in (fixed ++ edges ++ compares ++ random).zipIdx do
        IO.FS.writeFile (dir / s!"{n}.s") (hardware P lim)
        IO.println (modelResult P lim)
      return 0
  | _ =>
      IO.eprintln "usage: CompilerOutputCheck (capstan COUNT SEED | hardware COUNT SEED DIR)"
      return 2
