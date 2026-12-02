- Seachest's full public API (`lib/seachest/api.cap`, version 0.2.0): digests (SHA-2, SHA-3), HMAC,
  HKDF, PBKDF2, AES-256-GCM with module-chosen IVs and a per-key use limit, ECDSA P-256/P-384,
  ML-DSA-87 and the default hybrid signature (both must verify, bound to the whole public key),
  and key establishment in KEM form for ECDH P-256/P-384, ML-KEM-1024 and the default hybrid
  (one SP 800-56C KDF over both secrets). Keys live in opaque handles; known-answer self-tests for
  all twelve algorithms run before first use and pairwise consistency tests on every generated key
  pair, any failure entering the permanent error state. Randomness comes only from the module's
  HMAC_DRBG, which has no entropy source until Capstan gains an operating-system randomness
  builtin; until then a plain handle refuses services that need randomness.
  `tests/seachest/api/check.py` compares 144 results with output checked independently by
  hashlib and the `cryptography` package.
