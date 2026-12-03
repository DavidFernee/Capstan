- `seachest_clock_ns()` reads macOS's raw uptime clock (nanoseconds in the hardware counter's
  roughly 41.7 ns ticks) instead of `CLOCK_MONOTONIC`, which counts whole microseconds there. NIST's
  tool gave every candidate jitter source under 0.4 bits per sample on GitHub's Apple-silicon
  runners with the old clock.
