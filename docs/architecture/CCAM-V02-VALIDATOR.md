# CCAM v0.2-M validator and evaluator: implementation notes and open questions

**Status:** implementation record for RFC §21.3 step 1 (decision 1 of 13 December 2026,
`DECISIONS-2026-12-13.md`). The profile is [CCAM-V02-MANAGED.md](CCAM-V02-MANAGED.md); this
document does not change it. It says how the Capstan implementation reads the profile, which
points the profile leaves open, and how each open point is handled until the project owner
decides it.

**Rule for open points:** where the profile does not decide something the validator must decide,
the construct is **rejected** with the error `undecided:<question>`. Nothing undecided is
admitted, and nothing here chooses a semantics on the owner's behalf. Each question in §4 has
the fail-closed handling in force and, where one exists, the reading the text seems to point to.

## 1. Files

| File | Contents |
|---|---|
| `verification/ccam_m.cap` | In-memory program document, register type parser, descriptor table, instruction and control-flow validation, the `CCAMMValidated` capability that only the validator creates |
| `verification/ccam_m_labels.cap` | The independent label checker (§4 of the profile), run by the validator on the resolved program |
| `verification/ccam_m_label_tests.cap` | Label and secret vectors: sinks, concatenation, secret reads, literals (M-LABEL-01), and evaluator traces for secret confinement and wiping (M-SECRET-01) |
| `verification/ccam_m_choices.cap` | The analysis of what input chooses (M-LABEL-02, section 3c), run after the label checker |
| `verification/ccam_m_choices_tests.cap` | Its vectors: byte-by-byte copies through text, trusted bytes, counters, fields, calls, recursion and arrays refused, and the ordinary programs beside them accepted |
| `verification/ccam_m_forge_validated_probe.cap`, `verification/ccam_m_forge_resolved_probe.cap` | Programs that must not compile: building a `CCAMMValidated` or a resolved program outside the validator, or reading or changing one (`tests/run.sh` requires `CAP-PRIVATE` errors and no others) |
| `verification/ccam_m_validate_tests.cap` | Validator conformance vectors: an accepted program using every admitted construct, and negative vectors for each rule |
| `docs/architecture/ccam-v0.2-m.schema.json` | The closed JSON schema of the program document |
| `verification/ccam_m_eval.cap` | The reference evaluator: values, frames, heap, effects, trace and outcomes |
| `verification/ccam_m_intrinsics.cap`, `verification/ccam_m_intrinsics_tests.cap` | What each intrinsic computes (R1), and its vectors |
| `verification/ccam_m_ctext.cap`, `verification/ccam_m_ctext_tests.cap` | What C source text may be made of and joined to (G2-6), and its vectors; `tests/test_ccam_m_ctext.py` tries every short text |
| `verification/ccam_m_v01.cap` | v0.1 programs (the in-memory form of `ccam_calls.cap`) as v0.2-M documents, for M-SUB-01 |
| `verification/ccam_m_eval_tests.cap` | Evaluator conformance vectors, including the M-SUB-01 differential runs against the v0.1 call machine |
| `verification/ccam_m_charges.cap` | Charge comparison between two programs on one input (for the optimiser rule proposed in #1091, Q4) |
| `verification/ccam_m_testkit.cap` | Builders shared by the vector files (test support only) |
| `verification/ccam_m_heap_tests.cap` | Heap vectors: unobservable collection, the envelope, the wiping log, charge comparison |
| `tests/test_ccam_m_schema.py` | Keeps the schema in agreement with the validator (opcode sets, closed objects, type-tag pattern; with `jsonschema` installed, sample documents and negative controls) |

The resolved program is an opaque struct: only `ccam_m.cap` builds or reads it, and the
evaluator receives deep copies of its parts through the `ccam_m_v_*` accessors. As for v0.1,
the validator checks the in-memory form; a JSON decoder following
[CCAM-JSON-DECODER.md](CCAM-JSON-DECODER.md) is separate work.

## 2. Program document

A program is an object with exactly `profile` (`"ccam-0.2-m"`, §14), `entry`, `manifest`,
`descriptors`, `literals`, `diagnostics` and `functions`.

- **Manifest:** distinct capability kinds (§8). The entry function's parameters are exactly one
  `cap K` per manifest entry, in manifest order, and it returns `int` or `void`. A register type
  `cap K` for a kind not in the manifest is rejected, since no such capability can exist.
- **Descriptors** (§3): `{"kind": "record", "name", "module", "attributes", "fields": [{"type",
  "mutable", "private_to", "module", "exported"}]}` (`module` and `exported` only for a
  constant, N2), `{"kind": "array", "name", "module", "attributes", "element"}`,
  `{"kind": "variant_group", "name", "module", "attributes", "members"}`. Names and modules
  are 1–256 bytes of `[A-Za-z_][A-Za-z0-9_.:]*`, compared byte for byte. A type may name any
  declared descriptor, so recursion through references is allowed. Attributes (G2-4, profile
  §3a): `opaque` and `linear` on records, `opaque` on variant groups, none on arrays, each at most
  once (`invalid_attribute`); `lockable` is `undecided:G3-4` until G3-4. (`linear` was refused
  as `undecided:G2-14` until the linearity analysis landed: review of #1131, B1.) The constructors leave the module empty,
  which is `invalid_module`; the vectors name `main` through the testkit's `t_*` wrappers. `private_to` is empty or a module, which for every record but
  the globals record must be the record's own (`invalid_privacy`); a malformed module is
  `invalid_module`.
- **Functions** carry a `module` too (`invalid_module`), a `role` (`""`, `policy`, `protected`,
  `authorize`, `test`) and a `policy` (the policy function's name for protected and authorize,
  otherwise empty; `policy_name` in memory, since `policy` is a keyword). Records carry
  `grant_of` (empty, or the policy whose `Grant<P>` they are).
- **Exports** (review of #1131): every descriptor and function has a boolean `exported`; the
  constructors leave it false, so a declaration is private to its module unless the lowering
  says otherwise.
- **Function names** follow CCAM v0.1 (M-SUB-01): any non-empty, well-formed UTF-8 text without
  NUL, at most 1,024 bytes, compared byte for byte.
- **Register types** (§2): `int`, `bool`, `int?`, `bool?`, `ref D`, `ref D?`, `bytes L`,
  `bytes L?`, `cap K`; `void` only as a return type. Nothing else parses. A `cap K` register, field or return
  type is valid only if K is in the manifest.
- **Literal table:** byte strings, each byte 0–255. **Diagnostic table** (§10): message (1–4,096
  bytes), CWE (≥ 1) and location.

Instruction objects carry the profile's field names (§6). The in-memory form keeps them in fixed
positions:

| Opcode | `regs` | other parts |
|---|---|---|
| v0.1 opcodes | as CCAM.md §3.1, in field order | `imm` = `value` (`const_i`), `flag` = `value` (`const_b`), `targets`, `name` = `function`/`reason`, `args` |
| `new_record` | `dst` | `name` = `desc`, `args` |
| `get_field` / `set_field` | `dst, obj` / `obj, src` | `imm` = `field` |
| `new_array` | `dst, len, init` | `name` = `desc` |
| `array_len`, `array_get`, `array_set`, `array_copy` | field order | |
| `bytes_lit` | `dst` | `imm` = `literal` |
| `bytes_len`, `bytes_at`, `bytes_slice`, `bytes_concat`, `bytes_from_byte`, `bytes_eq`, `bytes_cmp`, `int_to_bytes`, `secret_eq`, `ref_same` | field order | |
| `relabel` | `dst, src` | `name` = `via` |
| `some`, `unwrap`, `box`, `unbox`, `const_none` | field order | |
| `branch_none` | `src` | `targets` = `if_none, if_some` |
| `as_group` | `dst, src` | |
| `match_tag` | `obj` | `cases` = member names, `args` = narrowed destinations, `targets`, in the same order |
| `get_global` / `init_global` | `dst` / `src` | `imm` = `field` |
| `check` | `cond` | `imm` = `diag` |
| `effect` | `dst` (if not null), `cap` | `name` = `operation`, `args` |

Every part an opcode does not use must hold its default, which is the in-memory form of the
schema's closed objects (`instruction_shape`).

## 2b. Modules, reserved modules and pinned fragments (amendment 1, G2-4c)

Q-M1 is decided (coordinator, 14 December, option C; layers 1–3 of the proposal, layer 4 as
the rule if documents are ever cached or shipped). The restrictions of G2-4 are only as good as
the modules they are keyed to, so the modules that protect anything outside the program's own
code are **pinned by content**: the validator refuses a reserved module whose code is not
exactly the code the build pinned.

- **Module names** are the source file's identity as the lowering takes it from the checker,
  never from declaration text: a path such as `lib/std/text.cap`, or `seachest:<file>` for
  Seachest's files. 1–256 bytes of letters, digits, `_`, `.`, `:`, `/` and `-`; a letter or `_`
  first; no empty segment, no `..` segment, no trailing `/` (`invalid_module`). Descriptors,
  functions and `private_to` all use this form.
- **Reserved modules:** every name beginning `seachest:` or `lib/`, `core:path` (the module of paths
  that the lowering writes; migration plan, step 2.10), `core:c` (the module of C source; step 2.13), `core:url` (the module of URLs), a module `core:list/...` that has a pin (below), and
  every path the compiler
  pins as privileged (all the lists `tools/privileged_table.py` is given). A reserved module named
  by any descriptor or function must have a pin, and the program's fragment for it must have
  exactly the pinned digest (`module_not_pinned` without a pin, `module_pin_mismatch` with a
  different fragment). A globals field `private_to` a reserved module is refused
  (`module_not_pinned`): constants are set in init, outside any module's fragment, so no pin can
  cover them yet; how a pinned module's constants are covered is decided with the lowering.
- **Pins** are generated by `tools/privileged_table.py` in the same run, from the same lists, as
  `build/privileged_table.cap`, into `build/ccam_pins.cap` (`ccam_privileged_path`,
  `ccam_fragment_pin`). The validator calls both, so a program built without the pins does not
  compile: there is no empty-table mode. `tests/ccam_m.sh test|check FILE...` adds the pins to
  every run (tests/run.sh, the forge probes). The digests are in `tools/ccam-fragment-pins.txt`,
  which pins `core:path`, `core:c` and `core:url`, the files of Seachest that the hash and password builtins need, and the list types and
  functions these use; every other reserved module is refused until it is pinned there. `ccam_m_eval --describe` prints
  the digests of a program's modules. The vectors that exercise a
  matching pin use a table generated from `tests/ccam/fragment-pins.txt`.
- **List types.** Each list type that belongs to no module of the program is a module of its own (`core:list/int`), and so
  is each function of it (`core:list/int.push`), so that none depends on what else the program does with lists. One that is pinned is
  reserved, and pinned code may use it; one that is not is an ordinary module.
- **What pinned code may depend on** (review of #1133): a reserved module's functions call only
  reserved modules' functions, its types and fields name only reserved descriptors, and its
  policy names and grants refer only to reserved policies (`reserved_depends_on_unpinned`);
  pinned code reads no constant, since constants are set in init, outside every fragment
  (`reserved_reads_global`, until each constant joins its module's fragment); init is never in
  a reserved module, since its `init_global` indices point into the globals record, which no pin
  covers (`reserved_init`; review of the stack); no constant is declared by a reserved module
  and the globals record is in none (`reserved_constant`; re-review, N2), until constants join
  their module's fragment; Seachest's test services are admitted only when the validator is the
  test toolchain's, the caller is a `test` function and its module is one the test pins list as
  Seachest's tests or as users of its test services (`ccam_m_test_services_admitted`,
  `ccam_seachest_test_module`; re-review, N1, and second re-review); protected(P) for a
  reserved policy P lives in P's module (`protected_module`); and a sensitive record of a
  reserved module is opened only by that module's code (`sensitive_access`). Because the
  fragment includes each declaration's `exported` flag, a pin also fixes what a reserved module
  lets other modules call and name (review of #1131). A defunctionalised
  dispatch function the validator recognises may become an exception with the lowering.
- **The test toolchain** gets its own pins, `build/ccam_pins_test.cap`, written by the test
  table's run with `--ccam-test-toolchain`; only there does `ccam_test_toolchain()` hold, and
  only then are test functions admitted (review of #1132, B3). Only there, too, does
  `ccam_seachest_test_module(name)` list the modules passed as `--seachest-tests` and
  `--seachest-test-services`; in production it is false for every name. Module names in the
  pins are paths relative to the repository, however the tool is called.
- **One program pinned whole (G2-15).** `ccam_program_pin()` is the digest of one document, or nothing. It is the
  SHA-256 of the canonical fragments of all its modules and the rest of the document
  (`ccam_m_program_digest`). In exactly that document `unmark` is admitted, reserved modules and Seachest's internals
  pass without pins of their own, `dir_write_c` and `arg_write_c` are admitted, and the analysis of section 3c's
  last part is not run. In every other, `unmark` is `unmark_not_pinned` and writing C is `c_writer_not_pinned`. The
  production pins hold no such digest; only `make ccam-compiler` makes some that do.
- **C source.** `c_ident`, `c_string` and `c_concat` are admitted only in `core:c` (`intrinsic_restricted`). Each call
  of `core.c:fixed` directly follows the `bytes_lit` that gives its argument, with no jump to the call
  (`c_text_not_fixed`), and the literal is whole tokens of C (`c_text_literal`, `c_text_comment` and so on, from
  `verification/ccam_m_ctext.cap`).
- **What a pin does not cover:** a program module that is not reserved. Two pieces of code that
  both claim the program's own module `vault` come from the same author, and no validator can
  tell which is genuine (in the source too, one file may hold both). Against a hand-written
  document that does this, the defence is layer 1: no production entry point accepts a CCAM
  document it did not lower itself (`CCAM-V02-MIGRATION-PLAN.md`, step 2.1;
  `tests/test_ccam_m_production_boundary.py`, which finds every production program from the
  Makefile's own build commands, follows their imports transitively, and refuses any mention of
  the v0.2-M document or validator; the built binaries keep no Capstan function names, so it does
  not search them).

**The canonical fragment** of module M, from which its pin is computed (reproduced independently
by `tests/test_ccam_m_fragment.py`):

- Encodings: `u32` is 4 bytes big-endian; `i64` is 8 bytes big-endian two's complement; a
  string is `u32` length then its bytes; a boolean is one byte, 0 or 1; a list is `u32` count
  then its elements.
- Fragment = string `"ccam-0.2-m/fragment/1"`, string M, then the descriptors whose module is M,
  then the functions whose module is M, each as a list **sorted by name, bytewise**.
- Descriptor = kind, name, exported (boolean), attributes (**sorted** bytewise, as a list of
  strings), `grant_of`, `sink`,
  fields (a list of: type, mutable as boolean, `private_to`), element, members (in the
  document's order). Its module is not repeated.
- Function = name, exported (boolean), role, policy, borrowed parameters (list of `i64`), register
  types (list of strings), parameter count (`i64`),
  return type, instructions (a list).
- Instruction = op, regs (list of `i64`), `has_dst` (boolean), imm (`i64`), targets (list of
  `i64`), flag (boolean), name, args (list of `i64`), cases (list of strings), then a payload
  (`u32` length and bytes). Table indices are replaced by what they index, so a fragment does not
  depend on where the program's tables put things: for `bytes_lit`, imm is 0 and the payload is
  the literal's bytes; for `check`, imm is 0 and the payload is the diagnostic's message (string),
  CWE (`i64`) and location (string). For every other instruction the payload is empty.
- **Excluded:** document order, the literal and diagnostic tables as such, other modules' code,
  and the program's `profile`, `entry`, `globals`, `init` and `manifest`.
- Digest: SHA-256 of the fragment written as lower-case hexadecimal ASCII, given as lower-case
  hex. The validator computes it with Seachest's public `hash()` (whose result is
  `cap1$sha256$` and the hex); when #1112's public SHA-256 lands, it may use that instead, with
  the same digest.

## 3. Rules implemented

All of CCAM v0.1's static rules (CCAM.md §3.1) carry over unchanged, including the
fall-through rule (a reachable non-terminal instruction needs a successor; a reachable infinite
loop is allowed). `effect` is not treated as terminal, even `exit`: a successor is required.

The profile's rules, with the reading taken where the text needs one:

- Types are exact; there are no implicit conversions (§2). `move` needs identical types, so
  `ref D` never moves into `ref D?` (only `some` converts).
- `new_record`: `dst` is `ref D` for the record named by `desc`; one argument per field, each of
  the field's exact type (see Q-R1). `get_field`/`set_field`: a non-optional `ref D` (Q-R2), a
  field index in range, the field's exact type; `set_field` only on a mutable field.
- Arrays: `new_array` needs `ref A` for the array named by `desc`, an `int` length and an `init`
  of the element type. `array_copy` needs both arrays of the same descriptor (layouts are nominal,
  §1). Arrays cannot hold capabilities (§8: only records that declare a capability field).
- `some`/`unwrap` convert between `ref D` and `ref D?`, and `bytes L` and `bytes L?`; `box`
  converts `int`/`bool` into `int?`/`bool?` (§2, §6). `const_none` and `branch_none` need an
  optional type.
- Byte strings: `bytes_slice` preserves the type, `int_to_bytes` gives `bytes trusted`,
  `bytes_from_byte` gives only `trusted` or `tainted`, `bytes_eq`/`bytes_cmp` refuse `secret`.
- **Group 1 of amendment 1** (variant groups, `unbox`, globals; profile §3, §5a, §6):
  - A record belongs to at most one variant group (`member_of_two_groups`).
  - `as_group` takes a member's `ref D` to its group's `ref G`; `match_tag` takes a
    non-optional `ref G` (so not `ref G?`: unwrap first, which gives `ref G`, never a member)
    and lists every member once. **Each case is its own block** (review of #1103): the case
    targets are distinct (`match_case_shared`), and each is entered only from that `match_tag`,
    never by a jump, a branch, a fall-through or as the function's first instruction
    (`match_case_entered_elsewhere`). So a case's code runs only after its own narrowing, and
    no case's code runs after another case's narrowing.
  - Globals: the globals record is never built by `new_record` (`globals_constructed`) and is
    never a variant member (`globals_in_group`). `init_global` only in init
    (`init_outside_init`), and no instruction calls init, init included (`init_called`).
    **Definite assignment over init** (review of #1103; SPEC: reading a constant before it has
    a value is a compile error, CWE-457): over init's control flow, no `init_global` writes a
    field that may already be written (`global_written_twice`, loops included); no `get_global`
    in init, and no call from init to a function that reads a global itself or through its
    callees, comes before the field is written on every path (`global_read_before_init`); and
    every field is written on every path to init's `ret_void` (`global_not_initialised`). Every
    other function runs after init has returned, so in a validated program the evaluator's
    `already_initialised` and `uninitialised_field` traps for globals are unreachable and stay
    only as defensive checks.
  - **Static classification** (re-review of #1103, M1): constants are an immutable binding, as
    in SPEC, so a constant's array or mutable field may be changed by sequential code and the
    validator accepts it. For each globals field it records (`ccam_m_v_globals_static`) whether
    the field is Static by SPEC's list, failing closed where CCAM cannot yet tell: `int`, `bool`,
    their optionals, and a byte string every path writes from a `bytes_lit` are Static; every
    variant group is confined, because a payload-free enum and a defunctionalised function value
    with no captures have the same shape (review of #1103); everything else is confined.
    The actor profile enforces A5 and decision 17 on it.
  - **For the label work** (decisions 9 and 19, the implicit-flow mirror, I8): `match_tag`
    counts as a branch on the label of the tag it reads, which is the label of the value the
    variant was built from where that was decided by input; and building a variant (`new_record`
    of a member, then `as_group`) under control that a labelled value decides is an R4 write
    like any other. Neither is enforced yet: both arrive with the pc rule.
- **Construction and read restrictions** (G2-4 part a; profile §3a), derived from the
  declarations alone: `new_record` of an opaque or linear record or of one with a private field,
  `new_record` of a member of an opaque group and `as_group` into one, only in the declaring
  module (`construction_restricted`); `get_field`/`set_field` of a private field (every field of
  an opaque record), including on a narrowed member, and `get_global` of a private constant,
  only in that module (`private_field`). Visibility across modules (review of #1131, the
  source's CAP-PRIVATE and CWE-284): a `call` to another module's non-exported function is
  `private_function`; a register, return, field or element type naming another module's
  non-exported descriptor is `private_type` (a private constant's type is checked in its own
  module); a call into a `seachest:` module other than `seachest:api.cap` from outside Seachest
  is `seachest_internal`, exported or not; and every variant group of a `seachest:` module is
  opaque, marked or not. Re-review (N1, N2): a call from outside Seachest to a test service of
  `seachest:api.cap` (`seachest_open_known_answer_test`, `seachest_..._for_...test`, by the
  checker's own name rule, whole or after the last `.` or `:`) is `seachest_test_service`
  (CWE-489), admitted only to a `test` function of a pinned Seachest test module under the
  test toolchain once G2-4c's pins exist; every constant names its declaring `module` and `exported` (a private constant is
  private to that module and not exported, `invalid_privacy`; other records' fields name none,
  `invalid_field_module`), and `get_global` is `private_constant` or `seachest_internal` by the
  same rules as a call. Vectors: `verification/ccam_m_g2_restrict_tests.cap`.
- **Linearity** (G2-14 part a; profile §3a): a forward analysis per function over the
  registers whose type is linear (held or not), with successor-specific states for
  `branch_none` (the None branch holds nothing) and `match_tag` (each case's register becomes
  held), and equality required at every join. Errors `linear_leaked`, `linear_overwritten`
  (CWE-772), `linear_released_twice` (CWE-1341), `linear_use_after_release` (CWE-672),
  `linear_paths_differ`, `linear_stored`, `linear_misuse`; `destroy` only in the record's module
  (`construction_restricted`), except a variant's record (part b). A third state, "an optional that may be none" (after `const_none`, or a
  linear optional parameter), is accepted by `branch_none` and `unwrap` and must agree at joins
  like the others (review of #1136, M1). A linear optional parameter starts in the may-be-none
  state; the callee must test it with `branch_none` or `unwrap`, or pass it on, before returning.
  This is conservative and safe (review of #1136, L2). A value held on a path that ends in a trap is accepted:
  the program stops (L1; the kernel profile decides whether that is acceptable for kernel
  resources, K1.1). Vectors: `verification/ccam_m_g2_linear_tests.cap`.
- **Linear fields and borrowed parameters** (G2-14 part b; profile §3a): the state vector gains
  one slot per linear field of each register holding a linear record, and a fourth register
  state, borrowed. Moving a field out opens the record; it is put back by `set_field`; `destroy`
  needs every linear field out; a borrowed parameter is read and lent, never consumed. Errors
  `linear_record_open`, `linear_borrowed_released` (CWE-1341), `linear_borrow_conflict`,
  `invalid_borrowed`. A linear field of a borrowed record, or of another module's linear struct, is
  lent for one instruction (`ccam_m_lin_lends`, step 2.15): a fifth state, which names the lender and
  ends after the instruction. Vectors: `verification/ccam_m_g2_linear_b_tests.cap`.
- **Sink types** (G2-6 part a; profile §3a): a `sink` record is opaque, of a known kind
  (`CSource`, `CChunk`, `Url`, `RelPath`, `PathName`, `NetAddress`, `Arg`), deeply immutable
  (review of #1135, S1: `int`, `bool`, byte strings, or references to same-module records that
  are deeply immutable in turn; no array, group or capability), one descriptor per kind, in a reserved module (`invalid_sink`, `duplicate_sink`); with
  G2-4 and G2-4c, only the module's pinned code builds or reads one. Vectors:
  `verification/ccam_m_g2_sinks_tests.cap` and the pinned `lib/sink_vector` in
  `ccam_m_g2_pinned_tests.cap`. The effects' side (exact descriptors) is part b, with G2-2.
- **Roles, grants and sensitive records** (G2-4 part b and G2-5; profile §3a): SPEC's
  §Authorisation signatures, grants made only by authorize for their policy and never stored,
  returned or taken elsewhere, sensitive fields only in protected functions, policies and tests,
  policies that do not act but may ask others (a fixed point over the call graph), and `ref_same` only in policies
  and authorize. After review of #1132: authorize's generated shape is checked (B1), only
  policies and authorize for P call P (decision 4; M1), role `test` is refused until G2-4c can
  tell the test toolchain apart (B3), and the termination side channel of policies is recorded,
  not closed (L1). Grant binding and the per-call re-check (B2) are enforced through the checked
  protected prologue and the generated binding policy `P$bound` (profile §3a). After the review
  of the stack: a grant's fields are immutable and its policy visible in its module
  (`invalid_grant`, `private_function`), and vectors fail if the prologue's rules are removed
  (an unbound parameter whose type matches no role; the CWE-367 re-check missing, on the wrong
  register or with the wrong CWE). Vectors: `verification/ccam_m_g2_roles_tests.cap`.
- **Labels** are checked by the independent label checker (§3c), which every program must also
  pass. (In the first pull request of the stack, before the checker existed, only `trusted` was
  admitted.)
- Effects (G1-11, G2-2a): capabilities are the language's authorities, of kinds `stdout`,
  `stderr`, `stdin`, `args`, `env`, `exit` and `random`. On `stdout` and `stderr`, `print` and `println` take
  one byte string the label checker restricts to `log`, `write` one restricted to `trusted`
  (§3c), and `flush()` takes nothing; all give nothing. `exit.exit(int)` gives nothing;
  `args.arg_count()` gives `int`; `args.arg(int, int)`, `stdin.read_line(int)` and
  `stdin.read_bytes(int)` give `bytes tainted?`; `env.secret_env(bytes trusted)` gives
  `bytes secret?` (§8). In the evaluator an index out of range and end of input give `None`,
  except that `read_bytes(0)` gives the empty string even at end of input (SPEC and the
  runtime's `cap_read_bytes`); a bound of `arg` or `read_line` outside 0..2^20, a count of
  `read_bytes` outside 0..2^30, an argument longer than its bound and a line longer than its
  bound are `effect_failed` with detail `CWE-789`; `read_line` stops at and consumes byte 10. The
  kinds `out`, `in`, `fs_read` and `fs_write` are `invalid_capability_kind`; `env.env` is
  `undecided:G2-2c`; any other operation is `unknown_effect`.
- **Seachest's effects** (G2-2c): `random` and `module` are admitted only in a module `seachest:...`
  (`seachest_internal`), which validates only as it was pinned. Which functions of `seachest:builtins.cap` a program may
  call is a list of eight (`ccam_m_seachest_builtin`): the five builtins, and three that take a `Secret`. The intrinsic
  `secret_text` is admitted only in that module (`intrinsic_restricted`). The evaluator makes the random bytes and
  the clock's noise from a number of its config (`noise`), so that a run can be repeated.
- **Directories** (G2-2b; profile §8): `host` in the entry's manifest, and `cap directory` and `cap directory?`,
  which no manifest can hold (`invalid_capability_kind`). The rights are read from the operation's name
  (`effect_rights`), and a path must be the `RelPath` record (`type_mismatch`). The label checker requires each
  writer's own label (`label_sink`), and the choices pass refuses to write plain text that input had a part in
  choosing (`label_origin`). In the evaluator the files are a model (`verification/ccam_m_files.cap`): the machine
  stops and asks for what it needs to know (`ccam_m_wanted`, `ccam_m_supply`), once for each thing, and
  keeps the program's changes to itself. Vectors: `verification/ccam_m_files_tests.cap`; whole programs against
  their build, with the files each leaves, in `tests/test_ccam_m_files.py`.
- **The environment** (G2-2c). `ccam_m_effect_names` reads the variables from an operation's name (`effect_names`), and
  `ccam_m_validate_env_names` checks over the whole program that every variable read as text is granted and none read as a
  secret is (`env_not_granted`, `env_secret_granted`). Vectors: `verification/ccam_m_env_tests.cap`; whole programs
  against their build in `tests/test_ccam_m_data.py`.
- **Standard output as a data channel** (S1; profile §8): `ccam_m_validate_output_effect`, and `ccam_m_effect_streams` for
  the label each operation takes (`label_sink`). The choices pass judges what they write as it judges a file's text.
  Vectors: `verification/ccam_m_output_tests.cap`; whole programs in `tests/test_ccam_m_data.py`.

## 3a. Evaluator

`ccam_m_machine(validated, config, input)` takes only a `CCAMMValidated` and copies the program
(through the validator's accessors) and the input record. The machine is an opaque struct: only
the evaluator builds it or changes its state, and everyone else reads it through accessors that
return values or copies (`ccam_m_outcome`, `ccam_m_trace`, `ccam_m_steps`,
`ccam_m_peak_reachable`, `ccam_m_heap_objects`, `ccam_m_machine_diagnostic`).
`verification/ccam_m_forge_machine_probe.cap` must not compile. The configuration is `max_steps` (≥ 0), `max_depth` (≥ 1) and
`heap_guarantee` G; the input record (§9) holds the argument vector, the environment, standard input and the places the
run begins with, whose files are asked for as they are needed.

- **Steps and limits** are v0.1's: one step per instruction, the limit checked before the
  instruction, a trapping instruction consumes its step, calls check depth after reading
  arguments. The M-SUB-01 vectors compare outcome, trap location and step count with the v0.1
  call machine on the same programs.
- **`depth_guarantee` is not modelled** (review, LOW). §7 makes `call_depth_exceeded` a *may*
  outcome above a declared `depth_guarantee`. The evaluator has only `max_depth` and traps
  exactly when a call would exceed it, so it reads the guarantee as equal to `max_depth`: a
  native backend conforms if it never traps at or below the depth the evaluator was run with.
- **Identities** are a counter; nothing depends on host state, so a run is a function of the
  program, configuration and input record (M-DET-01). Literals are not interned: each
  `bytes_lit` allocates (the profile allows either).
- **Heap envelope (§7).** The evaluator computes the reachable size after every allocation
  (roots: all registers of all frames, the allocation's destination counted with its new
  value, and the operands the new object keeps) and traps `heap_exhausted` exactly when that
  size would exceed G. This takes the may-trap whenever the profile allows it, and never traps
  where an allocation must succeed. G is limited to 0..2^31, so the profile's length limits
  (2^31 for arrays and concatenations) are always met before an allocation could fit in G; this
  is why no trap is needed for a concatenation longer than 2^31, which the profile does not
  name (Q-B1). The largest reachable size after any allocation is kept as `peak_reachable`.
- **Measuring less often.** With `measure_peak` off, the machine keeps an upper bound of the reachable size: what the
  last measurement found, and all that was allocated since. What is reachable grows by nothing else, so an allocation
  that fits by the bound fits, and only one that does not is measured. The same allocations trap, after the same steps
  (`verification/ccam_m_envelope_tests.cap`), and there is no `peak_reachable`. The driver runs so.
- **Observable behaviour** (§8, §10) is the trace of effects (`print`, `write` and
  `flush`, each on standard output or standard error, with their bytes) and the outcome (`Halt`, `HaltVoid`, `Exit`, or `Trap` with code,
  function, instruction index and detail: the reason of an explicit trap, the diagnostic index
  of `check_failed`).

## 3b. Collection and charge comparison

- **Collection (M-GC-01).** With `collect_every = k > 0` the evaluator reclaims every object
  unreachable from the current roots before every k-th allocation. A reclaimed byte string is
  zeroed before it is dropped and each reclamation is logged (`CCAMMReclaim`: object, kind,
  label, length, wiped), which is how the reference collector models §11 obligation 4. Marking
  that reaches a reclaimed object sets `collector_defect`. The vectors run programs with
  collection off, before every allocation and before every third, and require the same trace,
  outcome, step count and peak reachable size: collection is unobservable, including where the
  envelope traps.
- **Collecting for long runs.** With `measure_peak` off and `collect_grown = k > 0`, the evaluator collects once what was
  allocated since the last collection is k abstract bytes and no less than that one left, so that collecting costs no
  more than a share of the run. It wipes as above and logs nothing. The driver runs so.
- **The wiping log is self-attesting** (review, LOW): the evaluator zeroes a byte string and then
  records that it holds only zeros, so the log shows the reference collector does what §11
  obligation 4 asks of a native one; it is not evidence about any native collector, whose wiping
  must be shown by its own tests. When a run ends, the evaluator also zeroes every live `secret`
  byte string (`ccam_m_exit_wipes`) and its own copy of the environment values
  (`ccam_m_input_wiped`).
- **Charge comparison.** `ccam_m_compare_charges(a, b, config, input)` runs two validated programs
  on the same input and reports whether they are observably equivalent (same trace; same
  outcome kind, value, trap code, explicit-trap reason and failed check's diagnostic entry; trap
  locations are ignored, since an optimisation may move them), whether B's steps and peak
  reachable size are at most A's, and whether the comparison is conclusive (no resource trap in
  either run: `step_limit_exceeded`, `call_depth_exceeded` and `heap_exhausted` depend on the
  charges themselves). The profile states no relation between two programs: this is the harness
  for the rule the optimiser design proposes (#1091, Q4), not an obligation of the profile.

## 3c. Label checker

`verification/ccam_m_labels.cap` enforces §4 on the program actually lowered, with code that
shares nothing with the compiler's checker (RFC §21.1 item 2). It runs after structural
validation, on the resolved program. It relies on the structural validator's type parser
(`ccam_m_parse_type`): every type it inspects has been parsed and checked there, so a byte string's label is
always one of the nine and the checked operands are non-optional byte strings.

A pass over the instructions is enough for the labels. Types are exact and labels are part of them,
so moves, calls, fields, cells and optionals carry a label unchanged. Integers and booleans have
one label, `tainted` (`int tainted`, `bool tainted`; the source's `Tainted int` and `Tainted bool`,
decisions 9 and 19), and integers a second, `binary` (`int binary`; the source's `ByteInt`, G2-16). Only these instructions make a value with a label different from their
operands', read a byte string's bytes, or hand one to a sink:

| Rule | Instructions | Error |
|---|---|---|
| Sinks accept only their labels (§4.2) | `print`, `println`: `log`; `write`: `trusted` | `label_sink` |
| Secrets are not read (§4.3) | `bytes_at`, `bytes_eq`, `bytes_cmp` on `secret` | `label_secret_read` |
| | `bytes_len` on `secret` gives an `int` (G2-7); `bytes_slice` on `secret` | `label_secret_read` |
| | `secret_eq` needs a `secret` and then a `secret`, `trusted` or `tainted` text (G2-8) | `label_operand` |
| Concatenation (§4.4, SPEC's `+`) | `trusted+trusted` → `trusted`; `tainted` with `trusted`/`tainted` → `tainted`; `html+html`, `html+trusted`, `trusted+html` → `html`; `log+log` → `log`; `csv+csv` → `csv`; `json+json` → `json`. The result register must have the table's label | `label_concat`; `log`/`csv`/`json` with `trusted`: `undecided:Q-L1` |
| Literals (Q-L4) | `bytes_lit` into `secret` | `label_secret_literal` |
| Scalars from input (I3, decision 19) | `bytes_at`, `bytes_len`, `bytes_eq`, `bytes_cmp` of any text but `trusted`, and arithmetic, bit operations (G2-1), `eq_i`, `lt_i` and `not_b` with a labelled operand: the result is labelled. A result may always carry the label, which only loses trust | `label_scalar` |
| Decisions (R6) | `bytes_eq` of a `tainted` value with `trusted` fixed text may give a plain `bool`. Fixed: defined in the same block by `bytes_lit`, or by `bytes_concat` of two such. The `tainted` operand may not be defined in that block by `bytes_slice` of input, or by `bytes_concat` with one: a part is not the whole value | `label_scalar` otherwise |
| Binary data (G2-16) | `binary` counts as input in every rule here. An `int` computed from `binary` bytes or an `int binary` is an `int binary`; a `bool` is a `bool tainted`, and never a decision (R6). `binary+binary` → `binary`, and nothing else joins it. `text_of_bytes` takes only `binary` and gives `bytes tainted?`; `bytes_of_text` takes any text but `secret`; no other intrinsic takes `binary` | `label_scalar`, `label_concat`, `label_operand`, `label_result` |
| Positions (decision 19) | A labelled bound of `bytes_slice` only on `tainted` or `binary`; a labelled index of `array_get`, `array_set` or `array_copy` only where the elements are labelled, and an `int binary` one, among integers, only where they are `int binary`. `array_get` at a labelled index may read a plain element into a register with that label. An array's length is a plain `int` | `label_position` |
| New bytes (§6, decision 11) | `bytes_from_byte` and `int_to_bytes` of a labelled integer only into `tainted`, but that `bytes_from_byte` of any integer goes into `binary`, and `int_to_bytes` of an `int binary` also into `log`; of a plain one, into `trusted` or `tainted`, and `int_to_bytes` also into `csv`, since digits need no quoting | `label_result` |
| No rule exists (Q-L5) | any type with `sql` or `shell` | `undecided:Q-L5` |
| Escapers (R1) | `escape_log`, `escape_html` and `escape_csv` take any text but `secret` and give `log`, `html` and `csv`; `escape_c` gives `trusted`, and `escape_json` `trusted` or `json`. Each makes new bytes, encoded | `label_secret_read`, `label_result` |
| Validators (R1) | `validate_ident` takes `tainted` text and gives `bytes trusted?`, `validate_path`, `validate_name` and `validate_url` `trusted` text too; `validate_int` and `validate_range` give a plain `int?` | `label_secret_read`, `label_operand`, `label_result` |

`relabel` is not admitted (Q-L2). So no label is ever lowered but by an intrinsic, which computes its
result: tainted bytes and what is computed from them reach a sink only encoded for it, or once a
validator has accepted the whole of them, and secret bytes leave only as the boolean of
`secret_eq`. The vectors check that in the evaluator: secrets read with `secret_env` from the
input record never appear in the trace, and a reclaimed secret is logged as wiped (its storage
held only zeros when dropped), while one still reachable is not reclaimed.

### Text that input chooses

A branch on a labelled value is allowed, as it is in the source. What such a branch can choose is a
second, whole-program analysis, `verification/ccam_m_choices.cap` (obligation M-LABEL-02), which runs
once the labels hold. It is the validator's own form of the source rules R3 to R6 of
`docs/proposals/IMPLICIT-FLOW-V0.1.md` and of the origin mark (decision 15), worked out on the control
flow graph and not on statements:

- **The mark.** A register, field, element, global or result is marked when it holds what is computed
  from a `tainted` value, what an effect answers (but for output and `random_bytes`), or what is
  written where a marked value decides. What a loop changes, even to a constant, is
  marked once the loop is over if a marked value decides how often the loop runs.
- **Picked literals.** A register, field, element, global or result that is written where a marked value
  decides may still hold an earlier literal. A literal read from it is *picked*, and in repeated code is
  treated as one written under the choice.
- **What a branch decides.** In repeated code (a loop, a function called from one, a recursive
  function, a function that two places call), a branch on a marked value decides the instructions between it and its immediate
  post-dominator, within one pass of the outermost loop, or within the whole function if that may run
  again; and all that is called from there. An arm that leaves the loop or ends the program runs once,
  and decides nothing more (R5).
- **`label_choice`.** Where input decides, no `log` or `csv` text that the encoder would have changed
  is printed, returned, stored, or joined. Text that grows (`x = x + e`) is judged on `e`. Nor does a
  marked index or object pick one of several such texts in repeated code. (`html` is taken to join whole
  elements, as in the source; the validator does not check that an `html` literal is one, and no sink of
  the profile takes `html`. That check must come before one does.)
- **`label_origin`.** Marked `trusted` text is not written with `write` and does not join `html`. The
  source refuses a computed `string` there by its type (S6), which `bytes trusted` cannot say.
- **`label_choice_budget`.** The analysis counts its work and refuses a program that needs more than
  its bound.

One mark is kept per field and per array descriptor, not per object, and calling contexts are not told
apart; so a program may be refused that the source checker accepts, for example where one record type
serves both input and the program's own counters. Within a function a register that no instruction has
set cannot be read (`uninitialised_register`), so a register with one definition, a constant, is not
marked by the choice to run it. The source's rule R1 (byte access to input only in audited decoders) is
a rule on modules and is not checked here: the byte read is `int tainted` in any module.

A decision (R6) gives a plain `bool`, but its mark stays: what a branch on it decides is judged as above.
"Whole value" is a rule about how the comparison is written, in the source and here: a slice kept in a
variable first is compared as a value of its own in both. What makes that safe in the source is R1,
which leaves `slice` of input to the audited decoders.

## 4. Open questions for the project owner

Group 1 of the amendment (`docs/proposals/CCAM-V02-M-AMENDMENT-1.md`) was accepted on 13 December
2026 (decision 6). Rows marked **Decided** are now specified in the profile and implemented; the
others stay rejected until decided. (The intrinsics and the split of terminal output, also in
group 1, arrive in the next pull request of the stack.)

Each is a point the validator or evaluator must decide and the profile does not. The handling
in force is fail-closed.

| Id | Question | Handling now |
|---|---|---|
| Q-V1 | **Variant groups.** No instruction converts a member's `ref D` into `ref G` or back, and `match_tag`'s `desc_targets` has no stated form; it is not said whether `get_field` applies to `ref G` | **Decided** (amendment 1, G1-1): `as_group`, exhaustive `match_tag` with narrowing; no default |
| Q-V2 | May a record belong to more than one variant group? | **Decided** (G1-2): at most one group (`member_of_two_groups`) |
| Q-R1 | May `new_record` take fewer arguments than fields? §5 allows uninitialised fields and `get_field` checks for one, but §6 does not say how one arises | **Decided** (G1-3): exactly one argument per field |
| Q-R2 | `get_field` checks "`obj` non-`None`", which implies an optional object, but no trap is named for `None` | **Decided** (G1-4): only non-optional `ref D` |
| Q-R3 | `ref_same` is "for policy-grant role binding only", which a validator cannot check; which operand types it takes is not said | **Decided** (G2-5): two non-optional references of one descriptor, giving `bool`, only in policies and authorize (`ref_same_restricted`) |
| Q-O1 | `unbox` lists no check and names no trap for `None`; and whether `some`/`unwrap` also apply to `int?`/`bool?` | **Decided** (G1-5): `unbox` traps `none_unwrapped`; `some`/`unwrap` for `ref` and `bytes` only |
| Q-G1 | **Globals.** "A record held in a distinguished root the entry frame receives": as which parameter, with which initial field values? | **Decided** (G1-6): write-once globals set by the init function (profile §5a) |
| Q-E1 | **Effect signatures.** `arg(i, max)` (result optional? out of range?), `env(name, max)` (an over-long value?), `read_line`/`read_bytes` (labels, optional results, limits), `read_file(path, max)` (the path's label; the path types of 9 December say no string names a place), `write_file` and the "typed writers" (labels; paths), `random_bytes` (label), and when `effect_failed` is raised. Also, for the one admitted operation, `secret_env(name)`: the profile gives neither the name's label (the validator requires `trusted`) nor whether a value too large for the envelope traps `heap_exhausted` (the evaluator allocates it like any byte string, so it can) (review, LOW) | **Decided** (G2-2a) for `arg`, `read_line`, `read_bytes` as §3 states; `env`, `random_bytes` wait for G2-2c; files as profile §8 states (G2-2b) |
| Q-E2 | §4 makes terminal output accept `trusted` and `log`. The language now separates `print` (computed parts encoded by the compiler) from `stdout_write` (a data channel taking trusted text only). Which does `write_stdout` model, and does `write_stderr` take the same labels? | **Decided** (G1-11): both, as `print` (`log`) and `write` (`trusted`), on `stdout` and `stderr` alike |
| Q-L1 | **Concatenation labels.** §4 rule 4 defers to SPEC, whose rule depends on whether a trusted operand is fixed text: `LogText` and `CsvText` join only fixed text, while `Html` joins any trusted `string`. CCAM types do not distinguish fixed text | **Decided** (G1-9): as stated; fixed text is a labelled literal, computed text is escaped first |
| Q-L2 | **`relabel`.** Does it run the named sanitiser (escaping changes the bytes; `validate_*` gives an optional), or only change the label of bytes an `intrinsic` produced? §4's table also lets "any" label become `tainted`, which would let `secret` bytes out through a validator, against rule 3 | Rejected |
| Q-L3 | **`trust`.** §4 lowers `trust(t, reason)` to an audited `relabel`; the owner has since made `trust()` a compile error in release builds and decided to delete it (S0–S5, 8–9 December) | **Decided** (G1-12): no audited relabel |
| Q-L4 | Which labels may a literal carry? A `secret` literal is a hard-coded credential; `html`/`log`/`csv` literals are fixed text, which SPEC accepts | **Decided** (G1-10): `trusted`, `tainted`, `html`, `log`, `csv` (not `secret`) |
| Q-L5 | `sql` and `shell` have no source type left (sink types; `sql_query`/`run` take literals) and no rule in the profile | Rejected wherever they appear |
| Q-S1 | Does `bytes_len` "read the bytes" of a `secret` (SPEC: operand lengths are public)? May `bytes_slice`/`bytes_concat` copy secret bytes into another `secret`? Note (review finding M1): a secret's length is observable regardless, through the heap envelope, since its abstract size is `16 + length` rounded up to 8 and whether an allocation traps `heap_exhausted` depends on it; SPEC already treats secret lengths as public | Decided (G2-7): `bytes_len` is allowed; slices and joins of a `secret` are refused |
| Q-S2 | `secret_eq`'s operand labels (SPEC: `secret_eq(secret, other)`) | Decided (G2-8): the first `secret`, the second `secret`, `trusted` or `tainted` |
| Q-E3 | `exit(code)` with a code outside 0..255: the profile does not say what the status is | **Decided** (G2-17): trap `exit_status` (CWE-681), status 101 with the language's message (the fixed trap code, rather than `check_failed`, is approved: decision 20 of 20 December 2026, #1176); a main result outside 0..255 is the same check at the process boundary (`ccam_m_status`) |
| Q-L6 | May `bytes_from_byte` make `trusted` bytes? Without a label on integers, the byte may have been read from tainted text (`bytes_at`), and SPEC's rule (`char_str` of an untrusted byte is `Tainted`) needs it | **Decided and implemented** (decision 9 I3, decisions 11 and 19 of 13 December): integers and booleans drawn from input are `int tainted` and `bool tainted`; `bytes_from_byte` and `int_to_bytes` make `trusted` text only from a plain `int` |
| Q-L7 | **Implicit flow to sinks** (review, MEDIUM). A program can branch on a tainted byte and write a trusted literal it chose (`bytes_at` of tainted → `eq_i` → `branch` → `bytes_lit` "<" → output), rebuilding attacker-chosen output character by character | **Decided and implemented** (decision 9, I1 and I8; R3 to R6): §3c, "Text that input chooses", in the same release as the source rule |
| Q-M1 | Are modules, roles and grants authenticated? | **Decided** (coordinator, 14 December, option C): layer 1, no production entry point accepts a document it did not lower itself (migration plan, step 2.1); layer 2, the lowering takes modules from the checker's file identity; layer 3, reserved modules pinned by canonical fragment (§2b); layer 4, documents sealed if ever cached or shipped |
| Q-B1 | A concatenation longer than 2^31 has no named trap (§6) | Unreachable: G ≤ 2^31, so `heap_exhausted` comes first |
| Q-I1 | **Intrinsics.** The closed table is not enumerated; the passwordless decision of 8 December removed password hashing, so §4's "a password hash record is `trusted`" no longer applies | **Decided** (R1, 14 December). The five escapers and three validators of §3b are implemented, each keeping the mark of what input chose. Every other name is rejected |
