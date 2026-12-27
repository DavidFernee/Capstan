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

`verification/ccam_lean_compiler_tests.cap` is a small committed set of the first comparison, which
`tests/run.sh` runs without Lean. `tests/run.sh` also fails if the emitter's source and the tree in Lean
differ. After a change to the emitter run `check_evaluator_source.py --write` and `lake build`, which stops
at the proofs that the change affects; repair them and `Compile.lean`, then run
`check_compiler_output.py --write`.
