# Capstan: where things stand

**As of:** 23 December 2026, `main` at `66ea208b`. Rows marked *(1 December)* or *(7 December)*
were not re-checked in this update and stand as of those dates. What is said about concurrency was
updated on 28 December 2026 (`main` at `828a6848`). This is the single current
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
| Language and checker | Self-hosting; security checks for the CWE classes listed. v0.5 abstraction is on `main` (10 December): generics, interfaces with static dispatch, module visibility with `export`, closures, `Result` and `?` (#953–#962, #972, #973, #1028). Concurrency has a row of its own below; the single-threaded Watch event loop (#939) stays for programs without actors. Sink types under way: the terminal as a sink (#999), constant parameters, `NetAddress` (#1052); paths and `run()` arguments in progress. Protected by default behind public routes: R1–R3, `public struct` and `public enum`, and alias-aware input labels (D1) (#885, #891, #893, #897, #900). Credentials refused in comments (CWE-615, #888); `validate_path` refuses segments that resolve to another file or a device (#890); every `Html` value is complete markup, checked against an HTML tokenizer and a differential test (CWE-79, #910). Since 10 December: an ignored result (any enum, or a type holding one) is an error (CWE-252, decision 5, #1143); opaque enums whose results only Seachest constructs (#1116); an exit status outside 0..255 is a failed run-time check (CWE-681, #1134); only `authorize` evaluates a policy (#1138); `std/core` and `std/collections` (`Result`, `Ordered`, sort and search, `Set`, `Queue`; #968). Under review: `data enum` for enums that hold data rather than results (#1205, decided 23 December) | [SPEC.md](SPEC.md), [CWE-COVERAGE.md](CWE-COVERAGE.md), [PROTECTED-BY-DEFAULT.md](architecture/PROTECTED-BY-DEFAULT.md) |
| Concurrency (actors) | On `main` since 27 December (#1355), in both backends: actors with a heap each, linear credits, replies and budgets, limits on steps and hops, timers, standard input, files and the network, and `std/actors`. They run on as many threads as the machine has processors. **Tested:** each small program step by step against a reference machine, both backends against each other, ThreadSanitizer, planted faults. **Proved, about models of the rules and not about the runtimes' code:** credits are conserved, a message is a separate copy, work without outside input ends, each ready actor gets its turn, a run can be replayed. The surface is not yet stable. Open: the starting limits are not yet measured on large programs; one lock guards every queue, which may be slow on many cores; no display events; stage 0 and any future ARM64 target refuse actors | [CONCURRENCY-ACTORS-V1.md](architecture/CONCURRENCY-ACTORS-V1.md), [the plan, as built](proposals/CONCURRENCY-IMPLEMENTATION-PLAN.md), [threat matrix](architecture/CONCURRENCY-THREAT-MODEL-AND-ELIMINATION-MATRIX.md) |
| CWE Top 25 (2025) *(7 December)* | Goal: all 25, for April 2027 (David, 7 December). The atlas counts 20 prevented; open are 22 (only through the audited `trust()`), 352 and 434 (need Topsail and Gangway), and 863 and 20 (to be claimed relative to a stated specification) | [CWE-TOP25-ASSURANCE-PLAN.md](CWE-TOP25-ASSURANCE-PLAN.md), [CWE-ATLAS.md](CWE-ATLAS.md), #861 |
| Seachest (cryptographic module) *(7 December)* | Written in Capstan, designed for FIPS 140-3 Level 1, implemented through stage L6, and the route for all cryptographic builtins. **Not validated:** no CAVP, ESV or CMVP certificate, and no laboratory assessment | [docs/seachest/README.md](seachest/README.md), [SEACHEST-CRYPTO-MODULE.md](architecture/SEACHEST-CRYPTO-MODULE.md) |
| Helm and Schooner (operating system) *(7 December)* | Helm H0-C: a kernel image the compiler writes alone (`capstanc native --kernel`) boots in QEMU with no third-party boot loader, runs Capstan code in 64-bit kernel mode and halts (#915), tested in CI on every pull request (#919); no user mode, isolation, interrupts or devices yet. Schooner is a design: the RFC suite merged in #909, with decisions approved on 7 December; nothing in it is implemented or proved | [HELM-H0C-BOOT.md](architecture/HELM-H0C-BOOT.md), [schooner/ARCHITECTURE.md](schooner/ARCHITECTURE.md) |
| Default build | Capstan → generated C → GCC/Clang; C runtime whose collector is generational by default on both backends (v0.4, #1075, #1101). ASLR and DEP are mandatory (decisions of 15 December, #1158): the static-pie musl link and a start-up check that refuses to run without them are in the ASLR/DEP stack (#1160–#1162, #1171, #1185), reviewed and waiting for integration train 4 | [DESIGN-MAP.md §3.1](DESIGN-MAP.md#31-current-integrated-execution-path) |
| Native backend (`compiler/native.cap`) *(1 December)* | Milestones N1–N6 done: all 86 conformance programs and examples behave identically to the C build; the compiler rebuilds itself natively to an identical executable; precise collector in Capstan. Not the default; Linux x86-64 only (N7 open); lowers from the checked tree, not yet through CCAM. ARM64: an isolated checked instruction encoder (A0, #921) with encodings checked against Arm's machine-readable specification (A2, #948); not yet a backend. The optimiser is designed, not built: SSA from validated CCAM v0.2-M, an explicit `-O` mode, stages O1–O12 (#1091) | [NATIVE-BACKEND.md](NATIVE-BACKEND.md), [NATIVE-BACKEND-ASSURANCE.md](assurance/NATIVE-BACKEND-ASSURANCE.md) |
| CCAM (core IR and abstract machine) | **v0.1:** I01 and I02 merged as v0.1.0 freeze candidates (#884, #886); #25 records them as frozen with David's approval, but no acknowledgement is recorded, and the G1 close-out asks David which record stands; evaluator, validator and checked scalar lowering integrated; native-vs-CCAM differential test for the scalar subset. **v0.2-M (managed profile): step 1 of the migration plan is on `main`.** David approved RFC Amendment 1 on 13 December (CCAM first, #1094) and its answers to the step-1 questions on 14 December (#1100, #1126). Merged: the closed schema and a fail-closed validator (#1095); the reference evaluator with the heap envelope and the M-SUB-01 vectors (every v0.1 program behaves the same) (#1096); unobservable collection, the wiping log and charge comparison (#1097); an independent label checker with secret confinement (#1098, #1105); and the amendment's group 1 and group 2 rules in the validator: variant groups, unbox and write-once globals (#1103), construction and read restrictions (G2-4a, #1131), roles, grants, sensitive records and policies (G2-4b, G2-5, #1132), modules authenticated by content with reserved modules pinned by canonical fragment (G2-4c, #1133), sink types as opaque records (G2-6a, #1135), linearity (G2-14, #1136, #1137), and the language's authorities, print, write and exit status (G1-11, G2-2a, G2-17, #1139). **Step 2 (source lowering for the whole language) has started:** its first part, checked source lowered to a v0.2-M document with modules named by their text, is under review (#1206); the rest of step 2 (strings, records, enums, `Map`, closures, effects, labels, linearity) and the evaluator's speed (the compiler must self-compile in the evaluator for step 2's acceptance) are open. Step 3 (the native backend from validated v0.2-M) has not started | [CCAM.md](architecture/CCAM.md), [CCAM-V02-MANAGED.md](architecture/CCAM-V02-MANAGED.md), [CCAM-V02-VALIDATOR.md](architecture/CCAM-V02-VALIDATOR.md), [CCAM-V02-MIGRATION-PLAN.md](architecture/CCAM-V02-MIGRATION-PLAN.md) | [CCAM.md](architecture/CCAM.md), [CCAM-V02-MANAGED.md](architecture/CCAM-V02-MANAGED.md) |
| Proof of record: HOL in Capstan *(7 December)* | Kernel (`lib/hol/kernel.cap`), independent replay checker, libraries (numbers, integers, 64-bit words, lists, trees, linear arithmetic), a semantics of a first subset (`cap_sem`), an x86-64 machine model, and the model compiler proved correct for every expression (theorem 4) and every well-formed statement (theorem 5). Theorem 6 (int-only functions) proved in `fn_correct.cap`. Theorems 1 to 6 replayed by the independent checker, library by library (#727). One pinned production artifact is now tied to the model by a theorem: for the function in `verification/artifacts/a871/`, the encoding of the model compiler's code equals the bytes the production compiler emitted, for every byte the model fixes (#871); that the processor decodes those bytes as the model's instructions is still outside the logic. Theorem 7 (step 7) is translation validation by test, not a proof: for the six programs in `tests/native/e2e/`, `native.cap`'s bytes equal the encoding of the model's proved code, except for values the model leaves open (`tests/native/e2e_tv.py`, run by `tests/run.sh`) | [HOL-KERNEL.md](architecture/HOL-KERNEL.md), [E2E-SLICE.md](architecture/E2E-SLICE.md) |
| Shroud (GUI) *(7 December)* | First native window on Linux (Wayland) through ten host-I/O compiler builtins, with no C shim, in both backends (#725, #728) | [SHROUD.md](SHROUD.md), [SHROUD-LINUX-HOST.md](SHROUD-LINUX-HOST.md) |
| Lean *(1 December)* | Models of CCAM fragments and runtime properties. Role from now on: restate the key theorem statements independently | [formal/README.md](../formal/README.md) |
| Executable models | The CCAM v0.1 evaluator, the v0.2-M reference evaluator (`verification/ccam_m_eval.cap`), and aggregate and heap prototypes. Role: test oracles | `tools/ccam_eval.cap`, `verification/` |
| Testing and integration | Changes land through integration trains: member pull requests merged at their reviewed heads, then the full nightly suite (Linux gcc and clang, macOS) green on the train's exact head (#1169, #1189, #1204). Mutation testing samples compiler mutants on every run against a list of known survivors that may only shrink; every lexer and parser survivor is killed (#1202), and the checker, code generator and range analysis survivors are open. Every reject and diagnostics test has a full-output snapshot (#1199) | [tests/mutation/](../tests/mutation/), `tests/snapshots.py` |

## Roadmap

The versioned roadmap, with a dated status line for each milestone (10 December 2026), is in
[DESIGN-MAP.md, section 4](DESIGN-MAP.md#4-delivery-status-and-roadmap): v0.1–v0.3 and v0.5 done,
v0.4 mostly done, v0.6, v0.8 and v0.9 in progress, v0.7 with actors on `main` (27 December) and
its termination checking not started there, v0.10 and v1.0 proposed (the stable-core specification is a working draft).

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
6. Calls, CCAM v0.2-M, memory and the collector. (CCAM v0.2-M's profile, validator and
   evaluator are on `main`; see the CCAM row. No theorem covers them yet.)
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
