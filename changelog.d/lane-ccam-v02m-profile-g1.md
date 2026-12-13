- CCAM v0.2-M completed in place with group 1 of its amendment (decision 6 of 13 December 2026),
  first part: variant groups (`as_group`; `match_tag` lists every member and is the only way from
  a group to a member, so one variant cannot be treated as another; each case is its own block,
  entered only from its `match_tag`), `unbox` (`None` traps `none_unwrapped`), and write-once
  globals for constants (a globals record of immutable fields, made only by the machine, set by an
  init function that runs before the entry; `init_global` only in init). The validator proves
  definite assignment over init, so a second write or a read before the write is a validation
  error (CWE-457) and the evaluator's traps for them are defensive. A record in two groups has its
  own error, `member_of_two_groups`. In the profile text, the schema, the validator and the
  evaluator, with vectors for each rule (`verification/ccam_m_g1_tests.cap`). The profile also
  records literal labels, concatenation by SPEC's rule, no `trust()`, monomorphised generics and
  defunctionalised closures.
- CCAM v0.2-M globals keep SPEC's rule for constants, an immutable binding (a constant's array or
  mutable field may change in sequential code, as SPEC allows), and the validator classifies each
  globals field as Static or confined exactly as SPEC's "constants confined" section does, for the
  actor profile to enforce A5 and decision 17 on.
  Variant groups are always confined until a plain source enum can be marked, since a
  defunctionalised function value has the same shape (fail closed).
