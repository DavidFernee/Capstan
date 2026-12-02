- Seachest L2: HMAC_DRBG with HMAC-SHA-512 (`lib/seachest/drbg.cap`, SP 800-90A Rev. 1: instantiate,
  generate with additional input, reseed, a reseed interval, prediction resistance by reseeding,
  at most 65,536 bytes per request, state wiped on uninstantiate) and the SP 800-90B health tests
  (`entropy.cap`: repetition count and adaptive proportion tests with cutoffs for an assumed 1..8
  bits of min-entropy per sample, the start-up test, and SHA-512 conditioning to full-entropy
  input). Capstan has no operating-system randomness builtin yet, so no noise source is read.
  `tests/seachest/l2-drbg/check.py` checks NIST ACVP hmacDRBG SHA2-512 vectors, a Python
  HMAC_DRBG, and good, stuck and biased sample streams.
