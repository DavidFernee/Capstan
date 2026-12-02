- Seachest L1a, the start of Capstan's cryptographic module (`lib/seachest/`, design
  `docs/architecture/SEACHEST-CRYPTO-MODULE.md`): an opaque module handle with a permanent error
  state, status, self-test and zeroise services, and a SHA-256 digest service whose known-answer
  test runs before first use. Results carry the approved-service indicator and an error variant a
  caller must handle. `tests/seachest/check.py` checks the service against hashlib and forces a
  self-test failure; `tests/seachest/inventory.py` fails if a primitive is implemented outside
  Seachest, beyond a shrink-only list of three legacy copies that stage L1c retires.
