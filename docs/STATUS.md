# Capstan: where things stand

**As of:** 1 December 2026, `main` at `62e0fc6` (after #734). This is the single current
statement of the programme's position (RFC Amendment 2, D9). Update it when a milestone
lands. Dated reviews, gate records and assessments elsewhere are records of their dates,
not current status. For what any claim covers and what it does not, the linked documents
govern.

## In one paragraph

Capstan is a working, self-hosting language (0.4.0, unreleased) whose default build
generates C for GCC or Clang. A second backend in the production compiler writes x86-64
Linux executables with no C toolchain and compiles the whole language, the compiler
included, but it is not the default. The compiler is to be formally proved correct, in a
HOL proof kernel written in Capstan, before the native backend becomes the default. The
proofs so far cover model compilers for a first subset of the language (expressions, statements and int-only functions), not yet the production compiler's code; for six test programs, `native.cap`'s bytes are checked against the proved model's code (translation validation by test, not a proof about `native.cap`).

## Components

| Area | Position | Details |
|---|---|---|
| Language and checker | Self-hosting; security checks for the CWE classes listed; no generics or concurrency yet | [SPEC.md](SPEC.md), [CWE-COVERAGE.md](CWE-COVERAGE.md) |
| Default build | Capstan → generated C → GCC/Clang; C runtime with a conservative collector | [DESIGN-MAP.md §3.1](DESIGN-MAP.md#31-current-integrated-execution-path) |
| Native backend (`compiler/native.cap`) | Milestones N1–N6 done: all 86 conformance programs and examples behave identically to the C build; the compiler rebuilds itself natively to an identical executable; precise collector in Capstan. Not the default; Linux x86-64 only (N7 open); lowers from the checked tree, not yet through CCAM | [NATIVE-BACKEND.md](NATIVE-BACKEND.md), [NATIVE-BACKEND-ASSURANCE.md](assurance/NATIVE-BACKEND-ASSURANCE.md) |
| CCAM (core IR and abstract machine) | v0.1 normative; evaluator, validator and checked scalar lowering integrated, not yet a conforming v0.1 machine; native-vs-CCAM differential test for the scalar subset. v0.2-M (managed profile) proposed in RFC Amendment 1, not implemented | [CCAM.md](architecture/CCAM.md), [CCAM-V02-MANAGED.md](architecture/CCAM-V02-MANAGED.md) |
| Proof of record: HOL in Capstan | Kernel (`lib/hol/kernel.cap`), independent replay checker, libraries (numbers, integers, 64-bit words, lists, trees, linear arithmetic), a semantics of a first subset (`cap_sem`), an x86-64 machine model, and the model compiler proved correct for every expression (theorem 4) and every well-formed statement (theorem 5). Theorem 6 (int-only functions) proved in `fn_correct.cap`. Theorems 1 to 6 replayed by the independent checker, library by library (#727). Theorem 7 (step 7) is translation validation by test, not a proof: for the six programs in `tests/native/e2e/`, `native.cap`'s bytes equal the encoding of the model's proved code, except for values the model leaves open (`tests/native/e2e_tv.py`, run by `tests/run.sh`) | [HOL-KERNEL.md](architecture/HOL-KERNEL.md), [E2E-SLICE.md](architecture/E2E-SLICE.md) |
| Shroud (GUI) | First native window on Linux (Wayland) through ten host-I/O compiler builtins in the checker, the C backend and the C runtime (#725), with no C shim; the native-backend side of those builtins is in review (#728) | [SHROUD.md](SHROUD.md), [SHROUD-LINUX-HOST.md](SHROUD-LINUX-HOST.md) |
| Lean | Models of CCAM fragments and runtime properties. Role from now on: restate the key theorem statements independently | [formal/README.md](../formal/README.md) |
| Executable models | CCAM evaluator and aggregate/heap prototypes. Role: test oracle | `tools/ccam_eval.cap`, `verification/` |

## Governing decisions

- [Native compiler architecture RFC](architecture/NATIVE-COMPILER-ARCHITECTURE-RFC.md):
  baseline 1.0 (27 November); Amendment 1 (managed CCAM, label checking in CCAM,
  per-program evidence) **proposed**; Amendment 2 (the proof route and verification
  roles) **approved in direction**, 30 November; §22.7 (CWE traceability to the D4 theorem
  manifest, verified optimisation, trust accounting, replay budgets with D5 a hard gate for
  widening the formal proof) **approved**, 1 December.
- [C-FREE-BOOTSTRAP.md](C-FREE-BOOTSTRAP.md): the C-free self-hosting and release contract.
- [FORMAL-VERIFICATION.md](architecture/FORMAL-VERIFICATION.md) §0: the current proof strategy.
- Agent working rules: the "Lanes" section of `CLAUDE.md` (and the identical `AGENTS.md`
  and `.github/copilot-instructions.md`), merged in #730.

## Next, in order (RFC §22.4)

1. Step 7: corpus-based byte comparison, done (#723) and run by `tests/run.sh`; CI
   acceptance remains required. This is test evidence, not a production-compiler proof
   (RFC §22.7).
2. Every release theorem replayed within CI resources (D5, a hard gate before the formal
   slice grows, RFC §22.7): theorems 1 to 6 replay library by library in about 17 minutes with
   a 3.9 GB peak, within a 40-minute, 6 GB budget enforced by `tests/run.sh --full` (nightly
   and for releases), #727. See
   [HOL-KERNEL.md](architecture/HOL-KERNEL.md#replay-library-by-library).
3. The slice re-based on CCAM v0.1, or related to it by proof.
4. The key-theorem manifest and the Lean restatements.
5. A proof-producing translator, and the scalar emitter produced from the proved
   definitions.
6. Calls, CCAM v0.2-M, memory and the collector.
7. Kernel soundness and the bootstrap inside the logic.
8. The native backend made the default.

## Also merged on 1 December

- #726: Shroud v0.6 assessment records that #70, #72 and #79 have merged.
- #734: an AI blind relabel of the 588 hand-reviewed 2025 K0 CVEs, with the agreement rate.
  It is not the two-human relabel `tests/k0/README.md` requires.
- #739: CI cancels superseded native-systematic runs on pull requests.

## Not established

No theorem yet covers the production compiler's code, the lowering from source to CCAM,
function calls, memory or the collector. The kernel is trusted on inspection. The C
runtime, generated C and C toolchain remain in the trusted base of the default build. See
[THREAT-MODEL.md](assurance/THREAT-MODEL.md).
