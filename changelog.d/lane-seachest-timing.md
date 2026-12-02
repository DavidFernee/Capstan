- Seachest timing evidence: `tests/seachest/timing/` applies dudect's Welch t-test to AES-256,
  GCM and HMAC tag checks, constant-time comparison, ECDH P-256/P-384, ECDSA P-384 signing,
  ML-KEM-1024 decapsulation (valid against implicit rejection) and PBKDF2, with an early-exit
  comparison as a positive control that must show a leak. The new `seachest_clock_ns()`
  builtin (only `lib/seachest/` and `tests/seachest/` may call it) supplies the timer.
