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
- **A hole of an interpolated string is one expression.** The lexer used to put a hole's text
  between parentheses of its own before parsing, so a hole could close them and continue the
  surrounding expression: `println($"{1) + to_text(2}");` compiled and printed `12`, in the
  compiler and in stage 0. A hole's tokens are now delimited by tokens no source can spell, and
  the parser reads exactly one expression between them: anything left over, a second expression
  after a comma, and an empty hole are syntax errors. HTML literals (`html"...{x}..."`) had the
  same defect, and a second expression in one of their holes was checked and then never
  evaluated; their holes are delimited the same way.
- **A variable can no longer take over a builtin or a function.** A call `name(...)` calls a
  variable of a function type named `name` before anything else, so `fn(int) -> string to_text
  = |int x| "pwned";` made every interpolation hole below it call the variable, and any
  builtin, function or policy could be replaced the same way within a function, or through a
  parameter. A hole's conversion is now the builtin itself whatever is in scope, and a
  parameter or variable of a function type may not have the name of a builtin function (`run`
  included), a function or a policy: `error[CWE-694]`. Variables of other types are unaffected.
- **Builtin type names are reserved for functions, policies, constants, parameters and
  variables** (`error[CWE-694]`), as they already were for structs, enums, interfaces and type
  parameters. `int string(int bool) { return bool + 1; }` and `int List = 5;` compiled. The
  words come from the checker's type tables. No file in the repository used one.
- **Stage 0 evaluates `a.f = e` in the compiler's order**: the receiver `a`, then `e`. It
  evaluated `e` first, so a program whose receiver and value both print disagreed with the
  compiled one. `tests/accept/assignment_order.cap` pins the order for fields and elements.
- **Stage 0 reports integer overflow as the compiler does**: `CWE-191` for binary `-` and
  `CWE-190` for every other operator, with the same message ("integer overflow in -"). It
  reported `CWE-190` for all of them. The identifier follows the operator in all three
  implementations, so `INT_MAX - (-1)` reports `CWE-191` although the true result is too
  large; reporting the direction instead would change the code the native backend emits for
  `+`, `-` and `*`, which is pinned, and is left for a decision. A runtime test may now state
  `// expect-stage0: <text>`, and `tests/run.sh` then requires the same stop from stage 0.
- **A failed `assert()` reports `CWE-617`** in the C runtime, the native runtime and stage 0.
  It reported the word `test`, which is not a CWE identifier, while the compiler's warning for
  `assert()` outside a test cites CWE-617.
- **Character literals: a quote and a line feed are written as escapes.** The compiler accepted
  `'''` as 39 (stage 0 refused it) and a literal holding a raw line feed as 10, after which
  the lines of later diagnostics were one short. Both are errors in the compiler and stage 0.
- **A byte-order mark at the start of a file is refused, as documented now.** `docs/SPEC.md`
  and a comment in the lexer said a leading mark was allowed; the compiler refused it with three
  "unexpected character" errors. It still refuses it, with one `error[CWE-1007]` that says what
  it is, and the documentation says so.
- **The parser accepts only what the grammar allows**, in the compiler and in stage 0. Refused
  now, each with its own message: a trailing comma in any list (parameters, arguments, field
  initialisers, variants, payloads, bindings, type parameters and arguments, closure
  parameters); `- >` with a space as an arrow; empty type arguments (`P<>`, `g<>(x)`, `new
  P<>{...}`); an empty payload (`enum E { A() }`), `E.A()` for a variant without values and
  `case A()`; and `new List<int>?()`, which the compiler accepted with the type `List<int>?`.
- **A variable declared in a closure's body may not shadow an enclosing variable**
  (`error[CAP-SHADOW]`), like a closure's parameter and like every other nested scope, nested
  closures included. `int x = 1; fn() -> int f = || -> int { int x = 2; return x; };` compiled,
  with two variables called `x` in one function.
- **A deeply nested type gives a diagnostic.** `List<List<...>>` nested 100,000 deep ran the
  parser out of stack; types now count towards the nesting limit (1000) like expressions and
  blocks, and the compiler reports CWE-674.
- **Stage 0 reads identifiers and numbers as the compiler does**: ASCII letters, digits and
  `_`. It used Python's idea of a letter and a digit, so it accepted `café` as a name and died
  in `int()` on a superscript digit. A diagnostics test marked `// stage0: refuses` must now be
  refused by stage 0 too, without a traceback; the lexer and parser tests of this branch are
  marked.
- The CWE atlas gains the attempt for a constant read before it has a value (CWE-457).
- **A variable of a function type cannot take a generic function's name either**
  (`error[CWE-694]`): the check looked only at instantiated functions, so `esc(1)` called a
  parameter called `esc` beside `Html esc<T>(T x)`, and the C backend and stage 0 disagreed.
- **`const int NONE = -1;` is a literal constant** with its value from the start, like
  `const int N = 1;`, in the C and native backends and stage 0.
- **Stage 0 refuses what the compiler's lexer refuses** in interpolated strings and HTML
  literals (an unmatched `}`, a hole or string that does not end on its line or at all), a
  string literal at the end of the file, a decimal literal above the largest int, an enum with
  no variants, empty type parameters and a call of an unknown method, with messages instead of
  Python tracebacks; and nesting too deep for it is reported as CWE-674.
- **Stage 0 refuses a variable of a function type named like a function or a builtin**
  (`error[CWE-694]`), when its type is written (parameters, variables, closure parameters), as
  the compiler does. A binding of `if (let ...)` or of a `match` case has no written type, so
  the program stage 0 translates stops with CWE-694 where such a binding receives a function
  value. Reject tests may now say `// stage0: refuses` or `// expect-stage0: <text>`.
- **An enum with no variants is a syntax error** (`enum E { }`, `enum E<T> { }`), as the
  grammar says, in the compiler and stage 0. The checker refused it only after parsing, and
  named a generic one by its mangled name.
- **The specification (`spec/`) follows these fixes**: Annex E loses the entries they remove,
  their programs are now refused examples, §7.3 states which constants an initialiser may
  reach and has no open issue left, §7.1 and §11.3 state which names are reserved (a variable
  that is not of a function type may still share a builtin function's name, by decision), and
  §B.2 records that a stop's identifier follows its operator. The grammar's HTML-literal hole
  holds one expression.
- The CWE-694 rule for variables of a function type counts only the functions and policies the
  declaring file can see, as module visibility (#1028) intends: another file's private function
  cannot be called by its name, so a local may have it. Stage 0 resolves calls the same way.
- **Stage 0 resolves the calls in a method body by its file's visibility too.** Methods were
  not recorded with their file, so in a method every function counted as visible: a local of a
  function type named like another file's private function called that function (stage 0
  printed 2 where the compiled program printed 101), and an `if (let ...)` binding with such a
  name stopped stage 0 with CWE-694 although the compiler accepts it.
- **A function value bound by `if (let f = xs.pop())` can be called** (`f(1)`). The closure
  lowering typed `pop()` as `T` rather than `T?`, so the binding had no type there and the call
  was "unknown function" (or CAP-PRIVATE beside another file's private function `f`). The same
  change reaches generic inference: `desc(xs.pop())` for a generic `desc<T>(T x)` is now
  accepted as `desc<int?>`, where it was refused with CWE-476.
- `// stage0: refuses` now also requires stage 0's message to contain the expected one;
  `// stage0: refuses: <text>` gives stage 0's wording where it differs.
