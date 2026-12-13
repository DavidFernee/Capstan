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
