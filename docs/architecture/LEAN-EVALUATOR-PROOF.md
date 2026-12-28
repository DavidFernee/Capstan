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
   `ccam_call_machine_step`, `ccam_validate_multi_function`, `ccam_call_machine_create` and every
   function that they reach. It refuses any construct it does not know. It takes the code generator,
   `ccam_x64_emit_linux_elf`, too; the [compiler proof](LEAN-COMPILER-PROOF.md) says what is proved of it.
2. `Source/Lang.lean` gives the trees a meaning, from the specification.
3. The theorems are about those trees under that meaning.

The generated file records the git blob ids of the source files. `tests/run.sh` writes the trees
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
| `validator_sound` | If `ccam_validate_multi_function` returns and accepts a program, the program is valid in the model (`Valid`, CCAM.md section 3.1). It does not change the program. |
| `validator_answers` | `ccam_validate_multi_function` always returns, for every list of functions, valid or not: its loops end, no integer overflows and no index is outside its list. With `validator_sound`: it always answers, and what it accepts is valid. |
| `copy_function_ok` | If `ccam_copy_function` returns, what it returns is a true copy, made of new records. |
| `create_sound` | If `ccam_call_machine_create` returns and accepts, the program is valid and the machine stands for the model's first state under the limits asked for. |
| `evaluator_sound` | From the caller's records: if `ccam_call_machine_create` returns and accepts, the loop on its machine ends, with the outcome that the model gives. That the program is valid is a conclusion here, not an assumption. |

The step limit must be below 2^63 - 2, and the depth limit and the sizes below 2^63; the evaluator
itself allows far less. An outcome is the value returned, or the trap with its reason, function name and instruction. The
theorems on steps and runs also say that the evaluator never overflows an integer, divides by zero, or
uses an index outside a list while it does this.

### Limits of the theorems on the validator and on creating the machine

* **Creating the machine: "if it returns".** The validator is proved to return always. The rest of
  `ccam_call_machine_create`, which copies the program and makes the machine, is not. A program that is
  stopped there never runs, so this is not needed for safety.
* **The validator is given records of the right shape:** functions whose fields and lists are there,
  with values of their types, as Capstan's checker makes sure. A literal has fewer than 2^63 - 1 bytes. That
  the computer has the time and the memory is not part of the meaning.
* **They go one way.** An accepted program is valid. That every valid program is accepted is not
  proved, and is not true: the evaluator also limits sizes. Which programs are refused, and with which
  error, is tested.
* **They assume two things of the records** (`Plain` in `Source/Decode.lean`): that no instruction is
  `EMIT_BYTES`, which the validator accepts but CCAM v0.1 does not have, and that every constant is a
  64-bit integer, which holds for every `int` in Capstan.
* **They start from well-typed records** (`ProgIs` in `Source/Sites.lean`): every field holds a value of
  its declared type, which the Capstan compiler's type checker ensures. The records may share lists.

### The older model of one function

`CapstanVerification/Machine.lean` holds an older Lean model: one function, no calls, a step budget. Its
own theorems are part of the candidate. `Compiler/OneFrame.lean` proves that it and the model of whole
programs are the same machine on the programs that both can express.

| Theorem | Statement |
|---|---|
| `step_same` | One `budgetedMachineStep` and one `step` give the same registers, step count and value, or the same trap at the same instruction, under the same step limit. |
| `runs_same` | So a whole run ends in the same way in both. |
| `ofValid` | Every valid program whose entry function makes no call, and whose last instruction does not go on to the next, is a program of `Machine.lean`. |
| `toCcam` | Every program of `Machine.lean` is a function of the model of whole programs. The run theorem needs its entry to be instruction 0. |
| `evaluator_follows_machine` | For such a program, if the evaluator's source accepts it, its loop ends as `Machine.lean` says. |

Two limits. `Machine.lean` has a closed list of reasons for an explicit trap, where the evaluator has a
string, so the string itself is not compared there. `Machine.lean` asks that the last instruction ends or
jumps even where it cannot be reached, which validation does not ask. The other older modules
(`MultiFrame.lean`, `IntegratedMachine.lean`), which describe calls and returns one at a time, are not
linked.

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

* **That the creation of the machine always returns,** and that it and the validator accept every valid
  program within the limits. See above.
* **Byte output and memory regions.** `EMIT_BYTES` and the memory operations are not in v0.1. The
  theorems cover a machine with no open region, which is the only kind a v0.1 program has.
* **The JSON decoder** and everything else that makes the records of a program.

The evaluator has one trap that the model has not: `frame_identity_exhausted`, after about 2^63 calls.
The theorems show that no run reaches it, because the step limit is smaller.

## What is trusted

* The compiler's lexer and parser, and `source_export.cap`, which writes the trees.
* The meaning in `Lang.lean`. It says that arithmetic is exact and stops the program outside 64 bits,
  that division by zero and an index outside a list stop it, and that structs and lists are shared by
  reference. It also gives a meaning to strings (length, characters, equality, joining) and to maps
  from strings, which the validator uses. It leaves out running out of memory and running out of stack. It is tested against
  Capstan, field for field, on whole runs, and on what the validator says of programs with a fault.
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
run in Capstan with the one that the Lean meaning gives. It also puts a fault in four times as many
programs and compares the validator's answer, with its error, in Capstan and in Lean. These runs show
too that the theorems on accepted programs are about something: programs are accepted. `verification/ccam_lean_evaluator_tests.cap` is
a small committed set of these, which `tests/run.sh` runs without Lean.
