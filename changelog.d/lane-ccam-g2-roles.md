- CCAM v0.2-M amendment 1, G2-4 part b and G2-5 (approved, decision 2 of 14 December 2026):
  functions carry SPEC's roles (policy, protected, authorize, test) and records may be the
  `Grant<P>` of a policy or `sensitive`. The validator checks the §Authorisation signatures; a
  grant is made only by authorize for its policy and is never stored in a field, array or
  variant, returned or taken except as a protected function's first parameter; a sensitive
  record's fields are used only in protected functions, policies and tests; a policy performs no
  write, effect or protected call through anything it runs; and `ref_same` (now decided, Q-R3)
  is valid only in policies and authorize, and runs in the evaluator. In the profile, the schema,
  the validator, the evaluator and vectors (`verification/ccam_m_g2_roles_tests.cap`).
  Lands with G2-4a (#1131) and G2-4c, none alone.
