# The CCAM evaluator's source, proved to follow the model in Lean

`verification/ccam_core.cap` and `verification/ccam_calls.cap` hold the evaluator for the Capstan Core
Abstract Machine (CCAM v0.1), written in Capstan. `CapstanVerification/Compiler/Ccam.lean` holds the
Lean model of the same machine, which the [compiler proof](LEAN-COMPILER-PROOF.md) is about. This page
says what is proved about the two together, what is still trusted, and how to check it.

It is additional evidence for the G2 candidate `fa12dbf5`. It does not replace the tests or the HOL
proofs, and it does not by itself change the status of any requirement.

## How the theorem is about the real source

1. `verification/lean/source_export.cap` reads the evaluator with the compiler's own lexer and parser,
   and writes its functions as syntax trees in `Source/EvaluatorSource.lean`. It takes
   `ccam_call_machine_step` and every function that it reaches, 20 in all. It refuses any construct it
   does not know.
2. `Source/Lang.lean` gives the trees a meaning, from the specification.
3. The theorems are about those trees under that meaning.

The generated file records the git blob ids of the two source files. `tests/run.sh` writes the trees
again and fails if they or the ids differ, so the theorems cannot be left behind by a change to the
evaluator. After a change, run `check_evaluator_source.py --write` and `lake build`: the build fails in
the proofs that the change affects.

## What is proved

The files are in `verification/lean/CapstanVerification/Source/`.

| Theorem | Statement |
|---|---|
| `call_machine_step_refines` | For every valid program, and every machine that stands for a state of the model, one call of `ccam_call_machine_step` does exactly what the model's `step` does. |
| `drive_refines` | So does a whole run: `while (!machine.halted) { ccam_call_machine_step(machine); }`. |
| `evaluator_refines` | From the first machine, that loop ends, with the outcome the model gives. |
| `Drive.unique` | It ends in one way only. |
| `compiled_as_evaluated` | The machine code of the Lean compiler stops and shows the outcome that the evaluator's source ends with. |

The step limit must be below 2^63 - 2, and the depth limit and the sizes below 2^63; the evaluator
itself allows far less. An outcome is the value returned, or the trap with its reason, function name and instruction. The
theorems also say that the evaluator never overflows an integer, divides by zero, or uses an index
outside a list while it does this.

### By requirement

The numbers are those of the G2 acceptance matrix.

| Requirement | Theorems |
|---|---|
| R03.01 Addition traps on overflow | `arith_refines` with `.add` |
| R03.02 Subtraction and multiplication trap on overflow | `arith_refines` with `.sub`, `.mul` |
| R03.03 The least integer divided by -1 traps | `arith_refines` with `.div` |
| R03.04 The least integer modulo -1 is 0 | `arith_refines` with `.rem` |
| R03.05 A zero divisor traps | `arith_refines` with `.div` and with `.rem` |
| R03.06 The exact result is kept (inside the evaluator) | `machine_step_refines`, `retInt_run` |
| R03.07 Uninitialised reads trap, destinations are typed | `read_int_run`, `read_bool_run`, `write_int_run`, `write_bool_run`, `registers_create_run` |
| R03.08 Arguments are read left to right, then depth is checked | `call_run` |
| R03.09 A return pops and writes in one step | `retInt_run`, `retBool_run`, `retVoid_run` |
| R03.10 The reason of an explicit trap is kept | `machine_step_refines`, `call_trap_run` |
| R05.01 A trapping instruction counts, the limit stops before the next | `call_fetch`, `machine_step_refines` |
| R05.02 Call depth counts the entry frame | `call_run`, `layout_rep` |

`arith_refines` holds for every pair of 64-bit operands.

## What is not proved

* **Creating the machine.** `ccam_call_machine_create` validates a program, copies it and sets up the
  first frame. The theorems start from the heap that `layout` in `Source/Layout.lean` describes. That
  the two agree is tested, not proved.
* **The validator.** The theorems assume a program that is valid by CCAM.md section 3.1. That
  `ccam_validate_multi_function` accepts only such programs is a separate piece of work (P3).
* **Byte output and memory regions.** `EMIT_BYTES` and the memory operations are not in v0.1. The
  theorems cover a machine with no open region, which is the only kind a v0.1 program has.
* **The JSON decoder** and everything else before the machine is created.

The evaluator has one trap that the model has not: `frame_identity_exhausted`, after about 2^63 calls.
The theorems show that no run reaches it, because the step limit is smaller.

## What is trusted

* The compiler's lexer and parser, and `source_export.cap`, which writes the trees.
* The meaning in `Lang.lean`. It says that arithmetic is exact and stops the program outside 64 bits,
  that division by zero and an index outside a list stop it, and that structs and lists are shared by
  reference. It leaves out running out of memory and running out of stack. It is tested against
  Capstan, field for field, on whole runs.
* That the Capstan compiler and runtime do what that meaning says.
* Lean's kernel and its standard axioms (`propext`, `Classical.choice`, `Quot.sound`).

## Check it

With the toolchain in `verification/lean/lean-toolchain`:

```sh
cd verification/lean
lake build CapstanVerification --wfail
lake env lean AxiomAudit.lean
python3 check_evaluator_source.py
python3 check_evaluator_source.py --lean --count 100 --seed 1
```

The third command needs only `bin/capstan`. It also changes a copy of the evaluator in several places
and fails unless each change is noticed.

The last command tests what the theorems take for granted. For each program it compares, field by
field, the machine that `ccam_call_machine_create` makes with `layout`, and the machine at the end of a
run in Capstan with the one that the Lean meaning gives. `verification/ccam_lean_evaluator_tests.cap` is
a small committed set of these, which `tests/run.sh` runs without Lean.
