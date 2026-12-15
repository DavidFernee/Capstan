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

- **What is gated.** `bench/run.sh` (`bench/gate.py`, run by `tests/run.sh --full`, nightly) builds each benchmark with the C backend (`bin/capstan build`) and the native backend (`bin/capstan native --x64`) and runs it with `CAPSTAN_GC_STATS=1` and `CAPSTAN_MAX_HEAP=1G`. The collector's figures — bytes allocated, minor collections, full collections — depend only on the program, the compiler, the runtime and (for the C backend, whose collector scans the stack conservatively) the C compiler family, never on the machine, its load or address randomisation. Each run must give the same figures, or the gate fails.
- **Executed instructions, exactly (native).** The gate also builds each benchmark with `bin/capstan native --x64 --count-instructions` (NATIVE-BACKEND.md, "Counting executed instructions") and runs it with exactly the environment `CAPSTAN_MAX_HEAP=1G` and nothing else. The instrumented image reports every instruction it executed in its own image, the runtime and the collector included, as single-stepping counts them; its standard error must be exactly the one line `count: instructions=N`, so a program cannot print a figure of its own, and every run must give the same N. The figure does not depend on the machine, its load, the C compiler or ASLR, so it is gated like the collector's counters, as the `instructions` counter of the `native` backend. It takes the place of the cachegrind instruction ratio with a stricter measure: an absolute count, not a ratio to C, and exact rather than simulated.
- **Each limit is 5% above the figure measured when it was set** (for `instructions`, `n + n // 20`: an exact count needs no rounding up), rounded up to a whole number, per benchmark, backend (`native`, `c-gcc`, `c-clang`) and counter, in `bench/counter-limits.tsv`, an append-only ledger with the date and commit of each measurement. Only Linux is gated; other systems report the counters.
- **Limits only go down**, by the rules of the earlier ledger: `bench/limits.py check`, run by `tests/run.sh` on every pull request, refuses an edited or removed row, a raised limit, a limit that does not follow from its figure, a missing counter and an unreadable base (`tests/unit/bench_limits.py`). Raising a limit is David's decision, not an agent's.
- **A count is taken only from a correct run**: status 0, exactly the hand-written C program's output, and one well-formed `gc:` line (`tests/unit/bench_gate.py` shows a crash, a failing run, wrong output, a missing or malformed line and counters that vary between runs refused). A program refused by the start-up check (status 104) is a failure, never a measurement.
- **Wall time is reported, not gated**: the median of `RUNS` runs (default 5) with the median absolute deviation (MAD) as a share of it, for the C program and both backends. Results go to `build/bench-results.tsv`, which the nightly keeps as an artifact; with `BENCH_BASELINE` naming an earlier file, a median that moved by more than the larger of 10% and three MADs is listed as a note. The C backend keeps its long-standing limit of 5× C (`MAX_RATIO`), on medians.
- **Compiler work is reported, not gated**: the same counters and the median wall time of `build/capstanc` compiling the compiler to C and natively. The compiler's source grows with every change to it, so a limit would be a moving target.

**What the change loses, and what the instruction count restores.** The cachegrind gate measured the native code's instructions against C's; the collector's counters measure the work the runtime does, so a regression in the code the native backend emits that allocates nothing more — worse register use, a lost check elimination, a slower call sequence — moves none of them (`fib` and `calls` allocate almost nothing). The `instructions` counter catches exactly those regressions again: every instruction the emitted code executes is counted. What is still not gated is the comparison with C: the old limits were ratios to the C program's count, which the native count no longer needs, since it does not move with the C toolchain. The instruction counts of 15 December 2026 (below) are the native backend's new starting point; an optimisation stage that lowers them appends rows to the ledger. Hardware counts can still be taken outside the gate with `perf stat -e instructions:u` where the machine exposes them (GitHub's hosted runners do not). An allocation count (objects, not bytes) is not yet printed by either runtime; the gate adds it when they do.

The native instruction counts measured on 15 December 2026 (the first `instructions` rows of `bench/counter-limits.tsv`; a `rep` string instruction counts once per iteration):

| Benchmark | Instructions | Limit |
|---|---|---|
| alloc | 8,273,483,108 | 8,687,157,263 |
| arrays | 606,194,888 | 636,504,632 |
| arrays_push | 1,051,192,264 | 1,103,751,877 |
| calls | 2,248,162,278 | 2,360,570,391 |
| fib | 1,015,279,273 | 1,066,043,236 |
| strings | 18,266,211,069 | 19,179,521,622 |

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
