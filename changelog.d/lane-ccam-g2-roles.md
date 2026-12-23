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
  After review: authorize for P has a fixed, checked shape (the one authorize for P, in P's
  module, running P and minting the grant only on its true branch); only authorize for P
  calls a policy, not another policy either (decision 4 of 14 December, as corrected by David); role `test` is refused until the test
  toolchain can be told apart; the policies' termination side channel is recorded.
  Every call of a protected function now checks its grant: a fixed prologue binds the grant to
  the arguments through a generated binding policy `P$bound` (CWE-639) and runs the policy again
  (CWE-367), both checked in shape.
  The generated shapes' destination registers never alias a parameter or each other (review H1).
  A protected function's parameters bind the policy's roles canonically, a repeated type all or none (review of #1132).
  `policy_called` is CWE-862, as the source checker reports it (#1138).
  After the independent review of the stack: a grant's fields are immutable (`invalid_grant`), so
  the values its policy approved cannot be re-aimed; `Grant<P>` names a policy visible in the
  grant's module (`private_function`); and new vectors fail if the prologue's "every parameter
  binds a role" rule or its CWE-367 re-check (missing, wrong register, wrong CWE) is removed.
