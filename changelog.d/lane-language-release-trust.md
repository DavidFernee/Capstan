- `trust()` is an error (CWE-20) under `--release` (David's decision, 8 December 2026); in other
  builds it stays an AUDIT warning. No release build can depend on a reviewer accepting a
  justification. New reject test `release_trust.cap`; SPEC's built-in table and compiler modes
  updated. `tools/fmt.cap` and `lib/hol/e2e_model.cap` still use `trust()` and are therefore
  development builds only.
