- Seachest L4, part 3: ECDSA over P-256 and P-384 (`lib/seachest/ecdsa.cap`, FIPS 186-5 §6.4):
  signing with a caller-supplied per-message secret, digest truncation, verification with full
  public-key validation and range checks on r and s, and the pairwise consistency test.
  `tests/seachest/l4-ecc/check.py` adds the ACVP SigGen and SigVer FIPS186-5 vectors for both
  curves and signatures cross-checked against the `cryptography` package in both directions.
