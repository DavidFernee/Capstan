- Generics: `struct Box<T> { ... }` (with methods), `T first<T>(...)`, up to 8 type parameters,
  used with explicit type arguments (`Box<int>`, `new Box<int>{...}`, `first<int>(...)`). A pass
  at the start of `check_program` instantiates every use into an ordinary declaration
  (`Box__int`, `Box__int__get`, `first__int`), so each instance gets every check, both backends
  and the language server unchanged. Limits: no inference of type arguments, no generic enums,
  uninstantiated generics unchecked, at most 1,024 instances nested 8 deep (CWE-400 beyond).
  Stage 0 erases the syntax (and no longer fails on a user method sharing a built-in method's
  name with fewer arguments); `capstan fmt` keeps user type arguments tight. SPEC "Generics",
  area `decl.generic`; accept test `generics.cap`; four reject and five diagnostics tests.
