- Sink types: David decided that implicit flow (input rebuilt into a `string` through branches or
  loops) is closed at the sinks rather than traced (decision S6 in `docs/proposals/SINK-TYPES-V0.1.md`):
  no builtin sink accepts a computed `string`, and a test is to enforce that. The `Secret` type is to
  be reviewed separately for confidentiality.
- Sink types: David narrowed S3 (decision S3a): until a program declares its interface, `run()`
  accepts data only as a computed non-negative `int` in a `--name=` value position.
