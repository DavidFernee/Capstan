- Seachest has its own entropy source (route B of `docs/seachest/ENTROPY.md`): a CPU-jitter
  noise source (`lib/seachest/jitter.cap`) feeds the SP 800-90B health tests and SHA-512
  conditioning that seed the HMAC_DRBG. The operating system's randomness is mixed into the
  personalisation string, uncredited. It re-lands #804 (reverted by #810), repaired:
  - the walk covers 16 MiB, larger than the last-level cache, for at least 1,024 steps; NIST's
    SP 800-90B tool gave it 5.5 to 7.3 bits per sample on GitHub's AMD EPYC runners, against
    0.29 to 0.58 for #804's 64 KiB / 64-step walk;
  - calibration measures the clock's quantum, lengthens the walk until 2,048 samples show no
    value more than 1/32 of the time and no run of 5, or refuses to start, and the module fails
    closed with no fallback;
  - calibration runs once per process: the first source keeps its walk length in a write-once,
    Seachest-only word (`seachest_jitter_steps`, CWE-284 elsewhere, cleared at native start-up);
  - samples are taken back to back after a fresh clock read and a discarded sample, and the
    per-sample functions are private, so no code can use the source as a timer (CWE-208).
  `tests/seachest/jitter/check.py` requires 50 fresh starts of the module to succeed, and tests
  calibration against simulated 2 ns, 100 ns, 2 ms and frozen clocks. The embedded copy groups
  eight source lines per literal, so the compiler still compiles itself within N5's 64 MiB.
  Each handle and each `hash_password()` call holds a 16 MiB working set (GUIDE.md, Limits);
  `seachest_zeroise()` releases a handle's.
