# CCAM v0.2-M: the managed profile

**Status:** proposed normative profile, for approval as an amendment to the native
compiler RFC (`NATIVE-COMPILER-ARCHITECTURE-RFC.md`, Amendment 1). Nothing here is
implemented yet: no v0.2-M validator, evaluator, lowering, native lowering or proof is
claimed. CCAM v0.1 (`CCAM.md`) is unchanged and remains a strict subset: every valid
v0.1 program is a valid v0.2-M program with the same meaning.

**Purpose:** define the abstract machine that the whole Capstan language lowers to, so
that CCAM can be the single semantic authority for the native compiler (RFC §3.3) and
the native backend can be validated against it (RFC §6). The profile must be able to
express the compiler itself, because the compiler is the first program it must run.

**Owner:** native-path lead (coordination issue #25; programme issues #458, #481).

## 1. Decisions

The open decisions recorded in `C-FREE-COMPILER-FEATURE-CLOSURE.md` §9 are settled as
follows. Each choice favours a smaller machine, fewer observable implementation details,
or a security property that the machine itself can check.

| Decision | Choice | Reason |
|---|---|---|
| Arena or collected heap | **One managed heap, collection unobservable.** The machine never frees; an implementation may reclaim any object that is unreachable. | The language is garbage-collected (SPEC, Memory and limits). An arena that never frees is a *conforming implementation* of this profile (section 7), so the compiler-arena work under #458 is kept as a special case, not lost. |
| Layouts | **Nominal**, from a closed descriptor table validated before execution | Matches source structs and enums; lets every access check the descriptor. |
| Strings | **Byte strings**, immutable, with a **security label** (section 4) | SPEC: strings are byte sequences. The label makes taint and secret rules checkable in CCAM, independently of the source checker. |
| Arrays | **Fixed-length cells**; growable lists are library records over arrays | Capacity never becomes observable; the machine stays small. |
| Maps | **Library code** over records and arrays | As the feature-closure document recommends. The per-process hash key is an explicit external input (section 9). |
| Optionals | **Explicit nullable reference types** `T?` with a checked unwrap | SPEC: there is no null outside `T?`. |
| Allocation cost and fuel | Each instruction one step; allocation additionally charges the heap envelope (section 7) | Keeps v0.1's step rule unchanged. |
| Trusted handle components | None in the semantics: references are opaque values; native representation is a backend obligation (section 11) | No pointer, address or integer is ever a reference. |
| Object format | Out of scope; per-target | RFC §10. |

Bounded scratch regions (`CCAM-MEMORY-EXTENSION.md`) remain a separate profile for
frame-scoped workspaces; nothing here depends on them.

## 2. Values and types

`Value ::= Int64(n) | Bool(b) | Ref(o) | None`

`Ref(o)` denotes an object identity `o`. Identities are abstract: they have no numeric
value, no ordering and no conversion to or from integers. `None` is the single value of
every optional type that holds no reference.

A register type is one of:

| Type tag | Holds |
|---|---|
| `int`, `bool` | as v0.1 |
| `ref D` | a reference to an object whose descriptor is exactly `D` |
| `ref D?` | `None` or a reference to an object with descriptor `D` |
| `bytes L` | a reference to an immutable byte string with security label `L` |
| `bytes L?` | `None` or such a string |
| `int?`, `bool?` | `None` or an integer / boolean (boxed: see section 5) |
| `cap K` | an effect capability of kind `K` (section 8) |

There are no other types and no implicit conversions. `ref D` and `ref D?` are distinct;
`ref D` converts to `ref D?` only through an explicit `some` instruction, and back only
through `unwrap` (which traps on `None`) or a `branch_none` test.

## 3. Descriptors

A program carries a closed table of descriptors, validated in full before execution:

- **Record** `D`: an ordered list of fields, each with a register type and a mutability
  flag. Source structs, enum variants, grants, policy argument records and closure
  environments are records.
- **Array** `A`: one element register type. Every array object has a fixed length set at
  allocation.
- **Variant group** `G`: a closed set of record descriptors that share a tag; used for
  source enums. `ref G` holds a reference to any member; `match_tag` branches on which.

Descriptor identities are module-qualified names, canonical after linking; two
descriptors with the same name are a validation error. A descriptor cannot refer to an
undeclared descriptor. Recursive record types are allowed (through references).

## 4. Security labels on byte strings

Every byte string carries exactly one label from a closed set that mirrors the source
types:

`L ::= trusted | tainted | secret | html | log | csv | sql | shell`

The label is part of the static register type and of the object. The validator enforces
the following, whatever the program says:

1. **Only declared sanitisers change a label.** The instruction `relabel` exists for
   exactly the conversions in the table below, each naming a library sanitiser whose
   result the validator accepts. Every other label change is a validation error.
2. **Sinks accept only their labels.** `emit` (terminal output) accepts `trusted` and
   `log`; file writers accept the labels SPEC allows for each; `secret` is accepted by no
   output sink.
3. **Secrets do not flow into non-secret values.** No instruction reads the bytes of a
   `secret` string except `secret_eq` (constant-time comparison) and the declared key
   derivation and hashing intrinsics; their results are `bool` or labelled `secret`/
   `trusted` as SPEC states (a password hash record is `trusted`).
4. **Concatenation** is defined only where SPEC allows it (for example `html` with `html`
   or `trusted`), and the result label is the table's.

| From | To | Only via |
|---|---|---|
| `tainted` | `trusted` | `validate_*` intrinsics (result `bytes trusted?`) |
| `tainted`, `trusted` | `html` / `log` / `csv` | `escape_html` / `escape_log` / `escape_csv` |
| `tainted`, `trusted` | `trusted` (JSON text) | `escape_json` |
| any | `tainted` | `taint` (always allowed: it only loses trust) |
| `trusted` | `secret` | `secret_env` and the hashing intrinsics |

The audited escape hatch `trust(t, reason)` lowers to a `relabel` that carries its
reason string in the program's audit table; the validator lists every such site.

This is the profile's main security addition over v0.1. The source checker already
enforces these rules; the CCAM validator enforces them again, on the program actually
lowered, with code that shares nothing with the checker. A lowering bug or a checker bug
that lets tainted data reach a sink is a CCAM validation error.

## 5. Heap and objects

The heap is a finite partial map from identities to objects:

- `Record(D, fields)`, each field a value of its declared type or *uninitialised*;
- `Array(A, cells)`, fixed length, each cell a value of the element type or
  *uninitialised*;
- `Bytes(L, b0 … bn-1)`, immutable, `0 <= bi <= 255`;
- `Box(int | bool, v)`, immutable, for `int?` and `bool?` payloads.

Allocation always yields an identity distinct from every identity allocated before in
the same execution. Reading an uninitialised field or cell traps
(`uninitialised_field`). Objects are never freed by the program.

**Collection is unobservable.** No instruction can observe whether, when or how
unreachable objects are reclaimed, or the order of identities. An implementation may
reclaim any object not reachable from the roots (all registers of all frames, all
globals, and the capability table) through reference fields, cells and boxes.

## 6. Instructions

All v0.1 instructions are unchanged. The profile adds the following, each one step.
Operands are read left to right; every listed check happens before any state changes;
the first failing check determines the trap.

| Instruction | Fields | Semantics and checks |
|---|---|---|
| `new_record` | `dst, desc, args` | Allocate a record of `desc` with fields initialised from `args` in order (types exact); `heap_exhausted` per section 7. |
| `get_field` | `dst, obj, field` | `obj` non-`None`; field initialised; result type exact. |
| `set_field` | `obj, field, src` | field mutable; `src` type exact. |
| `new_array` | `dst, desc, len, init` | `0 <= len <= 2^31`; else `invalid_length`. Every cell set to `init`. |
| `array_len` | `dst, arr` | |
| `array_get` | `dst, arr, index` | `0 <= index < len`; else `index_out_of_bounds`. |
| `array_set` | `arr, index, src` | as `array_get`. |
| `array_copy` | `dst_arr, dst_at, src_arr, src_at, count` | both ranges within bounds, checked without overflow; overlapping copies behave as if through a temporary. |
| `bytes_lit` | `dst, literal` | `literal` indexes the program's literal table; label from the register type. Literals are interned: equal literals may share an identity, which is unobservable because byte strings are immutable and identities cannot be compared. |
| `bytes_len`, `bytes_at` | `dst, s[, index]` | `bytes_at` bounds-checked, result `0..255`. |
| `bytes_slice` | `dst, s, from, to` | `0 <= from <= to <= len`; label preserved. |
| `bytes_concat` | `dst, a, b` | result label per section 4; total length `<= 2^31`. |
| `bytes_from_byte` | `dst, b` | `0 <= b <= 255`; else `invalid_byte`. Label from the register type (only `trusted` or `tainted`). |
| `bytes_eq` | `dst, a, b` | byte equality; rejected statically for `secret`. |
| `bytes_cmp` | `dst, a, b` | lexicographic order as `-1, 0, 1`; rejected for `secret`. |
| `int_to_bytes` | `dst, n` | decimal, `trusted`. |
| `relabel` | `dst, src, via` | only the conversions of section 4; `via` names the sanitiser. |
| `some`, `unwrap` | `dst, src` | `unwrap` traps `none_unwrapped` on `None`. |
| `const_none` | `dst` | `dst` must be an optional type. |
| `branch_none` | `src, if_none, if_some` | |
| `box`, `unbox` | `dst, src` | for `int?` and `bool?`. |
| `match_tag` | `obj, desc_targets, default` | jump by the record descriptor of `obj` within a variant group. |
| `ref_same` | `dst, a, b` | identity equality, for policy-grant role binding only (SPEC: struct identity is not a general `==`). |
| `check` | `cond, diag` | if `cond` is false, trap `check_failed` with detail `diag` (section 10). |
| `secret_eq` | `dst, a, b` | constant-time comparison obligation (section 11). |
| `intrinsic` | `dst, name, args` | a closed table of library primitives that are not expressible more cheaply in the machine (hashing, key derivation, `validate_*`, `escape_*`); each has a reference definition in Capstan and a declared label signature. |
| `effect` | `dst, cap, op, args` | section 8. |

Globals are a record held in a distinguished root the entry frame receives; there are no
other globals.

## 7. Resources

All v0.1 limits apply (`max_steps`, `max_depth`). The heap adds an **envelope**:

- The machine configuration declares `heap_guarantee` `G` in bytes.
- The *reachable size* of a state is the sum, over objects reachable from the roots, of
  a fixed abstract size: records and arrays `16 + 8 × (fields or cells)`, byte strings
  `16 + length` rounded up to 8, boxes 24.
- An allocation **must succeed** if the reachable size after it is at most `G`.
- An allocation **may** trap `heap_exhausted` otherwise. Only allocating instructions
  may raise it.

This states, without describing any collector, the property the native heap limit
provides: a program whose live data fits never fails, and running out of memory is a
defined trap at an allocation, never undefined behaviour. An arena that never frees
satisfies it when `G` is at least everything the program allocates; a collector
satisfies it with an implementation-specific relation between `G` and the configured
heap limit, which the backend must state and justify (section 11).

`call_depth_exceeded` is likewise a *may* outcome at a call when the implementation's
stack is exhausted, provided the depth is above a declared `depth_guarantee`.

## 8. Effects and capabilities

A program can affect or observe the world only through `effect` instructions, and each
needs a capability value of the right kind. The entry function receives one capability
of each kind the program's manifest declares; capabilities cannot be created any other
way, cannot be stored in the heap except in records whose descriptor declares a
capability field, and cannot be converted to anything.

| Kind | Operations |
|---|---|
| `out` | `write_stdout(bytes)`, `write_stderr(bytes)`, `flush` |
| `in` | `read_line`, `read_bytes(n)` |
| `args` | `arg_count`, `arg(i, max)` (results `tainted`) |
| `env` | `env(name, max)` (result `tainted?`), `secret_env(name)` (result `secret?`) |
| `fs_read` | `read_file(path, max)` (result `tainted?`) |
| `fs_write` | `write_file(path, data)` and the typed writers |
| `exit` | `exit(code)` |
| `random` | `random_bytes(n)` |

The validator checks label signatures on every effect (section 4). The observable
behaviour of a program is its trace of effects plus its outcome (section 10); two
implementations conform only if they produce the same trace for the same inputs.

## 9. Determinism and external inputs

For a fixed validated program, configuration and **input record** — the argument
vector, environment, standard input, file contents, and the bytes returned by `random` —
execution has exactly one transition sequence, one trace and one outcome, except for the
`may` resource traps of section 7. The per-process hash key of `Map` is drawn from
`random` by the library at its first use, so differential tests can fix it.

## 10. Observable outcomes and traps

Outcomes extend v0.1: `Halt(v)`, `HaltVoid`, `Exit(code)`, or `Trap(code, function, pc,
detail)`.

New trap codes: `index_out_of_bounds`, `invalid_length`, `invalid_byte`,
`none_unwrapped`, `uninitialised_field`, `heap_exhausted`, `check_failed`,
`effect_failed`, and the defensive `invalid_reference`, `descriptor_mismatch` (which
validation makes unreachable).

Source programs report a failed run-time check as `runtime check failed: <message>
[CWE-n prevented]` with status 101. The program carries a closed **diagnostic table**:
each entry is a message, a CWE identifier and a source location. `check_failed` carries
an index into it, and every machine trap code maps to a fixed message and CWE (for
example `integer_overflow` to the source runtime's overflow message and CWE-190/191,
`index_out_of_bounds` to CWE-125/787 by access direction, `heap_exhausted` to CWE-400,
`call_depth_exceeded` to CWE-674). The source-level output is therefore a function of
the CCAM outcome, and the native backend reproduces it exactly.

## 11. Obligations on native implementations

A native backend for this profile must state and discharge:

1. **Representation.** A reference is represented so that it cannot be forged from an
   integer and never denotes a reclaimed object (SPEC: reuse of storage creates a new
   identity).
2. **Root completeness.** Every reference reachable in the abstract state at a point
   where collection can happen is found by the collector. (Evidence today: the
   collector's stack maps, `CAPSTAN_GC_VERIFY`, and the fault-injection tests.)
3. **The heap envelope** of section 7: the relation between `heap_guarantee` and the
   configured heap limit.
4. **Wiping.** Storage of reclaimed `secret` strings is zeroed before reuse (SPEC,
   CWE-244); the current native collector wipes every freed block.
5. **Constant time.** `secret_eq` and the secret-reading intrinsics run in time
   independent of secret bytes at the machine-code level.
6. **Traps and outputs** reproduce section 10 exactly, including the source-level
   message, CWE and status.
7. **Effects** happen in trace order and only through the declared OS adapter.

## 12. Proof obligations

| ID | Proposition |
|---|---|
| M-TYPE-01 | Validation implies every register, field and cell always holds a value of its declared type (preservation). |
| M-PROG-01 | A validated state either halts, exits, traps with a listed code, or steps (progress). |
| M-LABEL-01 | No trace contains bytes derived from a `tainted` string at a sink that does not accept `tainted`, except through a listed sanitiser or an audited `trust` site (label soundness). |
| M-SECRET-01 | No trace contains bytes derived from a `secret` string, except through the listed intrinsics (secret confinement). |
| M-GC-01 | Reclaiming any set of unreachable objects does not change the trace or outcome (collection is unobservable). |
| M-ENV-01 | A run whose reachable size stays within `G` never traps `heap_exhausted`. |
| M-DET-01 | Section 9 determinism. |
| M-SUB-01 | Every v0.1 program has the same outcome under v0.2-M. |

These are stated against the evaluator's transition relation; the Lean model of v0.1
(`formal/`) is the starting point, and `formal/CCAMHeap.lean`'s allocation lemmas carry
over to `new_record` and `new_array`.

## 13. Conformance

The conformance vectors are Capstan programs under `verification/`, run by the
reference evaluator, the native backend and (later) the Lean model. The first acceptance
test of the profile is the compiler itself: every module of `compiler/` lowers to valid
v0.2-M, and the compiler run in the evaluator produces the same output as the C and
native builds on the conformance programs.

## 14. Versioning

The profile name is `ccam-0.2-m`. A program declares it in its envelope; a v0.1
implementation rejects it. Existing v0.1 instructions keep their meaning. New
instructions, labels, effects or descriptor kinds need a new profile version.
