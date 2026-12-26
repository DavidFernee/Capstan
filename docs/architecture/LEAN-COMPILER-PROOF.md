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

The hypotheses are the ones the emitter checks or sets up:

* the program is valid by CCAM.md section 3.1, and no function takes more than six arguments;
* the stack holds `max_depth` frames of the largest size, below 2^64 and 8-byte aligned;
* the step and depth limits are below 2^63;
* the counters start as `_start` leaves them. Other registers and all memory may hold anything.

## What is not proved

* **The emitter itself.** The theorem is about `compile` in `Compile.lean`, a Lean function that
  follows `verification/ccam_native_x64.cap`. That the two give the same assembly is tested, not
  proved.
* **The machine code bytes.** Code is a list of instructions. The assembler, the linker and the
  loader are trusted.
* **`_start` and the exit.** Mapping the stack, setting up signals, turning a result into an exit
  status (0 to 255) and the status number of each stub are outside the model.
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

`check_compiler_output.py` tests the first and the last limit above:

* it compares the text that the emitter gives for each program with the text of the Lean compiler's
  output, labels included;
* it assembles and runs each program, and compares the exit stub and all 64 bits of `rax` with the
  model.

The programs are a fixed set, which includes each arithmetic operator on 625 pairs of edge values,
and random valid programs. `--count` and `--seed` choose more.

`verification/ccam_lean_compiler_tests.cap` is a small committed set of the first comparison, which
`tests/run.sh` runs without Lean. If the emitter changes, that test fails: change `Compile.lean` to
match, repair the proof, and run `check_compiler_output.py --write`.
