# The route to a proof that the native compiler is correct

This page says what "the compiler is correct" will claim, what is proved today, what each remaining
piece rests on, and the order of work. It adds no decision. The proof of record stays HOL, and Lean
stands beside it ([RFC section 22, D1 and D4](NATIVE-COMPILER-ARCHITECTURE-RFC.md)).

**Today no theorem covers the production compiler.** `compiler/native.cap` goes from the checked
source tree to machine code and does not pass through CCAM. The theorems below are about the scalar
path beside it, and about models.

## 1. The claim

> For every program that the compiler accepts, every input and every setting of the limits: if the
> executable file it writes is started, then what the program outputs, and how it ends, is something
> that the meaning of the source program allows. If it cannot go on, it stops with a declared stop
> (a failed check, or a limit reached), after a prefix of the allowed output, and never carries on
> with a wrong value.

It splits into four statements, each proved for itself and then joined:

| | From | To | Statement |
|---|---|---|---|
| S1 | source text | checked tree | The lexer, parser and checker accept only programs with a meaning, and give the tree of that text. |
| S2 | checked tree | CCAM | The lowering keeps the meaning. |
| S3 | validated CCAM | machine code | The native code keeps the meaning, with the runtime and the collector. |
| S4 | machine code | the file that runs | The bytes and the ELF file decode to that code, and `_start` sets up what S3 assumes. |

S1 to S4 are about the algorithms. One more statement makes them about the compiler that runs:

* **S5.** The compiler's own executable computes those algorithms. The compiler is a Capstan program,
  so this follows from S1 to S4 applied to its own source, once that is proved to compute them (D7).

**What stays assumed,** and is named in every theorem's document: the processor does what the model
of x86-64 says; Linux loads the file and answers system calls as modelled; memory holds what was
written; and the proof checkers (the HOL kernel with its independent replay, and Lean's kernel) are
right. Time, power and side channels are outside the claim.

## 2. What is proved

| Piece | In Lean | In HOL |
|---|---|---|
| Meaning of CCAM v0.1 (whole numbers, true and false, calls, limits) | `Ccam.lean`; the evaluator's own source is proved to follow it, given that it returns | a model of one frame, without calls (`lib/hol/ccam.cap`) |
| Source to CCAM | for scalar programs, a meaning, a relation between source and instructions, and that related programs do the same; not yet the lowering's own function ([LEAN-LOWERING-PROOF.md](LEAN-LOWERING-PROOF.md)) | a placement relation for a subset, not yet the lowering's own function ([CCAM-CORRESPONDENCE.md](CCAM-CORRESPONDENCE.md)) |
| CCAM v0.1 to x86-64 instructions | every valid program ([LEAN-COMPILER-PROOF.md](LEAN-COMPILER-PROOF.md)) | expressions, statements and one function of an earlier source subset (theorems 1 to 6) |
| The scalar emitter's own code (`ccam_native_x64.cap`) | its source writes the assembly of the proved compiler, given that it returns; `_start` and the exit code as text only | tested, not proved |
| CCAM v0.1 to the bytes of a program file (`ccam_direct_elf.cap`) | whenever the backend's own source returns `ok`, a process started from its bytes ends with the result that the program means, for every valid program ([LEAN-COMPILER-PROOF.md](LEAN-COMPILER-PROOF.md)) | nothing |
| Instructions to bytes | for that backend, by its own decoder | the encoding of the model's code; for one function of one program the bytes are proved equal to the production compiler's ([the record](../../verification/artifacts/a871/EVIDENCE.json)) |
| Memory, strings, structs, lists, the collector | models of parts, joined to no compiler | nothing |
| Actors, files, network | nothing | nothing |

## 3. What is left, in order

Sizes are relative: S is about the size of the evaluator proof's smaller parts, L is larger than all
that is proved today.

| Step | What it proves | Rests on | Size | Lane |
|---|---|---|---|---|
| 0 | The machine code record is about today's compiler, and a check keeps it so | nothing | done with this page | Lean proofs |
| 1 | The scalar emitter's own source (`verification/ccam_native_x64.cap`) gives what the proved `compile` gives | nothing | done: `emitter_correct`, given that the emitter returns | Lean proofs |
| 2 | The direct route (`verification/ccam_direct_elf.cap`) down to the bytes of the file: decoding, `_start`, the result record, the exit status. It needs no assembler or linker | 1's method; contracts I03 and I06 | done: `direct_backend_correct`, given that the backend returns. The start-up check that the command line adds is left | Lean proofs |
| 3 | The reader of CCAM files gives the program that the file says, and the validator always returns | the G2 thread's decoder | S; the validator is done: `validator_answers` | Lean proofs, with G2 |
| 4 | The scalar lowering's own source keeps the meaning. With 1 to 3: **a theorem from scalar source to a running file** | a Lean meaning for scalar source, compared with HOL's | M; the meaning and `program_works` are done, the lowering's own source is left | Lean proofs |
| 5 | A Lean meaning for all of CCAM v0.2-M, tied to its evaluator as v0.1's is | the profile being frozen (step 2 of the [migration plan](CCAM-V02-MIGRATION-PLAN.md), #1398) | L | Lean proofs, reviewed by CCAM |
| 6 | The lowering of the whole language keeps the meaning | 5, #1398 | L | Lean proofs, with CCAM |
| 7 | `native.cap` compiles from validated v0.2-M. **This is building, not proving** | #1398 | L | CCAM (migration step 3) |
| 8 | The production emitter keeps the meaning, with the memory layout, the runtime (`rt.cap`) and the collector | 5, 7, and the memory promise in contract I04 | L, the largest | Lean proofs |
| 9 | Actors, files and network, each against its own versioned profile | those profiles, not yet written | L | later |
| 10 | The lexer, parser and checker (S1), and the compiler compiled by itself (S5) | 6 and 8 | L | later |

Steps 1 to 4 need nothing from step 7; 1 and 2 are done. Steps 5 and 6 can start while step 7 is
built. Step 8 cannot: proving today's direct path would be thrown away when step 7 replaces it.

**HOL.** A claim that the production compiler is proved needs the theorem of record in HOL (D1), and
the switch of the default needs D8. Lean goes first here because a wrong statement shows there
sooner. Each finished step is then restated and proved in HOL before it counts for D8. Under D2 the
HOL route derives the emitter's code from its definition instead of proving existing code; steps 1, 2
and 8 prove existing code. Which of the two the production emitter takes must be settled before step
8 starts.

## 4. Rules for each step

* The theorem is about the source file that runs, read into Lean as a syntax tree, and a test fails
  when file and tree differ. A theorem about a model alone says so.
* Its document lists what is not proved.
* Before a statement is proved, it is run against the real program on many inputs, so that a false
  one is found cheaply.
* A step says "for every valid program", or names the subset. It never says "verified" without that.
