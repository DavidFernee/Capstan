# CCAM v0.2-M migration plan: steps 2 and 3 of RFC Amendment 1

**Status:** plan, written on 13 December 2026 by the review session's CCAM sub-agent after step 1
(decision 1 of 13 December, `DECISIONS-2026-12-13.md`), and revised on 14 December after two
independent reviews, to take in the decisions made since: group 1 of the profile's amendment
accepted (decision 6), the implicit-flow decisions (9–11 and 14–19), the launcher (18, #1117),
the concurrency rules A5 and A6 (#1092, #1093, decision 17) and Seachest labelled in stages
(decision 1 of 14 December, #1126). **On 14 December David approved the rest of the
amendment as recommended** (decision 2 of 14 December, #1126): R1 and R2 (replacing G1-7 and
G1-8), and every item of groups 2 and 3, so every question in §6 now has an answer; the
"Blocked" entries below wait on implementation, not on a decision. It extends nothing: where the language has something the
profile lacks, this document lists it as a question for the project owner (§6). [CCAM-V02-MANAGED.md](CCAM-V02-MANAGED.md) remains the authority, and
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

All four are merged. Step 1 is complete for everything the profile decides; everything it does
not decide is rejected (`undecided:<question>`).

**Since step 1.** Group 1 of the amendment (`docs/proposals/CCAM-V02-M-AMENDMENT-1.md`, #1100)
was accepted as a set on 13 December (decision 6), and the profile is completed in place as
`ccam-0.2-m`. Its first part (variant groups with `as_group` and exhaustive `match_tag`, `unbox`,
write-once globals with definite assignment over init) is #1103; #1105 records Q-L6 and Q-L7 as
decided. The intrinsics that replace `relabel` (R1 and R2,
which replace G1-7 and G1-8 and were approved on 14 December, decision 2, after decision 15
changed what a validator returns) landed with steps 2.10 and 2.11, and the split of terminal output (G1-11) with 2.10. Groups 2 and 3 were
approved the same day (decision 2); R1, R2 and G2-15 are implemented with the CCAM label step of
the implicit-flow stack (2.14, I8), the rest of group 2 as its own stack.

**The implicit-flow decisions change the profile's label model.** Decisions 9 (I3, I8), 11, 15
and 19 make integers drawn from input labelled, add an origin mark that validators keep, and
add a rule for writes under control that input decides (R4, extended to numbers, and I5 for
loops counted by input). I8 requires CCAM to mirror each source rule **in the same release** as
the source checker, so that the validator neither refuses what the checker accepts nor accepts
what it refuses. These rows are in the inventory (§3.2) and the work is step 2.14.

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
and files.

**Directories in the input record follow the launcher** (decisions 8 and 18, #1117). No runtime
opens a path from the command line, and neither does the evaluator. The input record holds, per
argument position, at most two directory entries, exactly as the launcher passes them in
`CAPSTAN_PREOPENS`: the directory the argument names (kind `d`, for `host_arg_directory`) and
the directory that holds its last name (kind `p`, for `host_arg_parent`), each a directory tree
captured by the driver, never a path string. `host_arg_directory(i, rights)` and
`host_arg_parent(i, rights)` give a `Directory` only if the record holds that entry for `i`
(otherwise none, as for a program run without the launcher); `arg_name(i)` gives the last name;
a file's name is opened only beneath its passed directory. The driver builds the record the way
`bin/capstan-launch` opens the directories, so the evaluator and the native build see the same
handles. Step 2 is accepted when:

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
| Unary `-`, checked `<<` | `sub_i` from 0; `<<` as `wrapping_shl` and the source's check that `shr_i` undoes it | Direct; lowered (2.7) |
| `&`, `|`, `^`, `~`, `>>`, `>>>`, `wrapping_*` (38 uses in the compiler, and SHA-256) | `and_i`, `or_i`, `xor_i`, `not_i`, `shr_i`, `ushr_i`, `wrapping_*` (G2-1) | Direct; lowered (2.7). Labels propagate as through `add_i` (decision 19) |
| `string` | `bytes trusted`; `len`, `at`, `slice`, `+`, `==`, `<` map to `bytes_*` | Direct |
| `char_str`, `taint_char` | `bytes_from_byte` | Direct: `trusted` from a plain integer, `tainted` from a labelled one (decisions 11 and 19). `char_str` lowered (2.10, and 2.14 for a labelled one), and `taint_char` of a number (2.13); of a `ByteInt` it waits for that |
| `int_to_str` | `int_to_bytes` | Direct (decision 11: `trusted` from a plain integer, `tainted` from a labelled one); lowered (2.10, and 2.14 for a labelled one) |
| Interpolation `$"…"` | `int_to_bytes` and `bytes_concat` of the parts; `LogText` holes through `escape_log`, `Html` ones through `escape_html` | Lowered (2.10, 2.11, 2.14) |
| `Tainted int`, `Tainted bool` (I3) | `int tainted`, `bool tainted` | Direct; lowered (2.14, first part), with the decisions of R6 in the label checker |
| Rule R4 and I5: no fixed text to a sink, and no write outside it, where input decides, numbers included | `verification/ccam_m_choices.cap` (`label_choice`, `label_origin`) | In the validator (Q-L7, I8) |
| Origin marks (decision 15): carried by everything computed from input | the choice analysis derives the mark; it is not part of a type | In the validator. The intrinsics (G1-7, G1-8) must keep it when they are admitted |
| `unmark` (decision 10), allowed only in a whole pinned program | an intrinsic from a labelled to an unlabelled integer | Lowered (2.13): the intrinsic `unmark`, in the program pinned whole by its digest and in no other (G2-15) |
| Digests of marked data compare-only (decision 14b); stored or published only through AES-CMAC under a deployment key (14c) | the digest's result carries the origin mark; a marked digest is accepted only by a comparison | **Blocked: step 2.14**, and on Seachest's labelled interface (decision 1 of 14 December, #1126) |
| I8: CCAM mirrors each source rule in the same release | the label checker | The rule for steps 2.14 and 2.11: no CCAM label rule lands before, or after, its source rule |
| `join` | Library function over `bytes_concat` | Library; lowered for `string` (2.4) and `Tainted` (2.14) |
| `Tainted` | `bytes tainted` | Direct; lowered (2.14, first part). Its sources are the rest of 2.10 |
| `Secret`, `secret_eq` | `bytes secret`, `secret_eq` | Direct, wherever a `Secret` may stand; `secret_env:NAME`. `Secret` being Move is not represented (P7), and matters only to actors |
| `Html`, `LogText`, `CsvText`, `JsonText` | labels `html`, `log`, `csv`, `json` | Labels direct; joins as G1-9 (accepted); `LogText` lowered (2.10) |
| `escape_*`, `validate_*` | intrinsics that compute their result (R1) | Lowered (2.10, 2.11), and `url`, whose result is a restricted record (G2-6), of one pinned module |
| `Bytes`, `ByteBuffer`, `ByteInt` (S2: binary data is not text) | `bytes` with a **binary** label (P16), or a restricted descriptor; `ByteInt` as a labelled integer | Yes (step 2.14): `bytes binary` and `int binary`, whose rules are S2's (no sink, no conversion but the `text_of_bytes` decoder, which gives `tainted?`), checked by the label checker; a `ByteBuffer` is a list of `int binary` |
| `Box<T>` and other generic library structs | records after monomorphisation (G1-14) | Direct |
| `print`/`println` (the compiler encodes computed parts), `flush`, `exit` | `print` and `println` of `log` after `escape_log` (G1-11), `flush`, `exit` | Lowered (2.10, 2.14) |
| `stdout_write` (data channel) | `stdout_write` and one operation for each format on a `cap output` | Lowered (2.10) |
| `trust()` | none | Deleted (G1-12, accepted) |
| Structs | records; fields `get_field`/`set_field` | Direct; lowered (2.4) |
| `sensitive`, `opaque`, `public` structs, opaque enums (#1116) | records and variant groups with descriptor attributes (G2-4) | `opaque` and private fields lowered (2.4, 2.6), as the validator now has G2-4; `public` asks nothing of CCAM; `sensitive` lowered (2.12) |
| `List<T>` | Library record `{length, array}` over `new_array`/`array_copy` | Library; lowered (2.4) |
| `Map<T>` (273 uses in the compiler) | Library functions over records: a balanced tree ordered by the keys' bytes, deterministic, with the entries in insertion order (G2-3 without its table of hashes) | Lowered (2.8). SPEC's `Map` row changes when the source runtimes do |
| `T?` of a reference, string or struct | `ref D?`, `bytes L?`, `some`, `branch_none`, `unwrap` | Direct; lowered (2.4) |
| `int?`, `bool?` | `box`, `branch_none`, `unbox` | Direct (G1-5, #1103); lowered (2.6) |
| Enums, `match`, `Result<T, E>`, `?` | variant groups, `as_group`, `match_tag` | Direct (G1-1, #1103); lowered (2.6); `match_tag` counts as a branch on the tag's label once the pc rule lands (2.14) |
| Generics | Monomorphised before lowering (V0.5-DESIGN §1) | Direct after monomorphisation (G1-14) |
| Interfaces and impls | Static calls after monomorphisation | Direct |
| Closures and function types (41 uses of `fn(` in the compiler) | defunctionalised into variant groups and dispatch functions (G1-13); no indirect call | Direct: the checker defunctionalises them, and the enums and dispatchers it makes are lowered (2.9) |
| Constants (initialised before `main`, in order) | write-once globals set by init (G1-6, #1103) | Direct; lowered (2.5) |
| `assert`, runtime checks | `check` with the diagnostic table | Direct |
| `exit` | `exit` effect | Direct |
| `args()` | `Args`: `arg_count`, `arg` (G2-2) | Lowered (2.10) |
| `read_line`, `read_bytes` | `StandardInput` (G2-2) | Lowered (2.10) |
| Path types (`Directory`, `RelPath`, `PathName`), `dir_*`, `host_*`, `arg_name` | `Directory` capabilities from the input record's preopens (§3.1); `RelPath`/`PathName` as restricted descriptors (G2-6) | Lowered (2.10) |
| `host_env`/`env_get` (`Environment`) | `host_env:NAMES`, `env_get:NAME` on a `cap environment` | Direct (step 2.10) |
| `StandardOutput` | `host_stdout`, a `cap output` | Lowered (2.10) |
| Clock | capabilities (G2-2) | Blocked on implementation (group 2 stack) |
| Display, shared memory, TCP/UDP, `NetAddress` | capabilities (G2-2) | **Rejected fail-closed** by the validator until something lowered needs them (the compiler uses none); each is a **gate on step 3.7** |
| `hash`, `hash_verify`, the password builtins, `os_random_bytes` | Seachest's own source, lowered and pinned (G1-8, G2-1); `random` and `module` for Seachest alone (G2-2c) | Lowered; a digest of marked data is not yet compare-only (14b), in the source either |
| `sql_query`, `run` (demonstration sinks) | `println` of what the runtimes print | Lowered (2.10) as what they are, sinks that print. A sink that queries or starts a program needs the labels `sql` and `shell` (P5, Q-L5) |
| Sink types: `CSource`, the CSV field/row/file types, `Url`, `NetAddress` | records whose construction the validator restricts (G2-6) | `CSource` and `CChunk` lowered (2.13) and `Url` (2.10), each of one pinned module; the others wait for 2.15 |
| Policies, `Grant<P>`, `authorize`, `protected`, routes | records restricted by G2-4; `ref_same` for role binding (G2-5) | Lowered (2.12); a route has no code in a build, so none here |
| Termination checking and budgets (D16) | `check` against counters, or a machine budget | Question (P9) |
| Input labels (D1) and classification levels | none | Question (P8) |
| Concurrency, v0.7 (actors, per-actor heaps, mailboxes with linear credits, deep copy at task boundaries, M:N scheduling; A4 sendability, which refuses opaque structs, lockable and linear structs, closures and grants; A5 constants confined, and decision 17: no actor reads a constant that can hold a function value; A6 the `blocks` effect, nothing blocks inside an actor, with decision 17's narrow exemption for Main's constructor; opaque result enums) | none | **Blocked (P3)**: needs a new profile (G3-1) |
| Linear and Move types (`linear struct`, K1.1; `Environment`, `Secret`, task handles) | descriptor attribute `linear`; the validator checks release exactly once on every path | `linear struct` lowered (2.15, first part); the Move values wait (P7). Linearity is sequential (CWE-772, CWE-1341, CWE-672), so it is checked in v0.2-M group 2, not left to the actor profile |
| `lockable` structs, `locking`, `lock_order` (K1.2–K1.4) | descriptor attribute `lockable`; a lock-held set per instruction; the program's lock order | **Blocked (P17)**: no lock exists at run time yet, so lowering would erase the sections and with them the K1.2 and K1.4 rules (CWE-667, CWE-833) |
| Modules, `export`, `private` | module-qualified names after linking (§3), with G2-4's restrictions; an `exported` flag on every function and descriptor | **Blocked until G2-4 is in the validator**, and its gate covers function and type visibility as well as fields: a `call` to another module's non-exported function, or a register, field or return type naming another module's non-exported descriptor, is refused (the source's CAP-PRIVATE), and a function of a Seachest file other than `api.cap` is called only from Seachest's own modules (the source's CWE-284). Without these any CCAM function can read a private field, call a private function or hold a private type |
| `test` blocks | a separate entry per test | Driver work; the lowering leaves them out, as a build does (2.12) |
| `std/regex`, `std/text`, the rest of `lib/std` | library code | Library |

### 3.3 Gaps in detail

- **Actors and concurrency (v0.7).** The profile is sequential: one frame stack, one heap, no
  scheduler, no messages. The v0.7 decisions are actors that never block, an M:N scheduler with a
  heap per actor (D2), deep copy at the boundary (D1), a trap stopping the whole program (D3), and
  mailbox exhaustion made inexpressible by linear credits (D15). Each needs machine state the
  profile lacks: actor identities, mailboxes, per-actor heaps and envelopes, and a deterministic
  schedule for M-DET-01 with the schedule as an input. That is a new profile (§14 of the profile
  forbids adding it to v0.2-M), not a lowering task. Since this plan was first written the
  language has gained A4 (sendability: opaque, lockable and linear structs, closures and grants
  are not sendable), A5 (constants confined) with decision 17 (no actor reads a constant that can
  hold a function value) and A6 (the `blocks` effect: nothing blocks inside an actor, Main's
  constructor excepted narrowly by decision 17); the actor profile must check each. The compiler
  uses no concurrency, so step 2's acceptance does not depend on it.
- **Closures.** Decided (G1-13): no indirect call. The lowering defunctionalises (one variant
  group of environment records per function type, and a dispatch function per type), using only
  `match_tag` and direct calls.
- **Maps.** Library code over arrays, as the profile decides. SipHash under a key from
  Seachest's DRBG is out (decision 13 keeps the compiler off the DRBG); David approved a
  deterministic table with a bounded worst case and no key instead (G2-3, decision 2 of
  14 December), which needs a change to SPEC's `Map` row and no randomness. Iteration in insertion order is library code.
- **Implicit flow and integer labels** (decisions 9–11, 14–19). The validator has integer
  labels, the origin mark and the rule on choices, landed with the source rules of the implicit-flow
  stack (#1109, #1110, #1114, #1121, #1122, #1124, #1128) as I8 asks. Still to come: compare-only
  digests, and a representation of the pinned compiler's exemption (decision 16) that no other
  program can use (P15).
- **Grant binding for bool, optional and enum roles**: done in step 2.12. `P$bound` compares a `bool` by a
  branch on each, an optional by `branch_none` on both and then its value, and an enum by `match_tag` on
  both and then each value of the variant, by the rule of its type; the validator checks that shape (profile §3a).
- **Construction and read restrictions** (G2-4, G2-6). Opaque, sensitive and public structs,
  grants, sink types and module privacy are all protections the source gives by construction.
  Lowering them as plain records before the validator enforces G2-4 and G2-6 would make each
  forgeable in CCAM, so those rows are blocked until then, and step 3.7 waits for them.
- **The lowering's visibility obligations** (review of the step-1 stack). The validator keys
  CAP-PRIVATE and Seachest's CWE-284 to each declaration's `exported` flag (profile §3a), so the
  lowering must set it exactly as the source decides visibility, or a program the checker
  refuses could validate:
  - outside Seachest, `exported` is set exactly when the declaration is `export`;
  - in Seachest (`seachest:*`), it is set unless the declaration is `private`, since Seachest's
    files see each other's declarations; this holds for constants as for functions and types;
  - Seachest's test services (in `api.cap`, `seachest_open_known_answer_test` and the
    `seachest_*_for_*test` names) are refused to callers outside Seachest by name whatever
    their flag, and admitted only from the pinned Seachest test modules in the test toolchain;
  - a function's CCAM name is its source name, or that name qualified with a prefix that ends in
    `.` or `:`, the only separators; the validator tests a test service's name whole and after
    the last `.` or `:`, so no other qualification may be used;
  - a variant record takes its enum's flag;
  - the generated binding policy `P$bound` takes P's flag, and so does `Grant<P>`;
  - every constant (globals field) names its declaring module and takes the flag the same rule
    gives: `export` outside Seachest, not `private` in Seachest.
- **The pinned compiler's use of Seachest's internals** (answered 26 December 2026, with step 2.13). In the
  source, the pinned compiler modules that call Seachest's internals (`compiler/native.cap`,
  `compiler/seachest_pin.cap`, `compiler/privileged_pin.cap`) are granted them by their pinned
  text (`seachest_internals_granted`). In CCAM a call from outside `seachest:*` into a Seachest file
  other than `api.cap` is `seachest_internal`, but for the one program that the validator pins whole
  (G2-15), whose digest covers those calls and what they reach.
- **Secret.** The label, `secret_env`, `secret_eq`, confinement and wiping are done. Still
  missing: Move semantics (P7, step 2.15). (The length question, Q-S1, is decided: G2-7.)
- **Tainted labels.** The label and its sink rules are done, but no source of tainted bytes is
  admitted yet: every input effect is open (Q-E1, G2-2). The sanitisers are decided as
  intrinsics (R1, which replaces G1-7). They have landed (steps 2.10 and 2.11), each with its rule in
  the label checker and negative vectors.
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

**Step 2.1, first part (23 December 2026).** `verification/ccam_lowering_m.cap` lowers checked
source to a v0.2-M document in memory: the instructions are `ccam_lowering.cap`'s, carried over by
`ccam_m_v01.cap` (renaming only), and the v0.2-M validator has the last word. Each function's module
is its file's by the file's *text*: `tools/ccam_modules.py` writes `build/ccam_modules.cap`, which maps
the SHA-256 of every library file and pinned compiler module to its path; any other text is the
ordinary module `user:` plus its path, which no path can make reserved. Exports come from `export`.
Scalar parity is checked through the lowering (M-SUB-01: same outcome and step count). Still open in
2.1: the fragment pins of the reserved modules, which need those modules to lower (they use strings,
records and enums, steps 2.3 to 2.6), so until then every reserved module fails validation (fail
closed); and naming Seachest's files `seachest:`, which the validator reserves but the lowering does
not yet produce (they are named by their `lib/` paths, also reserved). Before step 3 takes the
lowering into the compiler (review of #1206): the identity uses Seachest's `hash()`, which on a text
over 8 KB marks the process as having used an unregistered service, so a production lowering needs
a digest that is not a security service; `ctx.files` holds paths as spelt on the command line, so
ordinary module names (and documents) depend on the working directory, and a path with a space or
other character outside the name alphabet fails the lowering; and a pinned text's imports are
resolved by location, so its fragment pin must cover its import closure.

**Step 2.2 (23 December 2026).** `verification/ccam_m_eval.cap` dispatches on integer opcodes,
decoded once from the instruction names when the machine is built (a name it does not know is 0,
which reaches the same `invalid_instruction` trap); computes the reachable size at an allocation
by marking from the roots with an epoch stamp and summing the sizes of the objects marked, so an
allocation costs time in the roots and the reachable heap instead of in every object ever
allocated; and stores a value it has just made without copying it a second time (no value is
changed after it is made). The reference behaviour is the only behaviour, and it is unchanged:
`tests/ccam_m_eval_speed.py` builds the generated programs of `verification/ccam_m_eval_diff.cap`
(1,000 programs, five configurations, allocating in callees with live references below, with
globals, boxes, variant groups and secrets) and the vectors of three vector files against this
evaluator and against the one before the change (kept byte for byte in `tests/ccam/eval-base/`),
requires the same outcomes, step counts, peak reachable sizes, heaps, wiping logs and traces, and
requires eight deliberately wrong evaluators (an admission or a peak skipped, reclaimed bytes not
wiped, a wrong opcode, frames below the top or the globals not marked, a peak off by one at depth
above 1, exit wiping miscounted) to be told apart. Measured on fixed workloads (-O2, x86-64, 2 cores): 24 to 31 million steps
a second on a scalar loop (1.5 to 2 times as fast as before), 16 to 22 million with a call an
iteration (1.4 to 1.5 times), and 1.3 to 3.8 million where nearly every iteration allocates (5 to
12 times); `tests/run.sh` fails below a floor set from these numbers. The driver
`tools/ccam_m_eval.cap` checks a program of one or more files, lowers it with
`ccam_lowering_m.cap`, validates and runs it, with an empty input record until step 2.10 gave
the lowering effects; on `tests/runtime` it ends as the v0.1 driver does
(`tests/test_ccam_m_eval_driver.py`). Not done, and still needed before 2.13 can run the compiler:
the amortised envelope of §3.3. As written there it does not keep `peak_reachable` exact, which
the charge comparison needs, and it skips markings that also detect collector defects, so it
needs its own mode alongside the exact one, which is not decided. (The opt-in "fast heap" path
of the external handoff this step consolidates was a narrower, exact form of it, off by default
and called by nothing; it is not taken.) Collection still sweeps every object ever allocated,
since the heap is never compacted.

**Step 2.3, first part (23 December 2026): one lowering.** Decision: from 2.3 on there is one
source-to-v0.2-M lowering, `verification/ccam_lowering_m.cap`, and it emits v0.2-M directly. A
second lowering beside it (a literal-only bridge, or v0.1 plus a v0.2-M patch-up) would be a
second account of what source means, so it is not made. For the scalar subset the lowering emits
exactly what `ccam_lowering.cap` emits for v0.1, renamed as `ccam_m_v01.cap` renames it: the tests
compare the two documents instruction for instruction and run both (M-SUB-01, same outcome and
step count), and that comparison is all the v0.1 path is kept for. Strings are `bytes trusted`:
locals, parameters, results, calls, literals (decoded by the one canonical decoder,
`ccam_decode_escaped_literal`, now exported from `ccam_lowering.cap`; each distinct literal once in
the table), `+` and `+=` (`bytes_concat`), `len`, `at`, `slice`, `==` and `!=` (`bytes_eq`). The
receiver and arguments are evaluated from left to right, then the source's bounds checks, each a
`check` on `lt_i`/`not_b` results naming a diagnostic-table entry with the runtime's own message
and CWE (`string index out of bounds`, `string slice out of bounds`, CWE-125, as `cap_str_at` and
`cap_str_slice` give them) and the source location `file:line`, then the operation; the
evaluator's own bounds fault in `bytes_at` and `bytes_slice` stays as a defence that the checks
make unreachable. The evaluator is unchanged (so the step 2.2 base copy stands); the driver
prints a failed check as `FILE:LINE: runtime check failed: MESSAGE [CWE-N prevented]`, as a build
does. `char_str`, `int_to_str`, `to_text` and interpolation (2.14) and output (2.10) are refused
with `gated: <name> (step N)`. `tests/test_ccam_m_strings.py` runs the driver against
`bin/capstan` builds on `tests/accept` and `tests/runtime` (one string program there is in the
subset today; the rest print, which is 2.10) and on generated programs (every index and slice
around both ends, and random programs with escapes, non-ASCII bytes, concatenation, calls and
loops), requiring the same status, output and message byte for byte, and requires four wrong
lowerings (an index check admitting the length, a slice check missing a negative start, a wrong
message, a wrong CWE) to be told apart. Still open in 2.3: the scalar traps (integer overflow
and division) are still v0.1 traps without the source's message and line, since making them
`check`s changes the step counts M-SUB-01 compares, which needs its own decision (the strings
test counts them, and requires the build to fail a check too); main's status check (G2-17) gives
its message without the line; a concatenation over the evaluator's length limit is
`heap_exhausted` where the C runtime says `string allocation exceeds runtime limit` (CWE-789),
not reachable in a test of reasonable size; `Tainted` and the other text types; and the
location. The driver names the file as it was given on the command line, as the native x86-64
build does, while the C build names it by its recorded name, which for a file named with a
directory is its basename (`sub/x.cap` against `x.cap`). The C and native runtimes already
disagreed before this step; the test records what each route does, the agreement is left to the
runtime lane, and step 3 must take whatever name the compiler records. Review of #1214: the
scalar cross-check runs over every program of `ccam_lowering.cap`'s own tests and 300 generated
scalar programs (for and while loops with `break` and `continue` at any depth, int, bool and
void functions), through the test-only parity driver `verification/ccam_lowering_m_parity.cap`
(`tests/test_ccam_m_scalar_parity.py`), with three wrong lowerings as controls (a `continue` in a
`for` jumping to the condition, `>` without its operands swapped, `&&` with its targets swapped);
the corpus's allowance for a message-less scalar trap is limited to the build's own check for
the same failure, in a program without strings, and its count is pinned.

**Steps 2.4, 2.5, 2.6 and 2.9 (26 December 2026): data.** The one lowering now takes structs,
`List<T>`, optionals, constants, enums with `match`, and closures. *Structs* are records, field for
field, with `opaque` and each private field's module; `linear`, `lockable` and `sensitive` structs
are refused as gated. A literal's values are evaluated as written and stored in the order of the
declaration. *Optionals* are `ref D?`, `bytes trusted?`, `int?` and `bool?`; `if (let x = e)` is
`branch_none`. *`List<T>`* is a record of a length and an array whose cells are the elements of an
`int` or `bool` list and otherwise optionals, None where the list holds nothing, so that a popped
or removed element is not kept alive. Reads and writes are lowered in place with the source's checks
and diagnostics (CWE-125 to read, CWE-787 to write or insert, CWE-789 for a size), in the source's
order: the check of `l[i] = v` is made after `v`, against the length the list has then. `push`,
`pop`, `insert`, `remove_at`, `clear`, `sort` and `join` are functions the lowering makes for each
list type that uses them, written in CCAM instructions: there is no source text for them, so they
are part of what step 3 has to trust or have proved. *Constants* whose initialiser is a literal are
read as that literal; the others are fields of the globals record, each set through a function in
the constant's own module, in the order of the declarations. *Enums* are variant groups with
immutable payloads; `==` compares the variants' places. An `else`, which `match_tag` does not have,
is entered from every variant that no case names. *Closures* needed nothing of their own but a
module: the checker has already replaced function types with enums, and calls through them with a
dispatcher. The scalar subset is unchanged (M-SUB-01), and so are the validator and the evaluator.

`tests/test_ccam_m_data.py` runs the driver against builds of programs written for a rule each, of
programs of two modules and of generated ones, and requires eight wrong lowerings to be told apart.
`tests/accept` gains almost nothing, since nearly every program there prints (2.10).

Limits, each refused rather than lowered some other way, except the last two:
- Binary data (`ByteInt`, `Bytes`) waited for P16 (2.14, below). (Numbers labelled as input, refused when
  this was written, are lowered since the first part of 2.14.)
- Names private to two modules cannot meet in one function: constants whose types are private to
  two different modules, and in a program of several modules a closure that captures a private type
  or a function type that names one, are `private_type`. So is a function that holds another
  module's private type without naming it. The compiler's own modules have to be measured against
  this before 2.13. (They were: none of them is refused.)
- A list belongs to its element's module, or to `core:list` for `int`, `bool` and `string`, and the
  types of functions to `core:fn`. Before a reserved module can validate, those two have to be
  reserved and pinned themselves: a reserved module may not depend on one that is not.
  (Since then each such list, and each of its functions, is a module of its own, as
  `core:list/int`, reserved where it has a pin: see hash() below.)
- The record of a list is not opaque: its length and array are read in place, in every module.
- Every expression takes a register of its own, and a function may have 4,096. The compiler's
  largest functions will need registers to be used again.
- `new List<T>(n, v)` for n above the evaluator's array limit (2^31) is the evaluator's trap
  (`invalid_length` or `heap_exhausted`), where a build runs out of memory with CWE-400.
- Overflow and division are still v0.1's traps without a message, as step 2.3 records.

**Step 2.7 (26 December 2026): bit operations.** The profile has G2-1's eleven instructions, in the
validator, the label checker, the evaluator and the schema: `and_i`, `or_i`, `xor_i`, `not_i`,
`shl_i`, `shr_i`, `ushr_i` and the four `wrapping_*`. They are an addition within `ccam-0.2-m`, as
the instructions of group 1 were: no earlier instruction changes. The lowering checks a shift's
count with the source's own check (CWE-1335), and lowers `<<` as `wrapping_shl` followed by the
source's check that shifting back gives the operand (`integer overflow in <<`, CWE-190), so that
both stop with the source's message and line; `shl_i` is in the profile and not yet used.
`verification/ccam_m_bits_tests.cap` holds vectors computed with Python's integers, and
`tests/test_ccam_m_data.py` compares programs with their builds. The evaluator before step 2.2
(`tests/ccam/eval-base/`) stays the base of the speed test, whose programs use none of these.

**Step 2.8 (26 December 2026): maps.** `Map<T>` is a record of a balanced tree (AVL) ordered by the
bytes of the keys, whose entries are also in a list in the order they were set. `get`, `has`, `set`,
`remove` and `keys` are functions the lowering makes once for each map type, as for `List`, in the
module of the value's type or in `core:map` (which needs pinning as `core:list` does). There is no
key and no randomness, and every operation takes logarithmic steps for any keys (CWE-407); a test
counts the steps of rising, falling and mixed keys.
- **Difference from G2-3's wording.** G2-3 puts such trees behind a table of hashes. The lowering
  has the tree alone. No program can tell the two apart, and the bound is the same; the table
  would save comparisons when the native compiler lowers through CCAM (step 3), and can be added
  then without changing the meaning of a program.
- **Limit.** A list or map type's record is named after what it holds, so about 25 levels of nesting
  reach the profile's 256 bytes for a name and are refused.
- **SPEC is unchanged.** Its `Map` row describes the runtimes that programs are built with today,
  which still use SipHash under a random key. The row changes with them.

**Step 2.10, first part (26 December 2026): output, `exit`, and numbers as text.** `print`, `println`,
`flush`, `exit`, `assert`, `int_to_str`, `char_str`, interpolation and `LogText` are lowered.
- **Capabilities.** The source has no value for the right to print or to exit. The lowering works
  out which functions need one, directly or through what they call, and gives those a capability
  parameter after their own. `main` gets what any function needs, and the manifest lists it. So a
  function that cannot print in the source has no capability to print with in CCAM, and the
  validator checks that.
- **The encoder.** `escape_log` is the first intrinsic in the profile (R1). It computes its result, so
  no label is lowered without the bytes being encoded. Its vectors were made from SPEC's words with
  Python's own UTF-8 decoder and character tables, not with Capstan's.
- **Fixed text** is printed as it stands, so it is a literal labelled `log`, never computed text. A
  `const string` parameter's text is known only to the callers, who pass it a second time as `log`.
- **Constants.** Output or `exit` in a constant's initialiser is refused: it runs before `main` has a
  capability.
- **Still to come in 2.10** when this was written: everything that reads. The second part, below, does
  arguments and standard input.
- **The test programs.** With output lowered, about half of `tests/accept` and `tests/runtime` runs in
  the evaluator and does what its build does. Two end elsewhere, at the memory limit a real run is
  given (`heap_limit.cap`, `list_filled_limit_at.cap`): the evaluator counts abstract bytes.

**Step 2.10, second part (26 December 2026): arguments and standard input.** `args`, `read_line` and
`read_bytes` are lowered to the profile's `arg_count`, `arg`, `read_line` and `read_bytes`, with a
capability for each of `args` and `stdin` passed as output's is.
- **Bounds** are checked before the effect, with the source's messages. `args` reads each argument with
  the profile's largest bound and measures it afterwards, for the same reason. A line longer than
  its limit is found inside the effect, so that one stops with the same status and without the
  source's message (`effect_failed`).
- **A limit that itself comes from input** is refused (`gated`): the source accepts one, and the profile
  requires a plain number (decision 19). No program in the corpus gives one.
- **The driver** (`tools/ccam_m_eval.cap`) runs a program on the arguments after `--` and on its own standard
  input.
- **Checked by** four programs run on 39 command lines and inputs, as builds and in the evaluator.
- **The environment** came last, on 26 December 2026 (below).

**Step 2.10, last part (26 December 2026): the environment and secrets (G2-2c, G2-7, G2-8).** `Environment`, `host_env`,
`env_get`, `secret_env`, `Secret` and `secret_eq` are lowered.
- **The variables are in the operation's name,** `host_env:A,B`, as a directory's rights are. The validator checks over the
  whole program that no variable is both granted and read as a secret, as the source's checker does (CWE-200).
- **A `Secret`** is `bytes secret` wherever it may stand. It has no other form in CCAM, so nothing but `secret_eq` and its
  length can be asked of it. That it is Move matters only to actors, which come with concurrency.
- **Bounds.** A variable is read with the largest bound and then measured, so that the message is the source's. A closed
  `Environment`, or one that does not grant the variable, stops inside the effect, with the same status and CWE and
  without the message.
- **Changes to the validator, to review.** A capability that a program asks for (a directory, an environment) may be
  held in an array; before, only a record could hold one. `secret_eq` takes text as its second operand, and
  `bytes_len` a secret, as decided.
- **The driver** gives the program the variables named with `--env NAME=VALUE` and never its own.
- **Not modelled:** a set-user-ID process, in which the runtimes give `None`.
- **Checked by** vectors (`verification/ccam_m_env_tests.cap`), three programs on 14 environments, one of them the
  program that the C and native backends and stage 0 are compared on, and two wrong lowerings.

**Step 2.10, standard output, JSON, URLs and the demonstration sinks (26 December 2026).** `StandardOutput`, `JsonText`,
`url()`, `sql_query` and `run` are lowered.
- **`stdout_write`** is an operation for each format, chosen by the type of the text, as a file's writers are. A string
  joined round `escape_json()` is written as JSON: the label `json` says so in the document, where the source's checker
  only knows how the string was made.
- **`json` is a new label, to review.** Only `escape_json` and literals give it, it joins only itself, and only
  `dir_write_json` and `stdout_write_json` take it. The label checker does not say that the document as a whole is
  well-formed JSON; nor does the source's.
- **A `Url`** is a record of `core:url`, a third module that the lowering writes and `tools/ccam-fragment-pins.txt` pins.
  The machine decides what a URL is (`validate_url`), and nothing else makes one.
- **`sql_query` and `run`** print what they were given, encoded, as the runtimes do in this version of the language. An
  `Arg` is `bytes trusted`: the rule that a `run()` argument is fixed text and numbers is the source checker's alone.
  That is enough while `run` only prints. Before it starts a program, `Arg` must become the sink type that the profile
  names. That a number in one is not negative (CWE-88) is a check of the document.
- **Found on the way:** in a C build, text that `stdout_write()` wrote came out before what `print()` had written earlier,
  because `print()` has a buffer of its own. That runtime now writes the buffer out first, as the native one does
  (`tests/accept/stdout_write_order.cap`).
- **Refused for now:** `json_text()`, which only a few privileged modules of the libraries may call.
- **Checked by** vectors (`verification/ccam_m_output_tests.cap`), three programs against their builds, and two wrong
  lowerings.

**After step 2.12 (26 December 2026): `hash()` and the password builtins.** `hash`, `hash_verify`, `hash_password`,
`verify_password` and `needs_rehash` are lowered.
- **They are Seachest's source.** The driver adds the same 13 files that the compiler adds, and they are lowered like any
  other code. Nothing in CCAM computes a digest for them.
- **Each file is pinned** (G2-4c), so a document cannot carry a changed Seachest. What the lowering writes for a file does
  not depend on the program round it: for that, each list type is now a module of its own, and so is each function
  on it, and a place in Seachest is named by its module (`seachest:builtins.cap:68`).
- **A change to one of those files changes its pin.** `tests/test_ccam_m_hash.py` then says which, and `ccam_m_eval --describe`
  prints the new digest, to be put in `tools/ccam-fragment-pins.txt` once the change has been reviewed.
- **Seachest's effects** are two capabilities that only its modules may use: `random`, and `module` (its flags, its noise
  source's calibration and clock, its sealed code, and the stop after a failed self-test).
- **A `Secret`** may be given to `hash_verify`, `hash_password` and `verify_password`, as in the source. One new intrinsic,
  `secret_text`, gives its bytes to Seachest. Only `seachest:builtins.cap` has it, and what it gives is `tainted`.
- **To review:** the two capabilities' operations, `secret_text`, and list modules that are reserved only where they are pinned.
- **Compare-only digests (14b) come in a change of their own.** The checker here lets a program store `hash()` of validated
  input, and the lowering says what the checker says. The source's rule is written (27 December 2026, pull request 1438),
  and so is the validator's own form of it, which follows it.
- **Refused for now:** a hash in a constant's initialiser, which runs before the program has any capability; and Seachest's public interface
  (`lib/seachest/api.cap`), whose other files are not pinned.
- **Checked by** vectors (`verification/ccam_m_module_tests.cap`), programs against their builds and hashlib, and two wrong
  lowerings. `hash_password()` repeats its work 600,000 times, which takes the evaluator too long for CI
  (`CCAM_M_HASH_ALL=1` runs it).

**Step 2.11 (26 December 2026): escapers and validators.** `escape_html`, `escape_csv`, `escape_json`,
`escape_c`, `validate_ident`, `validate_int` and `validate_range` are intrinsics of the profile, and `Html` and
`CsvText` are lowered as the labels `html` and `csv`.
- **Reference definitions** are in `verification/ccam_m_intrinsics.cap`. Their vectors were made from SPEC's
  words with Python, not with Capstan, and the lowered programs are compared with builds as well.
- **Labels (R1).** An escaper takes any text but a secret and gives its own label; a validator takes
  only `tainted` text and gives a plain value or none. All of them keep the origin mark, so what
  input chose is still known to be its choice after it is escaped or validated.
- **Our choice, `escape_c`.** R2's table does not name it, but the source has it and the compiler uses it.
  It has `escape_json`'s signature, and the validator refuses both to `write` once input had a part
  in the text.
- **Our choice, numbers in CSV.** The source writes a number into `CsvText` as it stands. `escape_csv` would
  put quotation marks round it, so `int_to_bytes` of a plain number may give `csv` directly. Its
  digits, and a minus sign, need no quoting.
- **Kinds of markup.** `Html<Flow>`, `Html<Phrasing>` and the others share the label `html`. Which may go inside
  which is checked by the source checker alone.
- **Refused for now:** a `const string` parameter joined to `Html`, `CsvText` or `JsonText`. (`url()` came with the
  part of 2.10 on standard output, above.)
- **Not yet in the profile:** the `derived` mark, under which a digest may only be compared and not
  escaped or validated (R1, R2). It comes with the compare-only digests of 2.14.

**Step 2.10, paths (26 December 2026).** `RelPath` and `PathName` are the profile's sink types of those names,
and `validate_path`, `validate_name`, `path_join`, `path_name`, `path_parent`, `path_text`, `==` and `!=` are lowered.
- **One module makes and reads them.** The lowering writes the module `core:path`, the same in every program
  that has a path: the two records, and the functions that make one of text that `validate_path` or
  `validate_name` accepts, join two, take one apart, or give its text. The name is reserved, and its digest is
  pinned in `tools/ccam-fragment-pins.txt`, so a document in which any of it differs is refused.
- **Fixed text** that the source checker accepted as a path is validated again where it runs, and unwrapped.
- **Validators of paths** take the program's own text as well as untrusted text, as in the source.
- **What a name is** has a definition of its own for the evaluator (`verification/ccam_m_names.cap`), written over
  characters rather than bytes, with the Unicode tables that `tools/unicode/gen_names.py` generates for the other
  four. `tests/unit/path_names_agree.py` compares it with them and with the rule over Python's Unicode data.
- **Printing a path** goes through `escape_log`, which keeps every character that a name may hold (a test tries
  them all).

**Step 2.10, files and directories (26 December 2026).** `Directory` is lowered as a capability, with
`host_start_directory`, `host_arg_directory`, `host_arg_parent`, `host_temp_directory`, `host_close`, `dir_sub`, `dir_read`,
`dir_list`, `dir_error`, `dir_write` and `dir_create` of text, `dir_write_html`, `dir_write_csv`, `dir_write_log`, `dir_make`,
`dir_remove`, `dir_remove_dir` and `arg_name` (profile §8, G2-2b).
- **Authority.** The rights are part of the effect's name, fixed when the program is compiled. Only `main` is given
  `host`; every other function has the directories it is handed.
- **The machine never touches a disk.** It has a model of the files, asks for each thing the first time it
  matters, and reports each change as an event. The driver (`tools/ccam_m_eval.cap`) looks through the directories the
  launcher opened, and prints the changes (`@@ccam-file`) in place of making them.
- **Checked by** a program of every operation run on 12 command lines and 40 generated programs of 40
  operations, against their builds: output, status, and the names, kinds and bytes left on the disk. Nine
  deliberately wrong models are each told apart.
- **Writers of JSON** came later, with the type (above). No writer takes `Bytes`, which is not a file's
  content. (`dir_write_c`, `arg_write` and `arg_write_c` came with step 2.13.)
- **Known limits of the driver, not of the profile.** One directory that is named in two ways, by a link, `..` or an
  absolute path as well as from the start directory, is two to the machine, so a change through one name is not
  seen through the other. Every file is taken to be one the user may write. The run stops, saying that it is
  unsupported, on removing a pipe or a second name of a file, which the record does not tell apart, and on
  reading a file over 16 MiB with a limit above that.

**Step 2.14, first part (26 December 2026): untrusted text, and what is computed from it.** `Tainted`,
`Tainted int` and `Tainted bool` are lowered wherever a value may stand: locals, parameters,
results, fields, payloads, elements, optionals, and the elements of lists and maps.
- **Labels are the source's.** Each register has the type the source checker gave the expression. The
  lowering never drops a label: where the source converts a plain value to a labelled one it emits an
  instruction that does so (`add_i` with 0, `not_b` twice, `bytes_concat` with nothing), and there is
  no lowering for the other direction. The validator's label checker works them out again.
- **Decisions (R6).** The source gives `t == "yes"` a plain `bool` when `t` is a whole `Tainted` and the
  other side is fixed text. The label checker refused that; it now allows it where it can see, in
  the same block, that one side is a literal (or literals joined) and that the other is not a slice
  of input. The lowering writes the constants of such a comparison out as literals. A comparison
  with a `const string` parameter is refused for now (`gated`): its text is the caller's.
- **`println` is an effect of its own** in the profile, on `stdout` and `stderr`, beside `print`. The line
  feed was a literal before, and where input decides whether a line is printed, R4 refuses a literal
  that the encoder would change, though the source allows that `println`.
- **Lists of a labelled size.** `new_array` takes only a plain length (decision 19), so `new List<T>(n, v)`
  with an `n` from input adds its elements one at a time.
- **Checked by** seven programs written for a rule each, 40 generated ones over labelled values, and four more
  wrong lowerings that must be told from the build (`tests/test_ccam_m_data.py`), and by vectors for
  each rule of the label checker.
- **Still to come in 2.14:** compare-only digests. (`ByteInt` and `Bytes` came with its second part, below.)

**Step 2.14, second part (26 December 2026): binary data (P16, G2-16).** `Bytes`, `ByteBuffer` and `ByteInt` are
lowered wherever a value may stand. Every program of `tests/accept` and `tests/runtime` about them ends as its
build does, with the same message, line and CWE.
- **The label.** `bytes binary` and `int binary`, as approved. It counts as input wherever a rule speaks of input. A
  number computed from binary data never becomes an `int` or an `int tainted`, so text is not rebuilt from it but as
  untrusted text; `CCAM-V02-MANAGED.md` §4 has the rules.
- **Two intrinsics,** `bytes_of_text` and `text_of_bytes`. The second is the only way from binary data to text.
- **A `ByteBuffer`** is a list of `int binary` of a type of its own, `core.list:ByteBuffer`. `push` and `set` check each value, and
  `freeze` joins them, each half and then the two. `append` pushes one byte at a time, since the length of an array is
  a number of the program's own (decision 19).
- **One change to the validator, to review.** `array_get` at a labelled position could read only labelled elements. A
  plain number or truth value may now be read there too, into a register with the label, as SPEC gives
  `table[t.len()]`. The label checker still asks for the label, so this only loses trust.
- **Checked by** vectors for each rule of the label checker and for the decoder (against Python's), programs written for
  a rule each, 24 generated ones over buffers, slices and numbers, and four wrong lowerings that must be told from
  the build (`tests/test_ccam_m_data.py`).

**Step 2.12 (26 December 2026): policies, grants and sensitive structs.** Every program of `tests/accept` and
`tests/runtime` about them that uses no other step's features lowers and ends as its build does, with the
same message, line and CWE.
- **What is made for a policy P:** the record `core.grant:P`, which only `P$authorize` builds; `P$authorize`,
  which asks P and answers with a grant or `none`; and `P$bound`, which compares two sets of P's values. A
  `protected(P)` function begins by reading the grant, comparing each of its parameters with what the grant
  holds (CWE-639), and asking P again (CWE-367). All of this is checked by the validator, by shape; the
  lowering's tests change each instruction in turn and see the program refused.
- **Two changes to the validator.** The beginning may compare the parameters by several calls of `P$bound`, each
  with its check, so that a wrong object and a wrong value have the source's two messages; each parameter must
  still be compared by one of them, except a capability that is not a directory: the source's function does not
  declare it (G1-11), and P says nothing about it. And a policy may ask another by `authorize`, which the
  source accepts (`tests/accept/policy_pure.cap`): that runs policies alone, and no policy may act.
- **Left out of the document, as of a build:** tests, `access` blocks and routes. The source checker reads the
  last two and a build has no code for them, so CCAM does not check their rules again.
- **Refused:** a `const string` parameter of a protected function (its LogText form would be an argument that no
  policy has seen), a policy that needs the host, and a grant that holds values more than eight deep.

**Step 2.15, first part (26 December 2026): linear structs.** A `linear struct` lowers to a linear record, and so
does the record of a variant that carries a linear value; a move, a call, a match and `destroy` are the
same instructions as in the source, and the validator proves again that each value is released exactly once.
- **The checker keeps one more fact.** It removes `destroy(v);` once it has checked it, as the C has nothing to
  do there. The empty block that is left now names `v`, so that the lowering can write `destroy`. The C
  is the same.
- **A field that is lent.** `self.f.method()` in a method, which borrows `self`, and `h.f.method()` or `h.f.x` in
  another module than `h`'s were refused by the validator, though SPEC allows them. There a linear field is
  now lent for one instruction (profile §3a), which cannot outlast the record. The lowering reads it after the
  call's other arguments, just before the call.
- **Still to come in 2.15:** `Environment`, `Secret` and the other Move values.

**Step 2.13, first part (26 December 2026): the compiler as a CCAM program.** Every function of the compiler
lowers, the validator that pins the document accepts it, and the evaluator runs it. `make ccam-compiler` does the
three steps: it lowers the compiler's sources once for the digest of the document, writes that digest into
the pins of a second validator (`tools/privileged_table.py --ccam-program-pin`), and builds the driver with it.
- **Checked by** `tests/test_ccam_m_compiler.py`: on four accepted and two refused programs the compiler in the
  evaluator gives the status, the messages and, byte for byte, the C of the built compiler. The first
  validator, without the pin, refuses the document, and so does the second one when the compiler has one more
  function.
- **The exemption (G2-15, P15).** The digest is of the whole document, so nothing in a document can ask for the
  exemption. It allows the intrinsic `unmark` (a labelled number or truth value as a plain one), passes the
  reserved modules and Seachest's internals, which the digest covers, and skips the analysis of what input
  chooses. The label checker, its sinks and every structural rule still run. The document has 31 `unmark` sites, and the
  test holds them under that ceiling. The lowering writes one where the pinned source, and only it, converts a
  `Tainted int` or `Tainted bool` to a plain one.
- **C source (G2-6).** `CSource` and `CChunk` are one record of `core:c`, a reserved module whose digest is pinned
  as that of `core:path` is. Its functions make a value of fixed text, of a name, a string or a number, and of
  two values joined. Fixed text must be a literal of the document, directly before the call, and whole
  tokens of C; a join is checked where it runs. `tests/test_ccam_m_ctext.py` holds the token rule against a
  separate tokenizer, for every text of up to three bytes over an alphabet of 24. Only the program pinned
  whole may write C to a file (decision 16).
- **What the C rule leaves to the source checker:** which names, macros and headers fixed text may use (its C
  vocabulary), and that brackets and statements are complete. A document is not asked about those.
- **Registers.** The longest functions of the compiler would need more than the 4,096 registers that a function may
  have. In the pinned program alone, a register that no later statement reads is used again for the same type.
- **Seachest's files** are the modules `seachest:<file>`, each declaration exported unless it is `private`.

**Step 2.13, second part (26 December 2026): the native code generator, and the corpus.** Run in the evaluator, `capstanc
native` writes the same x86-64 program as the built compiler, byte for byte (455,912 bytes for a program of one line,
since the runtime is compiled with it): 584 million steps and 100 seconds.
- **What made it possible.** The evaluator measured all that is reachable at every allocation, to know the peak. The
  driver no longer asks for the peak, so the machine measures only when an upper bound does not fit in the guarantee
  (`CCAM-V02-VALIDATOR.md` section 3a), and it reclaims what the program dropped (section 3b). A program of 40 lines
  compiles in 7 seconds, not 40, of which 5 go to lowering and validating the compiler.
- **The corpus.** The compiler in the evaluator gives the built one's status, messages and C, byte for byte, for 375 programs:
  every one of `tests/accept` and `tests/runtime` that is one file, and every twelfth of `tests/reject`. The longest,
  `long_chains.cap`, takes 3 billion steps. CI compares ten of them, and one native program
  (`CCAM_M_COMPILER_ALL=1` compares them all).
- **Found on the way:** the evaluator gave a checked or converted string (`validate_ident`, `bytes_of_text` and the like)
  the same bytes as the string it was made of, so reclaiming one of them wiped the other. Each now has its own.
- **The compiler on itself.** The compiler in the evaluator compiles the compiler: the C is the built one's, all 3,925,008
  bytes. It takes 6.2 billion steps, 26 minutes and 7 GB, so CI does not run it.
- **CI's cost** (26 December 2026, before the native program was added): the v0.2-M checks took 24 of the 92 minutes of one
  job, and the whole compiler 4 of those. On 28 December, with the native program in: about 21 of 79 minutes, and the
  compiler's own check two and a half (one run each, on GitHub's machines, whose speed varies).

| # | Work | Waits on | Size |
|---|---|---|---|
| 2.0 | Owner's answers to the blocking questions (§6, first group) | — | — |
| 2.1 | Lowering framework: `ccam_lowering.cap` emits v0.2-M documents; scalar parity with the v0.1 lowering, checked by M-SUB-01 through the lowering. **Acceptance conditions (Q-M1, layers 1 and 2):** no production entry point loads a CCAM document from a file or JSON; documents are constructible only in the lowering module, in memory; loaders exist only in test-toolchain files; the lowering takes each module name from the checker's file identity (pinned text for `lib/` and Seachest), never from declaration text; `tests/test_ccam_m_production_boundary.py` lists the lowering module as the one exception; and the build writes the fragment pins of every reserved module into `build/ccam_pins.cap` through `tools/privileged_table.py` (G2-4c). If documents are ever cached or shipped between processes, they are sealed as the native image is (layer 4) | — | 800 |
| 2.2 | Evaluator performance: integer dispatch, the amortised envelope, driver `tools/ccam_m_eval.cap` | — | 900 |
| 2.3 | Strings and literals, runtime checks with the diagnostic table and the exact source messages | Integer labels and the pc rule (2.14) for `char_str`, `int_to_str` and interpolation; the rest can start | 1,200 |
| 2.4 | Structs as records, `List<T>` as a library over arrays, reference optionals | — | 1,500 + 400 library |
| 2.5 | Constants and globals | — (G1-6, #1103) | 300 |
| 2.6 | Enums, `match`, `Result`, `?`; `int?`/`bool?` | — (G1-1, G1-5, #1103) | 900 |
| 2.7 | Integer bit operations and wrapping arithmetic (new instructions, new profile version) | P1 | 400 + validator and evaluator 300 |
| 2.8 | `Map<T>` as a library (deterministic table with a bounded worst case, insertion order; G2-3) | — (G2-3; SPEC's row changes with the source runtimes) | 700 |
| 2.9 | Closures and function values (defunctionalised) | — (G1-13) | 700 |
| 2.10 | Effects the compiler uses: arguments, directory reads under the path types and the launcher's preopens (§3.1), standard output, `print`'s encoding | Q-E1, G2-2, G2-6, G1-11 | 900 |
| 2.11 | Sanitisers as intrinsics: `escape_*`, `validate_*` | G1-7/G1-8 as revised (origin mark) | 800 |
| 2.12 | Construction and read restrictions in the validator (G2-4), then sink types, opaque/sensitive/public structs, module privacy, policies and grants lowered as restricted records (G2-5, G2-6) | G2-4, G2-5, G2-6, and the binding shapes for bool, optional and enum roles | 1,200 |
| 2.13 | Acceptance harness: the compiler in the evaluator against the C and native builds, on the corpus and on itself; a CI job sized to fit | 2.1–2.12, 2.14, 2.15 | 400 |
| 2.14 | Implicit-flow mirror (I8): integer labels (I3, decision 19, including `ByteInt` and the binary label of P16), the origin mark (15), the pc label with R4 and I5 (`branch`, `branch_none` and `match_tag` on a labelled value; building a variant under labelled control is a write), `int_to_bytes` and `bytes_from_byte` by label (11), compare-only digests (14b), `unmark` and the pinned compiler's exemption (P15) | The source rules of the implicit-flow stack, landing in the same release | 1,500 |
| 2.15 | Linearity in the validator (P7, G2-14 in #1100): `linear` descriptors released exactly once on every path (CWE-772, CWE-1341, CWE-672), Move values (`Secret`, host authorities) | G2-14 decided | 600 |

Total: about 13,500 lines, of which about 1,500 are library code. Concurrency (P3) and the lock
discipline (P17) are outside step 2's acceptance; the compiler uses neither.

## 4. Step 3: `compiler/native.cap` from validated v0.2-M

`native.cap` (4,872 lines on 14 December) lowers the checked tree directly today, recorded as a deviation in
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
| 3.7 | Remove the direct checked-tree path and close the deviation. **Gated** on 2.12 (construction restrictions), 2.14 (labels) and 2.15 (linearity): until then the checked tree carries protections that validated CCAM would not, and closing the deviation would drop them. **Also gated on every language feature the validator still rejects:** the direct native path cannot be removed while any program the checker accepts has no validated CCAM form. Today that includes the display, shared-memory and network authorities (TCP/UDP, `NetAddress`), which group 2 leaves rejected fail-closed, the lock discipline (G3-4) and concurrency (G3-1); step 3.7 starts only when this list is empty or each remaining item is recorded by David as out of the native backend's scope | 300 |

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

These are listed with their handling in `CCAM-V02-VALIDATOR.md` §4.

- **Decided:** Q-V1, Q-V2, Q-R1, Q-R2, Q-O1, Q-G1, Q-L1, Q-L2, Q-L3, Q-L4, Q-I1 and Q-E2 by
  group 1 (decision 6); Q-L6 by decisions 9 (I3), 11 and 19; Q-L7 (implicit flow, recorded in
  #1105) by decision 9 (I8). Q-L2/Q-I1 are answered in their revised form by R1 and R2
  (approved, decision 2 of 14 December); they and Q-L6/Q-L7 are implemented in step 2.14.
- **Decided on 14 December** (decision 2, the amendment's groups 2 and 3 as recommended): Q-E1
  (G2-2), Q-R3 (G2-5), Q-S1 and Q-S2 (G2-7, G2-8), Q-L5 (G2-9), Q-B1 (G2-10), and Q-E3 (G2-17:
  an `exit` status outside 0..255 is a failed run-time check, CWE-681, status 101; the source
  side is fixed separately, decision 3 of 14 December). None is open.

### 6.2 What the language has and the profile lacks

Each would be a new profile version (profile §14), except that decision 6 completes v0.2-M in
place. **All are answered** by the amendment as approved (decisions 6 of 13 December and 2 of
14 December): P1 by G2-1, P3 by G3-1, P4 by G2-2, P5 by G2-6, P6 by G2-4, P7 by G2-14, P8 by
G3-3, P9 by G2-11, P11 by G2-3 (a deterministic table with a bounded worst case, no key), P13 by
G2-12, P15 by G2-15 (option c), P16 by G2-16 (the binary label), P17 by G3-4. The questions are
kept below as they were put.

| Id | Question |
|---|---|
| P1 | **Bit operations and wrapping arithmetic.** `&`, `|`, `^`, `~`, `>>`, `>>>`, checked `<<` and `wrapping_*` have no instruction. The compiler, `Map`'s SipHash and Seachest's SHA-256 (embedded in the compiler) all need them. |
| P2 | **Function values.** Decided: defunctionalised, no indirect call (G1-13). |
| P3 | **Concurrency (v0.7).** Actors, per-actor heaps and envelopes, mailboxes with linear credits, deep copy, a trap stopping the program, A4 sendability, A5 confined constants with decision 17 (no actor reads a constant that can hold a function value), A6 (nothing blocks inside an actor, with decision 17's exemption for Main's constructor), opaque result enums, and a deterministic schedule as an input: a new profile (for example v0.3-A), designed after step 3 (G3-1). |
| P4 | **Host capabilities.** The language now has `Directory` with rights and path types (no string names a place), `Environment` grants, `StandardOutput`, display, shared memory, clock, TCP/UDP and `NetAddress`; the profile's eight kinds take string paths and names. Should the capability table be replaced by the language's handles? |
| P5 | **Sink types.** (G2-6; blocking the sink-type rows until the validator enforces it.) `CSource`, the CSV field/row/file types, `Url` and the path types guarantee their contents by construction in the source. Should CCAM represent them (labels, or descriptors whose constructors the validator restricts), so that a lowering bug cannot forge one, or are they library records trusted from the checker? |
| P6 | **Construction restrictions.** `Grant<P>`, `opaque`, `sensitive` and `public` structs, opaque enums, `linear` structs and module privacy are enforced only by the source checker; in CCAM any function may `new_record` any descriptor. G2-4 (revised in #1100): the validator derives construction and read restrictions from descriptor attributes and module-qualified names. Every row that depends on it is blocked until it is in the validator. |
| P7 | **Linear and Move types** (`linear struct`, K1.1; `Environment`, `Secret`, task handles): the review's answer is yes, in v0.2-M group 2 (step 2.15), because linearity is a sequential property (CWE-772, CWE-1341, CWE-672); #1100 moves it from G3-2 to G2-14. |
| P8 | **Input labels (D1, echo to the requester) and classification levels**: should they be CCAM labels? |
| P9 | **Termination budgets (D16)**: lowered to `check`s against counters, or a machine-level budget? |
| P10 | **`trust()`**: decided, deleted (G1-12). |
| P11 | **`Map`'s key**: decision 13 keeps the compiler off Seachest's full DRBG, so the key cannot come from it in the compiler. Approved: a deterministic table with a bounded worst case, no key (G2-3, decision 2 of 14 December). |
| P12 | **Generics**: decided, monomorphised (G1-14). |
| P13 | **Optimisation charges** (#1091 Q4): should "an optimisation may lower step and heap charges, never raise them" become a profile obligation (an M-OPT-01 stated against pairs of programs), with resource traps excluded as §2 above explains? |
| P14 | Done: the profile's header is updated in #1103 (normative, completed in place). |
| P15 | (G2-15 in #1100.) **The pinned compiler's exemption in CCAM** (decision 16). Under R4/I5 and the origin mark the compiler cannot compile itself, so decision 16 exempts the whole pinned compiler. How does CCAM represent that without making an exemption expressible to other programs? Options: (a) a flag or per-function "decoder" mark in the CCAM document, set by the lowering: expressible by any document and by any lowering bug, so refused; (b) no exemption in CCAM, with the compiler's lowered program checked under the full rules: it fails, so step 2's acceptance could never pass; (c) the exemption keyed to the validator's own pinned input: the validator is built with the digest of the compiler's exact lowered document (computed at build time from the pinned sources, as the compiler's pins are, decision 16 and #1114), relaxes only declassification (decisions and value flows under R4/I5 and the origin mark, and `unmark`), and keeps every sink, secret and construction rule; any other document, including one containing an exact copy of compiler functions, gets the full rules, and the exemption is counted in the audit as `unmark` sites are. **Recommendation: (c).** |
| P16 | (G2-16 in #1100.) **Binary data is not text** (S2: `Bytes`, `ByteBuffer`, `ByteInt`). CCAM's `bytes` carry text labels only, so a lowered `Bytes` could become text. Options: (a) a **binary** label on `bytes`: no sink accepts it, it joins nothing but binary, `bytes_at` of it gives a labelled integer (the `ByteInt` rule, under step 2.14), and the only way out is a `text_of_bytes` intrinsic giving `tainted?`; (b) `Bytes` as a record over an integer array whose descriptor G2-4 restricts. **Recommendation: (a)**, which mirrors S2 rule for rule in the label checker that already exists. |
| P17 | (G3-4 in #1100.) **Lock discipline** (`lockable`, `locking`, `lock_order`; K1.2–K1.4). The sections have no run-time effect yet, so a lowering would erase them, and with them CWE-667 and CWE-833. Options: (a) erase them and trust the source checker until threads exist; (b) a `lockable` descriptor attribute, `lock_enter`/`lock_exit` instructions on a path, a lock-held set per instruction checked by the validator (fields of a lockable record read or written only while it is held, release on every path, no re-entry), and the program's lock order checked at each `lock_enter` through call summaries. **Recommendation: (b)**, in group 3, before any lockable code is lowered; until then lockable code is not lowered (blocked, not erased). |
