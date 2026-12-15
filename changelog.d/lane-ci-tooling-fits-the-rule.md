- Benchmark gate: no longer uses valgrind, which cannot run a Capstan program now that ASLR and
  DEP are mandatory (decision 12 of 15 December 2026). `bench/run.sh` (`bench/gate.py`) gates
  Capstan's own deterministic counters (bytes allocated, minor and full collections, from
  `CAPSTAN_GC_STATS` with a fixed heap limit) per benchmark and backend against the append-only
  ledger `bench/counter-limits.tsv`, whose limits may only go down; every run must give the same
  figures. Wall time is reported as the median of five runs with its median absolute deviation,
  written to `build/bench-results.tsv` (kept by the nightly) and compared with `BENCH_BASELINE`
  as notes, not gated; the C backend keeps its 5x C limit. The compiler's own work compiling
  itself is reported. `bench/native-limits.tsv` (cachegrind) is removed, and CI no longer
  installs valgrind.
