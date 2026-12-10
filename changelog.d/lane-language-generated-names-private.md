- **Generated names cannot be written.** Every declaration the compiler makes after parsing has a
  `$` in its name, which no identifier can contain: instances of generics (`Box$int`), impl
  methods, the enum, functions and dispatcher a function type is lowered to, the placeholders
  generics are checked with and the locals of a rewritten `?`. A private generic function, a
  private constrained generic and a private impl's method could be called from another file by
  the names instantiation gave them (`identity__int`); those names now name nothing. The C
  backend spells such a name `0`, then the name with `_` doubled and `$` as `_S`.
  `Struct__method` is unchanged. A declaration can no longer collide with an instance's name.
- **A function value can only be called.** `match` on a function value and `==`/`!=` on function
  values are `error[CAP-CLOSURE]`; a closure's enum, variants, function and dispatcher cannot be
  named, so captures cannot be read or changed, a closure cannot be forged and its code cannot be
  called directly. The placeholder variant has no dispatcher arm: a value of it would stop with
  CWE-617 on either backend at any optimisation level (the arm used to call itself, a loop for
  ever at `gcc -O2`).
- **Every policy is free of effects**, not only a route's: through everything it reaches, a
  policy may call only reading builtins and pure computation and may not assign to a field or
  element, change a collection or call a protected function (`error[CWE-862]`). A policy could
  change, print or copy out a `sensitive` struct while denying, with no grant issued.
- `const int M = -0x8000000000000000;` no longer stops the compiler (exit 101, no diagnostic, in
  `build` and `native`): the program compiles and stops with CWE-190 when the constant is
  initialised, like any other overflowing initialiser and like stage 0.
- The lexer decodes string, interpolated-string and HTML literals in linear time (800,000 bytes
  took 72 s; 2 MB now takes about 10 ms), and the checker's second decoding of an HTML literal
  likewise.
- **A name is declared once in a program, generics included.** Two generic functions, structs or
  enums of one name were accepted and the later one silently replaced the earlier, while the
  visibility check looked at the first: a file could declare `export T unlock<T>(T x)` beside
  another file's private `unlock<T>`, and its call, checked against its own declaration, ran the
  private one. A second declaration of a top-level name is now an error wherever it is and
  whatever it is (generic or not, a function beside a struct, an interface beside a struct, a
  function named like a generic struct's `Struct__method`), as it already was for two
  non-generic declarations. Top-level names are unique across the program; `private` limits who
  may refer to a name, not who may declare it.
- **Different function types are different types.** A function type's generated name left out
  the HTML content category, so `fn(Html<Flow>) -> int`, `fn(Html<Phrasing>) -> int` and
  `fn(Url) -> int` were one type, and with a struct named `Opt` so were `fn(Opt?, int) -> int` and
  `fn(Opt, int?) -> int`. Generated names now spell `Html<Flow>` as `Html$Flow` and `Url` as
  `Url` (this renames, in generated C, instances and function types over those types; two
  instances such as `Box<Html<Flow>>` and `Box<Html<Phrasing>>` are no longer refused as sharing
  a name), and a function type whose name is already held by a different type is
  `error[CAP-CLOSURE]`, as a generic's instances already were.
- **Builtin type names are reserved** for struct, enum, interface and type-parameter names
  (`error[CWE-694]`): `string`, `List`, `Html`, `LogText`, `Grant`, `Opt`, `fn`, `to`, the host
  handle types and the rest, taken from the checker's own type tables so a type added later is
  covered. Such a declaration was accepted and unusable ("expected Html, found Html").
- A policy refused because a closure of the function type it calls has an effect now says where
  that closure is.
