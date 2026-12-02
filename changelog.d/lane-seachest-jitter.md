- Seachest has its own entropy source (route B of `docs/seachest/ENTROPY.md`): a CPU-jitter
  noise source (`lib/seachest/jitter.cap`) feeds the SP 800-90B health tests and SHA-512
  conditioning that seed the HMAC_DRBG; the operating system's randomness is mixed into the
  personalisation string, uncredited. NIST's SP800-90B_EntropyAssessment gave 3.58 bits per
  sample (non-IID and restart tests); the module uses H = 3. `tests/seachest/jitter/` holds
  the capture tools and a CI check of the health tests on real samples.
- Seachest's jitter source exports only `sc_jitter_samples(n)`, which takes its samples back to
  back; the per-sample functions are private, so other code beside an unmodified `jitter.cap`
  cannot use it as a nanosecond timer (CWE-208; regression case 10 in
  `tests/unit/seachest_builtins_integrity.py`).
