- Seachest has its own entropy source (route B of `docs/seachest/ENTROPY.md`): a CPU-jitter
  noise source (`lib/seachest/jitter.cap`) feeds the SP 800-90B health tests and SHA-512
  conditioning that seed the HMAC_DRBG; the operating system's randomness is mixed into the
  personalisation string, uncredited. NIST's SP800-90B_EntropyAssessment gave 3.58 bits per
  sample (non-IID and restart tests); the module uses H = 3. `tests/seachest/jitter/` holds
  the capture tools and a CI check of the health tests on real samples.
- Seachest's jitter source is calibrated to the timer: each source measures the clock's quantum,
  then lengthens its walk until samples are spread enough, or refuses to start. The module then
  fails closed, with no fallback. One calibrated source is kept per module handle and per builtin
  call. Samples are taken back to back after a fresh clock read and a discarded sample, and the
  per-sample functions are private, so no code can use the source as a timer (CWE-208; case 10
  in `tests/unit/seachest_builtins_integrity.py`). `tests/seachest/jitter/check.py` tests
  calibration against simulated 100 ns, 2 ms and frozen clocks.
