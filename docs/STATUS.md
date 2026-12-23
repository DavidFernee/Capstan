# Capstan: where things stand

**As of:** 7 December 2026, `main` at `289f244d`. The rows marked *(1 December)* were not
re-checked in this update and stand as of `62e0fc6`. This is the single current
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
| Language and checker | Self-hosting; security checks for the CWE classes listed. v0.5 abstraction is on `main` (10 December): generics, interfaces with static dispatch, module visibility with `export`, closures, `Result` and `?` (#953–#962, #972, #973, #1028). No concurrency yet: actors are decided (D1–D29, #1044) but not implemented; the single-threaded Watch event loop and linear values in enum payloads and fields are on `main` (#939, #1051). Sink types under way: the terminal as a sink (#999), constant parameters, `NetAddress` (#1052); paths and `run()` arguments in progress. Protected by default behind public routes: R1–R3, `public struct` and `public enum`, and alias-aware input labels (D1) (#885, #891, #893, #897, #900). Credentials refused in comments (CWE-615, #888); `validate_path` refuses segments that resolve to another file or a device (#890); every `Html` value is complete markup, checked against an HTML tokenizer and a differential test (CWE-79, #910) | [SPEC.md](SPEC.md), [CWE-COVERAGE.md](CWE-COVERAGE.md), [PROTECTED-BY-DEFAULT.md](architecture/PROTECTED-BY-DEFAULT.md) |
| CWE Top 25 (2025) | Goal: all 25, for April 2027 (David, 7 December). The atlas counts 20 prevented; open are 22 (only through the audited `trust()`), 352 and 434 (need Topsail and Gangway), and 863 and 20 (to be claimed relative to a stated specification) | [CWE-TOP25-ASSURANCE-PLAN.md](CWE-TOP25-ASSURANCE-PLAN.md), [CWE-ATLAS.md](CWE-ATLAS.md), #861 |
| Seachest (cryptographic module) | Written in Capstan, designed for FIPS 140-3 Level 1, implemented through stage L6, and the route for all cryptographic builtins. **Not validated:** no CAVP, ESV or CMVP certificate, and no laboratory assessment | [docs/seachest/README.md](seachest/README.md), [SEACHEST-CRYPTO-MODULE.md](architecture/SEACHEST-CRYPTO-MODULE.md) |
| Helm and Schooner (operating system) | Helm H0-C: a kernel image the compiler writes alone (`capstanc native --kernel`) boots in QEMU with no third-party boot loader, runs Capstan code in 64-bit kernel mode and halts (#915), tested in CI on every pull request (#919); no user mode, isolation, interrupts or devices yet. Schooner is a design: the RFC suite merged in #909, with decisions approved on 7 December; nothing in it is implemented or proved | [HELM-H0C-BOOT.md](architecture/HELM-H0C-BOOT.md), [schooner/ARCHITECTURE.md](schooner/ARCHITECTURE.md) |
| Default build *(1 December)* | Capstan → generated C → GCC/Clang; C runtime with a conservative collector | [DESIGN-MAP.md §3.1](DESIGN-MAP.md#31-current-integrated-execution-path) |
| Native backend (`compiler/native.cap`) *(1 December)* | Milestones N1–N6 done: all 86 conformance programs and examples behave identically to the C build; the compiler rebuilds itself natively to an identical executable; precise collector in Capstan. Not the default; Linux x86-64 only (N7 open); lowers from the checked tree, not yet through CCAM | [NATIVE-BACKEND.md](NATIVE-BACKEND.md), [NATIVE-BACKEND-ASSURANCE.md](assurance/NATIVE-BACKEND-ASSURANCE.md) |
| CCAM (core IR and abstract machine) | Under G1, interfaces I02 (CCAM program bytes to the validated program; decision D-G1-1 on numbers) and I01 (the checked source program) are merged as v0.1.0 freeze candidates (#884, #886), recorded on #25 as frozen with David's approval while acknowledgements are still collected. v0.1 normative; evaluator, validator and checked scalar lowering integrated, not yet a conforming v0.1 machine; native-vs-CCAM differential test for the scalar subset. v0.2-M (managed profile) proposed in RFC Amendment 1, not implemented | [CCAM.md](architecture/CCAM.md), [CCAM-V02-MANAGED.md](architecture/CCAM-V02-MANAGED.md) |
| Proof of record: HOL in Capstan | Kernel (`lib/hol/kernel.cap`), independent replay checker, libraries (numbers, integers, 64-bit words, lists, trees, linear arithmetic), a semantics of a first subset (`cap_sem`), an x86-64 machine model, and the model compiler proved correct for every expression (theorem 4) and every well-formed statement (theorem 5). Theorem 6 (int-only functions) proved in `fn_correct.cap`. Theorems 1 to 6 replayed by the independent checker, library by library (#727). One pinned production artifact is now tied to the model by a theorem: for the function in `verification/artifacts/a871/`, the encoding of the model compiler's code equals the bytes the production compiler emitted, for every byte the model fixes (#871); that the processor decodes those bytes as the model's instructions is still outside the logic. Theorem 7 (step 7) is translation validation by test, not a proof: for the six programs in `tests/native/e2e/`, `native.cap`'s bytes equal the encoding of the model's proved code, except for values the model leaves open (`tests/native/e2e_tv.py`, run by `tests/run.sh`) | [HOL-KERNEL.md](architecture/HOL-KERNEL.md), [E2E-SLICE.md](architecture/E2E-SLICE.md) |
| Shroud (GUI) | First native window on Linux (Wayland) through ten host-I/O compiler builtins, with no C shim, in both backends (#725, #728) | [SHROUD.md](SHROUD.md), [SHROUD-LINUX-HOST.md](SHROUD-LINUX-HOST.md) |
| Lean *(1 December)* | Models of CCAM fragments and runtime properties. Role from now on: restate the key theorem statements independently | [formal/README.md](../formal/README.md) |
| Executable models *(1 December)* | CCAM evaluator and aggregate/heap prototypes. Role: test oracle | `tools/ccam_eval.cap`, `verification/` |

## Roadmap

The versioned roadmap, with a dated status line for each milestone (10 December 2026), is in
[DESIGN-MAP.md, section 4](DESIGN-MAP.md#4-delivery-status-and-roadmap): v0.1–v0.3 and v0.5 done,
v0.4 mostly done, v0.6, v0.8 and v0.9 in progress, v0.7 designed (actors) with first slices on
`main`, v0.10 and v1.0 proposed (the stable-core specification is a working draft).

## Governing decisions

- [Native compiler architecture RFC](architecture/NATIVE-COMPILER-ARCHITECTURE-RFC.md):
  baseline 1.0 (27 November); Amendment 1 (managed CCAM, label checking in CCAM,
  per-program evidence) **proposed**; Amendment 2 (the proof route and verification
  roles) **approved in direction**, 30 November; §22.7 (CWE traceability to the D4 theorem
  manifest, verified optimisation, trust accounting, replay budgets with D5 a hard gate for
  widening the formal proof) **approved**, 1 December.
- [C-FREE-BOOTSTRAP.md](C-FREE-BOOTSTRAP.md): the C-free self-hosting and release contract.
- [FORMAL-VERIFICATION.md](architecture/FORMAL-VERIFICATION.md) §0: the current proof strategy.
- **G0 accepted** by David on 5 December 2026; the programme proceeds to G1
  ([G0-OWNER-ACKNOWLEDGEMENT-AND-SIGNOFF.md](../programme/native-compiler/G0-OWNER-ACKNOWLEDGEMENT-AND-SIGNOFF.md), #875).
  The [G1 action plan](../programme/native-compiler/G1-ACTION-PLAN.md) was adopted on
  6 December with decisions D-G1-1 to D-G1-6.
- Security design decisions of 2–7 December are recorded in their documents, listed in
  [DESIGN-MAP.md, "Security platform programmes"](DESIGN-MAP.md#security-platform-programmes-december-2026):
  among them ASD-Approved Cryptographic Algorithms only, MFA for every account, cookieless web
  authentication, every input classified and untrusted, and the Schooner RFC decisions.
- **The v1.0 severity gate** was adopted by David on 23 December 2026
  ([DECISIONS-2026-12-23.md](architecture/DECISIONS-2026-12-23.md)): the v1.0 goal now excludes
  Medium findings as well as High and Critical. No in-scope finding with a CVSS v4.0 Base score
  of 4.0 or higher may be unresolved at 1.0, with no waivers; the rule is in the
  [release scorecard](assurance/V1-RELEASE-SCORECARD.md#severity-gate).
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

## Also merged since 1 December

- #726: Shroud v0.6 assessment records that #70, #72 and #79 have merged.
- #734: an AI blind relabel of the 588 hand-reviewed 2025 K0 CVEs, with the agreement rate.
  It is not the two-human relabel `tests/k0/README.md` requires.
- #739: CI cancels superseded native-systematic runs on pull requests.
- The native collector checks its own memory accesses, so a collector bug stops the program
  (status 101) instead of corrupting memory, at a measured cost of about 18% on a native
  self-compile.
- #741: the design of end-to-end stage 2 (calls and divergence).
- #894: the CWE atlas names the layer (language, runtime, stdlib, webserver, auth) that removes
  each weakness.

## Not established

No theorem yet covers the production compiler's code, the lowering from source to CCAM,
function calls, memory or the collector. The kernel is trusted on inspection. The C
runtime, generated C and C toolchain remain in the trusted base of the default build. See
[THREAT-MODEL.md](assurance/THREAT-MODEL.md).
