# G1 action plan: from candidate contracts to a frozen specification

- **Status:** adopted by David, 6 December 2026, with his decisions D-G1-1 to D-G1-6 (§3). A plan, not
  a gate record: it changes no criterion, contract or baseline, and claims no G1 evidence.
- **Author:** Claude (native-path lead session), at David's request ("We're through G0, you can also
  prepare an action plan for G1").
- **Inputs:** G0 accepted by David on 5 December 2026 (`G0-OWNER-ACKNOWLEDGEMENT-AND-SIGNOFF.md`, #875);
  `docs/programme/STAGE-GATES.md` (G1 "Specified"); `CURRENT-DEVELOPMENT-ASSESSMENT.md`; the candidate
  contracts `G1-B01` to `G1-B05` and `G1-I06-I07`; `G1-CROSS-INTERFACE-REVIEW.md` (X01–X12);
  `G1-DECISION-LEDGER.md`; `G1-BUILD-READINESS.md`.

## 1. What G1 requires

`STAGE-GATES.md` defines G1 as **Specified**: a reviewed normative contract for each interface, with its
inputs and outputs, error and trap semantics, resource limits, compatibility and versioning, and
security boundary. For the native compiler that means freezing the seven interfaces I01–I07 at an
exact version. Each frozen interface needs:

- a schema;
- pre- and postconditions;
- failure priority;
- a bounded resource ledger;
- security metadata;
- executable vectors;
- a proof relation (or an explicit not-applicable rationale);
- producer and consumer acknowledgement.

The twelve cross-interface findings X01–X12 must each be resolved, deferred by a recorded versioned
decision, or rejected.

G1 does **not** require implementation or proof of conformance. Those are G2 and G3. Missing fixtures
become G2 tasks unless one is needed to settle a G1 ambiguity.

## 2. Where it stands

All seven interfaces have candidate contracts. None is frozen, none has producer and consumer
acknowledgement, and the cross-interface ledger is all "proposed". Every candidate was written under
"G0 HOLD", which no longer applies.

| Interface | Candidate | Open design decisions |
| --- | --- | --- |
| I01 checked source | G1-B01 | Immutable checked snapshot or revalidation (X09); source-size ceiling, 32 MiB against 64 MiB; token, AST, import and nesting budgets |
| I02 scalar CCAM | G1-B02 | Numeric admission: the mathematical-integer reading of JSON numbers (X01); deterministic diagnostic order; aggregate limits |
| I03 terminal result | G1-B03 | 0xffffffff sentinel; status 76 for transport failure; the registered table of platform codes (X03); bounded write retries; launcher deadline (X10) |
| I04 memory and resources | G1-B04 | Profile separation A/R/G; order of competing faults; generation ceiling; physical failure against logical quota (X04) |
| I05 effects and capabilities | G1-B05 | Separate namespaces for handles, grants and host capabilities (X06); the private result descriptor (X07); wipe scope (X08); noninterference deferred (X11) |
| I06 executable | G1-I06-I07 | Target profile (Linux x86-64 SysV, direct static ELF first); numeric ceilings; the image validator's checks |
| I07 certificates | G1-I06-I07 | Validator trust basis; exact binding of artifact and budget; behaviour on timeout and unknown (X12) |

Evidence that already exists and can be cited, at a commit to be recorded:

- The native image validator (`tools/native_check.cap`) and the rel32 fixup tests (I06).
- The #871 artifact evidence and theorem (#876, #882): one production artifact bound to the model by a
  proof, which is the first concrete instance of the I06/I07 binding.
- The CCAM reference evaluator and differential fuzzing (I02, I03).
- Location-independent builds (#879), which I06's reproducibility needs.

## 3. Decisions only David can make

These change normative semantics or claims, so the plan asked for them rather than assuming them.
**David accepted every recommendation on 6 December 2026** ("Continue as recommended"). Each work
package records its decision in `G1-DECISION-LEDGER.md` when it freezes the interface.

| ID | Decision | Decided (David, 6 December 2026) |
| --- | --- | --- |
| D-G1-1 | **Numeric admission (X01).** Keep v0.1's mathematical-integer reading of JSON numbers (1.0 and 1e0 mean 1), or adopt a strict lexical profile as a new version | Keep v0.1; any strict profile is a new, separately versioned profile |
| D-G1-2 | **Platform record kind (X03).** Enable platform error records now, or reserve the kind until the code table is approved | Reserve; enable with the registry in a later version |
| D-G1-3 | **Physical failure against quota (X04).** Map both to `allocation_failed`, or distinguish them in a versioned extension | Distinguish, in a versioned extension; deterministic quota stays separate |
| D-G1-4 | **Noninterference (X11).** Claim it at G1, or defer it until the observer model and permitted declassification are approved | Defer, explicitly: functional trace simulation is not noninterference |
| D-G1-5 | **Source ceiling (B01).** One unified admitted-source ceiling, or keep both layers with the tighter one applying | Keep both until a unified policy is reviewed |
| D-G1-6 | **Target scope (I06).** First frozen target: Linux x86-64 SysV direct static ELF only, with macOS and Windows as later profiles | Yes, Linux x86-64 first |

## 4. Work packages, in dependency order

The order follows `G1-BUILD-READINESS.md`: I02 first, then I01 and I03 together, then I04 and I05,
then I06 and I07. Each package ends in one reviewed pull request that turns its candidate into a
versioned contract, with its vectors listed as existing or missing.

| WP | Interface | Work | Producer / consumer review | Depends on |
| --- | --- | --- | --- | --- |
| WP1 | I02 | Freeze v0.1 numeric admission (D-G1-1) and diagnostic order; list decoder vectors (1.0, 1e0, -0, MIN, MAX, duplicate keys, an unreachable malformed instruction, quota exact and one over); state the proof relation to `cap_sem` | CCAM / Formal, Native | D-G1-1 |
| WP2 | I01 | Choose snapshot or revalidation (X09); fix the size and nesting budgets (D-G1-5); vectors for binding, evaluation order, traps and rejection | Frontend / CCAM, Security | WP1 |
| WP3 | I03 | Freeze the sentinel, status 76, retry bounds and launcher deadline; reserve the platform kind (D-G1-2); vectors for byte-exact records and their mutations | Native, CCAM / Formal, launcher | WP1 |
| WP4 | I04 | Freeze profiles A, R and G, fault order, generation ceiling and reset zeroing; X04 (D-G1-3) and X05 | Runtime / CCAM, Native, Formal | WP2, WP3 |
| WP5 | I05 | Freeze namespaces (X06), the private result descriptor (X07), wipe scope (X08) and the noninterference deferral (D-G1-4). Align with the protected-by-default design (#880: entry points, critical effects, input labels) | Security / Runtime, CCAM, Native | WP2, WP4 |
| WP6 | I06 | Freeze the target profile (D-G1-6), relocation domain, numeric ceilings and image-validator checks; cite `native_check` and the rel32 tests, and #879 for reproducibility | Native / Formal, Security, Integration | WP3 |
| WP7 | I07 | Freeze the certificate schema and validator trust basis; bind artifact, profile and budget digests (X12); cite the #871 theorem as the first instance | Formal / Native, Security | WP6 |
| WP8 | all | Close X01–X12 in the ledger with named acknowledgements; run the build-readiness recipe (exact commit, `make` and `tests/run.sh` on Ubuntu GCC, Ubuntu Clang and macOS Clang, CodeQL and formal-verification results); independent review of the frozen set | All owners; an independent reviewer | WP1–WP7 |
| WP9 | gate | G1 decision record: each interface's disposition, version, reviewers, and the G0 acceptance identity; David's acceptance | Programme authority | WP8 |

Shared documents (the RFC, `DESIGN-MAP.md`, `STATUS.md`) change only through the docs lane, batched
from #25. Each package's own contract file is changed in its own pull request.

## 5. Running in parallel with G1

These G2-and-later items may proceed now, under recorded interface assumptions, as the programme
already permits. None may be claimed as G1 evidence beyond what it demonstrates:

- #871 increments: a CI target that re-proves the artifact theorem for each release artifact (I07).
- Protected-by-default implementation (#880): entry-point rules R1–R2 (CWE-306), then input labels
  (CWE-862). WP5 must match whatever lands.
- The HOL proofs for Seachest's cryptography, and the SHA-256 compression proof.

## 6. Schedule

The April 2027 papers need G1 frozen well before then, so that G2 and G3 evidence can be cited:

| By | Milestone |
| --- | --- |
| 6 December 2026 | David's decisions D-G1-1 to D-G1-6 (done) |
| mid-December 2026 | WP1 merged |
| end of December | WP2 and WP3 merged |
| mid-January 2027 | WP4 and WP5 merged |
| end of January | WP6 and WP7 merged |
| mid-February | WP8: ledger closed, build matrix recorded, independent review |
| end of February | WP9: G1 decision for David |

## 7. Exit criteria

G1 is ready for David's decision when:

1. I01–I07 are each frozen at an exact version, with schema, conditions, failure priority, resource
   ledger, security metadata, vectors and proof relation (or a not-applicable rationale);
2. X01–X12 are each resolved, deferred by a recorded versioned decision, or rejected, with named
   producer and consumer acknowledgement;
3. D-G1-1 to D-G1-6 are recorded as David's decisions in the ledger (taken 6 December 2026);
4. the build-readiness matrix has run on the exact candidate commit, with results recorded;
5. an independent review has assessed the frozen set and its findings are triaged.

Anything not met is UNKNOWN, which blocks promotion (`STAGE-GATES.md`).
