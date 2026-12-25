# G1 build readiness and evidence plan
Status: candidate; G0 acceptance prerequisite remains. This record does not amend normative semantics or certify implementation. Use CAP-003/004/006 and G1 B01–B04 candidates; B05 and cross-interface decision work claimed separately on #25.

## Build admission and sequencing
Freeze I02 with CCAM/Formal/Native first, jointly reconcile I01 and I03, then I04 and I05. Review I06 and I07 with Native/Formal before the dependent C04/E01/E02/F03 work; identify exact version and explicit exclusion of any deferred profile. Every interface requires schema, pre/postconditions, failure priority, bounded resource ledger, security metadata, vectors, proof relation and producer/consumer approval. No candidate decision silently overrides an existing normative contract.

| Boundary | Build evidence to prepare | Blocking design decision |
|---|---|---|
| I01 | Checked source and canonical CCAM fixtures; binding, evaluation order, trap/source-map and rejection cases | immutable checked boundary, source/import and nesting limits |
| I02 | Decoder/evaluator corpus including exact decimal/exponent integrality, decoded duplicate keys, unreachable malformed instructions and quota boundaries | numeric admission, deterministic diagnostics, aggregate limits |
| I03 | Same-CCAM full terminal tuple differential; malformed record and short-write fault injection | sentinel, entry domain, transport deadline, platform code registry |
| I04 | Profile-specific state snapshots for stale handles, quota exhaustion, generation ceilings and root/mark failures | profile version, fault precedence, concrete resource ceilings |
| I05 | Authority-negative matrix covering forged, stale, attenuated and revoked grants and host failures | reviewed effects and host contract; no ambient authority |
| I06 | ELF header/segment/relocation mutation corpus, deterministic object bytes and W^X checks | supported target, relocation domain, loader assumptions |
| I07 | Certificate mutation, input/output identity, unknown/timeout rejection and counterexample retention | validator trust basis, exact artifact and budget binding |

## Execution recipe and recording
1. After G0 approval select immutable candidate commit and record checkout SHA/tree, clean status, tracked dependency manifest, runner images, tool versions and artifact SHA-256; use G0 provenance controls only once integrated.
2. Run repository-prescribed matrix: make and bash tests/run.sh on Ubuntu GCC, Ubuntu Clang and macOS Clang; inspect current workflow definitions before execution. Collect formal-verification and CodeQL outcomes and native ELF harness where applicable. Do not infer success from a prior commit.
3. For each interface identify existing fixture paths and theorem declarations at that commit, tag vectors as existing/missing, and record command, profile, expected/actual, assumptions, owner and result. Missing fixtures become downstream implementation tasks unless required to resolve G1 design ambiguity.
4. Preserve baseline regression outcomes separately from new-profile experiments. Reject unsupported operations before publication; never substitute the legacy C backend without explicit profile selection.
5. Any failed check blocks integration; successful checks support build health but do not approve semantic contracts. G1 acceptance records all interface dispositions, normative amendment versions, producer/consumer review and G0 acceptance identity. Later gates still require concrete conformance/refinement.

No build executed in this preparation pass. No new normative decision, fixture implementation, approval or independent reproduction claimed. Coordinate with current B05, cross-interface and scalar-vector owners on #25 rather than duplicating their work.

## Candidate run (G1 close, 23 December 2026)

The build-readiness matrix of the G1 close is integration train 4's full run on its exact head:
`make` and `tests/run.sh --full` on Ubuntu GCC, Ubuntu Clang and macOS Clang, with CodeQL and the
formal-verification jobs, through the full-run dispatch of `.github/workflows/ci.yml`. The candidate
commit, run identifier and each job's result are recorded here. A green run supports build
health; it approves no contract (§ "Execution recipe", item 5).

The full run could not finish on train 4's head itself: the unsplit Ubuntu Clang job needs about
seven hours, and GitHub stops a job after six. The run recorded below is on `e49ccc97`, which is
train 4's head merged with the split of the full run into parallel parts (#1286, #1354). Beside
train 4 it changes only the workflow, the test scripts, the merge-train tool and documents, not the
compiler, the runtime or the libraries. Whether a run on that commit meets criterion 4 of
`G1-ACTION-PLAN.md` §7, which asks for the exact head, is for the G1 sign-off to decide.

| Field | Value |
|---|---|
| Candidate commit | `38c9e81456a0f38a1cc65215614e51f4655fb51a` (train 4, #1217; merged to `main` as `dfc764e2` on 25 December 2026, UTC, with the same tree) |
| Commit the full run tested | `e49ccc97766e115e2637e07e90629c618b8f833a` (the candidate and the split of the full run) |
| Full run | [51751776127](https://github.com/DavidFernee/Capstan/actions/runs/51751776127), attempt 1, 25 December 2026: success |
| Ubuntu GCC | success: `linux1` to `linux5` |
| Ubuntu Clang | success: `linux1` to `linux5` |
| macOS Clang | success: `macos1` to `macos3` |
| Unsplit full run on the candidate | [51664096184](https://github.com/DavidFernee/Capstan/actions/runs/51664096184): Ubuntu GCC and macOS Clang passed; Ubuntu Clang was stopped at GitHub's six-hour limit, so the run did not pass |
| CodeQL / formal verification (on the candidate) | success: [51664011364](https://github.com/DavidFernee/Capstan/actions/runs/51664011364), [51664011270](https://github.com/DavidFernee/Capstan/actions/runs/51664011270) |
