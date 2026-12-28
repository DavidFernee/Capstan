# The CCAM to x86-64 compiler, proved correct in Lean

The Lean package `verification/lean` proves that a compiler from the Capstan Core Abstract Machine
(CCAM v0.1) to x86-64 is correct for every valid program. This page says what the theorem states,
what it leaves out, and how to check it.

[LEAN-EVALUATOR-PROOF.md](LEAN-EVALUATOR-PROOF.md) says how the CCAM model used here is tied to the
source of the CCAM evaluator.

It stands beside the HOL proofs in `lib/hol`, which remain the proof of record
([RFC section 22, decision D4](NATIVE-COMPILER-ARCHITECTURE-RFC.md)). The Lean text was written from
[CCAM.md](CCAM.md) and the Intel instruction descriptions, not translated from the HOL.

## What is proved

The files are in `verification/lean/CapstanVerification/Compiler/`.

| Theorem | Statement |
|---|---|
| `compile_correct` | If CCAM runs a program to an outcome, the compiled code stops and shows that outcome. |
| `compile_refines` | However the compiled code ends, the outcome it shows is CCAM's. |
| `compile_terminates` | The compiled code always stops. |
| `compile_never_faults` | It never touches memory outside its stack, uses an undefined flag, makes `idiv` fault, or jumps outside its code. |
| `cmp_lt`, `cmp_le`, `cmp_eq` | The Lean restatement of key theorem T1: the flags after `cmp` give the signed comparison. |
| `factorial_compiled` | A recursive program meets every hypothesis, and its compiled code returns 120. |

They cover every CCAM v0.1 instruction, calls and recursion, every trap, and the step and depth
limits. A normal end shows the full 64-bit result in `rax`. A trap shows which check failed, by the
exit stub the code reaches.

## The emitter's own source

These theorems are about `compile`, a function in Lean. `emitter_correct`, in `Source/Emitter.lean`, joins
it to the Capstan program that writes the assembly, `ccam_x64_emit_linux_elf` in
`verification/ccam_native_x64.cap`. That source is read into Lean as a syntax tree, in the same way as
[the evaluator's](LEAN-EVALUATOR-PROOF.md).

> Given records that hold a CCAM v0.1 program, whenever the emitter returns and answers `ok`: the program is
> valid; the assembly is the start-up text, the lines of the program and the closing text; those lines
> assemble to `compile` of the program; and with the stack that the file reserves, that machine code stops
> and shows the outcome that CCAM gives.

| Theorem | Statement |
|---|---|
| `emit_instruction_ok` | One call of `ccam_x64_emit_instruction` that answers `true` writes the lines of that instruction. |
| `emit_function_ok` | The same for `ccam_x64_emit_function`: the frame, the cleared flags, the parameters and the instructions. It also refuses more than six parameters. |
| `emit_ok` | The whole file, `fileText`, character by character, with the checks that come before it. |
| `resolve_lines` | With each label standing for its position, the lines are the instructions of `compile` after the first eight. |
| `lines_placed`, `labels_once`, `Lab.text_inj` | Each label's position is where the file defines it, it is defined once, and no two labels of the program are written the same way. |

It assumes two things of the records, as the evaluator's theorems do (`Plain`): no `EMIT_BYTES`, and 64-bit
constants. The first eight instructions of `compile` are the model's own call of the entry function and
its exit stubs; `_start` and the closing text do that work in the file, and the link between them is a
limit below.

## The direct route, down to the program file

`verification/ccam_direct_elf.cap` writes a Linux program file itself, without an assembler or a linker.
The files in `Compiler/Direct/` follow it to the bytes. `elf P o` is the file for the program `P`, described in
Lean, and these theorems say what a process started from it does.

| Theorem | Statement |
|---|---|
| `elf_correct` | If CCAM runs a program to an outcome in some number of steps, the process ends and shows that outcome and that number. |
| `elf_refines` | However the process ends, it shows CCAM's outcome. |
| `elf_terminates`, `elf_never_faults` | It always ends, and never faults: no access outside the stack, no byte that is not an instruction of the file, no undefined flag, no fault in `idiv`. |
| `load_header` | The model of the loader accepts the file and starts it at its first instruction. |
| `factorial_file`, `started_exists` | A recursive program meets every hypothesis, and every such file can be started. |

*Shows* means: the bytes on descriptor 3 are the result record (or the bare 8 bytes of the value) and the
status is 0 or the trap's own; or the kernel did not take the whole record, and the status says so (76 or
77). The record holds the value, or the trap's number, function, instruction and reason, and the steps.

The machine here fetches **bytes**: `decode` reads each instruction from the file, and every jump and call
is a four-byte distance. The hypotheses are:

* the program is valid, and is one that the backend takes (`Taken`): no path reads a register before it is
  written, nothing calls the entry function, a frame has at most 15 registers when there are calls and 256
  when there are none, and the step limit is below 2^31;
* the file is loaded as Linux loads it (`Started`), with 3,184 bytes free below the stack pointer. The other
  registers, the flags and the stack's contents may be anything.

**The backend's own source writes that file.** `ccam_direct_elf.cap` and the files it uses for number
fields, distances, linking and the header (`native_binary_fields.cap`, `native_rel32.cap`,
`native_link_model.cap`, `native_elf64.cap`) are read into Lean as syntax trees, and
`Source/DirectTop.lean` joins the two halves:

> Given records that hold a CCAM v0.1 program, whenever `ccam_direct_elf_with_record` returns and answers
> `ok`: the program is valid, and a process started from the bytes it gives ends with the outcome and the
> number of steps that CCAM gives, and in no other way.

| Theorem | Statement |
|---|---|
| `direct_backend_correct` | The statement above. |
| `direct_ok` | If the answer is `ok`, the program is valid and one the backend may take, and the bytes are `elf P o`. |
| `profile_ok` | A function that `ccam_direct_profile` accepts never reads a register before it is written, on any path. |
| `round_ok`, `func_ok` | One turn of the loop over the instructions, or over the functions, writes the code of that instruction or function, with every label where `elf` has it. |
| `link_ok` | If the linker succeeds, the labels have different numbers and every distance leads to its label. |
| `elf_image_ok` | The header is right for the length of the code. |

It assumes three things of the records: no `EMIT_BYTES`, 64-bit constants, and function names whose
characters are single bytes, because Lean's reading of the source takes text as characters where Capstan
has bytes. Trap reasons need no such assumption: the validator checks them.

Its limits, beside those below:

* **If it returns.** The theorem says what an answer of `ok` means. That the backend always returns, and
  that it takes every program that it should, is tested, not proved.
* **The start-up check.** The command line puts a check of the process in front of the program
  (`tools/ccam_startup_x64.hex`) and starts there. The theorem is about the file without it.
* **The model of the processor and of Linux.** Both are readings of their manuals. `write` may refuse, or take
  fewer bytes than it was given. Signals, other threads and a stack that cannot grow are outside the model.

## What `compile_correct` assumes

The hypotheses are the ones the emitter checks or sets up. `emitter_correct` derives the first and the
third, and proves that the stack the file reserves is enough for the second. It takes the rest, and that
the code fits in 2^64 places, as facts about the machine that runs the file:

* the program is valid by CCAM.md section 3.1, and no function takes more than six arguments;
* the stack holds `max_depth` frames of the largest size, below 2^64 and 8-byte aligned;
* the step and depth limits are below 2^63;
* the counters start as `_start` leaves them. Other registers and all memory may hold anything.

## What is not proved

* **That the emitter returns.** `emitter_correct` says what the answer is when there is one. That the
  emitter always returns, and accepts every program within the limits, is tested, not proved.
* **The assembler.** Code is a list of instructions. That the GNU assembler reads each line of text as
  the instruction it stands for is not proved, nor are the linker and the loader.
* **`_start` and the exit.** Mapping the stack, setting up signals, turning a result into an exit
  status (0 to 255) and the status number of each stub are outside the model. Their text is proved to
  be `startText`, `callText` and `endText`; what that text does is not.
* **Byte output.** `EMIT_BYTES` belongs to [CCAM-IO.md](CCAM-IO.md), not to v0.1.
* **Where a trap happened.** CCAM records the function, the instruction and the reason. The native
  code keeps only the kind of trap, so the theorem says only that.
* **Capstan source to CCAM.** That step has its own HOL proof work.
* **The production native compiler**, which does not go through CCAM yet.

The x86-64 model is a reading of the manual. It is tested against a processor, not proved.

## Check it

With the toolchain in `verification/lean/lean-toolchain`:

```sh
cd verification/lean
lake build CapstanVerification --wfail
lake env lean AxiomAudit.lean
python3 check_compiler_output.py
```

The theorems use only Lean's standard axioms (`propext`, `Classical.choice`, `Quot.sound`).

`check_compiler_output.py` tests what the theorems take for granted:

* it compares the whole file that the emitter gives for each program, built and run by Capstan, with the
  file that `emitter_correct` describes and with what Lean's meaning of the emitter's source gives. So the
  emitter does answer `ok` on these programs, and Lean reads its source as Capstan runs it;
* it assembles and runs each program, and compares the exit stub and all 64 bits of `rax` with the
  model.

The programs are a fixed set, which includes each arithmetic operator on 625 pairs of edge values,
and random valid programs. `--count` and `--seed` choose more.

For the direct route it compares every byte of the program files with `elf` (or that both refuse), and runs
the files on Linux: the status and the bytes on descriptor 3 must be those of the model, and CCAM's.
`--direct-only` runs only this part.

`verification/ccam_lean_compiler_tests.cap` is a small committed set of the first comparison, which
`tests/run.sh` runs without Lean, and `verification/ccam_lean_direct_tests.cap` is the same for the direct
route. `tests/run.sh` also fails if the emitter's source and the tree in Lean
differ. After a change to the emitter run `check_evaluator_source.py --write` and `lake build`, which stops
at the proofs that the change affects; repair them and `Compile.lean`, then run
`check_compiler_output.py --write`.
