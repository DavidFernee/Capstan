# Decisions of 15 December 2026

David Fernée made these decisions in his conversation with the Claude review session on
15 December 2026 (times are Melbourne, UTC+11). Each is recorded here in the same turn.

1. **Merge #1143 now; close the storing-helper gap in an immediate follow-up** (09:02). The
   follow-up is #1155, stacked on #1143.
2. **The review session may reduce the native compiler's peak heap** (10:54), keeping the
   64 MiB self-compilation budget (N5).
3. **The 64 MiB N5 budget stays for now** (13:09). The production ceiling is decided after the
   native compiler's heap profile is measured. The proposal is a reviewed ceiling with headroom,
   plus a per-pull-request check against regressions.
4. **ASLR and DEP are mandatory** (13:32): "Capstan cannot run without ASLR or DEP, nor any
   compiled programs." This applies to the toolchain and to every program it compiles, on every
   supported platform. Enforcement makes running without them inexpressible: a program never
   runs with address-space randomisation turned off or with any memory both writable and
   executable.
   - The ASLR-off runs used earlier to diagnose the generational heap-limit flake were
     diagnostic only. Under this decision such a run is refused at start-up.
5. **A library without DEP can never be called by a Capstan executable** (13:34). No library
   that asks for an executable stack or has a writable and executable segment is loaded, linked
   or called. This covers the system libraries a program is linked against now, and any library
   loading the language gains later.
6. **Full randomisation or no Capstan** (13:59). On Linux, `/proc/sys/kernel/randomize_va_space`
   must be 2. At 1 the heap is not randomised, so a program refuses to run there, as it does at 0.
7. **The merge train runs as a GitHub Action** (15:01). The workflow (#1164) acts with a
   fine-grained token of DavidFernee held as an environment secret, `MERGE_TRAIN_TOKEN`, in an
   environment `merge-train` limited to `main`. Once David has created them, together with a
   ruleset on `main` that blocks force-pushes and deletion, #1164 is merged directly after an
   independent review (a workflow change cannot ride a train). From then on, sessions run the
   tool only with `--dry-run`.
8. **Approvals keep their meaning** (19:56). A pull request stays approved when its head is the
   approved commit plus clean merges of main. The train runs the full CI on the merged result.

Decisions 9–12 come from the independent review of the ASLR and DEP pull requests
(#1160–#1162). David accepted the review session's recommendations at 19:56, on the ground that
the language is more secure and robust as a result. These restrictions govern how a program is
run and inspected, not what it can express.

9. **Someone who controls the environment is in scope.** A library injected with `LD_PRELOAD`,
   `LD_AUDIT` or `DYLD_INSERT_LIBRARIES` runs before the start-up check and can defeat it, so:
   - on Linux, Capstan programs are static position-independent executables (static-pie, built
     against musl), with no dynamic loader, so nothing can be preloaded and no library is ever
     loaded;
   - on macOS, programs use the hardened runtime, under which dyld ignores injected libraries.
10. **Native executables become position-independent next.** Their code and data load at fixed
    addresses (spec Annex E.1.2). That is recorded as a deviation until it is fixed, and making
    them position-independent is the native backend's next priority, ahead of the performance
    work.
11. **A route with no start-up check produces no program.** The CCAM `capstan native` route and
    `--direct` refuse to produce an executable until their runtime has the check.
12. **No switch turns the check off; the tools fit the rule.**
    - Valgrind cannot run a Capstan program, because its code cache is writable and executable.
      The nightly instruction-count gate is replaced by Capstan's own deterministic counters
      (allocations, collections) and timed runs.
    - `capstan debug` starts gdb with randomisation left on, and `capstan profile` wraps `perf`.
    - Every refusal message says how to fix the environment.
13. **Exact executed-instruction counting** (22:01). Valgrind's instruction count is lost under
    decision 12, and it is not given up: the native backend gains an instrumented build that
    counts every executed instruction of the program's own code exactly, with ASLR and DEP on and
    no writable-and-executable memory. Benchmark instruction counts are gated with limits that
    may only go down. Whether the C backend can be counted exactly is assessed separately.
14. **lldb without pre-opened directories** (22:03). Under lldb, `capstan debug` cannot pass
    the launcher's pre-opened directories, so the program gets none. That fails closed and is
    accepted, with a message saying so.
15. **macOS debug builds may be debugged** (22:03). Debug builds made by `capstan debug`, and
    only those, carry the `com.apple.security.get-task-allow` entitlement, so that lldb can
    attach to a program signed with the hardened runtime. `capstan build` never adds it.
16. **The merge train stays a hand-run tool** (22:39). This replaces decision 7: the GitHub
    Action (#1164) and its cache hardening (#1174) are closed, with their branches kept. No token,
    environment or variable is created. The approval fix (#1169) goes ahead, because hand runs use
    it too.

## 20 December 2026

17. **The CCAM runtime gets the start-up check now** (09:31). Decision 11 is met by closing the
    gap, not by an exception: the CCAM `capstan native` route and `--direct` run the same start-up
    check before any program code, with the same refusals and messages, and the post-link check
    holds their output to the same rules. No route, released or test-only, produces a program
    without the check. Annex E.1.3 is removed when this lands.
18. **The nightly is never made red again** (09:38). A change lands on main only after passing
    exactly what the nightly runs: the full suite (`tests/run.sh --full`) on Linux with gcc, Linux
    with clang, and macOS with clang. Trains run those jobs and land only when they are green on
    the train's exact head; a direct merge needs the same. The PRs already in flight land once the
    nightly is green again and this guard is in place (09:37).
19. **No build mode weakens a protection** (09:43). Instruction-counting builds keep the random
    per-process map key that resists hash flooding (CWE-407); benchmarks are written so that their
    counts stay exact with it. The same holds for every build mode, released or not.
20. **An out-of-range exit status is a fixed trap** (13:34). When `main` returns a status outside
    0..255, the program stops with status 101, a fixed message ("main returned an exit status
    outside 0..255"; for `exit()`, "exit status outside 0..255", as the C runtime already gives) and
    CWE-681, on every route: the C runtime, the native backend and CCAM (G2-17 of
    `docs/proposals/CCAM-V02-M-AMENDMENT-1.md`, and `CCAM-V02-MANAGED.md`). This replaces the
    wording of decision 2 of 14 December ("check_failed with that diagnostic"): a program never
    chooses its own failure message.
21. **Seachest's secret registry has a fixed allowance per session** (13:34). Each session on a
    module handle gets its own fixed, documented allowance of secrets. A session that reaches it is
    refused (fail closed) with a message naming the limit and how to free secrets, and other
    sessions are unaffected. The registry's overall cap of 65,536 stays, so total memory remains
    bounded. No program can change either limit. This applies to #1128 and the implicit-flow work
    that follows it.
22. **Merging comes first** (14:46–14:48). The open pull requests are landed in a chain of
    integration trains, one per major area, each built on the one before and landed only when the
    full nightly suite is green on its exact head (decision 18): nightly fixes; housekeeping;
    ASLR and DEP with the developer tooling; CCAM; implicit flow. Fixes are made in the member pull
    request and re-reviewed, never only in the integration branch. Concurrent development stops
    until the queue is merged; only fixes that unblock a merge continue. Development resumes
    afterwards on a develop-and-merge footing, so work does not wait unmerged again.
