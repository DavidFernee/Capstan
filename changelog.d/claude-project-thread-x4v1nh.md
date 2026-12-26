- **More of the language lowers to CCAM (migration plan steps 2.4 to 2.7 and 2.9).** The lowering to
  CCAM v0.2-M (`verification/ccam_lowering_m.cap`) takes structs, `List<T>`, optionals, constants, enums
  with `match` and `?`, closures, bit operations and `wrapping_` arithmetic, with the source's run-time checks, order of evaluation and module
  privacy. Maps, output, untrusted text and labelled numbers in data are still refused. No production
  program uses it yet: the native compiler does not go through CCAM until step 3.
