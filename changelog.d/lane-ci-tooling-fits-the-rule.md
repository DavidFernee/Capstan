- Benchmark gate: no longer uses valgrind, which cannot run a Capstan program now that ASLR and
  DEP are mandatory (decision 12 of 15 December 2026). `bench/run.sh` (`bench/gate.py`) gates
  Capstan's own deterministic counters (bytes allocated, minor and full collections and the peak
  heap, from `CAPSTAN_GC_STATS` with a fixed heap limit, whose line must be the whole of standard
  error) and the native code size (`code_bytes`, less an empty program's) per benchmark and
  backend against the append-only ledger `bench/counter-limits.tsv`, whose limits may only go down
  (5% above a byte count, n + n // 20 for a collection count); every run must give the same
  figures. Wall time is reported as the median of five runs with its median absolute deviation,
  written to `build/bench-results.tsv` (kept by the nightly) and compared by hand with
  `BENCH_BASELINE`, never gated; the C backend keeps its 5x C limit. The compiler's own work
  compiling itself is reported. `bench/native-limits.tsv` (cachegrind) is removed, and CI no
  longer installs valgrind.
