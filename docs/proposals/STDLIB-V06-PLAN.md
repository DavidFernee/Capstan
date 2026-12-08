# Standard library v0.6: plan of work

*Status: stdlib lane plan, 8 December 2026. It records David's decisions of that day and how the
lane intends to deliver the whole v0.6 roadmap of [`STDLIB-V06.md`](../STDLIB-V06.md). Changes to
that document, to the [T1 proposal](T1-STANDARD-LIBRARY.md), to SPEC and to DESIGN-MAP go through
the docs lane (requested on #25); this file describes only the lane's own plan.*

## 1. Decisions (David, 8 December 2026)

1. **Scope:** the whole v0.6 roadmap in STDLIB-V06 §3, P0 to P3.
2. **T1, as proposed:** `import std "x";` is a distinct import root (the compiler's own
   `bin/../lib/std`, overridable by `--stdlib DIR`, never by the environment); builtin names keep
   working through implicit imports; module visibility lands before T1; and a library function
   that must declassify uses a **compiler-checked `declassify` construct limited to `lib/std/`**,
   not `trust()`, which is now an error in release builds (#950).
3. **`Bytes` provenance:** bytes from untrusted input carry the **D1 input label**. There is no
   separate `TaintedBytes` type.
4. ~~The `std` root is requested from the language lane.~~ Superseded the same day (17:05): the
   stdlib lane may write the compiler and runtime parts the library needs (the `std` root,
   `declassify`, the `std/fs` host operations), coordinating on #25.
5. Other lanes' library code **moves into `lib/std/`** rather than being wrapped (17:10).

## 2. Where STDLIB-V06 has drifted

For the docs lane to correct when it next revises STDLIB-V06 and T1:

- Both describe `lib/crypto.cap` (SHA-256, HMAC, PBKDF2) as the T3 crypto. Cryptography now lives
  in Seachest, and under the 8 December admissibility rules (CRYPTOGRAPHIC-ADMISSIBILITY §1.2)
  PBKDF2, standalone HMAC and password hashing are gone. The `hash_password`, `verify_password` and
  `needs_rehash` builtins and the checker messages that recommend them remain in
  `compiler/checker.cap` and SPEC: they should be retired, not moved into `std`.
- STDLIB-V06 §1 says there is no network or time API. Chronometer (`lib/chronometer/`) has merged,
  and net/0.1 (#930–#932), clocks (#938) and Watch (#939) are open.
- `args()` takes three bounds (`args(max_count, max_bytes, max_total)`); SPEC still lists `args()`.
  #957 corrects the drifted signatures.

## 3. Module map

`std` is a set of modules under `lib/std/`. Each row names the module, what it provides, who
writes it and what it waits for. "Wraps" means the module exposes another lane's code under `std`
without moving or duplicating it.

| Module | Provides | Owner | Waits for | State |
|---|---|---|---|---|
| *std root* | `import std "name";`, `--stdlib`, stage 0 and the LSP | stdlib | nothing | #974 |
| `std/core` | `Result<T, E>`, `Ordered<T>`, shared vocabulary | stdlib | the generics stack and #962 | #968 (draft) |
| `std/utf8` | strict validation, bounded decode, encode, explicit scrub, truncation | stdlib | nothing | #963 |
| `std/num` | canonical decimal and hex parsing and formatting (T4) | stdlib | nothing | #964 |
| `std/text` | KMP search, bounded split, ASCII trim and case | stdlib | nothing | #966 |
| `std/encoding` | hex, RFC 4648 base64 and base64url, canonical only | stdlib | nothing | #967 |
| `std/collections` | stable sort, search, AVL `Set<T>`, `Queue<T>`, capacity-bounded | stdlib | generics | #968 (draft) |
| `std/json` | strict RFC 8259 / I-JSON parser and writer, bounded | stdlib | generics, `Result` | #969 (draft) |
| `std/path` | validated, bounded relative `Path` | stdlib | `Result` | #971 (draft) |
| `std/fs` | directory capabilities: host operations (C backend) | stdlib | native half: lead's answer on #25 | #976 |
| `std/fs` (library) | `Path` + `Result` wrappers over the host operations | stdlib | #968, #971, #976 | next |
| `std/chronometer` | Chronometer, moved | stdlib (move), time lane (code) | nothing | #975 |
| `std/watch` | Watch, moved | stdlib (move) | #939 | after #939 |
| `std/net*` | net/0.1, moved | stdlib (move) | #930–#932 | after them |
| `std/bytes` | `Bytes` helpers | stdlib | the `Bytes` type | design |
| `declassify` | compiler-checked declassification for `lib/std/` | stdlib | its first user (builtins moving into the library) | design (§5) |

Shroud's and Shackle's private UTF-8, JSON and base64 code moves onto `std/utf8`, `std/json` and
`std/encoding` once those land.

Not in `std`: shells, process execution beyond `run`'s literal form, any ambient filesystem or
network access, any algorithm outside the admissible list, and any convenience function that skips
a capability, a limit or the taint rules (STDLIB-V06 §3 non-goals, unchanged).

## 4. Conventions every module follows

- **Trust never changes by accident.** A function that takes `Tainted` returns `Tainted`, a number,
  a `bool` or a validated value from a fixed alphabet. A function that must turn untrusted bytes
  into trusted text uses `declassify` (§5), which the build lists.
- **Limits are arguments.** Anything that allocates in proportion to its input, or loops over it
  more than linearly, takes an explicit bound and refuses input beyond it. There are no unlimited
  defaults.
- **Errors are values.** Until `Result` lands, a module returns an optional and documents each
  reason for `none`. Once `Result` lands, each area gets one error enum (`Utf8Error`,
  `ParseError`, `IoError`, `NetError`), and conversion between them is explicit, as V0.5-DESIGN
  §5 requires (`?` does no conversion). Optional-returning functions stay where `none` has one
  meaning.
- **No `assert()` on reachable input** (the checker enforces CWE-617). An out-of-range bound fails
  closed with `none`.
- **Names:** until visibility and the `std` root land, every public name carries its module's
  prefix (`utf8_`, `num_`), no name repeats one already in `lib/`, and helpers are `private`. After
  T1, the prefixes can be dropped behind module-qualified names in a single migration.
- **Evidence for every module:** positive, negative, boundary and adversarial unit tests;
  differential tests against an independent implementation (Python, or the C code being replaced)
  on both backends; `capstan fmt --check`; and a changelog fragment.

## 5. `declassify`: proposed contract (for the language lane)

`declassify` replaces `trust()` inside `lib/std/` (decision 2). Proposed shape:

```java
// In lib/std/ only.
string hex_of(Tainted t) declassify("hex digits of the input; alphabet 0-9a-f") {
    ...
}
```

1. It is a function annotation with a reason, not an expression, so the boundary is a whole
   function whose contract can be tested.
2. It is accepted only in files under the compiler's `std` root; anywhere else it is an error,
   whatever the build mode.
3. Inside such a function, returning trusted text built from `Tainted` input is allowed. Every
   other rule still applies (bounds, CWE checks, no `Secret` escape).
4. Every build lists each declassifying function that the program reaches, in the same place
   AUDIT warnings appear today, but as an information line, not a warning, so `--release` accepts
   it.
5. Each declassifying function ships with a test that checks its output alphabet or grammar
   against its stated reason, on random input.

No module in this plan needs `declassify` yet: `std/utf8` and `std/num` return numbers or
`Tainted`. The first expected users are `std/bytes` (hex and base64 encoding of untrusted bytes)
and the builtins that become library functions under T1 (`escape_html`, `escape_json`).

## 6. Order of work

1. `std/utf8` (#963) and `std/num` (#964): self-contained, available now.
2. `std/text`, the byte-level forms, which need nothing new.
3. Once the generics stack and `Result` merge: `std/core`, then `std/collections`, then `std/json`
   (with Shackle's lane), then `std/fs` and `std/path` (with the runtime and native lanes for host
   operations).
4. Once the `std` root exists: the wrapping modules (`std/time`, `std/net`, `std/watch`,
   `std/crypto`), the migration of builtins to library functions with side-by-side parity tests
   (T1 step 3), and the removal of name prefixes.
5. Retire the C code each step replaces, only after a release in which both implementations agree.
