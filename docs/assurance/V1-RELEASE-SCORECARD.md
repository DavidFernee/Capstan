# v1.0 security and assurance release scorecard

## Purpose

This scorecard is completed for each release candidate and regenerated from the exact
release commit. It records evidence for the v1.0 security and assurance acceptance criteria
in [DESIGN-MAP.md](../DESIGN-MAP.md). It is not a substitute for the threat model,
independent review or technical evidence.

A missing or unverifiable entry is UNKNOWN. UNKNOWN is not PASS.

## Severity gate

This section is the single source of truth for the v1.0 severity rule. David adopted it on
23 December 2026 ([decisions record](../architecture/DECISIONS-2026-12-23.md); #1149, #1081). Other
documents summarise it and point here; where one differs, this section governs. The design
principle behind it is that every vulnerability should be inexpressible.

**The rule.** No unresolved in-scope finding may have a CVSS v4.0 Base score of 4.0 or higher.
Every in-scope finding has a recorded CVSS-B vector. There are no exceptions, waivers or risk
acceptances for in-scope findings at 4.0 or higher. An unscored finding, a missing assessment or a
disputed rating that could reach 4.0 blocks release until it is resolved.

**In-scope** is the union of:

1. every vulnerability in Capstan's own deliverables: the compiler, CCAM, lowering, the native
   backend, the runtime, the host adapters, the standard library, the toolchain and the release
   artefacts; and
2. any failure of a language guarantee in a program the compiler admits, at any stage, including
   an instance of a weakness class Capstan claims to exclude, as the CWE atlas lists.

Application logic in user programs is out of scope.

**Definitions.**

- **The score** is CVSS-B, the Base score under the
  [FIRST CVSS v4.0 specification](https://www.first.org/cvss/v4.0/specification-document) and the
  calculator revision recorded under release identity. Threat (BT), Environmental (BE) and combined
  (BTE) scores never clear a finding.
- **Library-style scoring.** The compiler, runtime and standard library are scored as libraries,
  for the reasonable worst case: use the least restrictive exploitability metrics that any admitted
  program allows. A finding never scores 0, or lower than that worst case, because no known
  application calls the affected code.
- **Chains.** Findings that can be chained are scored as the chain, and the chain's score applies
  to each finding in it.
- **Disputed ratings.** Where more than one rating is defensible, the highest defensible rating
  governs.
- **Frozen scope.** The scope, and the CWE atlas classifications, are frozen at the release
  candidate. Changing the scope to clear a finding requires David's recorded decision, and the
  affected feature must actually be removed from the deliverables.
- **Resolution.** A finding is resolved only when it is fixed and independently retested at the
  candidate digest, or shown to be invalid with independent evidence. "Mitigated", "documented",
  "accepted risk", "won't fix", deployment guidance and rescoring are not resolutions.

**Trusted base.** The operating-system kernel and hardware, the bootstrap seed, the Lean kernel and
checker, the pinned CVSS calculator and FIRST's specification are assumed. The gate is only as
strong as the assessment's search: passing it means that no unresolved finding at 4.0 or higher is
known, not that none exists. The research behind the rule, and the Lean results on the CVSS tables,
are in [SEVERITY-BOUND.md](../../verification/lean/SEVERITY-BOUND.md).

In practice, any in-scope finding with any impact on the vulnerable system scores at least 6.9
under library-style scoring, so the gate is close to "no in-scope finding with any impact".

## Findings

Record every in-scope finding, whatever its score, from the independent assessment and every other
source. A finding without a CVSS-B vector is treated as 4.0 or higher. A finding at 4.0 or higher
blocks release until its status is RESOLVED (fixed and retested) or INVALID (with independent
evidence).

| ID | Component | CVSS-B vector | Score | Calculator pin | Assessor | Status | Fix digest | Retest evidence |
|---|---|---|---|---|---|---|---|---|
| | | | | | | | | |

## Release identity

| Field | Value |
|---|---|
| Release/version | |
| Exact source commit | |
| Build/toolchain identity | |
| Supported platforms and architectures | |
| Threat-model revision | |
| CWE atlas revision | |
| Scorecard generated at | |
| Scorecard generator/version | |
| Independent assessor and report | |
| CVSS specification and calculator revision | |

## Evidence states

Use exactly one primary disposition per row:

- PREVENTED — an enforceable compiler/language rule rejects the unsafe program and a regression test demonstrates rejection.
- SAFELY REJECTED/CONTAINED — a runtime or boundary check safely stops the operation; availability impact is separately recorded.
- FORMALLY ESTABLISHED — a machine-checked theorem applies to the identified implementation through a documented refinement/correspondence argument and explicit assumptions.
- RESIDUAL — the weakness remains possible within scope; impact, mitigation and explicit acceptance are recorded. RESIDUAL is not allowed for an in-scope finding with a CVSS-B score of 4.0 or higher, or without a CVSS-B vector: such a row blocks release (see [Severity gate](#severity-gate)).
- UNKNOWN — evidence is missing, stale, incomplete or not independently reproducible.

Do not combine these states into a single coverage percentage. Report separate counts and
denominators for each state, including UNKNOWN.

## Property and CWE register

Add one row for every applicable CWE class and every cross-cutting security property. Split
rows where platforms, execution paths or threat scenarios have materially different evidence.

| ID / CWE | Threat scenario and scope | Primary state | Implementation reference | Test / proof reference | Platform(s) | Assumptions / TCB | Residual impact and mitigation | Owner | Independent reviewer | Verified commit | Release disposition |
|---|---|---|---|---|---|---|---|---|---|---|---|
| | | UNKNOWN | | | | | | | | | BLOCKED |

## Mandatory v1.0 gates

For each gate, record PASS, FAIL or UNKNOWN. PASS requires linked evidence at the exact
release commit. A gate with UNKNOWN evidence is not satisfied.

| Gate | Required evidence | Status | Evidence references | Reviewer |
|---|---|---|---|---|
| Threat model | Current, reviewed threat model; platforms, assumptions, TCB and exclusions enumerated | UNKNOWN | | |
| CWE disposition | Every applicable atlas entry has an evidence state and owner; no silent omissions | UNKNOWN | | |
| Memory and lifetime | Bounds, validity and lifetime guarantees cover all execution paths and external-memory boundaries | UNKNOWN | | |
| Concurrency | Implemented sharing, locking, atomicity, teardown and cancellation rules are tested, for actors included | UNKNOWN | Where the evidence is, not a result: [threat matrix §3.1](../architecture/CONCURRENCY-THREAT-MODEL-AND-ELIMINATION-MATRIX.md#31-where-actors-stand); `tests/actors/`, `tests/native/actors.py`, `tests/net/actors.py` | |
| Input and resource safety | Input validation and CPU, memory, recursion, concurrency and I/O limits are enforced | UNKNOWN | | |
| Authority and isolation | Capabilities/grants, identity binding, least privilege and isolation are tested | UNKNOWN | | |
| Cryptography | Approved policy, known-answer/differential tests and independent cryptographic review | UNKNOWN | | |
| Compiler and runtime | Exact release compiler, lowering, optimiser, code generator, runtime and adapters tested and scoped | UNKNOWN | | |
| Formal assurance | Proof obligations, assumptions, axioms, checker and implementation correspondence documented | UNKNOWN | | |
| C-free execution | Supported release path is C-free on every claimed platform; no silent generated-C fallback | UNKNOWN | | |
| Supply chain | Signed artefacts, SBOM, provenance, reproducibility and independent verification evidence | UNKNOWN | | |
| Independent assessment | External review complete; every in-scope finding has a recorded CVSS-B vector; no unresolved in-scope finding has a CVSS v4.0 Base score of 4.0 or higher; no exceptions | UNKNOWN | | |

## Platform execution matrix

Linux, macOS and Windows are the minimum major-platform targets for the v1.0 C-free gate.
Use one row per OS/architecture pair; duplicate the placeholders below as needed. One passing
architecture does not establish another. A valid C-free path must not generate C, require a C compiler, or depend on a
Capstan-owned C runtime to compile or execute a supported program.

| Platform / architecture | Release backend | No generated C / C compiler / Capstan C runtime | System boundary / TCB | Conformance evidence | Status |
|---|---|---|---|---|---|
| Linux — [architecture] | | UNKNOWN | | | BLOCKED |
| macOS — [architecture] | | UNKNOWN | | | BLOCKED |
| Windows — [architecture] | | UNKNOWN | | | BLOCKED |
| Other target — [architecture] | | UNKNOWN | | | BLOCKED |

Do not list a platform/architecture as supported for the v1.0 assurance claim until its row is
complete. Vendor system libraries and the operating-system kernel may remain below the Capstan
boundary, but must be named as TCB dependencies and their returned data treated as untrusted.

## Proof register

| Theorem / property | Formal model | Production component and revision | Assumptions | Axioms / trusted checker | Refinement or correspondence evidence | Unproved dependencies | Reviewer |
|---|---|---|---|---|---|---|---|
| | | | | | | | |

A proof over an abstract model does not establish a production implementation unless the
correspondence/refinement argument is itself supported. Record counterexamples and failed
proof obligations; do not omit them from the release evidence.

## Residual-risk acceptance

| Risk | Scope and affected assets | Likelihood / impact | Existing mitigation | Further action / owner | Accepted by | Review date |
|---|---|---|---|---|---|---|
| | | | | | | |

No risk is accepted merely because it is outside the current implementation plan. Hardware,
firmware, platform, specification and unknown-vulnerability risks must be stated explicitly.

Risk acceptance is not available for an in-scope finding with a CVSS-B score of 4.0 or higher, or
for one without a CVSS-B vector. Such a finding is fixed and retested, or shown invalid with
independent evidence; it is never accepted here. This table records only risks outside the scope
of the [severity gate](#severity-gate) and in-scope findings scoring below 4.0.

## Release decision

- [ ] All mandatory gates PASS with exact-commit evidence.
- [ ] No in-scope critical property is UNKNOWN.
- [ ] Every in-scope finding has a recorded CVSS-B vector, and no unresolved in-scope finding has a CVSS v4.0 Base score of 4.0 or higher. No exceptions.
- [ ] Every residual risk has an accountable owner and explicit acceptance, and none is an in-scope finding at 4.0 or higher.
- [ ] The scorecard, threat model, SBOM, provenance and independent assessment are attached to the release record.

**Decision:** BLOCKED / APPROVED

There is no approval with exceptions. A release with any unresolved in-scope finding at 4.0 or
higher, or any in-scope finding without a CVSS-B vector, is BLOCKED.

**Decision owner:**

**Date:**

**Exact release commit:**
