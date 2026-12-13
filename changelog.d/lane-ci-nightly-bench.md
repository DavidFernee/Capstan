- Benchmark gate: the native backend is gated on cachegrind instruction counts (native over
  hand-written C) instead of wall time, with per-benchmark, per-compiler limits 5% above the
  measured ratio in the append-only ledger `bench/native-limits.tsv`; limits may only go down.
  `bench/limits.py check` refuses an edited or deleted row (against the ledger at the merge base
  with main) and a raised limit. A count is taken only from a run that exits 0 with the expected
  output. The nightly Linux jobs run on ubuntu-24.04 and install valgrind, as do release builds.
- Native backend: `new List<T>(n, v)` allocates its storage once (`rt_list_fill`) instead of
  pushing n times, and checks the size again itself; `bench/arrays` runs about 42% fewer
  instructions natively.
