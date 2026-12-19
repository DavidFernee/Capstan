# CCAM v0.2-M, amendment 1: answers to the step-1 questions, for acceptance as a set

**Status:** **approved in full.** Group 1 was accepted as a set by the project owner on
13 December 2026, 11:54 (`docs/architecture/DECISIONS-2026-12-13.md`, decision 6), which also
chose to complete the profile in place as `ccam-0.2-m`. After two independent reviews the
amendment was revised on 14 December, and David approved every item of "Decisions for David"
as recommended on 14 December 2026, 10:05 (`DECISIONS-2026-12-14.md`, decision 2, #1126): R1 and
R2 replace G1-7 and G1-8, and groups 2 and 3 are approved. The source side of G2-17 (the `exit`
status) is fixed in the language separately (decision 3 of 14 December); CCAM's side matches it.
The password builtins are removed (decision 7 of 13 December). Approved answers are written into
`CCAM-V02-MANAGED.md` and implemented, each with vectors: R1, R2 and G2-15 with the CCAM label
step of the implicit-flow stack (I8, migration plan step 2.14), the rest of group 2 as its own
stack of pull requests; the validator keeps rejecting each point until its implementation lands.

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
  - *As implemented (#1103, after review):* the validator proves definite assignment over
    `init`, so a second write or an early read is a validation error (CWE-457) and the traps
    are defensive; the globals record is never built by `new_record` nor a variant member.
  - *Immutable binding (re-review of #1103, M1):* as in SPEC, the binding is immutable, not the
    object: sequential code may change a constant's array or mutable field, as SPEC allows
    (`C.push(...)` on a `const List`). The validator classifies each globals field as Static or
    confined exactly as SPEC's "constants confined" section does, and G3-1 enforces A5 and
    decision 17 on that classification. Whether constants should be deeply immutable in the
    language is a separate question for David.
- **Reason:** no instruction can rebind a constant after initialisation, so a lowering bug
  cannot overwrite one.
- **Grounding:** SPEC has no mutable globals, only constants. Constants get their values before
  `main`, in declaration order, and reading one early is `error[CWE-457]`.
- **Alternative:** a mutable globals record passed to the entry as a parameter, as §6 literally
  reads. It is simpler, but a lowering bug could then rewrite a constant.

**G1-7. Q-L2: `relabel`.** *Settled in direction.* **Superseded by R1 below** (decision 15),
approved on 14 December (decision 2); `relabel` stays deleted.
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

**G1-8. Q-I1: the intrinsic table.** *Settled in content.* **Superseded by R2 below**
(decisions 14 and 15), approved on 14 December (decision 2).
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
- **Wiping (review note):** in the amortised mode a secret that becomes unreachable is reclaimed,
  and so zeroed and logged in the wiping log, only at the next collection, which may be much
  later than in the exact mode; until then its bytes stay in the evaluator's heap, bounded by G.
  The end-of-run wipe (`ccam_m_exit_wipes`) still zeroes every live secret. This changes nothing
  for native code, whose §11 obligation 4 is about its own collector, but the wiping log of an
  amortised run must not be read as showing prompt wiping.
- **Reason:** it conforms to §7 by construction and makes running the compiler in the evaluator
  feasible (step 2's acceptance).
- **Grounding:** §7's must-succeed/may-trap envelope. The compiler's run allocates millions of
  objects.

### Superseding revisions of G1-7 and G1-8 (approved, decision 2 of 14 December)

**R1. Supersedes G1-7: intrinsics keep the origin mark.** *Design.* **Approved** (decision 2 of 14 December), replacing G1-7.
- **Why G1-7 no longer stands:** decision 15 makes validators and escapers remove `Tainted` but
  keep a "came from input" mark, which flows through everything computed from the value,
  numbers included (decisions 15 and 19). G1-7's signatures (`validate_ident` gives
  `bytes trusted?`, `validate_int` gives `int?`) drop that mark, so CCAM could not tell
  `hash(validate_ident(x))` (refused by 14b) from `hash` of program-owned text (allowed).
- **Recommendation:** every byte string and integer type carries, besides its label, an origin
  mark: **none**, **marked** (came from input) or **derived** (computed from marked data by
  arithmetic, byte access or a digest, not by a validator or escaper). Joins take the strongest.
  Input effects give `tainted` and **marked**. The intrinsics compute their results and keep the
  mark:
  - `escape_html`, `escape_log`, `escape_csv`: `html`, `log`, `csv`, mark kept;
  - `escape_json`: `trusted`, mark kept;
  - `validate_ident`: `bytes trusted?`, mark kept; `validate_int`, `validate_range`: `int?`,
    marked (an origin-marked integer, not a labelled one, as the source's lexer note of
    13 December records);
  - `taint`: any label except `secret` to `tainted`, mark kept, bytes unchanged;
  - no intrinsic removes a mark, and every validator and escaper **refuses a derived operand**,
    so a digest or a rebuilt string cannot be made storable by validating it again.
  A comparison of a marked or derived value is a decision about input (R4, I5).
- **Reason:** decision 15 states that no validator is exempt; without the mark in CCAM, a
  lowering bug could turn validated input into program-owned data and reopen 14b and the
  piece-by-piece rebuilding decision 15 closes.
- **Grounding:** decisions 14b, 15, 19; the "derived" transfer rule of the source's laundering
  analysis (`derived(unmark(e)) = true`, #1110). The CCAM rule lands with the source rule (I8),
  in step 2.14 of the migration plan.

**R2. Supersedes G1-8: the intrinsic table, and compare-only digests.** *Design.*
**Approved** (decision 2 of 14 December), replacing G1-8.
- **Recommendation:** the closed table is R1's escapers and validators, `taint`, `secret_eq` (an
  instruction), `text_of_bytes` if G2-16 is accepted, and `unmark` (decision 10) only under
  G2-15's exemption. Hashing and the rest of Seachest stay library code, compiled through CCAM
  (G2-1). **14b in CCAM:** the result of any computation over derived data is derived (R1), and
  an unkeyed digest is such a computation, whether Seachest's or written by hand. A **derived**
  value is accepted only as an operand of a comparison (`bytes_eq`, `eq_i`, and the
  constant-time comparison Seachest exposes), whose result is a decision about input; it reaches
  no sink, no validator or escaper, no conversion to text, and no effect argument. Storing or
  publishing goes through 14c's AES-CMAC under an opaque deployment key, whose result type
  Seachest declares and G2-4 restricts to Seachest's constructor. Required negative vectors:
  `hash(validate_ident(x))` stored, a hand-written hash over the bytes of validated input stored,
  a digest turned into hex and validated again, and rebuilding input through
  `validate_ident(part) == "lt"` in a loop over its parts (decision 15).
- **Reason:** 14b must hold whatever route the digest takes; a rule keyed to Seachest's function
  names would miss the hand-written hash.
- **Grounding:** decisions 13, 14, 15; decision 1 of 14 December (Seachest's public functions
  take labelled input and return labelled results, except a declared yes/no).

## Group 2: needed before step 2 completes (approved 14 December 2026, decision 2)

**G2-1. P1: bit operations and wrapping arithmetic.** *Settled in semantics; the profile must
gain instructions.*
- **Approved** (decision 2 of 14 December).
- **Recommendation:** add `and_i`, `or_i`, `xor_i`, `not_i`; `shl_i`, which traps
  `invalid_shift` outside 0..63 and `integer_overflow` when a bit is lost; `shr_i` and `ushr_i`,
  which trap `invalid_shift`; and `wrapping_add`, `wrapping_sub`, `wrapping_mul` and
  `wrapping_shl`. Each is defined exactly as in SPEC, and §10 maps the traps to SPEC's CWEs
  (1335, 190).
- **Labels and marks (decision 19):** the result of each operation carries the strongest label
  of its operands (an integer label from input, or the binary label of G2-16 for `ByteInt`) and
  the strongest origin mark (R1), as `add_i` and the other v0.1 operations do once integers carry
  labels; a shift amount counts as an operand. A comparison of a labelled or marked result is a
  decision about input. Whether a labelled operand may make the operation trap is the same
  question as for `add_i`'s overflow: CCAM does what the source does (I8).
- **Grounding:** SPEC §Expressions defines every operator and `wrapping_*`. The compiler,
  `Map`'s SipHash and Seachest need them.

**G2-2. Q-E1 and P4: effects and capabilities.** *Settled in direction by SPEC's host API.*
- **Approved** (decision 2 of 14 December).
- **Recommendation:** replace the profile's eight capability kinds with the language's own
  authorities, issued only to the entry (SPEC: issuers are callable only in `main` or a test):
  - `Args`: `arg_count`; `arg(i, max)` gives `bytes tainted?`, `None` out of range.
  - `StandardOutput`: G1-11.
  - `StandardInput`: `read_line(max)` and `read_bytes(n)` give `bytes tainted?`.
  - `Environment` with its granted names: `env_get(name, max)` gives `bytes tainted?`.
  - `secret_env(name, max)` gives `bytes secret?`.
  - `Directory` with its rights: `dir_read`, `dir_list`, `dir_write`, `dir_create`, `dir_make`,
    `dir_remove`, `dir_sub`, `dir_error`, on `RelPath`/`PathName` values (G2-6).
  - The directory issuers, only to the entry: `host_start_directory(rights)`,
    `host_temp_directory()`, and **`host_arg_directory(i, rights)` and `host_arg_parent(i,
    rights)`, which take a position, never text** (decisions 8 and 18, #1117), with `arg_name(i)`
    giving a `PathName?`. The input record models the launcher's preopens: per argument position,
    at most a directory the argument names and a directory that holds its last name, each a
    captured directory tree, never a path. An issuer gives `None` when the record has no entry
    for that position and kind, as the runtimes do for a program run without the launcher; a
    file's last name is opened only beneath its passed directory. Rights are a literal (CWE-732).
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

**G2-3. P11: `Map`'s key.** *Design choice* (the first answer is withdrawn).
- **Approved: option (b)** (decision 2 of 14 December).
- **Why the first answer fails:** it drew the SipHash key from Seachest's DRBG, but decision 13
  keeps the compiler off the full Seachest module and its DRBG, and the compiler is `Map`'s
  largest user (273 uses).
- **Options:**
  - (a) a keyed hash seeded once per process from the operating system, through a small public
    function like decision 13's SHA-256 (no DRBG, no module handle); in CCAM, 16 bytes of the
    input record. Keeps SPEC's SipHash-1-3; hash flooding stays prevented only while the key is
    secret.
  - (b) a deterministic structure with a bounded worst case: the same table, with each bucket
    that grows past a small bound turned into a balanced tree ordered by key bytes, so every
    operation is O(log n) whatever the keys; iteration stays in insertion order. No key, no
    randomness, no secret to keep.
- **Recommendation: (b).** It makes hash flooding (CWE-407) inexpressible rather than unlikely,
  needs no randomness in the compiler or in CCAM's input record, and makes every run a function
  of the program and its input (M-DET-01). Cost: a language change to SPEC's `Map` row, and some
  speed on adversarial keys only.

**G2-4. P6: construction and read restrictions** (grants, `opaque`, `sensitive`, `public`,
`linear`, opaque enums, module privacy). *Design choice.*
- **Approved** (decision 2 of 14 December).
- **Recommendation:** the validator **derives** the restrictions; the lowering supplies no lists.
  Descriptors carry attributes (`opaque`, `sensitive`, `grant_of: P`, `linear`, `lockable`,
  private fields) and every descriptor and function has a module-qualified name (§3). From those
  alone the validator computes who may:
  - `new_record` a descriptor, or `as_group` a member: for `opaque` structs and opaque enums
    (#1116), functions of the defining module; for `Grant<P>`, only the generated `authorize`
    for P; for `linear`, the defining module (SPEC);
  - read or write a field (`get_field`, `set_field`): private fields, the defining module only;
    `sensitive`, protected functions, policies and tests, as SPEC states;
  - read a narrowed member: `match_tag` writes a member's `ref D`, and the same read
    restrictions apply to `get_field` on it, so matching on a variant from another module never
    opens its private payload.

  Attributes a function needs (protected, policy, test, generated `authorize`) are attributes of
  the function, checked against the call graph (a policy calls no effect; `authorize` for P is
  the only function with `grant_of: P` in its result). The `Random` capability, if G2-3 keeps
  one, may be passed only into Seachest's functions by the same rule.
- **Reason:** with lists filled by the lowering, a lowering bug would write the list; deriving
  the restriction from the declaration leaves a bug only the declaration to get wrong, and the
  declaration is what the source checker also reads. Without any restriction, any CCAM function
  could forge a grant or open a vault (CWE-862, CWE-284). The label checker exists for exactly
  this reason (RFC §21.1 item 2).

**G2-5. Q-R3: `ref_same`.** *Settled in use.*
- **Approved** (decision 2 of 14 December).
- **Recommendation:** operands are two non-optional references of the same descriptor, giving
  `bool`. It is allowed only in generated policy and `authorize` functions, by G2-4's lists.
- **Grounding:** SPEC §"Proposed reference values": identity is "not exposed as a general `==`",
  and is used for "policy-grant role binding".

**G2-6. P5: sink types** (`CSource`, the CSV field/row/file types, `Url`, `RelPath`, `PathName`,
`NetAddress`). *Design choice.*
- **Approved** (decision 2 of 14 December).
- **Recommendation:** they are records whose descriptors G2-4 restricts to their constructor
  functions. The constructors are library code or intrinsics, each with its validity rule and
  vectors. Effects that take them (G2-2) require exactly those descriptors.
- **Reason:** a forged `RelPath` or `CSource` value then cannot be expressed in CCAM, which is the
  property S0–S6 and D1–D8 give the source.
- **Alternative:** new CCAM labels per sink type. That gives more labels and the same effect, but
  no structure.

**G2-7. Q-S1: a secret's length and slices.** *Settled.*
- **Approved** (decision 2 of 14 December).
- **Recommendation:** `bytes_len` on `secret` is allowed. `bytes_slice` and `bytes_concat` on
  `secret` stay refused.
- **Grounding:** SPEC §Secret comparison ("treat both lengths as public"); SPEC §Types (a `Secret`
  cannot be "concatenated … or read").

**G2-8. Q-S2: `secret_eq`'s operands.** *Settled.*
- **Approved** (decision 2 of 14 December).
- **Recommendation:** the first operand is `secret`; the second is `secret`, `trusted` or
  `tainted`. The result is `bool`.
- **Grounding:** this is the checker's rule (`checker.cap`, `secret_eq`: first `Secret`, second
  `Secret`, a string or `Tainted`). Comparing a request's token with a stored secret is the
  common case.

**G2-9. Q-L5: `sql` and `shell`.** *Settled.*
- **Approved** (decision 2 of 14 December).
- **Recommendation:** remove both labels from the profile.
- **Grounding:** `sql_query` takes a literal and bound parameters, and `run` takes literals and
  `--name=` integers (S3, S3a). No source type carries either label.

**G2-10. Q-B1: over-long concatenation.** *Design choice, minor.*
- **Approved** (decision 2 of 14 December).
- **Recommendation:** state that G is at most 2^31, so `heap_exhausted` covers it, as step 1
  does.
- **Alternative:** a named trap `invalid_length`.

**G2-11. P9: termination budgets.** *Settled for sequential code.*
- **Approved** (decision 2 of 14 December).
- **Recommendation:** no machine budget. Loops and recursion carry compile-time termination
  arguments (T1–T10), so CCAM needs nothing beyond `max_steps`. Handler step budgets and hop
  budgets (D16(2), D16(3)) belong to the actor profile (Group 3).
- **Grounding:** `TERMINATION-V0.1.md` (adopted 10 December).

**G2-12. P13: the charge rule.** *Design choice.*
- **Approved** (decision 2 of 14 December).
- **Recommendation:** add obligation **M-OPT-01**: for validated programs A and B, where B is an
  optimisation of A, and for every input record and configuration under which **A** does not
  end in a resource trap:
  - **B does not end in a resource trap either** (`step_limit_exceeded`, `call_depth_exceeded`,
    `heap_exhausted`): an optimisation never makes a run that fits its limits stop on one;
  - B's trace and observable outcome equal A's (trap locations excepted);
  - B's step count, deepest call depth and peak reachable size after an allocation are at most
    A's.

  `ccam_m_charges.cap` is its test harness; when M-OPT-01 is adopted, a resource trap in B where
  A has none is reported as a violation, not as an inconclusive comparison.
- **Reason:** an optimisation can then never turn a program that fits its budgets into one that
  does not.
- **Grounding:** #1091 Q4; David's native benchmark rule of 13 December ("tighten as the
  optimisation stages land", limits never raised).
- **Alternative:** per-stage benchmark gates only.

**G2-13. P14: docs fix.** *Not a decision.*
- Editorial (decision 2 of 14 December).
- **Recommendation:** the docs lane updates the profile's status line (Amendment 1 approved;
  step 1 implemented). It folds this amendment into the profile, and removes SPEC's password
  builtins in line with the decision of 8 December. (The status line is updated in #1103; the
  builtins are removed by decision 7.)

**G2-14. P7: linearity, in v0.2-M** (moved from G3-2, reversed). *Design choice.*
- **Approved** (decision 2 of 14 December).
- **Recommendation:** the validator checks linearity now: a register of a `linear` descriptor
  (SPEC's `linear struct`, K1.1, and every type that holds one, A2/A3), and Move values
  (`Secret`, host authorities, per `DECISIONS-2026-12-11` item 1), is released exactly once on
  every path: moved by a call argument, a return, a `move`, or a store into a field of a linear
  record or a variant payload, or ended by the defining module's `destroy`. Not released is
  `error[CWE-772]`, released twice `CWE-1341`, used after release `CWE-672`, each a validation
  error at the instruction.
- **Reason:** linearity is a sequential property; a lowering bug that drops or duplicates a
  release is a leak or a double release in sequential code, whatever the actor profile does.
- **Grounding:** SPEC's `linear struct` rules; DESIGN-MAP K1.1.

**G2-15. P15: the pinned compiler's exemption (decision 16) in CCAM.** *Design choice.*
- **Approved: option (c)** (decision 2 of 14 December).
- **Options:** (a) a flag or a "decoder" mark in the CCAM document, set by the lowering: any
  document could carry it, so the exemption would be expressible to every program; (b) no
  exemption: the compiler's own lowered program fails R4/I5 and the origin mark, so step 2's
  acceptance could never pass; (c) the exemption keyed to the validator's own pinned input: the
  validator is built with the digest of the compiler's exact lowered document, computed at build
  time from the pinned sources (as the compiler's pins are, #1114), and for that document alone
  relaxes declassification (decisions and value flows under R4/I5 and the origin mark, and
  `unmark`), keeping every sink, secret, construction and linearity rule.
- **Recommendation: (c).** No bit, attribute or instruction in any document grants it; a document
  that contains an exact copy of compiler functions gets the full rules; the exemption is counted
  in the audit beside the `unmark` sites.

**G2-16. P16: binary data is not text.** *Design choice.*
- **Approved** (decision 2 of 14 December).
- **Recommendation:** a **binary** label on `bytes`: no sink accepts it; it joins only binary;
  `bytes_at` and `bytes_len` of it give an integer with the binary label (SPEC's `ByteInt`, which
  never becomes an unlabelled `int`); `bytes_from_byte` and `int_to_bytes` of a binary-labelled
  integer are refused (SPEC: `char_str` of a `ByteInt` is `Tainted`, `int_to_str` is `LogText`,
  mirrored as `tainted` and `log`); the only way to text is the intrinsic `text_of_bytes`, which
  gives `tainted?`.
- **Reason:** S2 makes binary data never text; without a label a lowered `Bytes` is a
  `bytes trusted` that can reach every sink.
- **Alternative:** `Bytes` as a record over an integer array whose descriptor G2-4 restricts:
  more code, the same effect, and no help for `ByteInt`.

**G2-17. Q-E3: `exit(code)` outside 0..255.** *Design choice* (a language change too).
- **Approved** (decision 2 of 14 December). The source side is done separately and first (decision 3 of 14 December, `lane/runtime/exit-status`); CCAM's check uses the same range, CWE and status as that fix, and its vectors are taken from the fix's tests.
- **Proposed refinement** (review session, 14 December; awaiting David's confirmation, not yet
  approved): CCAM traps with its own fixed code
  `exit_status` (detail `CWE-681`) instead of `check_failed` with a program-supplied diagnostic,
  so a program cannot supply its own message; §10 maps the code to the language's message
  (`exit status outside 0..255`) and status 101, so the observable output is the same. A main
  result outside 0..255 is the same check at the process boundary (`main returned an exit
  status outside 0..255`). Implemented in #1139.
- **Recommendation:** a code outside 0..255 stops the program as a failed run-time check
  (CWE-681, status 101), in the source and in CCAM (`check_failed` with that diagnostic), in the
  same release (I8). Today the C runtime passes the code to `exit()`, which keeps its low 8 bits,
  so `exit(256)` reports success: a failure that turns into a success cannot be written once
  this lands.
- **Alternative:** a compile-time error only for constant codes, with the run-time check for the
  rest; this is the same rule with an earlier diagnostic, and can be added later.

## Group 3: later (approved 14 December 2026, decision 2)

**G3-1. P3: concurrency (v0.7).** *Settled in design; needs its own profile.*
- **Approved** (decision 2 of 14 December).
- **Recommendation:** a separate profile `ccam-0.3-a` (actors), designed after step 3. It covers:
  - actor identities with a per-actor heap and envelope (D2, D10);
  - the compiler-generated copier as the only path between heaps (D1, D24);
  - mailboxes with linear credits (D15, D18, D19);
  - FIFO order per sender–receiver pair (D26);
  - a trap stopping the program (D3);
  - heap accounting at send (D29);
  - handler step and hop budgets (D16, D21, D28);
  - A4 sendability (only `Static`, `Copy` and `Move` values cross; opaque, lockable and linear
    structs, closures and grants never do);
  - A5 confined constants, and decision 17, enforced on the validator's Static classification
    of globals fields (#1103, profile §5a): an actor other than `Main` reads only Static
    globals, and no actor, Main included, reads a global whose type can hold a function value
    (a defunctionalised function type's variant group, which the descriptor marks);
  - A6: nothing that blocks is reachable from an actor's constructor or behaviours, with
    decision 17's narrow exemption for Main's constructor before its first spawn;
  - opaque result enums (#1116) not sendable, and constructed only by their module (G2-4);
  - the lock discipline (G3-4);
  - the schedule as an input for M-DET-01.
- **Grounding:** the concurrency decisions; D11 (the compiler needs no actors), so step 2's
  acceptance does not wait for it.

**G3-2. P7: linear and Move types.** *Withdrawn:* reversed by the review and moved to group 2 as
G2-14 (linearity is sequential: K1.1, CWE-772, CWE-1341, CWE-672). The actor profile adds only
moves across actors (A10).

**G3-3. P8: input labels and classification.** *Design choice.*
- **Approved** (decision 2 of 14 December).
- **Recommendation:** an input-label dimension on byte strings and records, checked by the label
  checker, when the HTTP server (Topsail) makes public routes run. Classification levels follow
  the classification RFC.
- **Grounding:** SPEC §Input labels (D1, echo decision of 7 December).
- **Alternative:** rely on the source analysis only.

**G3-4. P17: the lock discipline** (`lockable`, `locking`, `lock_order`; K1.2–K1.4). *Design
choice.*
- **Approved** (decision 2 of 14 December).
- **Recommendation:** a `lockable` descriptor attribute; `lock_enter path` and `lock_exit path`
  instructions; the validator keeps the set of held locks at each instruction and checks that a
  lockable record's fields are read or written only while it is held (CWE-667), that every way
  out of a section releases it, that no lock is taken while one of the same type is held, and
  that the program's lock order is respected through per-function summaries (CWE-833). Until
  this is in the validator, lockable code is not lowered (blocked, not erased).
- **Reason:** the sections have no run-time effect yet, so a lowering that erased them would
  silently drop K1.2 and K1.4.
- **Alternative:** erase the sections and trust the source checker until threads exist.

## Decisions for David

Group 1 is accepted (decision 6). These were what remained, one line each: the item, its kind,
and the recommendation. "Settled" means SPEC or an earlier decision already fixes it, "design"
that it is a choice, "editorial" that it changes no rule. **David approved all 23 as recommended
on 14 December 2026, 10:05 (decision 2 of 14 December, #1126).**

1. **R1, revised G1-7** (intrinsics keep the origin mark; validators and escapers refuse derived
   operands) — design, re-approval — approve. **Approved** (re-approved).
2. **R2, revised G1-8** (intrinsic table; derived values compare-only, which closes 14b by every
   route) — design, re-approval — approve. **Approved** (re-approved).
3. **G1-6 with decision 17** (write-once globals, now with definite assignment over init; actors
   never read a global that can hold a function value) — settled — confirm. **Approved.**
4. **G2-1** (bit and wrapping operations; results keep labels and marks) — settled — approve. **Approved.**
5. **G2-2** (the language's authorities as capabilities; directories only as the launcher's
   preopens) — settled — approve. **Approved.**
6. **G2-3** (`Map`'s key) — design — (b), a deterministic table with a bounded worst case, no
   key. **Approved.**
7. **G2-4** (construction and read restrictions derived by the validator from attributes and
   module names) — design — approve. **Approved.**
8. **G2-5** (`ref_same` only in policies and `authorize`) — settled — approve. **Approved.**
9. **G2-6** (sink types as restricted records) — design — approve. **Approved.**
10. **G2-7** (a secret's length is public; no slice or join of a secret) — settled — approve. **Approved.**
11. **G2-8** (`secret_eq`: first `secret`, second `secret`, `trusted` or `tainted`) — settled —
    approve. **Approved.**
12. **G2-9** (remove the `sql` and `shell` labels) — settled — approve. **Approved.**
13. **G2-10** (G at most 2^31, so no extra trap) — design, minor — approve. **Approved.**
14. **G2-11** (no machine budget for sequential code) — settled — approve. **Approved.**
15. **G2-12** (M-OPT-01, including no new resource trap in B) — design — approve. **Approved.**
16. **G2-13** (docs fix) — editorial — nothing to decide (done in #1103 and decision 7). **Approved.**
17. **G2-14** (linearity checked in v0.2-M, reversing G3-2) — design — approve. **Approved.**
18. **G2-15** (decision 16's exemption in CCAM) — design — (c), keyed to the validator's pinned
    input, never a flag. **Approved.**
19. **G2-16** (a binary label for `Bytes` and `ByteInt`) — design — approve the label. **Approved.**
20. **G2-17 / Q-E3** (`exit` outside 0..255) — design — a failed run-time check (CWE-681,
    status 101), source and CCAM together. **Approved.** (The refinement to a fixed
    `exit_status` trap code is proposed, awaiting David's confirmation.)
21. **G3-1** (the actor profile, now with A4, A5 and decision 17, A6, opaque result enums, locks)
    — settled in design — approve, designed after step 3. **Approved.**
22. **G3-3** (input labels and classification in CCAM, with Topsail) — design — approve. **Approved.**
23. **G3-4** (the lock discipline in the validator; lockable code not lowered until then) —
    design — approve. **Approved.**
