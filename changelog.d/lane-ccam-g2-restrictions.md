- CCAM v0.2-M amendment 1, G2-4 part a (approved, decision 2 of 14 December 2026): construction
  and read restrictions that the validator derives from declarations alone. Every descriptor and
  function names its module; records may be `opaque` or `linear` and variant groups `opaque`;
  fields and constants may be private to a module. An opaque or linear record, a record with a
  private field and a member of an opaque enum are built only in their module
  (`construction_restricted`); a private field, including on a member narrowed by `match_tag`,
  and a private constant are read or written only by their module (`private_field`). In the
  profile (§3a), the schema, the validator and vectors (`verification/ccam_m_g2_restrict_tests.cap`).
