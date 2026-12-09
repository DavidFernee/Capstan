- **A constant can no longer be read before it has a value** (`error[CWE-457]`). A constant's
  initialiser may call functions, and a function may read any constant: one called while an
  earlier constant was being initialised read a constant with no value yet (0 for an `int`; for
  a struct, list or string the program ended with "invalid memory access", status 105; stage 0
  died with a Python `NameError`). The checker now works out what every initialiser may reach
  (functions, methods, generic instances, interface methods, policies, the hash builtins, and
  closures, counted where they are created) and refuses one that may reach a constant declared
  later or the constant itself. An `int` or `bool` constant with a literal value has it from
  the start in the C backend and stage 0, as it already had in the native backend, so reading
  one is always allowed; the C backend used to give 0 for one read early. The C backend now
  initialises Seachest's constants first, as the native backend does: `const string H =
  hash("x");` stopped with CWE-327 on C and worked on native.
