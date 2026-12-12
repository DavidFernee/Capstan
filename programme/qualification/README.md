# Capstan Independent Qualification Programme

[Tracker #1081](https://github.com/DavidFernee/Capstan/issues/1081) · [Assessment routes](ROUTES.md) · [Evidence register](evidence.csv) · [Assessor brief](BRIEF.md)

Opened 12 December 2026. Q0 is in progress. No external body has assessed this programme. All routes remain open. No safety level, approval or certificate is claimed.

## First configuration to investigate

Use Linux x86-64 as both host and target for the native compiler producing native executables with [the native runtime](../../lib/native/rt.cap). The first proposed use is offline compilation of a bounded integer-expression application with a known expected result. Verify that the application uses only supported operations. This narrow pilot tests the evidence process before extending it to the wider compiler. The compiler implementation and runtime remain in scope even when the input language is restricted.

Before Q0 closes, record the actual industrial use case, effects of incorrect output and downstream checks. Freeze the source tree, compiler and runtime digests, seed, build commands, enabled features, optimisation options, CPU/ABI, OS image, linker and libraries, distribution format and application corpus. Name the consumer and assessor for each route. Other architectures, editor tools and alternate backends require separate scope decisions.

### When can C leave scope?

The [Makefile](../../Makefile) currently uses a C-built compiler to produce the first native compiler. Matching subsequent native stages establishes reproducibility within that chain. It cannot independently establish seed provenance.

1. Inventory the bootstrap, release build, generated applications, runtime, verification tools and optional C backend separately. Record which failures could affect delivered output or acceptance evidence.
2. Rebuild from an identified native seed on a clean host without a C compiler. Retain the environment manifest, process and dependency records, stage hashes and comparison. Inspect delivered executables for required libraries, loaders, foreign calls and linked code. Account for static dependencies too.
3. Obtain an independent comparison with a separately justified seed or diverse build. Resolve differences and document the residual trust assumptions at G6.
4. Retire C qualification from a specific profile only after independent review of dependency closure and agreement with the relevant assessor. Retain historical bootstrap provenance. If C is an optional comparison oracle, document its limitations and corroborate critical results independently. Reopen the decision if dependencies change.

## Delivery and authority

The programme owner approves intended use, funding and public claims. Engineering supplies reproducible evidence. A reviewer independent of the work records identity, prior involvement, conflicts, method and decision. An external body determines its own scope and outcome. Assign named people in #1081 before accepting their decisions. An automated check or agent cannot grant external approval.

| Stage | Responsible role | Exit evidence |
| --- | --- | --- |
| Q0 Scope | Programme owner | Signed configuration, use cases, exclusions and dependency decisions per route |
| Q1 Requirements | Specification lead | Versioned requirements matrix with clause IDs, applicability, expected outcomes, tests or proofs, and rationale reviewed in both directions |
| Q2 Verification | Compiler and runtime leads | Full run on frozen profile, reviewed deviations, closure of applicable engineering gates and evidence gaps |
| Q3 Replication | Independent reviewer | Clean rebuild, checked artefact identities, replay report, model-to-binary limitations and signed disposition |
| Q4 Gap assessment | Assessment coordinator | Written eligibility, standards editions, independence requirements, costs, gaps and agreed closure plan for each route |
| Q5 Decision | External assessor or project authority | Route-specific report, safety manual where applicable, decision reference, approved scope and limitations |
| Q6 Maintenance | Release manager | Change-impact record, rerun results, renewal conditions and current public claims per release |

Start Q4 scoping during Q0. Progress each route separately. Record an unavailable route as blocked with the reason and reconsideration trigger. Never translate a gap report into approval.

Use the existing [G0–G7 verification plan](../native-compiler/VERIFICATION-PLAN.md) and [release scorecard](../../docs/assurance/V1-RELEASE-SCORECARD.md). Q stages organise external evidence and do not replace engineering gates or move G0. Reassess changes to source, dependencies, tool options, hardware, known deviations, standards or intended use before carrying any decision forward. Suspend affected claims pending review and notify the assessor as agreed.

## First evidence cycle

[Scheduled CI](https://github.com/DavidFernee/Capstan/actions/runs/48737952901) and [local replication notes](https://github.com/DavidFernee/Capstan/pull/1080#issuecomment-7639184180) concern investigation commit 9574493a3a7d7d42984ba755e8075f06701ec026. No release candidate has been nominated.

The register is a worklist. For each row attach a dated record to #1081 containing requirement and clause, exact commit/tree, input and output digests, tool versions, environment, command, expected and observed result, raw log digest and durable location, limitations, deviations and independent disposition. Preserve failed runs. Missing evidence remains unknown. Reconcile each row against the exact release scorecard before making claims.
