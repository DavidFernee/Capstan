# CCAM v0.2-M, amendment 1: answers to the step-1 questions, for acceptance as a set

**Status:** **group 1 accepted as a set** by the project owner on 13 December 2026, 11:54
(`docs/architecture/DECISIONS-2026-12-13.md`, decision 6), which also chose to complete the
profile in place as `ccam-0.2-m`. The password builtins are removed (decision 7), so G1-8 and
G2-13 stand as written. Groups 2 and 3 remain proposed. Accepted answers are written into
`CCAM-V02-MANAGED.md` and implemented, each with vectors, in step 2's stack; the validator keeps
rejecting what groups 2 and 3 would decide.

Proposed by the review session's CCAM sub-agent, 13 December 2026, for acceptance as a set, as
the G1 contract answers were accepted.

**What it answers:**

- the questions step 1 found in the profile (Q-*, from `docs/architecture/CCAM-V02-VALIDATOR.md`
  §4);
- the gaps between the language and the profile (P1–P14, from
  `docs/architecture/CCAM-V02-MIGRATION-PLAN.md` §6.2);
- the evaluator's amortised envelope check.

**How the answers were chosen.** Each answer cites what already settles it, wherever something
does:

- `docs/SPEC.md`;
- the decision records (`DECISIONS-2026-12-11.md`, `DECISIONS-2026-12-13.md`);
- the sink-type decisions S0–S6 (`docs/proposals/SINK-TYPES-V0.1.md`);
- the path decisions D1–D8 (`SINK-TYPES-PATHS-V0.1.md`, in #1074);
- the CSource decision (`CSOURCE-V0.2.md` §11);
- the concurrency decisions (`docs/proposals/CONCURRENCY-IMPLEMENTATION-PLAN.md`);
- termination T1–T10 (`TERMINATION-V0.1.md`);
- the compiler's checker where it is the implemented rule.

Where nothing settles a question, the entry says **design choice**. It then gives the
recommendation that makes the vulnerability inexpressible (David's governing rule) and the main
alternative.

**Versioning** (decided: completed in place, decision 6). Profile §14 says new instructions need a new profile version, and Amendment 2 D3
freezes a profile once proofs are stated against it. No proof is stated against v0.2-M, and
nothing outside step 1's stack implements it. **Recommendation:** these answers complete
`ccam-0.2-m` itself, and the profile is frozen when they are written into it. Alternative: call
the completed profile `ccam-0.3-m` and leave v0.2-M as a never-implemented draft.

## Group 1: needed to start step 2 (accepted 13 December 2026, decision 6)

Step 2's first stages (migration plan 2.1–2.6) need these answers. They cover the lowering
framework, strings and literals, structs and lists, constants, enums, `match` and closures,
optionals and terminal output.

**G1-1. Q-V1: variant groups.** *Design choice.*
- **Recommendation:**
  - `as_group dst, src`: converts `ref D` to `ref G` when D is a member of G. It cannot fail.
  - `match_tag obj, cases`: `obj` is a non-optional `ref G`. `cases` lists every member of G
    exactly once, each as `{desc, dst, target}`. It writes the narrowed `ref D` into `dst` and
    jumps to `target`. It has no default and is exhaustive.
  - There is no other way from `ref G` to `ref D`, and `get_field` does not apply to `ref G`.
- **Reason:** a reference is narrowed only by the dispatch that proves its variant, so type
  confusion between variants cannot be written.
- **Grounding:** SPEC requires enums with payloads, `match` and `Result`/`?`, and §"Function types
  and closures" lowers closures to enums. The closures' extra variant becomes an explicit case
  that runs `check` with a CWE-617 diagnostic, as SPEC prescribes.
- **Alternative:** a `default` target plus a checked `downcast` that traps `descriptor_mismatch`.
  It is more compact, but it keeps a run-time type check reachable.

**G1-2. Q-V2: a record in two groups.** *Settled.*
- **Recommendation:** a record belongs to at most one group, as step 1 already does.
- **Grounding:** a source variant belongs to exactly one enum, and monomorphisation gives each
  generic instance its own variant records (V0.5-DESIGN §1).

**G1-3. Q-R1: partial records.** *Settled.*
- **Recommendation:** `new_record` takes exactly one argument per field. `uninitialised_field`
  stays as a defensive trap, plus the global case in G1-6.
- **Grounding:** the checker refuses a struct literal that leaves a field out (`error[CWE-908]`,
  "field … is not initialised").

**G1-4. Q-R2: `get_field` on an optional.** *Settled.*
- **Recommendation:** only a non-optional `ref D`. The lowering unwraps with `branch_none` first.
- **Grounding:** SPEC: "an optional must be unwrapped with `if (let …)` before use".

**G1-5. Q-O1: `unbox`.** *Settled in substance.*
- **Recommendation:** `unbox dst, src` converts `int?`/`bool?` to `int`/`bool` and traps
  `none_unwrapped` on `None`, like `unwrap`. `some`/`unwrap` stay for `ref` and `bytes`; `box`
  makes `int?`/`bool?`.
- **Grounding:** the trap is defensive, because SPEC's `if (let …)` lowers to `branch_none`
  before `unbox`. Using `unwrap`'s trap keeps one meaning for one fault.

**G1-6. Q-G1: globals.** *Design choice*, inside a settled frame.
- **Recommendation:**
  - The program names a globals record descriptor, whose fields are all immutable, and an
    `init` function. The machine allocates the record with every field uninitialised and runs
    `init` before the entry.
  - `init_global field, src` writes a field once. It is valid only in `init`, and it traps if the
    field is already set.
  - `get_global dst, field` reads a field. It traps `uninitialised_field` if the field is unset.
  - The record is a root (§5).
- **Reason:** constants cannot be changed after initialisation by any instruction, so a lowering
  bug cannot overwrite a constant.
- **Grounding:** SPEC has no mutable globals, only constants. Constants get their values before
  `main`, in declaration order, and reading one early is `error[CWE-457]`.
- **Alternative:** a mutable globals record passed to the entry as a parameter, as §6 literally
  reads. It is simpler, but a lowering bug could then rewrite a constant.

**G1-7. Q-L2: `relabel`.** *Settled in direction.*
- **Recommendation:** delete `relabel`. Every label change is an `intrinsic` that computes its
  result from its input bytes, with a declared label signature:
  - `escape_html`, `escape_log` and `escape_csv` give `html`, `log` and `csv`;
  - `escape_json` gives `trusted`;
  - `validate_ident` gives `bytes trusted?`;
  - `validate_int` and `validate_range` give `int?`;
  - `taint` takes any label except `secret`, gives `tainted` and changes no byte.

  Each intrinsic has a reference definition in Capstan and its own vectors.
- **Reason:** a label change separate from the transformation would let a program call bytes
  escaped without escaping them, which is exactly the laundering S0 removed.
- **Grounding:** S0 ("delete `check_laundering` and `trust()`"); SPEC's escapers, validators and
  `taint(s) → Tainted` (a `Secret` cannot be read).

**G1-8. Q-I1: the intrinsic table.** *Settled in content.*
- **Recommendation:** the closed table is:
  - the escapers and validators of G1-7, plus `taint`;
  - `secret_eq`, already an instruction.

  Hashing and every other Seachest function is library code in Capstan, compiled through CCAM
  once P1 gives bit operations; it is not an intrinsic. The password builtins are not
  intrinsics.
- **Reason:** fewer primitives to trust. The profile reserves intrinsics for what the machine
  cannot express more cheaply (§6), and Seachest is Capstan code already.
- **Grounding:** SPEC's builtin table; the passwordless decision of 8 December, which removed
  password authentication (SPEC still lists `hash_password`; see P14).

**G1-9. Q-L1: `log`/`csv` joined to trusted text.** *Settled.*
- **Recommendation:** CCAM keeps rejecting `log+trusted` and `csv+trusted`. The lowering emits
  fixed text as a literal labelled `log`/`csv` (G1-10), and passes computed text through
  `escape_log`/`escape_csv` before the join.
- **Grounding:** SPEC: `LogText` joins fixed text as written and encodes computed parts; `CsvText`
  joins only fixed text. S1 says the compiler applies `escape_log` to computed parts, and these
  are exactly that rule.

**G1-10. Q-L4: literal labels.** *Settled.*
- **Recommendation:** a literal may be `trusted`, `tainted`, `html`, `log` or `csv`, never
  `secret`, as step 1 already does.
- **Grounding:** SPEC: fixed text joins `Html`, `LogText` and `CsvText` as written. The checker
  refuses hard-coded credentials (`error[CWE-798]`), and Secrets come only from `secret_env`.

**G1-11. Q-E2: terminal output and the data channel.** *Settled.*
- **Recommendation:** split the profile's `write_stdout` into two operations on one ordered
  stream:
  - `print` takes only `log`;
  - `write` takes only `trusted`, through the `StandardOutput` capability (P4).

  The same split applies to standard error. A run's trace keeps their order.
- **Reason:** one sink per label, so text can never reach the terminal without the encoding.
- **Grounding:** SPEC: `print` encodes computed parts (S1), `stdout_write` is a data channel for
  trusted `string` only, and both "share one buffer … so output keeps its order".

**G1-12. Q-L3: `trust()`.** *Settled.*
- **Recommendation:** delete the audited `relabel` and the audit table from the profile.
- **Grounding:** S0 deleted `trust()`. It is a release-build error today (checker, CWE-20).

**G1-13. P2: function values.** *Settled.*
- **Recommendation:** no indirect call, ever. Closures reach CCAM already defunctionalised into
  enums and dispatchers, using G1-1.
- **Grounding:** SPEC §"Function types and closures": "function types are defunctionalised before
  checking … There are no code pointers."

**G1-14. P12: generics.** *Settled.*
- **Recommendation:** CCAM never sees a type parameter, because the lowering takes the
  monomorphised program.
- **Grounding:** V0.5-DESIGN §1 ("the initial implementation will use monomorphisation"); generics
  are checked parametrically (decision of 8 December) and compiled per instance.

**G1-15. Amortised envelope check (evaluator).** *An implementation choice the profile permits;
no profile change.*
- **Recommendation:** the evaluator keeps a bound B: the reachable size at the last collection
  plus everything allocated since.
  - While B after an allocation is at most G, the allocation succeeds with no check, because
    the reachable size can only be smaller.
  - Past G, it collects, recomputes B exactly, and traps only if the exact reachable size after
    the allocation exceeds G.

  The exact per-allocation mode stays for the conformance vectors and for charge comparison.
- **Reason:** it conforms to §7 by construction and makes running the compiler in the evaluator
  feasible (step 2's acceptance).
- **Grounding:** §7's must-succeed/may-trap envelope. The compiler's run allocates millions of
  objects.

## Group 2: needed before step 2 completes

**G2-1. P1: bit operations and wrapping arithmetic.** *Settled in semantics; the profile must
gain instructions.*
- **Recommendation:** add `and_i`, `or_i`, `xor_i`, `not_i`; `shl_i`, which traps
  `invalid_shift` outside 0..63 and `integer_overflow` when a bit is lost; `shr_i` and `ushr_i`,
  which trap `invalid_shift`; and `wrapping_add`, `wrapping_sub`, `wrapping_mul` and
  `wrapping_shl`. Each is defined exactly as in SPEC, and §10 maps the traps to SPEC's CWEs
  (1335, 190).
- **Grounding:** SPEC §Expressions defines every operator and `wrapping_*`. The compiler,
  `Map`'s SipHash and Seachest need them.

**G2-2. Q-E1 and P4: effects and capabilities.** *Settled in direction by SPEC's host API.*
- **Recommendation:** replace the profile's eight capability kinds with the language's own
  authorities, issued only to the entry (SPEC: issuers are callable only in `main` or a test):
  - `Args`: `arg_count`; `arg(i, max)` gives `bytes tainted?`, `None` out of range.
  - `StandardOutput`: G1-11.
  - `StandardInput`: `read_line(max)` and `read_bytes(n)` give `bytes tainted?`.
  - `Environment` with its granted names: `env_get(name, max)` gives `bytes tainted?`.
  - `secret_env(name, max)` gives `bytes secret?`.
  - `Directory` with its rights: `dir_read`, `dir_list`, `dir_write`, `dir_create`, `dir_make`,
    `dir_remove`, `dir_sub`, `dir_error`, on `RelPath`/`PathName` values (G2-6).
  - `Clock`; the display and shared-memory authorities; the TCP/UDP authorities with
    `NetAddress`.
  - `Random`, for Seachest's DRBG seeding only (G2-4).
  - `exit`.

  Operations behave as SPEC states: they give `None` or a negative host error, or they trap
  `effect_failed`, with the CWE SPEC names as detail, exactly where SPEC says the program stops
  (CWE-789 limits, CWE-862 ungranted names).

  `read_file`, `write_file` and every string path are gone.
- **Reason:** string paths in CCAM would make a place nameable by a string, which D1 made
  inexpressible in the source.
- **Grounding:** SPEC §Built-in functions; D1–D8; S4; `DECISIONS-2026-12-11` item 9
  (`secret_env` stays main-only until v0.7).

**G2-3. P11: `Map`'s key.** *Settled.*
- **Recommendation:** the per-process SipHash key comes from Seachest's DRBG, which `Map`'s
  library code calls at first use. In the input record it is part of the `Random` input.
- **Grounding:** SPEC §Types: `Map` (SipHash-1-3 under a random per-process key); SPEC: programs
  get randomness from `seachest_random()`, and `os_random_bytes` is callable only from
  `lib/seachest/`.

**G2-4. P6: construction restrictions** (grants, `opaque`, `sensitive`, `public`, module
privacy). *Design choice.*
- **Recommendation:** each descriptor may name the functions allowed to `new_record` it and to
  read or write its fields, and the validator enforces those lists. The lowering fills them
  from:
  - module privacy;
  - `opaque` (defining module only);
  - `sensitive` (protected functions, policies and tests);
  - `Grant<P>` (only the generated `authorize` for P).

  The `Random` capability may be passed only into `lib/seachest` functions, by the same
  mechanism.
- **Reason:** without it, any CCAM function can forge a grant or open a vault, so a lowering bug
  would bring back CWE-862/CWE-284. The label checker exists for exactly this reason (RFC
  §21.1 item 2).
- **Alternative:** trust the source checker for these, and catch a lowering bug only by testing.

**G2-5. Q-R3: `ref_same`.** *Settled in use.*
- **Recommendation:** operands are two non-optional references of the same descriptor, giving
  `bool`. It is allowed only in generated policy and `authorize` functions, by G2-4's lists.
- **Grounding:** SPEC §"Proposed reference values": identity is "not exposed as a general `==`",
  and is used for "policy-grant role binding".

**G2-6. P5: sink types** (`CSource`, the CSV field/row/file types, `Url`, `RelPath`, `PathName`,
`NetAddress`). *Design choice.*
- **Recommendation:** they are records whose descriptors G2-4 restricts to their constructor
  functions. The constructors are library code or intrinsics, each with its validity rule and
  vectors. Effects that take them (G2-2) require exactly those descriptors.
- **Reason:** a forged `RelPath` or `CSource` value then cannot be expressed in CCAM, which is the
  property S0–S6 and D1–D8 give the source.
- **Alternative:** new CCAM labels per sink type. That gives more labels and the same effect, but
  no structure.

**G2-7. Q-S1: a secret's length and slices.** *Settled.*
- **Recommendation:** `bytes_len` on `secret` is allowed. `bytes_slice` and `bytes_concat` on
  `secret` stay refused.
- **Grounding:** SPEC §Secret comparison ("treat both lengths as public"); SPEC §Types (a `Secret`
  cannot be "concatenated … or read").

**G2-8. Q-S2: `secret_eq`'s operands.** *Settled.*
- **Recommendation:** the first operand is `secret`; the second is `secret`, `trusted` or
  `tainted`. The result is `bool`.
- **Grounding:** this is the checker's rule (`checker.cap`, `secret_eq`: first `Secret`, second
  `Secret`, a string or `Tainted`). Comparing a request's token with a stored secret is the
  common case.

**G2-9. Q-L5: `sql` and `shell`.** *Settled.*
- **Recommendation:** remove both labels from the profile.
- **Grounding:** `sql_query` takes a literal and bound parameters, and `run` takes literals and
  `--name=` integers (S3, S3a). No source type carries either label.

**G2-10. Q-B1: over-long concatenation.** *Design choice, minor.*
- **Recommendation:** state that G is at most 2^31, so `heap_exhausted` covers it, as step 1
  does.
- **Alternative:** a named trap `invalid_length`.

**G2-11. P9: termination budgets.** *Settled for sequential code.*
- **Recommendation:** no machine budget. Loops and recursion carry compile-time termination
  arguments (T1–T10), so CCAM needs nothing beyond `max_steps`. Handler step budgets and hop
  budgets (D16(2), D16(3)) belong to the actor profile (Group 3).
- **Grounding:** `TERMINATION-V0.1.md` (adopted 10 December).

**G2-12. P13: the charge rule.** *Design choice.*
- **Recommendation:** add obligation **M-OPT-01**: for validated programs A and B, where B is an
  optimisation of A, and for every input record and configuration under which neither run ends
  in a resource trap:
  - B's trace and observable outcome equal A's (trap locations excepted);
  - B's step count is at most A's;
  - B's peak reachable size after an allocation is at most A's.

  `ccam_m_charges.cap` is its test harness.
- **Reason:** an optimisation can then never turn a program that fits its budgets into one that
  does not.
- **Grounding:** #1091 Q4; David's native benchmark rule of 13 December ("tighten as the
  optimisation stages land", limits never raised).
- **Alternative:** per-stage benchmark gates only.

**G2-13. P14: docs fix.** *Not a decision.*
- **Recommendation:** the docs lane updates the profile's status line (Amendment 1 approved;
  step 1 implemented). It folds this amendment into the profile, and removes SPEC's password
  builtins in line with the decision of 8 December.

## Group 3: later

**G3-1. P3: concurrency (v0.7).** *Settled in design; needs its own profile.*
- **Recommendation:** a separate profile `ccam-0.3-a` (actors), designed after step 3. It covers:
  - actor identities with a per-actor heap and envelope (D2, D10);
  - the compiler-generated copier as the only path between heaps (D1, D24);
  - mailboxes with linear credits (D15, D18, D19);
  - FIFO order per sender–receiver pair (D26);
  - a trap stopping the program (D3);
  - heap accounting at send (D29);
  - handler step and hop budgets (D16, D21, D28);
  - the schedule as an input for M-DET-01.
- **Grounding:** the concurrency decisions; D11 (the compiler needs no actors), so step 2's
  acceptance does not wait for it.

**G3-2. P7: linear and Move types.** *Design choice.*
- **Recommendation:** the validator checks linearity of Move values (host authorities, `Secret`,
  per `DECISIONS-2026-12-11` item 1) with the actor profile, where moves across actors make it
  matter (A10).
- **Alternative:** check it in v0.2-M for host authorities now.

**G3-3. P8: input labels and classification.** *Design choice.*
- **Recommendation:** an input-label dimension on byte strings and records, checked by the label
  checker, when the HTTP server (Topsail) makes public routes run. Classification levels follow
  the classification RFC.
- **Grounding:** SPEC §Input labels (D1, echo decision of 7 December).
- **Alternative:** rely on the source analysis only.

## Summary for acceptance

Accepting this proposal decides G1-1 to G1-15, G2-1 to G2-13 and G3-1 to G3-3 as recommended.
Each "settled" entry only records what SPEC or an earlier decision already fixed. The design
choices to look at are:

- G1-1 (exhaustive `match_tag` with narrowing);
- G1-6 (write-once globals);
- G2-4 and G2-6 (construction lists; sink types as restricted records);
- G2-10;
- G2-12 (M-OPT-01);
- G3-2 and G3-3.
