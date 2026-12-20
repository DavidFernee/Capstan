- CCAM v0.2-M amendment 1, G2-4 part a (approved, decision 2 of 14 December 2026): construction
  and read restrictions that the validator derives from declarations alone. Every descriptor and
  function names its module; records may be `opaque` or `linear` and variant groups `opaque`;
  fields and constants may be private to a module. An opaque or linear record, a record with a
  private field and a member of an opaque enum are built only in their module
  (`construction_restricted`); a private field, including on a member narrowed by `match_tag`,
  and a private constant are read or written only by their module (`private_field`). In the
  profile (§3a), the schema, the validator and vectors (`verification/ccam_m_g2_restrict_tests.cap`).
  After review: `linear` is refused as `undecided:G2-14` until the linearity analysis lands; an
  unset module is refused (the constructors no longer default one); and opaque groups are
  confined constants. Lands with G2-4b (#1132) and G2-4c, none alone.
  A variant group lists only records of its own module (review of #1137), so no module reaches another's
  opaque, private or linear record through a group it declares.
  Functions and types follow the source's visibility (independent review of the stack, blocking
  1): every descriptor and function says whether its module exports it, and a call to another
  module's non-exported function (`private_function`) or a type naming another module's
  non-exported descriptor (`private_type`) is refused, as the source's CAP-PRIVATE; a call into a
  Seachest file other than `seachest:api.cap` from outside Seachest is refused
  (`seachest_internal`, the source's CWE-284); and every variant group of a Seachest module is
  opaque, marked or not.
  After the re-review: Seachest's test services in `seachest:api.cap` (the known-answer-test
  handle and the `seachest_..._for_...test` names, by the checker's own rule) are refused to
  callers outside Seachest (`seachest_test_service`, CWE-489); every constant names its declaring
  module and whether it exports it, and `get_global` follows the same rules as a call
  (`private_constant`, `seachest_internal`); the profile lists the lowering's obligations for
  setting these flags.
