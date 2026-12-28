# CWE coverage

This document maps the current integrated Capstan implementation against the 2024 CWE
Top 25 and additional weaknesses. It is a scoped engineering record, not a blanket
security certification. The current `main` execution path is C-backed; the C-free/CCAM
programme and Lean proof fragments do not change a row's status until their implementation
is integrated and the relevant evidence is rerun.

### Status vocabulary

- **Compile-time rejection**: the compiler rejects a prohibited source construct.
- **Runtime stop**: a checked operation terminates safely on the specified invalid input.
- **Inexpressible by absence**: the language exposes no construct or capability for the weakness.
- **Partial**: the mitigation has an explicit gap or depends on developer declarations.
- **Not yet**: no implemented mitigation is claimed.
- **Design limitation**: the weakness is outside the language's ability to determine, such as incorrect business policy intent.

Historical table entries using **Prevented** are shorthand for one of the first three
mechanisms; read each row's explanation to determine which. Compile-time rejection,
runtime stopping and inexpressibility are not interchangeable. Runtime safety also
remains conditional on the compiler, generated C, C runtime, libc, C compiler and host.

Evidence must be assessed in separate dimensions: (1) implementation path on the current
revision, (2) regression/conformance tests actually invoked by the standard test runner,
(3) exact-head CI results, (4) independent adversarial/reference-model verification, and
(5) formal proof of a precisely stated property and its assumptions. A fixture's presence
is not a passing test; a CI workflow definition is not a completed run; a Lean theorem about
a model is not proof that the Capstan implementation refines that model. The CWE atlas
([CWE-ATLAS.md](CWE-ATLAS.md)) records the attempt-by-attempt analysis and residual gaps. The CWE catalogue
([CWE-CATALOGUE.md](CWE-CATALOGUE.md)) accounts for every one of the 956 weaknesses in CWE 5.0:
each is tested by the atlas or assessed, with what Capstan could do about it.

## The 2024 CWE Top 25

| # | CWE | Weakness | Status | How |
|---|---|---|---|---|
| 1 | 79 | Cross-site scripting | **Prevented** for HTML built from `Html` values | Untrusted input must go through `escape_html()`, whose `Html` result can't be confused with other text. *Gap:* typed HTML templates and an HTML-only output sink are on the roadmap |
| 2 | 787 | Out-of-bounds write | **Prevented** | No pointers; every list write is bounds-checked, except where the compiler proves the index in range (see *Checks proved unnecessary* below) |
| 3 | 89 | SQL injection | **Prevented** | Query text must be a string literal; values are bound parameters |
| 4 | 352 | CSRF | Not yet | A framework concern (roadmap: web framework with built-in tokens) |
| 5 | 22 | Path traversal | **Prevented** | File paths must be `string`; `validate_path()` rejects `..` and absolute paths; imports are checked the same way |
| 6 | 125 | Out-of-bounds read | **Prevented** | Bounds-checked strings and lists (checks are left out only where proved unnecessary) |
| 7 | 78 | OS command injection | **Prevented** | No shell exists; `run()` takes a literal program and separate arguments |
| 8 | 416 | Use after free | **Prevented** | Garbage-collected memory; programs cannot free memory themselves |
| 9 | 862 | Missing authorisation | **Prevented** for `protected` functions and `sensitive` data | Protected functions require a `Grant`, which only `authorize` can create; fields of a `sensitive struct` can only be touched under a grant. *Gap:* the type must be declared sensitive (once per type) |
| 10 | 434 | Unrestricted file upload | Not yet | Roadmap: typed upload handling in the web framework |
| 11 | 94 | Code injection | **Prevented** | No `eval`. The compiler itself only emits source text through `escape_c()` |
| 12 | 20 | Improper input validation | **Prevented** as a type error | Input sources return `Tainted`. Leaving it requires a validator or an escaper |
| 13 | 77 | Command injection | **Prevented** | As CWE-78 |
| 14 | 287 | Improper authentication | Partial | `Secret` and `secret_eq()` make the parts safe, and there are no passwords: sign-in is to be by passkey or security key (Shackle, not finished). *Gap:* no built-in session/auth framework |
| 15 | 269 | Improper privilege management | Partial | Policies and grants. *Gap:* policy meaning is the developer's |
| 16 | 502 | Deserialisation of untrusted data | **Prevented** (by absence) | No object deserialisation. Roadmap: typed decoders that return `Tainted` fields |
| 17 | 200 | Exposure of sensitive information | Partial | `Secret` can't be printed, logged, concatenated, written or read; `sensitive struct` data needs a grant. *Gap:* the type must be declared sensitive |
| 18 | 863 | Incorrect authorisation | Partial | Policy analysis (trivially-true, ignored parameters, string roles, tainted inputs) and mandatory denial tests. *Gap:* the policy's meaning |
| 19 | 918 | Server-side request forgery | Not yet | v0.1 has no networking. Roadmap: capability-based network access |
| 20 | 119 | Buffer bounds | **Prevented** | As 787/125 |
| 21 | 476 | Null dereference | **Prevented** | No null; optionals must be unwrapped |
| 22 | 798 | Hard-coded credentials | Partial | Secrets only come from `secret_env()`, and literals assigned to credential-named variables or fields are rejected. *Gap:* a literal under an innocuous name isn't detected |
| 23 | 190 | Integer overflow | **Prevented** | All arithmetic is checked, except where the compiler proves the result fits; overflowing literals don't compile |
| 24 | 400 | Uncontrolled resource consumption | Partial | Direct external-input APIs require explicit finite bounds: `args(max_count,max_arg_bytes,max_total_bytes)`, `read_file(path,max)`, `read_line(max)`, `read_bytes(n)`, `secret_env(name,max_bytes)` and `workspace_read_file(root,relative,max)`. Runtime preflights count/aggregate limits before allocating. *Gaps:* CPU deadlines, loop bounds, and compositional parser budgets are not yet universal. |
| 25 | 306 | Missing authentication for a critical function | Partial | As CWE-862 |

## Other weaknesses addressed

| CWE | Weakness | How |
|---|---|---|
| 116 | Wrong output encoding | Escaped text is typed by context (`Html`, `LogText`) and can't pass as a plain string |
| 244 | Secrets left in freed memory | Secrets are zeroed when collected |
| 256 / 257 | Passwords stored readably | Untrusted input can't be written to files unescaped; password-named data can't be written at all |
| 390 / 546 / 547 / 617 / 783 / 489 | Ignored errors, suspicious comments, magic security numbers, reachable asserts, precedence slips, debug switches | Warnings (errors with `--strict`; debug switches are errors in `--release`) |
| 478 | Missing case | `match` must handle every variant |
| 1236 | CSV formula injection | `escape_csv()`; untrusted text can't be written to files unescaped |
| 88 | Argument injection | Every argument of `run()` is an `Arg`: fixed text, or an option written with its value (`"--name=" + value`), whose value may hold a number (never negative; decision S3a). Untrusted and computed text and words made from data, validated identifiers included, are refused in every position, and data is never an argument by itself, before `"--"` or after it, so it can't be read as an option, a subcommand or a command |
| 117 | Log injection | `Tainted` can't be printed without `escape_log()`, which neutralises line breaks and control bytes, and also C1 controls, bidirectional overrides, Unicode line separators and invalid UTF-8 |
| 1335 | Incorrect bitwise shift | Shift counts must be 0..63: a literal outside is a compile error, a computed one stops the program; `<<` that loses bits stops with CWE-190 |
| 783 | Operator precedence (bitwise) | Bitwise and shift operators cannot be mixed with other operators without parentheses |
| 480 | Incorrect operator (bitwise on booleans) | `&`, `\|`, `^`, `~` on `bool` are compile errors that name `&&`, `\|\|`, `!=`, `!` |
| 150 | Escape sequences in output | As 117: terminal control sequences, including 8-bit CSI (0x9B and U+009B), are escaped |
| 158 | NUL byte in a path | `read_file()` and `write_file()` refuse a path containing a NUL byte, which C would truncate to name a different file |
| 120 | Classic buffer overflow | `strcpy`/`memcpy`/`gets` don't exist |
| 134 | Format string | No format strings |
| 191 | Integer underflow | Checked arithmetic |
| 208 | Timing side channel on secret comparison | `==` on `Secret` is an error, as is `==` on strings named like tokens or passwords; `secret_eq()` is constant-time |
| 252 | Unchecked return value | Warning when `write_file()`'s result is ignored |
| 327 / 328 | Weak cryptography | No weak primitives. `hash()` tags its output with the algorithm, so a new language version can change the default while still verifying old values |
| 561 / 563 / 570 / 571 / 1164 | Dead code, unused variables, constant conditions, self-assignment | Warnings (errors with `--strict`) |
| 916 / 759 / 760 | Fast or unsalted password hashing | No password hashing exists, because Capstan has no passwords: `hash_password()` is refused (CWE-309), and `hash()` on a password-named or `Tainted` value is an error |
| 338 | Weak random numbers | `rand()` doesn't exist (secure random API on the roadmap) |
| 369 | Division by zero | Literal zero rejected at compile time; checked at run time |
| 415 | Double free | No manual memory management |
| 674 | Uncontrolled recursion | Runaway recursion stops safely; the compiler limits source nesting instead of overflowing its own stack |
| 457 / 908 | Uninitialised variables and fields | Declarations need an initialiser; `new` needs every field |
| 532 | Secrets in logs | `Secret` can't be printed or written |
| 613 | Grants outliving their request | Grants can't be stored, returned or put in collections |
| 639 | Insecure direct object reference | Grants are bound to the objects they were issued for; policies ignoring the object are flagged |
| 807 | Security decision on untrusted input | Policies cannot take `Tainted` parameters |

## What Capstan cannot prevent

- **The meaning of a policy.** Capstan proves that a check happened and flags
  suspicious policies, but it can't know that your organisation meant
  "clinicians on the care team" rather than "all clinicians".
- **Business-logic flaws**: a refund claimable twice, a race between checking and
  debiting at the database.
- **Bugs in the trusted base**: the compiler, the runtime (including the garbage
  collector), and the C compiler. The test suite fuzzes, stress-tests and sanitises
  them, but testing can't prove their absence.
- **Deployment and configuration**: open storage buckets, weak TLS settings.
- **Hardware side channels** below the language.
- **Laundering through data structures or control flow.** Rebuilding text from
  the bytes of untrusted input with `char_str()` is rejected, including through
  helper functions and parameters, lists, maps and struct fields, and bit masks
  and wrapping arithmetic. Information carried only by branching on each byte is
  not tracked: that is how a validator is written, so which branches are safe is
  the programmer's decision. The atlas records it.

## Checks proved unnecessary

Since v0.4 the compiler's range analysis (`compiler/ranges.cap`) leaves out an
overflow, division or bounds check when it can prove the check cannot fail: for
example `i += 1` in `for (int i = 0; i < xs.len(); i += 1)`, the read `xs[i]` in
that loop when nothing in it can shrink a list, or `n - 1` after
`if (n < 2) { return n; }`. Every check it cannot prove is kept, so no program
behaves differently; only the cost of checks that can never fire goes away.

- Facts are recorded only for variables that cannot change in the region concerned,
  and a list-length fact only where no list can shrink (no `pop`, `remove_at`, `clear`
  or call to user code, which might shrink another name for the same list).
- Lengths are bounded by the runtime's 2^48-byte heap cap, and bound arithmetic
  saturates, so the analysis cannot itself overflow.
- Facts about a parameter come from every call in the program, the recursive ones
  included: the compiler assumes a range for each integer parameter, checks every call
  against it, and widens it until no call falls outside. Only then are the ranges used,
  and a function that is never called gets none. The whole program is compiled at once,
  and every call to user code (method calls too) passes through one place in the
  compiler, so no call can be missed.
- `capstanc --keep-checks` (and `capstan build/run --keep-checks`) keeps every check,
  for anyone who would rather not rely on the analysis.
- Tested by: runtime stops that must still happen (`tests/runtime/range_*.cap`), an
  exact count of what is proved (`tests/accept/ranges_proved.cap`), identical results
  with `--keep-checks`, and differential fuzzing against stage 0, which has no range
  analysis, with programs built to tempt it (guards, loops at the 64-bit limits, lists
  shrinking in loop bodies, conditions and calls, and recursive functions called with
  values near the limits); facts across calls are pinned by `tests/accept/ranges_calls.cap`
  and `tests/runtime/range_call_*.cap`.

