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

Each stage is measured against GCC on `bench/`, with cachegrind instruction counts and wall time. The expected outcome is about 1.5–2× C natively, from 3.4–14× C on 10 December 2026. This is an estimate until it is measured.

## Rules the track keeps

- **No check is removed unless it is proved.** Every removal goes through the range prover, with the soundness tests the C backend already uses.
- **The native backend's purpose is unchanged:** Capstan builds itself without trusting a C compiler. Every stage keeps the self-compile fixpoint and agreement between native and C.
- **Algorithms, not GCC's source.** The optimisations are published algorithms (SSA construction, linear-scan allocation, value numbering, loop-invariant motion, inlining), implemented in Capstan and sized to it. GCC is used as a reference: the yardstick for speed, a differential oracle for correctness, and a source of example output for slow loops. Its code is not copied: GCC is GPLv3, and its optimiser is far larger than this backend should be.

## The native benchmark gate: instruction counts, tightened at each stage

**Decided by David on 13 December 2026** ("Let's tighten as the optimisation stages land"), after the nightly run failed the native wall-time limits on `arrays` and `arrays_push` with no change to the native code: the limits had been set from wall times on a heavily loaded machine, where memory stalls hid most of the gap, and GitHub's runners showed the full instruction ratio.

- **The native backend is gated on instruction counts.** `bench/run.sh` (run by `tests/run.sh --full`, nightly) measures each benchmark with cachegrind and compares the native program's Ir with the hand-written C program's (`-O2`, the runner's `$CC`). Instruction counts do not depend on the machine or its load. The nightly Linux runners install valgrind for it.
- **Each limit is 5% above the ratio measured when it was set**, rounded up to a hundredth, per benchmark and per C compiler family (gcc, clang). The limits are in `bench/native-limits.tsv`, an append-only ledger with the date and commit of each measurement.
- **Limits only go down.** When a stage (O1–O5) lands, it adds rows with the new, lower ratios. A row is never edited or removed and a limit is never raised. `bench/limits.py check`, run by `tests/run.sh` on every pull request, enforces this: the ledger at the merge base with main must be an exact prefix of the new one, no row may raise the limit in force, and each row must match its own counts; it fails if the base cannot be read. `tests/unit/bench_limits.py` shows that an edited row, a deleted row, a raised limit and an unreadable base are refused. A toolchain update that changes the C side's count is not a reason to raise a limit: that is David's decision, not an agent's. The nightly's Linux jobs run on a pinned `ubuntu-24.04` for this reason.
- **A count is taken only from a correct run.** Under valgrind, the program must exit with status 0 and print exactly the expected output, or the benchmark fails; the gate checks this on a crashing program, a failing one and a wrong one before it measures anything.
- **The C backend's gate is unchanged:** wall time, 5× C (`MAX_RATIO`).

Limits set on 13 December 2026 at e33c3eb8 (main 7ae7d008, with the generational collector, plus `new List<T>(n, v)` made in one allocation), Ubuntu 24.04, gcc 13.3.0, clang 18.1.3:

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
