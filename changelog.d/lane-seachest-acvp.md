- Seachest: an ACVP test harness (`tests/seachest/acvp/runner.cap`, `tools/seachest/acvp/acvp.py`)
  that answers NIST ACVP vector sets through the module's public services, and Seachest's
  ACVP capability registration (`tools/seachest/acvp/registration.json`). The native build
  answers all 3,698 in-scope tests of NIST's published samples and local AES-256-GCM, PBKDF2
  and P-256/P-384 ECDH sets with no failures; random answers are checked with
  pyca/cryptography. `tests/seachest/acvp/check.py` runs a subset on every change. See
  `docs/seachest/ACVP.md`.
