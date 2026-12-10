- Generics are checked once for every T (David's decision, 8 December 2026): each generic is
  also instantiated at placeholder types that support only what every type supports (store,
  pass, return, `T?`, collections) and checked, then dropped before code generation. Errors in a
  generic's body are reported there, naming `T`, and unused generics are checked. Per-use
  instances are still checked, so type-specific rules (grants, linear values, `Tainted`) apply.
  Four diagnostics tests (`generic_parametric_*`); SPEC "Generics" updated.
