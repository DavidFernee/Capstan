# Sink types v0.1: no sink takes a run-time string

**Status:** approved by David, 9 December 2026 (08:54, in the review session's conversation):
"Yes to all six", that is, decisions S0 to S5 in section 7, each as recommended. The rule in
section 2 is normative from that date. Nothing is implemented yet; section 8 is the order of work.
**Direction it answers:** David, 9 December 2026: "The language should always tend to make
vulnerabilities inexpressible", asked about [#991](https://github.com/DavidFernee/Capstan/issues/991).
**Author:** Claude (review session).

## 1. The problem

Capstan separates untrusted text (`Tainted`) from trusted text (`string`), and many sinks accept
`string`. The guarantee therefore rests on one claim: a program cannot turn `Tainted` into
`string` except through a validator, an escaper or `trust()`.

That claim is enforced by a whole-program analysis (`check_laundering`), and #991 shows it cannot
be both sound and usable:

- Nine ordinary data flows (a struct literal, a second name for one object, a list filled by a
  callee, an enum payload, an optional, and others) carry input bytes into a `string` on `main`
  and with #949. Each read `/etc/passwd` under `--release`.
- The sound version of the analysis (branch `lane/language/aggregate-flows-experiment`) refuses
  all nine, and refuses the compiler itself with 128 errors, because a program that transforms
  its input legitimately holds input bytes almost everywhere.
- Even a sound data-flow analysis leaves copying through branches
  (`if (b == 65) { out = out + "A"; }`). Forbidding that forbids lexers.

So "input bytes cannot become a `string`" is not a property this language can have. The property
it can have is the one that matters: **unvalidated input cannot reach anything that interprets
it.**

## 2. The rule

> **No operation that reaches outside the program, or that another component interprets, accepts
> a `string` computed at run time.** Each such parameter has its own type. A value of that type
> can be made in exactly two ways: from a compile-time literal, or by a constructor that the type's
> own module exports.

A laundered `string` then has nowhere to go. It can be compared, measured, hashed, used as a map
key, and that is all. The analysis that tried to stop it being made is deleted.

Half of Capstan already works this way, and those are the parts the review of 8 December could
not break: `Html` (#910), `LogText`, `CsvText`, SQL query text, the program name of `run()`,
`secret_env()` names, `host_directory()` rights, `host_tcp()` reach, `Directory` and the other host
handles. Path traversal broke because `read_file()` takes a `string`.

## 3. Mechanisms

Three, two of which exist.

### 3.1 Opaque sink types (exists)

An opaque struct, or a compiler-known type such as `Html`, whose constructors are the only way to
make one. This is the mechanism that protects `Thm` in the proof kernel (HOL-KERNEL.md, trust
argument 1; #985, #972).

### 3.2 Text types joined from literals (exists for three types; to be made general)

`Html`, `LogText` and `CsvText` join only with themselves and with literals, and interpolation
(`$"..."`) follows the same rule. The proposal makes this one mechanism: a **text type** is declared
with its encoders, joins only with itself, with literals, and with `int` and `bool` holes, and is
the only thing its sinks accept. New instances needed: `CSource` (from `escape_c`), `JsonText`
(from `escape_json` and `std/json`), `Arg` (one argument of `run()`).

### 3.3 `const` parameters (new)

The literal-only rule is hard-coded today for five builtins. A library author cannot write it. A
parameter declared `const string` accepts only a string literal, a `const` declaration, a join of
those, or the caller's own `const` parameter:

```java
export Rows query(Database db, const string sql, List<SqlValue> params) { ... }
```

This is what lets Bosun's Locker, Topsail and every future library define a sink as strict as
`sql_query()`, and it is checked per call site with no analysis. Prior art: Error Prone's
`@CompileTimeConstant`, on which Google's safe SQL and HTML APIs rest.

### 3.4 What is deleted

- `check_laundering` and both of its sinks (`char_str()` of a derived value, trusted text selected
  by a derived index). `char_str()` becomes an ordinary function.
- `trust()`. Its result is a `string`, which no sink accepts, so it no longer does anything.
  (#950 already makes it an error under `--release`.)
- The "trusted `string` only" rules on file contents, which the laundering routes defeat today.

`Tainted` stays: every input source still returns it, and every constructor takes it.

## 4. Inventory: every builtin that reaches outside, on `main` at `52f1f7e`

Tested by passing each one a `string` taken from `args()` at run time. Call-site counts are for
the whole repository (`*.cap`).

| Sink | Accepts a run-time `string` today | Proposed parameter type | Call sites |
|---|---|---|---|
| `sql_query` text | no (literal) | unchanged; expressible by libraries with `const string` | 10 |
| `sql_query` values | yes, as bound parameters | unchanged: a data channel, never parsed as SQL | |
| `run` program | no (literal) | unchanged | 116 |
| `run` arguments | yes, after `"--"` | `Arg`: a literal, an `int`, a `Path`, or `validate_ident` output. See S3, and section 10 for where data may stand | |
| `secret_env` name, `host_directory` rights, `host_tcp`/`host_udp` reach | no (literal) | unchanged | |
| `Html` joins, `write_html_file` data | no | unchanged | 29 |
| `write_log_file`, `write_csv_file` data | no | unchanged | 7 |
| **`read_file` path** | **yes** | removed; `fs_read(Directory, Path, max)` (#981) | 72 |
| **`write_file`, `write_html_file`, `write_log_file`, `write_csv_file` path** | **yes** | removed; `fs_write`/`fs_create` with a `Path`, one per text type | 102 |
| **`workspace_open` root, `workspace_read_file` relative** | **yes** | folded into `Directory` and `Path` | 10 |
| **`dir_read`, `dir_write`, `dir_create`, `dir_make`, `dir_remove`, `dir_sub`, `dir_list` relative path** | **yes** (confined beneath the directory by the kernel) | `Path`; the builtins become private to `std/fs`, as #981 already arranges for applications | 23 |
| **`host_directory` root** | **yes** (main or a test only) | a literal, or `RootPath` from a constructor that takes `Tainted`. See S4 | 6 |
| **`host_tcp`, `host_udp` address** | **yes** (main or a test only) | a literal, or `NetAddress` from an allow-list constructor. See S4 | 20 |
| **`write_file`, `dir_write` data** | **yes** | a text type or a literal; no format-agnostic write. See S2 | 72 |
| **`print`, `println`** | **yes** | a literal, `LogText`, or an interpolated literal whose holes are `int`, `bool` or `LogText`. See S1 | 1,206 (509 with a non-literal argument, 460 of those in `tests/`) |
| **`tcp_send`, `udp_send` bytes** | **yes** | `Bytes` at the transport, never text (25 December 2026); each protocol library exports its own sink types (an HTTP header value, a request target) | 27 |
| `display_send` bytes | yes | `Bytes`, never text (25 December 2026); private to Shroud's Wayland encoder, which is the sink | |
| `exit` code | an `int` | not a sink | |

Validators and escapers that return `string` today change with their sinks: `validate_path` gives
`Path`, `escape_c` gives `CSource`, `escape_json` gives `JsonText`. `validate_ident` keeps
returning `string`: an identifier is safe to hold, and each sink that accepts one says so.

## 5. The claim, and what proves it

**Claim.** For every sink parameter of type `T`, the value that arrives was produced by a literal
or by a constructor exported by the module that defines `T`.

It follows from two things the project already depends on: the type system is sound (a value of
type `T` has type `T`), and opacity holds (CAP-PRIVATE: only the defining file builds a `T`). It
needs no data-flow fact, so it is unaffected by aliasing, by callees, by generics and closures
(V0.5 section 8, invariant 1), and by concurrency (v0.7). It is a short theorem over the model
language in HOL, and it belongs in the staged proof plan next to the opacity argument.

What is then left to trust is each constructor's own correctness: that `validate_path` really
admits no `..`, that `escape_html` really escapes. Those are small, total functions with exact
specifications, which is the right thing to prove, and #910's tokenizer check is already the
pattern.

**Atlas wording.** CWE-22, 78, 79, 88, 89, 117 and 918: "no value reaches the sink that its
constructor did not build". CWE-20: "unvalidated input cannot reach any sink", which replaces
"input bytes cannot be rebuilt into a `string`".

**Performance.** The whole-program fixpoint leaves the checker: on the compiler's own source,
`capstanc check` falls from 0.198 s to 0.133 s with the analysis switched off (best of five,
2-core session), a third of checking time. Each value is validated once, where it is built, and
no sink re-checks it. The gain is real and modest; the reason to do this is the guarantee.

## 6. Limits

1. **A constructor can be wrong.** The guarantee is conditional on each one, by name. The
   audit lists them; the proof plan takes them one at a time.
2. **Library-defined sinks are a convention the compiler cannot force.** A library that sends
   bytes it assembled from a `string` over `tcp_send` has made its own sink. The transport builtins
   stay private to `lib/net/`, so this is a review rule for the standard library, not for
   applications.
3. **Influence remains.** Input can still decide *which* literal query runs or *which* allowed
   file is read. That is the program's logic, and authorisation (policies and grants), not this
   proposal, governs it.
4. **Data channels carry anything.** A bound SQL parameter or a file's bytes can be hostile text.
   It is safe there, and it is `Tainted` again when read back, which is what stops stored
   injection.
5. **Implicit flow is closed at the sinks, not traced.** A program can rebuild input into a
   `string` through control flow alone (`if (b == 47) { s += "/"; }`, or a loop that counts to a
   byte's value), with no assignment from the input. The language does not track this, and does
   not need to: because no sink accepts a computed `string` (section 2), text rebuilt in this way
   reaches a sink only as data, the same as any other input. The guarantee therefore rests on the
   inventory in section 4 being complete, which a test enforces: it fails if any builtin that
   reaches outside the process accepts a `string` parameter that is not a literal or `const`
   (decision S6). Confidentiality, meaning a `Secret` influencing control flow or timing, is a
   separate property, reviewed separately against the existing `Secret` type.

## 7. Decisions (S0 to S5 approved as recommended, 9 December 2026; S3a and S6 decided the same day)

| | Question | Recommendation |
|---|---|---|
| S0 | Adopt the rule in section 2 as normative, delete `check_laundering` and `trust()`, and restate CWE-20 as in section 5? | Yes |
| S1 | `println`: a literal, `LogText`, or an interpolation with `int`, `bool` and `LogText` holes? `println(int_to_str(n))` becomes `println($"{n}")`, mechanically; a computed `string` goes through `escape_log`. Raw bytes to standard output need a capability from `main`. | Yes. 509 call sites change, 460 of them in tests, nearly all by a script |
| S2 | File contents: no format-agnostic write. Every write names a text type (`Html`, `CsvText`, `LogText`, `JsonText`, `CSource`) or is a literal; binary data is `Bytes`, which carries its D1 label. This keeps the decision of 8 December that untrusted bytes are not written, and makes it enforceable. | Yes. The cost is the compiler's code generator, whose output becomes `CSource` |
| S3 | `run()` arguments: `Arg` only (a literal, an `int`, a `Path`, a validated identifier), no computed `string` even after `"--"`? | Yes, before `run()` stops being a demonstration sink |
| S4 | Addresses and directory roots chosen at run time: allow only (a) literals and (b) a value picked from a literal allow-list, with operator-supplied values through a separately named issuer that the audit counts? | Yes. An address taken from a request is server-side request forgery whatever its reach class |
| S5 | Add `const` parameters to the language (section 3.3) in v0.6? | Yes; libraries cannot define a strict sink without it |
| S6 | Implicit flow (input rebuilt into a `string` through branches or loops): trace it with an information-flow type system, refuse branching on input, or close it at the sinks? (Decided 9 December 2026 by David, separately from S0 to S5.) | Close it at the sinks (section 6, limit 5): finish the sink types, paths first, then audit that no builtin sink takes a computed `string` and add a test that fails if one is added. Review the existing `Secret` type for confidentiality separately |
| S3a | Narrowing of S3 after independent review rv10 (9 December 2026): a validated identifier in an option's value lets input name a program that tar (`--to-command=`, `--checkpoint-action=exec=`), sort (`--compress-program=`), rsync (`--rsh=`), man (`--pager=`) and others then run, and no list of launchers can be complete. Until a program declares its interface, does `run()` accept data only as a computed non-negative `int` in a `--name=` value position, with no validated identifier and no `Path`? (Decided 9 December 2026 by David.) | Yes: programs declare their interfaces first. Validated identifiers and paths return to `run()` only through a declared program interface |

## 8. Order of work, if approved

Each step is a small stacked pull request and leaves the tree compiling.

1. `const` parameters: checker, both backends, stage 0, SPEC. The five hard-coded literal rules
   are restated with it.
2. Text types as one mechanism; `CSource`, `JsonText`, `Arg`.
3. Paths: land #981; migrate the 184 call sites of `read_file`, `write_*_file` and
   `workspace_*`; remove those builtins.
4. `println` (S1), by script.
5. File contents (S2), with the code generator.
6. Addresses and roots (S4); `args()` returns `List<Tainted>` (D3, #989), which this makes
   straightforward because each consumer now names the constructor it needs.
7. Delete `check_laundering` and `trust()`; regenerate the atlas; the nine reproducers of #991
   stay as tests that the laundered string is refused at every sink.
8. The HOL statement of section 5.

Steps 1 to 3 do not depend on the others and close path traversal by themselves.

## 9. Prior art

- Christoph Kern, "Securing the Tangled Web", *Communications of the ACM* 57(9), 2014:
  injection prevented by types whose values are safe by construction.
- Pei Wang, Julian Bangert and Christoph Kern, "If It's Not Secure, It Should Not Compile:
  Preventing DOM-Based XSS in Large-Scale Web Development with API Hardening", ICSE 2021.
- W3C Trusted Types: injection sinks that accept only typed values instead of strings.

Those retrofit the idea onto languages where a string sink always remains reachable. Capstan can
have no such sink at all, which is what makes the property a theorem here.

## 10. Amendments after independent review rv7 (9 December 2026)

Decided in the review session; both narrow what sections 3 and 7 allow, and neither is a limit
of the guarantee, because each form that is not covered is refused.

### 10.1 `run()` arguments (S3): data only as the value of an option

S3 as first built let an `Arg` made from data (a validated identifier, a number) stand as an
argument by itself, and relied on a list of programs known to run a bare word as a command. The
review listed fifty programs outside the list (`ssh-agent`, `ccache`, `git`, `ninja`, `cargo`,
the setarch links `i386` and `x86_64`, loaders such as `ld-linux-armhf.so.3`), and
`run("kill", "--", n)`, which with `n = -1` signals every process the user owns. A deny-list of
program names cannot be complete, so the rule no longer depends on one:

> In a call of `run()`, an argument is either fixed text, or a join that begins, in fixed text
> written in the call, with a long option and its `=` (`--name=`, the name made of letters,
> digits, `-` and `_`). Data (a number computed at run time, `validate_ident()` output, any
> `Arg` value whose text the call does not show) stands only after that `=`. It is never an
> argument by itself, before `"--"` or after it, and an option that holds data does not follow
> `"--"`.

Every word a program can read as a subcommand, a file name, a command or a process number is
therefore text the programmer wrote. The reasoning about where `"--"` ends the options is gone
with the forms that needed it. The list of launchers stays as defence in depth for the program
position: for a listed program every argument is a literal.

**Decision S3a (David, recorded in PR #1038): programs declare their interfaces first.**
Review rv10 showed that a validated identifier in an option's value can still name a program
that the program runs: `tar --to-command=`, `--checkpoint-action=exec=` and
`--use-compress-program=`, `sort --compress-program=`, `rsync --rsh=`, `man --pager=`,
`wget --use-askpass=`, `nmap --script=`, `gcc --specs=`. Which options run what is a fact
about each program, which no list can hold. So until a program's interface is declared, the
data in an option's value is a number and nothing else (`"--lines=" + int_to_str(n)`, checked
at run time not to be negative), and a word made from data, a validated identifier included,
is refused in every position.

**Not in this version: positional data arguments and words made from data.** `run("id", who)`,
`run("id", "--user=" + who)` and `run("kill", "--",
pid)` are refused. They return when a program's interface can be declared (each position of its
command line given a kind: an operand of a stated type, an option, a subcommand), so that the
checker holds a call to a statement about that program instead of guessing from its name. Until
then a program that needs a data operand is called through an option that carries it.

### 10.2 `Bytes` (S2): bytes never become trusted text

Section 3.4 deletes `check_laundering` once no sink takes a `string` (step 7). Until then
`write_file()` and other sinks still take one, and `Bytes` gave a route round the analysis:
`bytes_of_text(t)`, then `char_str(b.at(i))`, rebuilt untrusted text as a `string` (the review
wrote `/tmp/rv7-pwned` through a path so made). The rule is carried by a type, not by the
analysis:

- what is read out of `Bytes` or a `ByteBuffer` (`at()`, `len()`, and arithmetic on them) has
  type `ByteInt`: the same integer as `int`, into which an `int` converts and which never
  converts to `int`, whatever holds it (a local, a field, a collection, an optional, an enum
  value, a closure, a type argument, a parameter, a result);
- text made from a `ByteInt` is `Tainted` (`char_str()`, `taint_char()`) or `LogText` (its
  digits), never `string`, and a `ByteInt` does not choose trusted text by position;
- the one way from bytes to text is the decoder `text_of_bytes(Bytes) -> Tainted?` (well-formed
  UTF-8 with no NUL), after which the ordinary validators and escapers apply.

This is the claim of section 5 applied to bytes: it needs no data-flow fact. `check_laundering`
is unchanged and still covers `Tainted.at()`; its known gaps (#991) are the subject of steps 3
to 7 and are not reached from `Bytes` by any route that does not first pass through `Tainted`.
