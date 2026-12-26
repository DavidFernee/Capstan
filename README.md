# Capstan

**A security-oriented, self-hosting programming language with C/Java-style syntax.** Capstan uses static checks, runtime guards and explicit trust boundaries to prevent or contain classes of defects; the scope and residual gaps are documented in [CWE coverage](docs/CWE-COVERAGE.md) and the [threat model](docs/assurance/THREAT-MODEL.md). These guarantees apply to the Capstan program model, not automatically to the C runtime, compiler toolchain or host platform.

![The Capstan Ecosystem — Capstan, Shroud and Anchor](assets/branding/capstan-ecosystem-brand-board.png)

![The Capstan Ecosystem](assets/branding/Capstan-Ecosystem-Blueprint-Poster.png)

```java
policy ReadRecord(User u, Record r) {
    if (u.role == ROLE_CLINICIAN && u.id == r.treating_clinician) { return true; }
    return u.role == ROLE_PATIENT && u.id == r.patient_id;
}

protected(ReadRecord) string read_notes(Grant<ReadRecord> g, Record r) {
    return r.notes;
}

void show(User u, Record r) {
    if (let g = authorize ReadRecord(u, r)) {
        println(read_notes(g, r));       // compiles: we hold a grant for r
    }
    println(read_notes(r));              // error[CWE-862]: read_notes() is protected
}
```

Capstan's compiler has targeted checks for source patterns associated with
weaknesses such as SQL/command injection, nullable-value misuse, hard-coded
credentials, weak cryptography and missing authorisation. These checks reject
specific constructs; they do not prove that every application is free of every
instance of those weaknesses. The CWE label and scope of each check are recorded
in [CWE coverage](docs/CWE-COVERAGE.md). Checked operations whose validity
depends on run-time values (for example, an input-derived index or arithmetic
overflow) stop safely when their specified guard fails.

The name: a capstan is the drum a ship's crew turns to haul up an anchor far
heavier than they could lift by hand. Like the compiler, it gets its leverage
by turning on itself.

## A self-hosting compiler

The Capstan compiler is written in Capstan, and it compiles itself. It's a nod
to Rear Admiral Grace Hopper, whose A-0 started the idea that programs could
write programs.

```
bootstrap/capstan0.py   stage 0: a small, unchecked Python translator, used once
        │ translates compiler/*.cap
        ▼
build/stage1.py         stage 1: the real compiler, running under Python
        │ compiles compiler/*.cap
        ▼
build/stage2.c → capstanc2   stage 2: native compiler
        │ compiles compiler/*.cap again
        ▼
build/stage3.c          must be byte-for-byte identical to stage2.c (the fixpoint)
```

The compiler also passes its own checks: it reads source files as `Tainted`, and
text from a source file reaches the generated C only through `validate_ident()`,
`validate_int()` and `escape_c()`.

## Architecture status

The default build is the C-backed path: Capstan source is checked and lowered to generated C, then GCC or Clang produces the native executable. The self-hosting compiler and the C runtime and garbage collector are part of the default build's trusted computing base.

A native backend in the production compiler, [`compiler/native.cap`](docs/NATIVE-BACKEND.md), writes x86-64 Linux executables with no C compiler, assembler, linker or C library (`capstan native --x64`). It compiles the whole language: every conformance program and example behaves identically to its C build (milestone N6), and the compiler compiles itself natively and rebuilds itself to an identical executable (`make native`, N4), so Capstan is self-hosting without a C compiler. Its programs have a precise garbage collector written in Capstan (N5). It targets x86-64 Linux only, is slower than the C build, and does not yet lower through CCAM, the typed core language.

**The native backend becomes the default only once the compiler is proved correct.** That is the project's direction ([RFC Amendment 2](docs/architecture/NATIVE-COMPILER-ARCHITECTURE-RFC.md#22-amendment-2-the-proof-route-one-semantics-three-verification-roles), 30 November 2026): the compiler is to be proved correct to the standard of CompCert and CakeML, in a proof checker written in Capstan, from frozen versions of CCAM down to machine code. Where things stand is in [docs/STATUS.md](docs/STATUS.md).

## Formal verification

Capstan has its own proof checker, written in Capstan: an LCF-style kernel for higher-order logic ([`lib/hol/kernel.cap`](lib/hol/kernel.cap), about 1,300 lines) with HOL Light's ten primitive rules, conservative definitions and the three standard axioms. Theorems are opaque values that only the kernel can build, so a bug anywhere else can make a proof fail but cannot make a false theorem. Every theorem can also be re-derived by an independent checker that shares no code with the kernel. On it, with no further axioms, are built numbers, integers, 64-bit machine words, pairs, lists, trees, a proof-producing decision procedure for linear arithmetic, a formal semantics for a first subset of Capstan, a model of the x86-64 instructions the native backend emits, and these compiler correctness theorems, each proved with no hypotheses:

| Model compiler | Theorem |
|---|---|
| Expressions to a stack machine, with and without variables | running the compiled code pushes the expression's value and continues |
| Assignment programs | running the compiled program leaves exactly the store the program specifies |
| Expressions to a register machine | the value lands in the target register; every register below it is preserved |
| 64-bit immediates | the eight little-endian bytes of a word decode back to it |
| Checked `+`, `-`, `*` and comparisons on x86-64 | the instructions the native backend emits give the true result exactly when it is in range, and otherwise reach the overflow stop |
| Capstan expressions to x86-64 (theorem 4) | for every expression, the code ends with its value in `rax` and the frame intact, or at the overflow stop |
| Capstan statements to x86-64 (theorem 5) | for every well-formed statement (assignment, sequencing, `if`, `while`, `return`), the code does what the formal semantics says |
| Capstan int-only functions to x86-64 (theorem 6) | model prologue, body and epilogue correctness, subject to the stated frame and stack conditions |

Alongside them, a translation-validation test (theorem 7 of [E2E-SLICE.md](docs/architecture/E2E-SLICE.md)) checks, for six test programs, that the bytes `compiler/native.cap` emits equal the encoding of the model compiler's proved code, apart from values the model leaves open. It is test evidence for those programs, not a proof about `native.cap`.

These theorems are about a **model** compiler that emits the same instructions as `compiler/native.cap`, for a subset of the language (64-bit integers and the statements above). They do not yet cover the production compiler's own code, function calls, other types, memory or the collector, and the kernel itself is trusted. The route from here is set by RFC Amendment 2:

- the verified compiler is defined and proved in the logic, and the production emitter is generated from those definitions with a proof that the code computes them (the CakeML approach), instead of proving the hand-written emitter after the fact;
- theorems are stated from frozen versions of CCAM, so new language features do not reopen them;
- three methods with distinct roles: the HOL proofs are the proof of record, Lean restates the key theorem statements independently as a check on the specification, and the executable CCAM models are the test oracle;
- the kernel is itself to be proved sound (as the Candle project did for HOL Light), and the compiler bootstrapped inside the logic (as CakeML is).
- every release theorem must be re-derived by the independent checker within a declared CI budget before the formal proof is widened, and CWE claims, optimisations and the trusted base are traced to the theorem manifest ([RFC §22.7](docs/architecture/NATIVE-COMPILER-ARCHITECTURE-RFC.md#227-assurance-traceability-and-engineering-acceptance)).

See [HOL-KERNEL.md](docs/architecture/HOL-KERNEL.md) for the trust argument and the libraries, and [FORMAL-VERIFICATION.md](docs/architecture/FORMAL-VERIFICATION.md) for the strategy.

## Quick start

Requirements: a C compiler (GCC or Clang) and Python 3 (only for the one-time bootstrap).

```sh
make                                          # bootstrap; verifies the fixpoint
bin/capstan run  examples/patient_records.cap
bin/capstan test examples/patient_records.cap
bin/capstan check --release examples/patient_records.cap
bin/capstan fmt   examples/patient_records.cap   # format in place (--check to verify only)
bin/capstan lsp                               # language server for editors (stdin/stdout)
tests/run.sh                                  # the full suite
```

The build and test commands above validate the default C-generated path, and the
test suite also runs the native backend's differential tests and the HOL proofs. They
do not establish an end-to-end formal proof of the compiler.

## Editors

`bin/capstan lsp` is a language server: any editor with an LSP client can start it to
underline what the compiler reports as you type, with each CWE code linked to its
description. For example, in Neovim:

```lua
vim.lsp.start({ name = "capstan", cmd = { "/path/to/capstan/bin/capstan", "lsp" },
                root_dir = vim.fs.root(0, ".git") })
```

See [the specification](docs/SPEC.md#language-server) for what it supports.

## What the compiler refuses

| You write | Capstan says |
|---|---|
| `sql_query("SELECT … '" + name + "'")` | `error[CWE-89]` query text must be a literal; pass values as parameters |
| `run("convert " + file)` / `system(…)` | `error[CWE-78]` no shell; program name must be a literal |
| `string s = read_line_value;` | `error[CWE-20]` untrusted input used as a trusted string |
| `println(user_input)` | `error[CWE-117]` wrap it in `escape_log()` |
| `account.owner` where `account` may be none | `error[CWE-476]` unwrap it with `if (let …)` |
| `int total;` | `error[CWE-457]` must be initialised |
| `new Config{port: 80}` missing a field | `error[CWE-908]` field not initialised |
| `string db_password = "hunter2";` | `error[CWE-798]` use `secret_env("NAME", 65536)` |
| `md5(…)`, `sha1(…)` | `error[CWE-327]` use `hash()` / `hash_password()` |
| `flags & 1 == 0` | `error[CWE-783]` bitwise operators need parentheses when mixed with others |
| `1 << 64`, `admin & owner` on bools | `error[CWE-1335]`, `error[CWE-480]` |
| `printf(…)`, `strcpy(…)`, `free(…)` | `error[CWE-134/120/415]` these don't exist |
| `println(api_key)`, `token == given` | `error[CWE-532]`, `error[CWE-208]` use `secret_eq()` |
| calling a protected function without a grant | `error[CWE-862]` |
| storing or returning a grant | `error[CWE-613]` |
| `policy P(...) { return true; }` | `error[CWE-862]` permits everything; mark it `public` |
| a policy deciding on `Tainted` data | `error[CWE-807]` |
| a policy that ignores the object | `warning[CWE-639]` (error with `--strict`) |
| a policy with no denial test | `warning[CAP-TEST]` (error with `--release`) |

At run time, the corresponding checked Capstan operations stop with
exit code 101 on out-of-bounds reads/writes (CWE-125/787), integer overflow
(CWE-190/191), division by zero (CWE-369), invalid shift counts (CWE-1335),
runaway recursion (CWE-674), and grant replay against a different object
(CWE-639). These language-level checks do not imply that the C runtime or
external toolchain is memory-safe.

See [docs/CWE-COVERAGE.md](docs/CWE-COVERAGE.md) for the full mapping,
including what Capstan does **not** prevent.

**The v1.0 goal excludes Medium findings as well as High and Critical ones** (decided
23 December 2026). Capstan 1.0 is not released while any in-scope finding with a CVSS v4.0 Base
score of 4.0 or higher is unresolved, and there are no waivers. In scope are vulnerabilities in
Capstan's own compiler, runtime, standard library, toolchain and release artefacts, and any
failure of a language guarantee in a program the compiler accepts. See the
[release scorecard](docs/assurance/V1-RELEASE-SCORECARD.md#severity-gate).

## Documentation

- [docs/STATUS.md](docs/STATUS.md): where the project stands now
- [docs/SPEC.md](docs/SPEC.md): the language reference for v0.1
- [docs/CWE-COVERAGE.md](docs/CWE-COVERAGE.md): which weaknesses are prevented, and how
- [docs/CWE-CATALOGUE.md](docs/CWE-CATALOGUE.md): every CWE 5.0 weakness, tested or assessed, and what could be done about it
- [docs/DESIGN-MAP.md](docs/DESIGN-MAP.md): design principles and roadmap, from language features to the IDE
- [docs/C-FREE-BOOTSTRAP.md](docs/C-FREE-BOOTSTRAP.md): the C-free native self-hosting, bootstrap and Capstan 1.0 acceptance contract
- [docs/NATIVE-BACKEND.md](docs/NATIVE-BACKEND.md): the native x86-64 backend, its milestones (N1 to N7) and how it is tested
- [docs/architecture/NATIVE-COMPILER-ARCHITECTURE-RFC.md](docs/architecture/NATIVE-COMPILER-ARCHITECTURE-RFC.md): the compiler architecture, with Amendment 2, the proof route
- [docs/architecture/FORMAL-VERIFICATION.md](docs/architecture/FORMAL-VERIFICATION.md): the proof strategy and the roles of HOL, Lean and the executable models
- [docs/architecture/HOL-KERNEL.md](docs/architecture/HOL-KERNEL.md): the HOL proof kernel written in Capstan, the libraries and compiler proofs built on it, and their trust argument
- [docs/assurance/NATIVE-BACKEND-ASSURANCE.md](docs/assurance/NATIVE-BACKEND-ASSURANCE.md): the native backend's assurance case, trusted computing base and review order
- [docs/architecture/CCAM.md](docs/architecture/CCAM.md): CCAM, the typed core abstract machine, and its [managed profile](docs/architecture/CCAM-V02-MANAGED.md)
- [docs/K0-KERNEL-CVES.md](docs/K0-KERNEL-CVES.md): the Linux kernel's 2025 CVEs measured against Capstan (roadmap K0)
- [docs/CHALLENGE.md](docs/CHALLENGE.md): draft rules for the Capstan Challenge, a planned yearly prize for writing a vulnerability Capstan says is impossible, subject to funding for a foundation to administer the language
- [docs/SHROUD.md](docs/SHROUD.md): Shroud, the cross-platform GUI library written in Capstan
- [docs/SHROUD-LINUX-HOST.md](docs/SHROUD-LINUX-HOST.md): Shroud's first native window, on Linux under Wayland
- [docs/seachest/](docs/seachest/README.md): Seachest, the cryptographic module: its status for reviewers, programmer's guide, draft FIPS 140-3 Security Policy, ACVP, entropy and timing evidence
- [docs/CWE-TOP25-ASSURANCE-PLAN.md](docs/CWE-TOP25-ASSURANCE-PLAN.md): the plan for all 25 of the 2025 CWE Top 25, with each claim's scope and the layer that removes it
- [docs/architecture/PROTECTED-BY-DEFAULT.md](docs/architecture/PROTECTED-BY-DEFAULT.md): protected by default at the boundary (CWE-862, CWE-306): entry points, `public struct` and input labels
- [docs/schooner/ARCHITECTURE.md](docs/schooner/ARCHITECTURE.md): Schooner, the operating system, and its RFC suite; [Helm H0-C](docs/architecture/HELM-H0C-BOOT.md), its kernel's first boot
- [docs/TESTING.md](docs/TESTING.md): how the language is tested
- [docs/assurance/](docs/assurance/README.md): memory-safety statement, threat model, and ISM and SSDF mapping

## Memory

Capstan has automatic memory management: a non-moving mark-sweep collector built
into the current C runtime (`runtime/capstan_gc.h`), which scans the stack
conservatively and is generational by default (sticky mark bits and a write
barrier the compiler emits; `CAPSTAN_GC_GEN=0` turns it off; see
[GENERATIONAL-GC.md](docs/architecture/GENERATIONAL-GC.md)). Capstan source has no general-purpose explicit
`free` operation, removing that class of source-level deallocation mistakes.
This does not establish the absence of memory-safety defects in the C runtime,
generated C, compiler toolchain or foreign interfaces. Conservative retention,
stale pointer-bearing slots and implementation/ABI assumptions remain relevant;
see the [runtime memory and lifetime model](docs/assurance/RUNTIME-MEMORY-MODEL.md)
and [memory-safety assessment](docs/assurance/MEMORY-SAFETY.md).

Programs built by the native backend use a different collector: precise (it scans only
recorded references, never guesses), non-moving mark-sweep, generational by default too,
written in Capstan (`lib/native/rt.cap`). Both collectors have a verification mode
(`CAPSTAN_GC_VERIFY`) that quarantines freed blocks, so a missed root or a write after
free is caught as CWE-416.

Every program the compiler builds refuses to run without address-space layout
randomisation and non-executable data (ASLR and DEP, decided 15 December 2026): on Linux
it is a static position-independent executable linked against musl, with no dynamic
loader, and it checks the process's protections before anything else runs; on macOS it is
signed with the hardened runtime. See [SECURITY.md](SECURITY.md) and the specification's
§15.1. The native backend's executables are still at fixed addresses, a recorded deviation
(Annex E.1.2) that keeps the native backend from becoming the default until it is closed.

## Testing

The standard local validation entry point is `tests/run.sh`. It exercises the
current C-backed compiler/runtime path and includes:

- runtime unit tests, cryptographic test vectors, validators and escaping;
- compiler rejection and diagnostic conformance suites;
- runtime safe-stop tests, collector stress and pathological-input limits;
- differential/adversarial fuzzing and self-hosting bootstrap/fixpoint checks;
- formatter and language-server protocol, limit and fuzz tests;
- GCC/Clang optimisation-level checks and ASan/UBSan runs where supported;
- compiler coverage floors and mutation testing in the full validation path, against a
  list of known surviving mutants that may only shrink;
- a full-output snapshot of every rejection and diagnostics test.

Test inventories and counts evolve; the test runner's output and the workflow
results for the exact commit are authoritative. A test file or verifier that is
not invoked by `tests/run.sh` is not part of the standard suite. CI currently
validates Linux/GCC, Linux/Clang and macOS/Clang, plus a separate supply-chain
job. These workflow definitions do not imply that a particular local checkout
has been tested, and no result should be carried across commits.

See [docs/TESTING.md](docs/TESTING.md) for the validation model and test
categories.
## Status

Capstan (0.4.0, unreleased) is a working, self-hosting language with garbage
collection, enums, modules, struct methods, a formatter, a language server and range
analysis, and since v0.5 generics, interfaces, module visibility, closures and `Result`
with `?`. Since then: ignoring a result (an enum, or a type holding one) is an error (CWE-252), and
`data enum` marks enums whose values are data rather than outcomes; `args()` and file
contents are untrusted, and every file operation takes a directory handle and a checked
path, never a string; and `main`'s exit status outside 0..255 is a failed check (CWE-681).
It is **not yet production-ready**: `sql_query()` and `run()` are
demonstration sinks that print rather than execute, and there is no concurrency yet
(the actor design is decided but not implemented). The C backend is the default; the native backend compiles the whole
language and the compiler itself without a C compiler, and becomes the default once the
compiler is proved correct. The proofs cover model compilers for a first subset of the
language and must not be read as an end-to-end proof of the production compiler. The
compiler's next intermediate form, CCAM v0.2-M (the managed profile), has its validator and
reference evaluator on `main`; lowering the whole language to it is under way. See
[docs/STATUS.md](docs/STATUS.md), the [design map](docs/DESIGN-MAP.md) and the
[assurance boundary](docs/assurance/README.md).

## Seachest: the cryptographic module

Capstan's cryptographic builtins go through Seachest, including `hash()`, `hash_password()`
alongside the services exposed by `lib/seachest/api.cap`. Seachest is written in Capstan and
designed for FIPS 140-3 validation at overall Security Level 1. **It is not validated: it
holds no CAVP, ESV or CMVP certificate, and no laboratory has assessed it.**

- **Built:**
  - the module: SHA-2, SHA-3, HMAC, HKDF, PBKDF2, AES-256-GCM, HMAC_DRBG, ECDSA and ECDH
    on P-256/P-384, ML-KEM-1024 and ML-DSA-87, with hybrid post-quantum defaults;
  - self-tests, a process-wide error state, an approved-service indicator, an integrity
    test, and a module boundary the compiler enforces;
  - its own CPU-jitter entropy source, with the operating system's randomness mixed in but
    never credited.
- **Tested:**
  - the native build answers all 3,698 in-scope tests of NIST's published ACVP sample
    vectors;
  - statistical timing tests saw no secret-dependent timing, down to limits that range from
    nanoseconds for fast operations to milliseconds for the elliptic-curve ones;
  - three independent audits; the third found no critical or high findings.
- **Not done yet:**
  - an SP 800-90B assessment of Seachest's own CPU-jitter entropy source, repaired on
    3 December and walking 64 MiB since 4 December, on each platform to be validated;
  - CAVP and ESV certificates, and laboratory assessment;
  - a compile-time constant-time checker.

[docs/seachest/README.md](docs/seachest/README.md) states exactly what has and has not been
done.

## Helm and Schooner: the operating system

Helm, Schooner's kernel, has reached its first gate, H0-C: `capstanc native --kernel` writes a
freestanding x86-64 kernel image with no C compiler, assembler, linker or boot loader. QEMU loads
it directly, and it runs Capstan code in 64-bit kernel mode with read-only code pages and
no-execute data, reports over the serial port and halts. `tests/helm/boot.sh` checks the clean
boot, run-time check failures, unbounded recursion, CPU exceptions and page permissions. Locally
it is deferred where QEMU is not installed; in CI the `Helm boot` workflow installs QEMU and runs it
on every pull request and push to main, where a deferral fails the job
([#919](https://github.com/DavidFernee/Capstan/pull/919)). There is no user mode, isolation,
interrupts or devices yet, and the kernel entry remains a trusted boundary pending independent
review. See [the H0-C boot record](docs/architecture/HELM-H0C-BOOT.md).

Schooner's [RFC suite](docs/schooner/ARCHITECTURE.md#11-related-documents) (merged in
[#909](https://github.com/DavidFernee/Capstan/pull/909)) specifies capabilities, resource
accounting, classified storage, networking, the trusted path, boot and supply chain, audit, and
AI agents as constrained native programs (Mate), led by an attack-class closure RFC that maps
every class of successful attack on operating systems to the mechanism meant to close it. These
are design commitments, not implemented or proved operating-system guarantees.

## Aldis: secure communications

Aldis is a planned messenger written in Capstan, for messaging, calls and file transfer on desktop
and mobile, combining Shroud for the interface and Seachest for its cryptography. Its
[protocol specification, theorem register and first machine-checked HOL4 proofs](research/aldis/README.md)
are on `main`, with the first piece of its core library, the hybrid handshake
([`lib/aldis/`](lib/aldis/README.md)). Under the 8 December rule that withdraws HKDF and stand-alone
HMAC ([CRYPTOGRAPHIC-ADMISSIBILITY §1.2](docs/architecture/CRYPTOGRAPHIC-ADMISSIBILITY.md)), the
handshake, the key schedule and the proofs that model them are to move to the one-step SHA-384 KDF
and AES-based MACs, so the current proofs are not final. Nothing of Aldis is a working or secure
messenger yet, and no security claim is made until its protocol proofs are linked to an
implementation and independently replayed.

![Aldis secure messenger: GUI design concept](assets/branding/Aldis-Tableau.png)

## Performance

Capstan compiles to C, which GCC or Clang optimises to native code. Against
equivalent hand-written C (`bench/run.sh`, all safety checks on):

| Benchmark | What it stresses | Capstan vs C |
|---|---|---|
| alloc | building and discarding trees | about **0.75×** (faster than malloc/free) |
| arrays | sieve over a 5-million-element `List<bool>` | about 1.4× |
| calls | 33 million recursive calls | about 1.7× |
| strings | string building and map updates | about 1.9× |

The compiler's range analysis leaves out overflow and bounds checks it can prove
will never fail, and keeps all the others (`--keep-checks` keeps them all).
`bench/fib.cap` shows how far that can go: once `n - 1` and `n - 2` are proved safe,
the C compiler restructures naive Fibonacci entirely and it runs about 20× faster than
the hand-written C, which says more about optimisers than about call overhead.

## Keel: the 3D engine

Keel is Capstan's 3D engine, for ships, water, cities and people. It is at an early stage and is not on the main branch yet.

> [!IMPORTANT]
> **Keel has an Acceptable Use Policy, and by downloading or using Keel you agree to it.** Although Keel is at present published under
> the Apache License 2.0 like the rest of Capstan, it must never be used to make child abuse material, bestiality,
> likenesses of real people without their consent, or anything else that is unlawful, and the safeguards built into it must
> not be removed. Please read the [Keel Acceptable Use Policy](KEEL-ACCEPTABLE-USE.md) first. If you do not agree to it, do not
> download or use Keel.

## Licence

Apache License 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE). Use of Keel, the 3D engine, is also subject to the
[Keel Acceptable Use Policy](KEEL-ACCEPTABLE-USE.md).


## Halyard: Capstan's media architecture

Halyard is Capstan's media architecture, comprising two independent first-class engines and their shared foundation:

- **Shanty** — audio ingest, decode/encode, playback/capture, mixing, synthesis, spatialisation and processing.
- **Deadeye** — image/video ingest, demux/decode, encode, frame scheduling, presentation, composition and streaming.
- **Capstan Media Core** — bounded streams, buffers, clocks, timestamps, resource accounting, format registry, graph contracts and codec-worker boundaries.

The Halyard architecture is introduced in [docs/media/HALYARD.md](docs/media/HALYARD.md), with detailed component design in [docs/media/ARCHITECTURE.md](docs/media/ARCHITECTURE.md), the [design charter](docs/media/DESIGN-CHARTER.md), [format catalogue](docs/media/FORMAT-CATALOGUE.md) and [research agenda](docs/media/RESEARCH-AGENDA.md). These documents describe the target and staged work; they do not imply that codecs, playback or hardware backends are implemented. The first implementation gates are a bounded WAV/PCM offline audio slice and a separately selected bounded image/frame slice. Shroud core remains media-independent; an optional, separately versioned Halyard–Shroud adapter may consume media presentation APIs alongside Shroud rendering/input APIs. Neither Shanty nor Deadeye depends on Shroud. See the design map for dependency and assurance boundaries.


**Media security is release-gated.** The vulnerability accounting policy, root-cause threat catalogue, reproducer workflow and release-blocking criteria are defined in [docs/media/SECURITY-ASSURANCE.md](docs/media/SECURITY-ASSURANCE.md). Every supported media configuration must have evidence-backed dispositions for known applicable findings; a clean scanner is not proof of safety. See tracking issue [#292](https://github.com/DavidFernee/Capstan/issues/292).
