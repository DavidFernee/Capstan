# CCAM v0.2-M migration plan: steps 2 and 3 of RFC Amendment 1

**Status:** plan, written on 13 December 2026 by the review session's CCAM sub-agent after step 1
(decision 1 of 13 December, `DECISIONS-2026-12-13.md`). It extends nothing: where the language
has something the profile lacks, this document lists it as a question for the project owner
(§6). [CCAM-V02-MANAGED.md](CCAM-V02-MANAGED.md) remains the authority, and
[CCAM-V02-VALIDATOR.md](CCAM-V02-VALIDATOR.md) records how step 1 reads it.

## 1. The three steps

RFC §21.3, as approved:

1. **v0.2-M validator and evaluator in Capstan, with conformance vectors.** These are pull
   requests #1095–#1098 (§2).
2. **Source lowering for the whole language.** Acceptance: the compiler itself, lowered to v0.2-M
   and run in the evaluator, produces output identical to the C and native builds.
3. **`compiler/native.cap` lowers from validated v0.2-M.** It keeps its encoder, ELF writer,
   runtime and collector, adds per-program differential checks against the evaluator, and
   preserves the native fixpoint.

Native optimisation (the stages of `NATIVE-OPTIMISATION-TRACK.md`, designed in #1091) builds its
SSA form from validated CCAM and starts after step 3.

## 2. Where step 1 stands

| PR | Contents |
|---|---|
| #1095 | Closed schema (`ccam-v0.2-m.schema.json`) and the structural validator (`verification/ccam_m.cap`) |
| #1096 | Reference evaluator: values, frames, heap, effects and trace, the exact heap envelope, determinism, and v0.1 programs compared with the v0.1 call machine (M-SUB-01) |
| #1097 | Unobservable collection (M-GC-01), the wiping log, and charge comparison between two programs |
| #1098 | The independent label checker (M-LABEL-01) and the secret vectors (M-SECRET-01, wiping) |

Step 1 is complete for everything the profile decides. Everything it does not decide is rejected
(`undecided:<question>`): variant-group dispatch, `relabel`, intrinsics, `unbox`, `ref_same`,
partial records, globals, and most effects (questions Q-V1 to Q-I1 in `CCAM-V02-VALIDATOR.md`
§4). Those questions block much of step 2, because the language needs most of these constructs.
§6 orders them by what they block.

**Charge comparison.** `verification/ccam_m_charges.cap` runs two validated programs on one input
and reports:

- whether their behaviour is the same. Trap locations are ignored, since an optimisation may
  move them;
- whether the second uses no more steps and no larger peak reachable size;
- whether the comparison is conclusive, that is, whether either run hit a resource trap.

It is the harness for the optimiser rule proposed in #1091 (Q4): an optimisation may lower the
step and heap charges, never raise them. Step 3's per-program differential checks use the same
equivalence, and every optimisation stage after step 3 is checked with it, on the conformance
corpus and on the compiler itself. The profile states no relation between two programs, so this
rule is not yet an obligation of the profile (question P13).

## 3. Step 2: source lowering for the whole language

### 3.1 Acceptance

A driver (`tools/ccam_m_eval.cap`, replacing the v0.1 `tools/ccam_eval.cap`) checks a program
with the compiler's front end, lowers it to a v0.2-M document, validates it and runs it in the
evaluator, with an input record built from the real command line, environment, standard input
and files. Step 2 is accepted when:

1. every module of `compiler/` lowers to a valid v0.2-M program (profile §13);
2. the compiler, run that way on the conformance programs **and on its own sources**, writes the
   same bytes (generated C, and ELF through `native.cap`) and exits with the same status as the C
   build and the native build;
3. the existing conformance corpus (`tests/accept`, `tests/reject`, `tests/native`) gives the
   same output and outcome under the evaluator as under both builds; runtime checks give the same
   message, CWE and status 101 (profile §10).

### 3.2 Inventory: language features against v0.2-M

"Direct" means a v0.2-M construct expresses the feature. "Library" means it lowers to Capstan
library code over records and arrays, as the profile intends. "Blocked" means it waits on a
question.

| Feature (SPEC, DESIGN-MAP) | v0.2-M construct | Status |
|---|---|---|
| `int`, `bool`, `+ - * / %`, comparisons, `&&`/`||`, `if`, loops, calls, recursion | v0.1 instructions | Direct (the v0.1 lowering exists, `verification/ccam_lowering.cap`) |
| Unary `-`, checked `<<` | `sub_i` from 0; `<<` as a checked multiplication loop, or a new instruction | `-` direct; `<<` blocked (P1) |
| `&`, `|`, `^`, `~`, `>>`, `>>>`, `wrapping_*` (38 uses in the compiler, and SHA-256) | none | **Blocked (P1)**: the profile has no bitwise or wrapping arithmetic |
| `string` | `bytes trusted`; `len`, `at`, `slice`, `+`, `==`, `<` map to `bytes_*` | Direct |
| `char_str`, `taint_char` | `bytes_from_byte` (`trusted`, `tainted`) | Direct |
| `int_to_str` | `int_to_bytes` | Direct |
| `join` | Library loop over `bytes_concat` (or `array_copy` into a buffer) | Library |
| `Tainted` | `bytes tainted` | Direct; sources blocked (Q-E1) |
| `Secret`, `secret_eq` | `bytes secret`, `secret_eq` | Direct; `secret_env` admitted; `Secret` being Move is not represented (P7) |
| `Html`, `LogText`, `CsvText` | labels `html`, `log`, `csv` | Labels direct; `log`/`csv` joined to fixed text blocked (Q-L1) |
| `escape_*`, `validate_*` | `relabel` or `intrinsic` | **Blocked (Q-L2, Q-I1)** |
| `print`/`println` (the compiler encodes computed parts) | `write_stdout` of `log` after `escape_log` | Blocked (Q-L2, Q-E2) |
| `stdout_write` (data channel) | `write_stdout` of `trusted` | Direct once Q-E2 says which operation it is |
| `trust()` | audited `relabel` (§4) | Rejected (Q-L3). It is a release-build error already |
| Structs | records; fields `get_field`/`set_field` | Direct |
| `sensitive`, `opaque`, `public` structs | records | Lowered; the protections are **not represented** (P6) |
| `List<T>` | Library record `{array, length}` over `new_array`/`array_copy` | Library |
| `Map<T>` (273 uses in the compiler) | Library hash table over arrays; SipHash key from `random` | **Blocked (P1, Q-E1)**: SipHash needs bitwise and wrapping arithmetic, and the key comes from `random` |
| `T?` of a reference, string or struct | `ref D?`, `bytes L?`, `some`, `branch_none`, `unwrap` | Direct |
| `int?`, `bool?` | `box`, `branch_none`, `unbox` | Blocked (Q-O1: `unbox`) |
| Enums, `match`, `Result<T, E>`, `?` | variant groups, `match_tag` | **Blocked (Q-V1)** |
| Generics | Monomorphised before lowering (V0.5-DESIGN §1) | Direct after monomorphisation (P12) |
| Interfaces and impls | Static calls after monomorphisation | Direct |
| Closures and function types (41 uses of `fn(` in the compiler) | environment records (§3); no indirect call | **Blocked (P2)** |
| Constants (initialised before `main`, in order) | the globals root (§6) | **Blocked (Q-G1)** |
| `assert`, runtime checks | `check` with the diagnostic table | Direct |
| `exit` | `exit` effect | Direct |
| `args()` | `args` capability: `arg_count`, `arg` | `arg` blocked (Q-E1) |
| `read_file`, `read_line`, `read_bytes` | `fs_read`, `in` | Blocked (Q-E1) |
| Path types (`Directory`, `RelPath`, `PathName`), `dir_*`, `host_directory` | none; §8's `read_file(path)` takes a string | **Blocked (P4)** |
| `host_env`/`env_get` (`Environment`) | `env.env` | Blocked (Q-E1, P4) |
| `StandardOutput`, display, shared memory, clock, TCP/UDP, `NetAddress` | none | **Blocked (P4)** |
| `hash`, `hash_verify`, Seachest's built-ins, `os_random_bytes` | intrinsics; `random` | Blocked (Q-I1, Q-E1) |
| `sql_query`, `run` (demonstration sinks) | output effects | Blocked (P5, Q-L5) |
| Sink types: `CSource`, the CSV field/row/file types, `Url`, `NetAddress` | records over byte strings | Lowered as library records; their construction rules are **not validated** (P5) |
| Policies, `Grant<P>`, `authorize`, `protected`, routes | records; `ref_same` for role binding | Lowered; grant unforgeability is **not validated** (P6, Q-R3) |
| Termination checking and budgets (D16) | `check` against counters, or a machine budget | Question (P9) |
| Input labels (D1) and classification levels | none | Question (P8) |
| Concurrency, v0.7 (actors, per-actor heaps, mailboxes with linear credits, deep copy at task boundaries, M:N scheduling) | none | **Blocked (P3)**: needs a new profile |
| Linear and Move types (`Environment`, `Secret`, task handles, `linear struct`) | none | Question (P7) |
| Modules, `export`, `private` | names are module-qualified after linking (§3) | Direct (privacy enforced by the checker only, P6) |
| `test` blocks | a separate entry per test | Driver work |
| `std/regex`, `std/text`, the rest of `lib/std` | library code | Library |

### 3.3 Gaps in detail

- **Actors and concurrency (v0.7).** The profile is sequential: one frame stack, one heap, no
  scheduler, no messages. The v0.7 decisions are actors that never block, an M:N scheduler with a
  heap per actor (D2), deep copy at the boundary (D1), a trap stopping the whole program (D3), and
  mailbox exhaustion made inexpressible by linear credits (D15). Each needs machine state the
  profile lacks: actor identities, mailboxes, per-actor heaps and envelopes, and a deterministic
  schedule for M-DET-01 with the schedule as an input. That is a new profile (§14 of the profile
  forbids adding it to v0.2-M), not a lowering task. The compiler uses no concurrency, so step 2's
  acceptance does not depend on it.
- **Closures.** Environments are records (§3), but the profile has no instruction to call a
  function value. A defunctionalising lowering (one variant group of environment records per
  function type, and a dispatch function per type) would need only `match_tag` and direct calls.
  It is whole-program, it waits on Q-V1, and the choice belongs to the owner (P2).
- **Maps.** Library code over arrays, as the profile decides. SipHash-1-3 needs 64-bit wrapping
  addition, rotation and exclusive or (P1). The per-process key comes from `random` (§9), whose
  label and signature are open (Q-E1). Iteration in insertion order is library code.
- **Secret.** The label, `secret_env`, `secret_eq`, confinement and wiping are done. Still
  missing: Move semantics (P7), the length question (Q-S1), and hashing intrinsics (Q-I1).
- **Tainted labels.** The label and its sink rules are done, but no source of tainted bytes is
  admitted yet: every input effect is open (Q-E1). No sanitiser either: `relabel` and the
  intrinsics are open (Q-L2, Q-I1). Once those are decided, the label checker gains their rules
  and negative vectors.
- **The collector.** The profile's collection is unobservable, and the evaluator models it
  (#1097). The native collector already exists. Step 3 must discharge the profile's §11
  obligations 2–4 for it (§4).
- **Evaluator performance.** The reference evaluator computes the reachable size at every
  allocation, so a run costs O(allocations × heap). That is fine for vectors and impossible for
  the compiler. For step 2 the evaluator needs an amortised envelope that still conforms:
  - while the total of objects allocated since the last collection, plus the reachable size at
    that collection, is at most G, every allocation must succeed, and no check is needed;
  - past that bound, collect, and decide exactly.

  Two further measures are needed: dispatch on integer opcodes instead of strings, and the
  precise mode kept for the vectors and for charge comparison.

### 3.4 Order of work and sizes

Sizes are new or changed lines of Capstan, from the size of comparable code in the repository.
Each step is a stack of small pull requests with vectors, as in step 1.

| # | Work | Waits on | Size |
|---|---|---|---|
| 2.0 | Owner's answers to the blocking questions (§6, first group) | — | — |
| 2.1 | Lowering framework: `ccam_lowering.cap` emits v0.2-M documents; scalar parity with the v0.1 lowering, checked by M-SUB-01 through the lowering | — | 800 |
| 2.2 | Evaluator performance: integer dispatch, the amortised envelope, driver `tools/ccam_m_eval.cap` | — | 900 |
| 2.3 | Strings and literals, runtime checks with the diagnostic table and the exact source messages | — | 1,200 |
| 2.4 | Structs as records, `List<T>` as a library over arrays, reference optionals | — | 1,500 + 400 library |
| 2.5 | Constants and globals | Q-G1 | 300 |
| 2.6 | Enums, `match`, `Result`, `?`; `int?`/`bool?` | Q-V1, Q-O1 | 900 |
| 2.7 | Integer bit operations and wrapping arithmetic (new instructions, new profile version) | P1 | 400 + validator and evaluator 300 |
| 2.8 | `Map<T>` as a library (SipHash, insertion order) | P1, Q-E1 | 700 |
| 2.9 | Closures and function values | P2, Q-V1 | 700 |
| 2.10 | Effects the compiler uses: arguments, file and directory reads under the path types, standard output, `print`'s encoding | Q-E1, Q-E2, Q-L2, P4 | 900 |
| 2.11 | Sanitisers and intrinsics: `escape_*`, `validate_*`, hashing | Q-L2, Q-I1 | 800 |
| 2.12 | Sink types, policies and grants as records, with whatever validation P5/P6 decide | P5, P6 | 900 |
| 2.13 | Acceptance harness: the compiler in the evaluator against the C and native builds, on the corpus and on itself; a CI job sized to fit | 2.1–2.12 | 400 |

Total: about 11,000 lines, of which about 1,500 are library code. Concurrency (P3) is outside
step 2's acceptance, and its profile is a separate design.

## 4. Step 3: `compiler/native.cap` from validated v0.2-M

`native.cap` (4,716 lines) lowers the checked tree directly today, recorded as a deviation in
`docs/assurance/NATIVE-BACKEND-ASSURANCE.md` §2. Step 3 replaces that front half and keeps the
encoder, the ELF writer, the runtime and the collector.

| # | Work | Size |
|---|---|---|
| 3.1 | Native lowering of v0.1 instructions from a validated document (the direct ELF prototype of `CCAM-NATIVE-BACKEND.md` already covers this subset); byte comparison with today's output on the scalar corpus | 900 |
| 3.2 | Byte strings, literals and the trap/diagnostic path, reproducing §10 exactly (obligation 6) | 900 |
| 3.3 | Records, arrays, optionals and boxes on the existing heap and collector: stack maps from CCAM register types (obligation 2, root completeness), references that cannot be forged and never denote reclaimed storage (obligation 1) | 1,500 |
| 3.4 | The envelope relation between `heap_guarantee` and the native heap limit, stated and tested at the boundary (obligation 3); wiping of reclaimed secrets (obligation 4, already done for every freed block) | 400 |
| 3.5 | Effects through the OS adapter, in trace order (obligation 7); `secret_eq` and the secret intrinsics in constant time at the machine-code level (obligation 5), with a timing-independence test | 700 |
| 3.6 | Per-program differential checks: every native build is run against the evaluator on the same input record, comparing trace and outcome (the equivalence of `ccam_m_charges.cap`); the native fixpoint (the compiler builds itself natively, identical bytes) | 500 |
| 3.7 | Remove the direct checked-tree path and close the deviation | 300 |

Total: about 5,000 lines changed in and around `native.cap`. Steps 3.1–3.3 can start once 2.1–2.4
have merged. Optimisation stage O1 (the SSA form, #1091) starts after 3.7, and each optimisation
stage is checked by charge comparison against the unoptimised program.

## 5. Proofs and models

Amendment 2 (§22) makes HOL the proof of record and Lean an independent restatement. The
evaluator is the test oracle (D4). §21.3 step 5 becomes the HOL model of v0.2-M and the §12
obligations, with Lean restating their statements. The evaluator's structure is meant to make
that translation direct:

- validation is separate from execution;
- the step function is total, with every trap an explicit outcome;
- the label checker is a separate pass whose soundness argument is the one in its header.

Closing each undecided point in §6 changes both the evaluator and, later, the model, which is
one more reason to decide them before the proofs are stated (D3: a profile is frozen once proofs
are stated against it).

## 6. Open questions for the project owner

### 6.1 Profile questions found in step 1 (blocking step 2)

These are listed with their handling in `CCAM-V02-VALIDATOR.md` §4. In order of what they block:

1. **Q-V1** variant groups (enums, `match`, `Result`, `?`; closures through P2);
2. **Q-L2 / Q-I1** `relabel` and intrinsics (every sanitiser, `print`'s encoding, hashing);
3. **Q-E1 / Q-E2** effect signatures (every input, files, randomness, and which output
   `write_stdout` is);
4. **Q-G1** globals (constants);
5. **Q-O1** `unbox` (`int?`, `bool?`);
6. **Q-R1, Q-R2, Q-R3, Q-V2, Q-S1, Q-S2, Q-L1, Q-L3, Q-L4, Q-L5, Q-B1**: smaller points; and two from the independent review: **Q-L6** (whether `bytes_from_byte` may make trusted bytes, since integers carry no label) and **Q-E3** (exit codes outside 0..255).

### 6.2 What the language has and the profile lacks

Each would be a new profile version (profile §14). None is added here.

| Id | Question |
|---|---|
| P1 | **Bit operations and wrapping arithmetic.** `&`, `|`, `^`, `~`, `>>`, `>>>`, checked `<<` and `wrapping_*` have no instruction. The compiler, `Map`'s SipHash and Seachest's SHA-256 (embedded in the compiler) all need them. |
| P2 | **Function values.** Closures and function types need either an indirect call or a defunctionalising lowering over variant groups. Which? |
| P3 | **Concurrency (v0.7).** Actors, per-actor heaps and envelopes, mailboxes with linear credits, deep copy, a trap stopping the program, and a deterministic schedule as an input: a new profile (for example v0.3-A), designed when? |
| P4 | **Host capabilities.** The language now has `Directory` with rights and path types (no string names a place), `Environment` grants, `StandardOutput`, display, shared memory, clock, TCP/UDP and `NetAddress`; the profile's eight kinds take string paths and names. Should the capability table be replaced by the language's handles? |
| P5 | **Sink types.** `CSource`, the CSV field/row/file types, `Url` and the path types guarantee their contents by construction in the source. Should CCAM represent them (labels, or descriptors whose constructors the validator restricts), so that a lowering bug cannot forge one, or are they library records trusted from the checker? |
| P6 | **Construction restrictions.** `Grant<P>`, `opaque`, `sensitive` and `public` structs and module privacy are enforced only by the source checker; in CCAM any function may `new_record` any descriptor. Should descriptors carry who may construct or read them, checked by the validator, as labels are? |
| P7 | **Linear and Move types** (`Environment`, `Secret`, task handles, `linear struct`): should the validator check linearity? |
| P8 | **Input labels (D1, echo to the requester) and classification levels**: should they be CCAM labels? |
| P9 | **Termination budgets (D16)**: lowered to `check`s against counters, or a machine-level budget? |
| P10 | **`trust()`**: now a release error and to be deleted; should the profile drop its audited `relabel` (Q-L3)? |
| P11 | **`Map`'s key**: the profile draws it from `random`; the language draws randomness only through Seachest's DRBG. Which input is it in the input record? |
| P12 | **Generics**: confirm that lowering follows the monomorphising implementation (V0.5-DESIGN §1), so CCAM never sees a type parameter. |
| P13 | **Optimisation charges** (#1091 Q4): should "an optimisation may lower step and heap charges, never raise them" become a profile obligation (an M-OPT-01 stated against pairs of programs), with resource traps excluded as §2 above explains? |
| P14 | The profile's header still says "proposed" and "nothing here is implemented". It needs updating through the docs lane now that Amendment 1 is approved and step 1 exists. |
