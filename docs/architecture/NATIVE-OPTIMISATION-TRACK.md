# Native optimisation track: decision record

**Status:** decided by David on 11 December 2026. This document records the decision and the plan; no part of it is implemented yet.

**Amended 13 December 2026** ([DECISIONS-2026-12-13](DECISIONS-2026-12-13.md), decision 1): the native backend is first moved onto validated CCAM v0.2-M (RFC Amendment 1, §21.3 steps 1–3). Stage O1 builds its SSA form only from validated CCAM, as RFC §3.4 requires, and starts after §21.3 step 3.

## Decision

1. **Performance work gets its own track, separate from the version milestones.** It runs alongside the concurrency, termination and standard-library work toward 1.0.
2. **The C backend's last two benchmarks come first, as part of v0.4.**
   - `calls` (1.26× C): a bound on what a function returns, inferred or written as a contract, so that the final overflow check on a sum of recursive results can be proved.
   - `strings` (1.39× C): fewer allocations in each iteration. Substrings are made without copying, and a key's hash is reused. SipHash stays, because it keeps hash maps resistant to flooding.
   - The aim is every benchmark within 20% of C on the C backend.
3. **The native backend is optimised in stages, starting on 13 December 2026.**

| Stage | Work | Gate before it merges |
|---|---|---|
| O1 | An SSA intermediate form between the checked program and native code generation | Native self-compile fixpoint; native and C agree on every test |
| O2 | A linear-scan register allocator | As O1, plus a proof or exhaustive check of the allocator |
| O3 | The range prover's results used by native code generation | The C backend's prover soundness tests, run natively |
| O4 | A cheaper calling convention, and inlining of small functions and runtime helpers | Stack-limit and collector-root safety tests |
| O5 | Packed `List<bool>`, and unboxed `int?`/`bool?` across calls | Collector verify mode (`CAPSTAN_GC_GEN_VERIFY`) |

Each stage is measured against GCC on `bench/`, with Capstan's own allocation and collection counters and wall time (cachegrind instruction counts until 15 December 2026; see below). The expected outcome is about 1.5–2× C natively, from 3.4–14× C on 10 December 2026. This is an estimate until it is measured.

## Rules the track keeps

- **No check is removed unless it is proved.** Every removal goes through the range prover, with the soundness tests the C backend already uses.
- **The native backend's purpose is unchanged:** Capstan builds itself without trusting a C compiler. Every stage keeps the self-compile fixpoint and agreement between native and C.
- **Algorithms, not GCC's source.** The optimisations are published algorithms (SSA construction, linear-scan allocation, value numbering, loop-invariant motion, inlining), implemented in Capstan and sized to it. GCC is used as a reference: the yardstick for speed, a differential oracle for correctness, and a source of example output for slow loops. Its code is not copied: GCC is GPLv3, and its optimiser is far larger than this backend should be.

## The benchmark gate: Capstan's own counters, tightened as stages land

**Decided by David on 15 December 2026** (decision 12, `docs/architecture/DECISIONS-2026-12-15.md`): ASLR and DEP are mandatory and no switch turns the start-up check off; the tools fit the rule. Valgrind cannot run a Capstan program, because its code cache is writable and executable, so the cachegrind gate below was replaced by Capstan's own deterministic counters and timed runs.

- **What is gated.** `bench/run.sh` (`bench/gate.py`, run by `tests/run.sh --full`, nightly) builds each benchmark with the C backend (`bin/capstan build`) and the native backend (`bin/capstan native --x64`) and runs it with `CAPSTAN_GC_STATS=1` and `CAPSTAN_MAX_HEAP=1G`. From the collector's statistics line it gates bytes allocated, minor collections, full collections and the peak heap. These depend only on the program, the compiler, the runtime and (for the C backend, whose collector scans the stack conservatively) the C compiler family, never on the machine, its load or address randomisation. Each run must give the same figures, or the gate fails. Standard error must be exactly one runtime's statistics line, in that runtime's field order, so a program cannot add or forge one.
- **Native code size, gated.** `code_bytes` is the executable segment of the benchmark's native executable less that of an empty program (`bench/base/empty.cap`), so the shared runtime cancels out. Native images are reproducible byte for byte, so it is exact.
- **Executed instructions, gated exactly (native).** Decision 13: the gate also builds each benchmark with `bin/capstan native --x64 --count-instructions` (NATIVE-BACKEND.md, "Counting executed instructions") and runs it with exactly the environment `CAPSTAN_MAX_HEAP=1G` and nothing else. The instrumented image reports every instruction it executed in its own image, the runtime and the collector included, as single-stepping the plain image counts them (a `rep` string instruction once per iteration), with ASLR and DEP on. Its standard error must be exactly the one line `count: instructions=N`, so a program cannot add or forge one, and every run must give the same N. It does not depend on the machine, its load, the C compiler or ASLR, and is gated as the `native` backend's `instructions` counter, with the collection counts' margin, n + n // 20.
- **Limits** are per benchmark, backend (`native`; `c-gcc` or `c-clang`, the family of the compiler that built the C-backend executable, read from its `.comment` section) and counter, in `bench/counter-limits.tsv`, an append-only ledger with the date and commit of each measurement. A byte count's limit is 5% above the figure, rounded up. A collection count's limit, and the instruction count's, is n + n // 20, which is exact below 20: one more full collection than measured is a regression, not noise. Only Linux is gated; other systems report the counters.
- **Limits only go down**, by the rules of the earlier ledger: `bench/limits.py check`, run by `tests/run.sh` on every pull request, refuses an edited or removed row, a raised limit, a limit that does not follow from its figure, a missing counter, a counter its backend lacks, and an unreadable base (`tests/unit/bench_limits.py`). Raising a limit is David's decision, not an agent's.
- **A count is taken only from a correct run**: status 0, exactly the hand-written C program's output, and the statistics line as the whole of standard error. `tests/unit/bench_gate.py` shows each of these refused: a crash, a failing run, wrong output, a missing, doubled, surrounded, forged, reordered or malformed line, and counters that vary between runs. A program refused by the start-up check (status 104) is a failure, never a measurement.
- **Wall time is reported, not gated**: the median of `RUNS` runs (default 5), with the median absolute deviation (MAD) as a share of it, for the C program and both backends. Results go to `build/bench-results.tsv`, which the nightly keeps as an artifact. Comparing two runs is manual: download an earlier night's artifact and name it in `BENCH_BASELINE`. A median that moved by more than the larger of 10% and three MADs is then listed as a note. The C backend keeps its long-standing limit of 5× C (`MAX_RATIO`), on medians.
- **Compiler work** is measured with the native-built compiler (its collector is precise) compiling the compiler to C and natively, from the same starting state each time. Its figures are not compared with limits, because the compiler's source grows with every change, but they must agree in every run.
- **No unmeasured variation in the C backend.** The C runtime's collector scans the stack conservatively, so the garbage it keeps can vary slightly between runs, and `minor`, `full` and `peak_heap` depend on it. Each C-backend program is therefore also run `COUNTER_RUNS` more times (default 30), untimed, and its gated figures must be the same every time. Measured on 20 December 2026: 200 runs of each C benchmark with gcc and with clang gave identical gated figures; only the ungated `live` moved, by 16 to 32 bytes.

**What the change loses, and what the instruction count restores.** The cachegrind gate measured the instructions the native code executes against C's. The collector counters measure the work the runtime does, and `code_bytes` measures the code emitted, not how often it runs: a regression that leaves both unchanged, such as code of the same size moved into a hot loop, worse register use or a slower call sequence, would go ungated, and `fib` and `calls` allocate almost nothing. The `instructions` counter closes that gap: every instruction the emitted code executes is counted, exactly. What is no longer gated is the comparison with C: the old limits were ratios to the C program's count; the native count is absolute and does not move with the C toolchain. Hardware counts can still be taken by hand with `perf stat -e instructions:u`, where the machine exposes them (GitHub's hosted runners do not). An allocation count (objects, not bytes) is not yet printed by either runtime; the gate adds it when they do.

The native instruction counts measured on 15 December 2026, the first `instructions` rows of `bench/counter-limits.tsv` and the native backend's new starting point (an optimisation stage that lowers them appends rows):

| Benchmark | Instructions | Limit |
|---|---|---|
| alloc | 8,273,483,108 | 8,687,157,263 |
| arrays | 606,194,888 | 636,504,632 |
| arrays_push | 1,051,192,264 | 1,103,751,877 |
| calls | 2,248,162,278 | 2,360,570,391 |
| fib | 1,015,279,273 | 1,066,043,236 |
| strings | 18,266,211,069 | 19,179,521,622 |

`strings` was rewritten on 20 December 2026 (decision 19): a counting build keeps the map's random per-process hash key, so a benchmark that uses `Map` has no exact count. It now compares each word with a table indexed by number, and its rows were measured again: 5,850,226,652 instructions, limit 6,142,737,984.

The cachegrind limits in force until 15 December 2026, set on 13 December 2026 at e33c3eb8 (Ubuntu 24.04, gcc 13.3.0, clang 18.1.3), are kept here as the record of the native backend's starting point:

| Benchmark | Ir ratio, gcc | Limit, gcc | Ir ratio, clang | Limit, clang |
|---|---|---|---|---|
| alloc | 7.068 | 7.43 | 6.526 | 6.86 |
| arrays | 8.477 | 8.91 | 6.548 | 6.88 |
| arrays_push | 14.662 | 15.40 | 11.326 | 11.90 |
| calls | 4.007 | 4.21 | 3.260 | 3.43 |
| fib | 3.395 | 3.57 | 3.369 | 3.54 |
| strings | 13.457 | 14.13 | 13.454 | 14.13 |

## Context

The benchmark study of 10 December 2026, together with #1063, showed these results:

- **C backend:** `alloc`, `fib` and `arrays` are within 20% of C; `strings` is at 1.39× and `calls` at 1.26×.
- **Native backend:** 3.4–14× C.

The native backend's costs are listed in `compiler/native.cap`:

- stack-machine code with no register allocation;
- no use of the range analysis;
- 70 instructions of overhead per call, against C's 17.5;
- runtime helpers that are not inlined;
- 8 bytes per `List<bool>` element.
