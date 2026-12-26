- **More of the language lowers to CCAM (migration plan steps 2.4 to 2.10).** The lowering to
  CCAM v0.2-M (`verification/ccam_lowering_m.cap`) takes structs, `List<T>`, `Map<T>`, optionals,
  constants, enums with `match` and `?`, closures, bit operations, `wrapping_` arithmetic, `print`,
  `exit`, interpolation and `LogText`, with the source's run-time checks, order of evaluation and
  module privacy. A map there is a balanced tree with no random key, so that no choice of keys makes it slow (CWE-407). The profile gains
  eleven instructions for the bit operations (amendment 1, G2-1) and its first encoder, `escape_log`
  (R1). Printing and exiting are effects there, and only a function that needs one is given the
  capability for it. Reading input, untrusted text and labelled numbers in data are still
  refused. No production program uses it yet: the native compiler does not go through CCAM until
  step 3.
