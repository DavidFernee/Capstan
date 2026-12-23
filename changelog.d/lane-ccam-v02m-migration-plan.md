- `docs/architecture/CCAM-V02-MIGRATION-PLAN.md`: the plan for steps 2 and 3 of RFC Amendment 1
  (source lowering for the whole language, accepted when the compiler runs in the evaluator with
  output identical to the C and native builds; then `native.cap` lowering from validated v0.2-M),
  revised after two independent reviews for the decisions of 13 and 14 December, and updated for
  the amendment's approval (decision 2 of 14 December): every question now has an answer. It has an
  inventory of every language feature against v0.2-M constructs (now including the implicit-flow
  rules: labelled integers, R4/I5, origin marks, `unmark`, compare-only digests and the
  same-release rule I8; `Bytes`, `ByteBuffer`, `ByteInt`, `Box` and interpolation; the lock
  discipline; and the concurrency rules A4–A6 with decision 17), with `char_str` and `int_to_str`
  blocked on integer labels and every protection the validator does not yet enforce (opaque,
  sensitive and public structs, sink types, grants, module privacy) blocked rather than lowered
  without it. Directories in the evaluator's input record follow the launcher's preopens
  (decisions 8 and 18). Linearity moves into v0.2-M (step 2.15), the implicit-flow mirror is
  step 2.14, and step 3.7 is gated on construction restrictions, labels and linearity. New
  questions for the project owner: how CCAM represents the pinned compiler's exemption
  (decision 16) without making it expressible elsewhere, a binary label so binary data cannot
  become text, and the lock discipline.
  After the review of the step-1 stack, the Modules row's gate names function and type
  visibility as well as private fields: a call to another module's non-exported function, a type
  naming another module's non-exported descriptor, and a call into a Seachest file other than
  `api.cap` from outside Seachest are refused.
  After the re-review: the gaps list states the lowering's visibility obligations (how
  `exported` is set inside and outside Seachest, for variants, `P$bound`, `Grant<P>` and
  constants, and Seachest's test services), and records as open that CCAM grants nothing to the
  pinned compiler modules that call Seachest's internals, so step 2's acceptance waits for a
  grant keyed to the validator's pinned input (G2-15 option (c)).
  After the second re-review: a Seachest constant is exported unless `private`, as functions
  are; Seachest's test services are admitted only from the pinned Seachest test modules in the
  test toolchain; and qualified function names use `.` or `:` as their only separators.
