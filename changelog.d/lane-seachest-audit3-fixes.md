- Seachest: fixes for the third independent audit. The compiler pins every file of
  `lib/seachest/` by SHA-256 (a modified, substituted or extra file is refused, CWE-494,
  however the path is spelt), so the integrity test attests Seachest as released. Only a
  build that passes `--seachest-tests` reaches the module's internals or its failure-test
  service from `tests/seachest/` or `compiler/` (CWE-284, CWE-489); location alone grants
  nothing. The approved-service indicator is false outside the CAVP-registered HKDF and
  PBKDF2 ranges (including HKDF input above 65,536 bits and PBKDF2 iteration counts above the
  registered cap for each output length), for AES-GCM sealing under an imported key, and on a zeroised or failed
  handle. KEM encapsulation and decapsulation also report non-approved for HKDF outputs above
  2,048 bits. A genuine failure on a test handle puts the process in the error state. The
  PBKDF registration now covers `hash_password()`'s 600,000 iterations.
  The hmacDRBG registration now covers the module's own instantiation (a 512-bit nonce and
  a personalisation string of up to 512 bits, which the module enforces), with a local
  ACVP-format vector set at those lengths; the ACVP check fails if the indicator's limits
  and the registration disagree.
