# CSource v0.1: a typed text for generated C

**Status:** implemented in this pull request, for David's review.
**Direction it answers:** David, 9 December 2026: "Keep S2 strict", then "Let's build CSource for
the emitter" (decision S2 of [SINK-TYPES-V0.1.md](SINK-TYPES-V0.1.md): file contents have no
format-agnostic write, and the cost is the compiler's code generator).
**Author:** Claude (review session, CSource sub-agent).

## 1. What it is

`CSource` is a text type (SINK-TYPES section 3.2), like `Html`, `LogText` and `CsvText`: it follows
the one text-type rule in `compiler/checker.cap` (`text_meets`, `text_joins`). A `CSource` value is
built in three ways only:

1. **Fixed text**: a string literal, a `const`, a constant parameter. These are the program's own
   C fragments (`"static "`, `" = "`, `"; })"`).
2. **A join** (`+`, `+=`, `join(list, fixed)`, an interpolation) of `CSource` with `CSource` or
   fixed text.
3. **A constructor**, which turns data into exactly one C token (section 2).

There is no constructor from an arbitrary `string`. A computed `string` that meets `CSource`
anywhere (joined, returned, initialised, assigned, a field, a list element, a map value, an enum
value, an optional, an argument, a closure's parameter or result, a type argument) is refused with
CWE-116, as for `CsvText`. `Tainted` joined to it is refused too. `CSource` does not convert to
`string` or to another text type, cannot be compared, and is not printed; `escape_log()` re-encodes
it for display. `write_c_file(path, data)` is its file sink.

## 2. The constructors

Four builtins. Each returns one token or stops the program (exit 101, CWE-94); none can return
text outside its token class, whatever it is given.

| Constructor | Result | Rule |
|---|---|---|
| `c_ident(prefix, name)` | one identifier, `prefix` followed by `name` | `prefix` is a string literal that the compiler reads: a letter, then letters, digits or underscores, ending in `_`, and not one of the fourteen prefixes that begin a C or C++ keyword with an inner underscore (`static_`, `thread_`, `and_`, `not_`, `or_`, `xor_`, `co_`, `const_`, `dynamic_`, `reinterpret_`, `char8_`, `char16_`, `char32_`, `wchar_`). `name` is a `string` of one or more bytes in `[A-Za-z0-9_]`, checked at run time |
| `c_digits(n)` | the decimal digits of `n` | `n` is an `int` and must not be negative |
| `c_string(t)` | one string literal, quotes included, holding the bytes of `t` | `t` is `string` or `Tainted`; any bytes at all. It cannot fail |
| `c_escaped(body)` | one string literal, quotes included, around `body` | `body` must be exactly what `escape_c()` produces: printable ASCII with no `"` and no `?` outside the escapes `\\`, `\"`, `\?` and `\ooo` (three octal digits, at most `377`) |

Why each exists, and why in this form:

- **`c_ident` takes the prefix.** The emitter never writes a source name bare: it writes `u_x`,
  `fn_main`, `S_List__int`, `f_name`. Requiring the prefix makes that the only way, and it is what
  makes the keyword question disappear: the result starts with a letter (so it is not a reserved
  identifier, C11 7.1.3) and has an underscore after its first character, and every C and C++
  keyword of that shape is excluded by the prefix check at compile time. So `name` needs only a
  character check, with no keyword table at run time. `name` may begin with a digit or be `while`:
  after `u_` both are ordinary identifiers. Mangled names (`List__Map__int`) need nothing more,
  because the checker's mangling already yields `[A-Za-z0-9_]`; no other character occurs in the
  generated C of any program in the repository (section 5). The mangling function was not made
  the constructor: it lives in the checker and returns the `string` the rest of the compiler
  compares and looks up, and `c_ident` re-checks its output for the price of one pass.
- **`c_digits` is not `int_to_str`.** The other text types accept `int_to_str(n)` and interpolated
  numbers as fixed text. `CSource` does not: `"x -" + int_to_str(-1)` is `x --1`, a different
  program. So a number enters through `c_digits`, which has no sign. It serves both as a number
  (`#line 12`, a tag, a length) and as the tail of a name (`_t12`, `a0`, `v_Some_0`): digits can
  extend an identifier or stand as a constant, and can do nothing else.
- **A signed constant is a library function, not a builtin.** `c_int(n)` in
  `compiler/codegen.cap` is three lines of Capstan over `c_digits`: `INT64_C(5)`, `INT64_C(-5)`
  (the sign is inside the macro's parentheses), and `INT64_MIN` for the one value C cannot write
  as a literal.
- **`c_string` includes the quotes; `escape_c` stays a `string`.** SINK-TYPES section 4 expected
  `escape_c` to return `CSource`. It does not, deliberately: the body of a string literal is C
  source only between quotes. Outside them, `escape_c("x; system(0)")` is `x; system(0)`
  unchanged, so a `CSource` body joined in the wrong place would be code. A constructor must
  return a whole token, so the quotes belong to it. `escape_c()` keeps its meaning and its type
  (the compiler's lexer still stores its output as a literal's text, and the native backend still
  decodes that form), and its output reaches C only through `c_escaped`.
- **`c_escaped` is a validator.** The syntax tree holds a string literal as the escaped body the
  lexer made. Rather than decode and re-encode every literal, the emitter passes that body to
  `c_escaped`, which checks it in one pass and adds the quotes. `c_string(t)` is
  `c_escaped(escape_c(t))`: the checker rewrites the call that way, so the compiled backends
  have three functions to get right, not four.
- **Operators need no constructor.** `c_op()` in `codegen.cap` maps the eleven operators Capstan
  shares with C to fixed text (`if (op == "<=") { return "<="; }`). An unknown one becomes the
  undeclared name `CAP_UNSUPPORTED_OPERATOR`, which no C compiler accepts.
- **No comment constructor.** The emitter's comments are fixed text. If a later emitter wants
  computed text in a comment, that is a new constructor with its own rule (no `*/`, no line
  break, no backslash before a line break), not a relaxation of these.

What stays hazardous inside a string literal and how `escape_c` already handles it: `"` and `\`
are escaped; `?` becomes `\?`, so no trigraph can form (`??/` is a backslash under `-trigraphs`
and ISO modes); every byte outside printable ASCII, including NUL, line breaks and all non-ASCII,
becomes three octal digits, which cannot absorb a following digit; `*/` and `%` are inert in a
literal. `c_escaped` refuses a body that breaks any of these.

## 3. The property, and its limits

**Every byte of a `CSource` value was written by the programmer as fixed text or produced by a
constructor that returns one token of a known class.** So data (a name from the source program,
the contents of a string literal, a file path, a number) cannot end a token early, start a new
one, or otherwise change the structure of the generated C around it. It follows from the
text-type rule (nothing is tracked: each rule looks at the expression in front of it) and from the
four constructors, which are the trusted part: about 45 lines in `runtime/capstan_rt.h`, 40 in
`lib/native/rt.cap` and 12 in `bootstrap/capstan0.py`, plus `c_prefix_fault` in the checker.

Limits, plainly:

1. **It does not show the C is the right C.** A wrong fixed fragment, a wrong name, a length
   that does not match its literal, or a call with its arguments in the wrong order is still a
   compiler bug. Translation validation is a separate line of work.
2. **Fixed text is trusted as written.** A programmer can write `"u_" + c_digits(n)`, or fixed
   text that makes no sense in C. The type says where each byte came from, not that the join is
   sensible.
3. **Lexical, not semantic.** `c_ident` returns one identifier that is not a keyword. It does not
   know what that identifier names in the C environment: `c_ident("u_", "char")` is `u_char`, a
   typedef in some system headers. Choosing a prefix that the runtime and the headers leave free
   is the emitter's job (the compiler's prefixes are unchanged by this work).
4. **Each constructor can be wrong**, and the guarantee is conditional on each, by name (SINK-TYPES
   section 6.1). They are small and total, and the tests give each its hostile inputs on all three
   implementations.
5. **Stage 0 does not enforce the rule.** `bootstrap/capstan0.py` has no static types. It accepts
   the type name and implements the constructors, so it prints the same bytes; the self-hosted
   checker is what refuses a program.
6. **The constructors stop the program** on a name or body that is not one, as an index out of
   range does. For the compiler that is right: such a value is a compiler bug, and the stop names
   it instead of emitting C. A program that builds C from input validates first
   (`validate_ident`); `c_ident` and `c_escaped` therefore take `string`, not `Tainted`.

## 4. The emitter

`compiler/codegen.cap` builds `CSource` throughout: `Gen.out` is `List<CSource>`, every helper
that returned C text as `string` returns `CSource`, and each computed piece goes through its
constructor. No piece failed to fit one. The expression generator is mutually recursive
(`gen_expr`, `gen_call`, `gen_method`, `gen_binary`, `gen_simple`), and a text type has no
conversion to or from `string`, so those moved together in one commit rather than one helper at a
time.

`compiler/main.cap` no longer shares one write: the C output is joined as `CSource` and written by
`write_c_file()`; the native executable image keeps `write_file()` and is marked as the call
waiting for `Bytes`. `write_c_file` follows `write_csv_file` and `write_log_file`: one sink name
per text type, all compiled to the runtime's one file write, so no new runtime code was needed.

`emit()` used to build a list of pads, join it, and concatenate twice for every line. It now
pushes the indentation (kept per depth), the text and the line break as three pieces, so a line
costs no allocation of its own; `#line` directives are pushed the same way. Every 4,096 pieces are
joined into one chunk, which keeps the list of pieces short and the finished output compact while
the syntax tree is still live.

Measured on the compiler compiling the base branch's own sources (`capstanc build`, the same
input for both compilers, identical output):

| | before | after | |
|---|---|---|---|
| instructions, `valgrind --tool=cachegrind --cache-sim=no` (cloud, x86-64) | 7,803 M | 6,973 M | -10.6% |
| of which after checking (`build` minus `check`, 2,321 M in both) | 5,482 M | 4,652 M | -15.1% |
| bytes allocated, native compiler (`CAPSTAN_GC_STATS`) | 944 MB | 815 MB | -13.7% |
| peak heap, native compiler under `CAPSTAN_MAX_HEAP=64M` (N5) | 57.8 MB | 51.2 MB | -11.4% |
| user CPU time, medians of two rounds of 7 (aarch64 VM on the MacBook, shared with other agents) | 0.59 s and 0.69 s (0.59 to 0.73) | 0.55 s and 0.55 s (0.54 to 0.87) | -7% to -20% |
| maximum resident set, same runs (C runtime) | 69.0 MB | 63.7 MB | -7.7% |

The constructors add work (a pass over each name and literal, and one more allocation for a
field access or a string literal than the plain join it replaces); the saving in `emit()` is
larger. The CPU times are noisy, because the machine is shared; the instruction count is the
steadier figure.

## 5. Evidence

- Generated C is byte-identical before and after for the compiler itself (build, `--keep-checks`
  and test mode), the language server, and every `.cap` file in the repository outside
  `tests/reject` and `tests/diagnostics`, in build and test mode: 787 outputs compared.
- `tests/accept/csource.cap`: every position and every constructor's edge cases, the same bytes
  from the C backend, the native backend and stage 0. `tests/reject/text_csource_*.cap` (41):
  every position refuses computed text; the prefix rules; no number hole; `escape_c()` output is
  not `CSource`. `tests/runtime/csource_*.cap` (7): each constructor stops on a hostile value.

## 6. Open questions for David

1. `escape_c` stays `string` (section 2), where SINK-TYPES section 4 said it would give `CSource`.
   If you agree, that line of the inventory wants a one-line amendment by the docs lane.
2. The constructors stop the program on a bad value. The alternative is `CSource?`, which the
   emitter would unwrap in about a hundred places for a case that is a compiler bug.
3. `join(List<CSource>, fixed)` gives `CSource`. `CsvText` and `LogText` could have the same rule;
   this pull request does not add it.
4. `CAP_LIT(body, n)` still takes its length from the syntax tree, separately from the literal
   (limit 1). A constructor that returns both from the same bytes would close that.
