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

## Runs after the split (27 December 2026)

Evidence for the choice in `G1-DECISION-RECORD.md` §3c, where David chose train 6 on 27 December
2026. The run on
`e49ccc97` above stays evidence about `e49ccc97` and is not a pass on `38c9e814`.

**Commits and trees.**

| Commit | Tree | What it is |
|---|---|---|
| `38c9e81456a0f38a1cc65215614e51f4655fb51a` | `66d06d614ff5993eea44f50db9e0d203880c37a0` | train 4, the candidate until 27 December 2026 |
| `e49ccc97766e115e2637e07e90629c618b8f833a` | `384fe51c83b8753b7793fdf3c5af44cd25aa5962` | train 4 and the split; ten files differ, none in the compiler, runtime or libraries |
| `9a23d5b36892bf59d33607ccc1a8659fc1c8b9dc` | `d79d144809ff2b5acb0128ac9d03164dd9926536` | train 5 (#1354), merged as `e1577bf9` |
| `fa12dbf56aca3610e3a0a563033eb1d153fa8116` | `95f8b82c6a715e8d0b7bd6493cfc21bcfe72f8dd` | train 6 (#1370), merged as `8625c498` with the same tree; **the candidate** |

**Does the split run everything the unsplit run did?** Yes, on the two platforms where the unsplit
run finished. The pass lines in the job logs were compared, with numbers masked:

| Platform | Unsplit, `38c9e814` (run 51664096184) | Split, `e49ccc97` (run 51751776127), all parts together | Difference |
|---|---|---|---|
| Ubuntu GCC | 2,875 passed, 0 failed; 3,423 pass lines | 47 + 102 + 2,628 + 66 + 32 = 2,875 passed, 0 failed; 3,423 pass lines | three lines whose text differs: the shard checker's own description, the runner's processor name, and the list of coverage files |
| macOS Clang | 2,761 passed, 0 failed; 3,309 pass lines | 47 + 96 + 2,618 = 2,761 passed, 0 failed; 3,309 pass lines | one line: the shard checker's own description |
| Ubuntu Clang | stopped at six hours, so there is nothing to compare | 47 + 102 + 2,628 + 66 + 32 = 2,875 passed, 0 failed | the same counts as Ubuntu GCC |

`tests/unit/run_shards.py` also proves, from the text of `tests/run.sh`, that each family of parts
runs every section and every full-only step exactly once. It runs in the suite, and passed locally
at `8625c498`.

**Full runs on one exact commit.** Both dispatches ran on the exact head, with the workflow in that
commit; the logs of all thirteen parts of the train 6 run show the checkout of the commit and tree
above. The other rows are the pull requests' own runs on the same heads. GitHub runs those on the
merge of the head with `main`, which here has the same tree as the head.

| | Train 5, `9a23d5b3` | Train 6, `fa12dbf5` |
|---|---|---|
| Full dispatch | [51819811739](https://github.com/DavidFernee/Capstan/actions/runs/51819811739), attempt 1: success | [51880414391](https://github.com/DavidFernee/Capstan/actions/runs/51880414391), attempt 2: success |
| Ubuntu GCC, `linux1` to `linux5` | success | success: 47 + 103 + 2,788 + 67 + 32 = 3,037 passed, 0 failed |
| Ubuntu Clang, `linux1` to `linux5` | success | success: 47 + 103 + 2,788 + 67 + 32 = 3,037 passed, 0 failed |
| macOS Clang, `macos1` to `macos3` | success | success: 47 + 98 + 2,776 = 2,921 passed, 0 failed |
| CodeQL | [51819725258](https://github.com/DavidFernee/Capstan/actions/runs/51819725258): success | [51880404315](https://github.com/DavidFernee/Capstan/actions/runs/51880404315): success |
| Formal verification | [51819725223](https://github.com/DavidFernee/Capstan/actions/runs/51819725223): success | [51880404607](https://github.com/DavidFernee/Capstan/actions/runs/51880404607): success |
| Native systematic assurance | [51819725250](https://github.com/DavidFernee/Capstan/actions/runs/51819725250): success | [51880404611](https://github.com/DavidFernee/Capstan/actions/runs/51880404611): success |
| Native bootstrap ELF harness | [51819725219](https://github.com/DavidFernee/Capstan/actions/runs/51819725219): success | [51880404688](https://github.com/DavidFernee/Capstan/actions/runs/51880404688): success |

**Tools in the train 6 run.** Ubuntu: runner image `ubuntu-24.04`, version 20261129.29.1; gcc 13.3.0
(13.3.0-6ubuntu2~24.04.1); clang 18.1.3; GNU Make 4.3; Python 3.12.3. macOS: runner image
`macos-26-arm64`, version 20261215.0569.1; Apple clang 21.0.0 (clang-2100.1.1.101); GNU Make 3.81;
Python 3.15.3.

**Limits to record beside the train 6 run.**

1. `macos1` was cancelled in attempt 1 because GitHub had no Mac for it, and passed in attempt 2. The
   other twelve parts ran once; their results were carried into attempt 2.
2. The pull request's own `ci` run on the same commit
   ([51880404654](https://github.com/DavidFernee/Capstan/actions/runs/51880404654)) failed once in
   `quarantine_stress_child`, a test that can fail by chance, and passed on a restart. Its fix is
   draft #1420, not merged.
3. When this was written, no nightly had finished on `8625c498`, and the push run on it
   ([52007920468](https://github.com/DavidFernee/Capstan/actions/runs/52007920468)) had not started.
4. Train 6's reviews were all made by AI models, and its open proof work is tracked in #1209.
5. The full run does not cover the G2 gaps: they have no tests to run (`G2-ACCEPTANCE-MATRIX.md`).

**Artifacts of the train 6 run** (GitHub's own SHA-256 of each archive; GitHub deletes them on the date
shown):

| Artifact | Id | SHA-256 | Kept until |
|---|---|---|---|
| `g0-baseline-macos-latest-clang-macos1` | 17907491755 | `ad944140b097487fb983113af73a4518251cdf7203cf6191b68f1b20bd56dc91` | 2027-03-26 |
| `g0-baseline-macos-latest-clang-macos2` | 17892970030 | `497847be26541d1948058c8de6f9216062c9c1b0f7d3c3b7e9666696ef80bb81` | 2027-03-26 |
| `bench-results-ubuntu-latest-gcc-linux5` | 17892161990 | `ad4e3b9be27644c489a5c1a5e29bfb3b1b608feb88eaa9332250dbac4d405d6f` | 2027-03-26 |
| `coverage-evidence-ubuntu-latest-gcc` | 17891399826 | `56e1da2c5fd8077fa914aa296f070a9096612ccc6b4e495166c33ef8b57c0be4` | 2027-03-26 |
| `coverage-evidence-ubuntu-latest-clang` | 17891227493 | `b6c90ed4a1f9adce188ec601f46ecd96482959c2990d1389a236cbd34bcd8313` | 2027-03-26 |
| `bench-results-ubuntu-latest-clang-linux5` | 17890859879 | `f2fd0b32b0f77bee11f5293c7305a16c613682e6ccc6c98e32b1c9349745846e` | 2027-03-26 |
| `bench-results-macos-latest-clang-macos3` | 17890771169 | `e6740098899bd54e373b8b11db9659308dcede55d882f7d1d4ad6d6472a90005` | 2027-03-26 |
| `g0-baseline-ubuntu-latest-gcc-linux5` | 17888969533 | `47495d9489fb49e1e37fdba880466e216cf32ed184d01a355cbb10a66920aac4` | 2027-03-26 |
| `g0-baseline-ubuntu-latest-gcc-linux2` | 17888900158 | `69f995528a5dd5ec6fd4e8391a4f4e8a16da795007dc9314c9f7eb853fc4dd29` | 2027-03-26 |
| `g0-baseline-ubuntu-latest-clang-linux3` | 17888686143 | `e8f2a594cc5f72ebc6841633fb0134ebb5b71bd5269aca3d5b6fb3d40b813c2f` | 2027-03-26 |
| `g0-baseline-ubuntu-latest-clang-linux4` | 17888411212 | `d9f5edfc7b779baa613e23fc7731c633262aac1da8948b0924d460a03094798a` | 2027-03-26 |
| `g0-baseline-ubuntu-latest-clang-linux5` | 17888072112 | `8b30ad63758aeceb49dea1a08a5c90eef901010eb93e8092cb91be22bd624345` | 2027-03-26 |
| `g0-baseline-ubuntu-latest-gcc-linux1` | 17888015316 | `617486919ace219d3131965c3887f56f96f5be8282d6a5347e6380da07bf95bf` | 2027-03-26 |
| `g0-baseline-ubuntu-latest-clang-linux1` | 17887977446 | `9e189c3b3ce58e995340b082dd32a5a7c5638189c24e7541f42dd771740b1cb3` | 2027-03-26 |
| `g0-baseline-ubuntu-latest-clang-linux2` | 17887575820 | `5bfdaf9ede579ee10e33a956883731c27293f3e4ee4867942c622a1e5c78f25f` | 2027-03-26 |
| `g0-baseline-ubuntu-latest-gcc-linux4` | 17887381205 | `7a1f4beb323fd16aac511b28543e030162e00c50186c8e38b22c7b5256d4416c` | 2027-03-26 |
| `g0-baseline-macos-latest-clang-macos3` | 17887176338 | `304907c27f9af5099fa7b96a469ee1f577eb930c1bdd154c83f80a90beb6c9c2` | 2027-03-26 |
| `g0-baseline-ubuntu-latest-gcc-linux3` | 17887083636 | `f746f7164d65ad8bdf3fcdb39414fcfcba700e15ad9ca0075ae476cd1e87d1a9` | 2027-03-26 |
