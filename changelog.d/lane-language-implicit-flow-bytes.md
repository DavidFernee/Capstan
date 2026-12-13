- Labelled bytes (IMPLICIT-FLOW-V0.1 step 3a, decisions 9, 16 and 19): `len()` and `at()` of
  `Tainted` text give `Tainted int`; `at` and `slice` of input are allowed only in pinned
  audited decoders and in the compiler's own whole pinned program (R1); a labelled index selects
  only numbers, Booleans or untrusted text, and positional writes by one need labelled lists; the
  length of a list of input pieces is labelled; a
  slice of trusted text at a labelled position is refused. In the compiler's whole pinned program
  decision 16 also exempts value flows. Decoders and tools not yet migrated are listed in the
  checker and are migrated one by one in the following pull requests. The accepted test
  `provenance_binding_identity` (the attack itself) moves to `tests/reject` (I9).
