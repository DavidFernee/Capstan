- Seachest L1b: SHA-384 and SHA-512 (`lib/seachest/sha512.cap`), HMAC-SHA-256/384/512
  (`hmac.cap`), HKDF extract and expand with HMAC-SHA-256/384/512 and PBKDF2-HMAC-SHA-256/512
  with the password-scheme bounds (`kdf.cap`), and a constant-time byte comparison (`ct.cap`),
  inside the module and not yet wired into its API. `tests/seachest/l1b-sha2-hmac-kdf/check.py`
  checks them against committed NIST ACVP vectors (SHA2-384/512 AFT and Monte Carlo,
  HMAC-SHA2-256/384/512, KDA-HKDF-Sp800-56Cr2 AFT and VAL), RFC 4231, 5869 and 7914 vectors,
  hashlib, and every refused parameter.
