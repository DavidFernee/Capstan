- Seachest L5 (part 3): ML-DSA (FIPS 204) in `lib/seachest/mldsa.cap`, internal to the module:
  KeyGen_internal, Sign_internal (hedged, or deterministic with a zero rnd) and
  Verify_internal, the external-mu forms, and pure ML-DSA signing and verification with the
  message encoding M' = 0 || len(ctx) || ctx || M (ctx at most 255 bytes). Secret values are
  handled without secret-dependent branches or indices; only the number of signing attempts may
  show in timing. ML-DSA-87 is the parameter set Seachest uses; 44 and 65 are also defined.
  `tests/seachest/l5-pqc/check.py` runs a selection of the NIST ACVP ML-DSA keyGen, sigGen and
  sigVer vectors (pure and internal interfaces), a cross-check against Python `cryptography`,
  tampered signatures, hint-encoding violations and wrong lengths.
