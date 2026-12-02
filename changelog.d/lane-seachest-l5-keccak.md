- Seachest L5 (part 1): SHA-3 and SHAKE (FIPS 202) in `lib/seachest/keccak.cap`, internal to the
  module: Keccak-f[1600], SHA3-256, SHA3-512, SHAKE128 and SHAKE256 with any output length, an
  incremental sponge (absorb, then squeeze byte by byte or in chunks) for ML-KEM and ML-DSA
  sampling, and bit-length messages. `tests/seachest/l5-pqc/check.py` checks a committed
  selection of the NIST ACVP SHA3-256, SHA3-512, SHAKE-128 and SHAKE-256 vectors (AFT, VOT and
  every Monte Carlo checkpoint).
