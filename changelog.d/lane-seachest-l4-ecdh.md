- Seachest L4, part 2: P-256/P-384 key-pair generation by testing candidates (FIPS 186-5 A.4.2),
  key-pair consistency, and the ECC CDH primitive (SP 800-56A Rev. 3 §5.7.1.2) with full
  validation of the peer's public key (`lib/seachest/ecdh.cap`). `tests/seachest/l4-ecc/check.py`
  adds every P-256/P-384 case of the CAVP KAS validity files and shared secrets cross-checked
  against the `cryptography` package.
