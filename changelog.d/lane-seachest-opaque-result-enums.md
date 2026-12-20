- `opaque enum` (and `public opaque enum`): only the defining source file may construct the enum's
  values; other files may hold, pass and `match` them, and a construction there (a variant with or
  without values) is refused (CAP-PRIVATE). Seachest's result enums in `lib/seachest/api.cap` are
  now opaque, and the checker treats every enum Seachest declares the same way, so no program can
  forge a result or its approved-service indicator (`SeachestDigest.Ok(d, true)` compiled and ran
  before). Closure types' generated enums are never refused. Stage 0 accepts the modifier (it checks
  no module privacy; it only builds the compiler); the grammar's `enum-modifier`, `spec/not-yet-stable.md`,
  `docs/SPEC.md` and Seachest's security policy describe it. New tests: `tests/seachest/forge/`
  (every variant of every Seachest enum, read from the source), `tests/reject/opaque_enum_*`,
  `tests/accept/opaque_enum_match.cap`.
