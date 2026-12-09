- Function types and closures (V0.5-DESIGN.md section 7): `fn(P...) -> R`, `|P a| expr`,
  `|P a| -> R { ... }` and `|| expr`, capturing locals by value (references shared). Calls go
  through locals and parameters. Defunctionalised before checking: each function type becomes an
  enum with a variant per closure carrying its captures, and calls become a `match`, so no code
  pointers are needed and both backends, the collector and every rule apply unchanged. A closure
  cannot capture a grant (CWE-613) or a linear value (CWE-772) or assign to a capture; captured
  `Tainted` and `Secret` keep their types. Closures passed to generic functions get their type
  from the arguments before them. Stage 0 hoists closures to nested functions; `capstan fmt`
  formats `->` and closure bars. SPEC "Function types and closures", area `decl.closure`;
  accept test `closures.cap` (C, native and stage 0 agree), three reject and two diagnostics
  tests.
- Stage 0 agrees with the C and native backends on two closure cases it got wrong: `?` inside a
  closure body now returns from the closure (it returned from the enclosing function, silently
  ending it), and a second closure in one statement is hoisted beside the first instead of into
  its body (`NameError`). Accept test `closures_try.cap`: `?` in block and expression closures,
  in a function that also uses `?`, two closures in one call and in one struct literal, and a
  closure returning a closure.
