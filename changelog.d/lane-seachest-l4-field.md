- Seachest L4, part 1: constant-time arithmetic for the NIST curves P-256 and P-384
  (`lib/seachest/ecfield.cap`, `lib/seachest/ecpoint.cap`): Montgomery multiplication with 28-bit
  limbs modulo p and n, Fermat inversion, complete Renes-Costello-Batina point formulas, a
  fixed-window scalar multiplication with a masked table scan, and public-key validation (SP 800-56A
  §5.6.2.3.3). `tests/seachest/l4-ecc/check.py` checks them against ACVP ECDSA key-generation and
  key-verification vectors and cases cross-checked against the `cryptography` package.
