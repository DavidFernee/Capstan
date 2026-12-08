- Type arguments are inferred where they can be: at calls (`first_of(names, "nobody")`), at `new`
  and for enum values (`Option<int> o = Option.Some(3);`), from argument types, the expected type
  (declaration, assignment, return, parameter) and enum payloads. Undetermined or conflicting
  type parameters are an error asking for explicit arguments. Accept test
  `generic_inference.cap`; diagnostics tests for an unconstrained call, a conflict and an
  uninferable enum value replace the two "needs type arguments" tests.
