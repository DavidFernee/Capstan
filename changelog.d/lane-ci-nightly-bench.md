- Benchmark gate: the native backend is gated on cachegrind instruction counts (native over
  hand-written C) instead of wall time, with per-benchmark, per-compiler limits 5% above the
  measured ratio in the append-only ledger `bench/native-limits.tsv`; limits may only go down,
  and `bench/limits.py check` fails if one is raised. The nightly Linux runners install valgrind.
- Native backend: `new List<T>(n, v)` allocates its storage once (`rt_list_fill`) instead of
  pushing n times; `bench/arrays` runs about 42% fewer instructions natively.
