# CI scope V0.1: what CI does not run, and where each piece belongs

Status: proposal. Nothing here is implemented.

Agents working locally keep reporting parts of the suite as "not run". This note checks each one
against the workflows on `main` at 3eec1bb5 and against the logs of the push run on `main` for
0ecd14dc (9 December 2026), and recommends where each belongs: every pull request, the merge train
only, or the nightly run.

## How CI is laid out today

| Event | Platforms for `ci`, `portable-assurance`, `anchor-smoke` | Suite |
|---|---|---|
| Ordinary pull request | ubuntu-latest/gcc | `tests/run.sh` in shards; generated reports deferred |
| Merge-train pull request (`train/*`) | ubuntu-latest/gcc, ubuntu-latest/clang, macos-latest/clang | `tests/run.sh` in shards; generated reports checked |
| Push to `main` | all three (`ci` only: the other two workflows have no push trigger) | as the train |
| Nightly (`schedule`, `ci` only) | all three | `tests/run.sh --full`, as shards (`linux1` to `linux5`, `macos1` to `macos3`) |
| Release tag | `release.yml` | `tests/run.sh --full` |

Costs below are runner-minutes measured from 7 to 9 December 2026 (2,245 workflow runs). One
shard-set of the standard suite costs about 88 runner-minutes on ubuntu-latest/gcc, 88 on
ubuntu-latest/clang and 82 on macos-latest.

## What agents report as not run, checked

These four do run in CI. They are reported as not run locally because the agents' machines lack
the tools, not because CI skips them.

| Item | Finding | Cost |
|---|---|---|
| Sanitisers (ASan + UBSan) | Run on every platform CI tests, in the `sanitizers`, `lsp`, Shroud, net, Shackle and `std/fs` sections. Ordinary pull requests run them with gcc only; clang's sanitisers run on the train. | `sanitizers` section: 2.4 to 3.1 min |
| Portability at -O0, -O2 and -O3 | Runs on every platform: 110 programs. On Linux with gcc and clang both, whichever `CC` is. On macOS with "clang gcc", but `gcc` there is Apple clang under another name, so macOS compares clang with itself. | 3.2 to 4.8 min |
| GC stress | Runs on every platform (`gc` section, and `CAPSTAN_GC_STRESS` in the sanitiser stanzas). Only the Wayland host's `--gc-stress` is `--full` only. | `gc` section: 1.4 to 2.2 min |
| Language-server fuzz | Runs on every platform: 40 sessions, and 20 more under the sanitisers. The 1,000-session campaign is `--full` only. | `lsp` section: 0.8 to 1.0 min |

## What CI does not run

| # | Item | Evidence | Recommendation | Cost |
|---|---|---|---|---|
| 1 | The `--full` additions: coverage floors, compiler mutation, the benchmark gate, the long fuzz campaigns (1,000 differential programs, 50,000 mutations, 1,000 language-server sessions, 30 formatter rounds), the library-by-library HOL replay of theorems 1 to 6 and Wayland under GC stress | Only the nightly and a release run them. The nightly has not passed since at least 26 November: 10 failures and 2 cancellations in the last 12. On 8 December both Linux jobs failed in `coverage` and `compiler mutation` ("the compiler's own sources no longer pass --strict --release"). So these checks have in effect not gated anything for two weeks. | Nightly, as now, but treat a red nightly as a blocker: the session that merges opens an issue for it and trains stop until it is green or the failure is understood. Coverage and mutation are deterministic enough to add to the train later if the nightly keeps being ignored. | 2.4 to 2.6 hours per Linux job, about 67 min on macOS: roughly 370 runner-minutes a night |
| 2 | HTML context oracle and typed-HTML oracle (CWE-79 differential test against html5lib) | "not run: html5lib is not installed" on all three platforms, in every run. No workflow installs it. With `VNU_JAR` unset, vnu.jar validation is never run either. | Every pull request: install the pinned `html5lib==1.1` with `--require-hashes`, as `supply-chain` does for its packages. vnu.jar: nightly. | Estimated under 1 min a job (400 and 200 generated cases); not measured, since it has never run |
| 3 | clang on Linux, and macOS, for ordinary pull requests | By design since #740: only trains, pushes and the nightly run them. Every commit on `main` has passed all three through its train. | Keep on the train only. Moving either to every pull request would add about 85 runner-minutes to each of roughly 90 pull-request runs a day, with the Linux runners already saturated. | 88 (Linux clang) and 82 (macOS) runner-minutes a run |
| 4 | Native backend tests anywhere but Linux x86-64 | The macOS `native` shard runs 6 of 54 checks in about 1 minute ("native backend tests run on Linux x86-64"); Seachest's native builds, the net tests, inbound descriptors and the Wayland host are likewise Linux only. There is no Linux AArch64 runner. | No change while the backend targets x86-64 only. When the ARM64 backend produces executables, add `ubuntu-24.04-arm` to the train's platforms, not to ordinary pull requests. | An AArch64 `native` shard would be about 22 min |
| 5 | gcc on macOS | Not installed: `gcc` is Apple clang. | Nightly, if wanted at all: install GNU gcc with Homebrew and set `CC` to it in one extra nightly job. Low value: gcc is covered on Linux. | About 80 runner-minutes on macOS |
| 6 | Helm H0-C boot inside `tests/run.sh` | Deferred in the suite on every platform ("qemu-system-x86_64 is not installed"). The separate `Helm boot` workflow installs QEMU and runs it on every pull request and push, on ubuntu-24.04 only. | No change. | `Helm boot`: 1.5 min |
| 7 | Shroud keyboard checks that need system files | Linux: "X11 keysym headers not installed: generated-table check skipped", and "installed Compose file differs from the one the table was generated from: freshness and libxkbcommon comparison skipped". macOS: libxkbcommon is not installed, so the differential comparison is skipped; golden digests are still checked. | Train only, on ubuntu-latest: install the X11 keysym headers and a pinned Compose file. Until then these lines should be counted as not run, not as passes: they are printed inside a `pass` line today. | Estimated under 1 min |
| 8 | `seachest zeroise` and Seachest's native builds on macOS | "not run (reads /proc; Linux on x86-64 or AArch64 only)", inside a `pass` line. | No change in scope; report it as not run instead of pass. | none |
| 9 | Workflows with path filters (`anchor-smoke`, `native-bootstrap-audit`, `native-memory-lifecycle`, the three media workflows) | They run only when a pull request touches their paths. A train runs them when any member does. | No change: each tests files that nothing outside its paths affects, except `anchor-smoke`, whose paths already include the compiler, runtime and Shroud. | 1 to 3 min each |
| 10 | Pushes to `main` for `portable-assurance`, `test-integrity` and `anchor-smoke` | These have no `push` trigger, though their comments say pushes run all three platforms. The train's run on the same commit covers it, since the train is merged at the tested head. | No change; correct the comments. | none |
| 11 | Windows, and any C compiler other than gcc and clang | No job. | Out of scope until a port is planned. | n/a |
| 12 | Entropy assessment of the jitter source (`seachest-entropy`) | Weekly and by hand, by design: evidence, not a gate. | No change. | 16 capture jobs of up to 60 min, weekly |

## Recommended order

1. Make the nightly green and keep it green (item 1). Apart from a release, it is the only place
   coverage, compiler mutation, the benchmark gate and the long fuzz campaigns run, and it has been
   red for two weeks.
2. Install html5lib in the `ci` test job (item 2): the cheapest real gap, and it is a security
   check (CWE-79).
3. Stop printing skipped checks inside `pass` lines (items 7 and 8), so that a log search for
   "not run" finds every one.
4. Leave the platform split as it is (items 3 to 5).
