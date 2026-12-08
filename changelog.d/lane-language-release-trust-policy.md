- `trust()` is an error (CWE-20) under `--release` (David's decision, 8 December 2026); in other
  builds it stays an AUDIT warning. No release build can depend on a reviewer accepting a
  justification. New reject test `release_trust.cap`; SPEC's built-in table and compiler modes
  updated. `tools/fmt.cap` and `lib/hol/e2e_model.cap` still use `trust()` and are therefore
  development builds only.
- A non-public policy that grants every request whatever its arguments is `error[CWE-863]`, even
  when it mentions every parameter: `u.id == u.id || d.owner == d.owner`, a condition joined to its
  opposite, or branches that all grant. The checker treats each comparison as a truth value and
  tries every combination (bodies of `return`, `if`/`else` and `bool` locals, up to 12
  comparisons). Three reject tests; SPEC's policy analysis list updated.
