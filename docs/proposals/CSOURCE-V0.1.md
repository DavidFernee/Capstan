# CSource v0.1: a typed text for generated C

**Status:** implemented in this pull request, for David's review.
**Direction it answers:** David, 9 December 2026: "Keep S2 strict", then "Let's build CSource for
the emitter" (decision S2 of [SINK-TYPES-V0.1.md](SINK-TYPES-V0.1.md): file contents have no
format-agnostic write, and the cost is the compiler's code generator).
**Author:** Claude (review session, CSource sub-agent).
**Revised** the same day, on David's decision: `c_escaped()`, a constructor from text that was
already escaped, is removed (section 2.1); the emitter decodes each literal and gives the bytes
to `c_string()` (decision S2-7 of SINK-TYPES-S2-FILE-CONTENTS.md).
**Revised again** after an independent review: `c_string()` writes no comment delimiter (section
2); two constructor results may not be joined with nothing between them (section 3, limit 3);
the emitter's struct prefix is `St_`, not `S_` (section 3, limit 4).
**Superseded in part** by [CSOURCE-V0.2.md](CSOURCE-V0.2.md): limit 3 of section 3 was a rule
about one spelling, and a second review showed eight routes round it. Keeping tokens apart is
now a property of the type. Limits 2 and 3 below are rewritten; the rest stands.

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

Three builtins. Each returns one token or stops the program (exit 101, CWE-94); none can return
text outside its token class, whatever it is given.

| Constructor | Result | Rule |
|---|---|---|
| `c_ident(prefix, name)` | one identifier, `prefix` followed by `name` | `prefix` is a string literal that the compiler reads: a letter, then letters, digits or underscores, ending in `_`, and not one of the seventeen prefixes that begin a C or C++ keyword with an inner underscore (`static_`, `thread_`, `typeof_`, `and_`, `not_`, `or_`, `xor_`, `co_`, `const_`, `contract_`, `dynamic_`, `reinterpret_`, `char8_`, `char16_`, `char32_`, `wchar_`, `atomic_`). `name` is a `string` of one or more bytes in `[A-Za-z0-9_]`, checked at run time |
| `c_digits(n)` | the decimal digits of `n` | `n` is an `int` and must not be negative |
| `c_string(t)` | one string literal, quotes included, holding the bytes of `t` | `t` is `string` or `Tainted`; any bytes at all. It refuses no input (only the runtime's limit on the length of a string applies). The token holds neither `*/` nor `/*` |

The prefix list is every prefix, ending in an underscore, of a keyword of C11, C17 and C23, of
C++ up to C++26 with its alternative spellings, and of the C++ transactional memory extension.
`tests/unit/csource_tokens.py` derives it from the keyword sets and requires the checker to
refuse exactly those. The first version listed fourteen by hand and missed `typeof_`
(`typeof_unqual`, C23), `contract_` (`contract_assert`, C++26) and `atomic_` (`atomic_cancel`
and two more, in compilers that implement the extension).

Why each exists, and why in this form:

- **`c_ident` takes the prefix.** The emitter never writes a source name bare: it writes `u_x`,
  `fn_main`, `St_0List_Sint`, `f_name`. Requiring the prefix makes that the only way, and it is what
  makes the keyword question disappear: the result starts with a letter (so it is not a reserved
  identifier, C11 7.1.3) and has an underscore after its first character, and every C and C++
  keyword of that shape is excluded by the prefix check at compile time. So `name` needs only a
  character check, with no keyword table at run time. `name` may begin with a digit or be `while`:
  after `u_` both are ordinary identifiers. A name the compiler generated holds `$` since #1012
  (`List$Map$int`), which `c_ident()` refuses; the emitter writes it through `cn()` in
  `compiler/codegen.cap` first, which escapes it into `[A-Za-z0-9_]` (`0List_SMap_Sint`), so no
  other character occurs in the generated C of any program in the repository (section 5). The mangling function was not made
  the constructor: it lives in the checker and returns the `string` the rest of the compiler
  compares and looks up, and `c_ident` re-checks its output for the price of one pass.
- **`c_digits` is not `int_to_str`.** The other text types accept `int_to_str(n)` and interpolated
  numbers as fixed text. `CSource` does not: `"x -" + int_to_str(-1)` is `x --1`, a different
  program. So a number enters through `c_digits`, which has no sign. It is a number
  (`#line 12`, a tag, a length). The first version also used it as the tail of a name (`_t12`,
  `a0`, `v_Some_0`); since v0.2 a numbered name is one `c_ident()` result, because digits that
  may follow fixed letters may follow fixed `0` or `0x` as well.
- **A signed constant is a library function, not a builtin.** `c_int(n)` in
  `compiler/codegen.cap` is three lines of Capstan over `c_digits`: `INT64_C(5)`, `INT64_C(-5)`
  (the sign is inside the macro's parentheses), and `INT64_MIN` for the one value C cannot write
  as a literal.
- **`c_string` includes the quotes; `escape_c` stays a `string`.** SINK-TYPES section 4 expected
  `escape_c` to return `CSource`. It does not, deliberately: the body of a string literal is C
  source only between quotes. Outside them, `escape_c("x; system(0)")` is `x; system(0)`
  unchanged, so a `CSource` body joined in the wrong place would be code. A constructor must
  return a whole token, so the quotes belong to it, and escaping and quoting are one function in
  each implementation (`cap_c_string` in `runtime/capstan_rt.h`, `rt_c_string` in
  `lib/native/rt.cap`, `b_c_string` in `bootstrap/capstan0.py`). `escape_c()` keeps its meaning
  and its type: the compiler's lexer still stores its output as a literal's text, and the code
  generators decode that form. Nothing takes its output as C.
- **Operators need no constructor.** `c_op()` in `codegen.cap` maps the eleven operators Capstan
  shares with C to fixed text (`if (op == "<=") { return "<="; }`). An unknown one becomes the
  undeclared name `CAP_UNSUPPORTED_OPERATOR`, which no C compiler accepts.
- **No comment constructor.** The emitter's comments are fixed text. If a later emitter wants
  computed text in a comment, that is a new constructor with its own rule (no `*/`, no line
  break, no backslash before a line break), not a relaxation of these.

What is hazardous inside a string literal and how `c_string` handles it: `"` and `\` are
escaped; `?` becomes `\?`, so no trigraph can form (`??/` is a backslash under `-trigraphs` and in
ISO modes); every byte outside printable ASCII, including NUL, line breaks and all non-ASCII,
becomes three octal digits, the longest octal escape C reads, so it cannot absorb a following
digit (a hexadecimal escape would: `\x41` followed by `1` is one character); `//` and `%` are
inert in a literal. No escape that `c_string` writes depends on what follows it.

**Comments.** `*/` is inert in a literal only while the literal stands in code. The first
versions wrote it as it stood, so fixed text `/* name: ` + `c_string(x)` + ` */` with `x` =
`*/ return 42; /*` was a program that returned 42: inside a comment a quote means nothing, and
the token's own bytes closed the comment. Now a `/` that follows `*` is written `\057` and a `*`
that follows `/` is written `\052` (the test is on the bytes of the input, so `*/*` is
`*\057\052`). The token therefore holds neither `*/` nor `/*`, whatever it is given: placed in a
block comment it cannot close it, and it cannot open one there either (which `-Wcomment`
reports, an error under `-Werror`) or in code read by a tool that does not know string
literals. A line comment needs nothing more: the token holds no line break (they are octal), no
backslash before a line break, and ends in a quote, so it cannot end `// ...` or splice the
next line into it, and `??/` cannot form because every `?` is `\?`. What is covered is the
token itself. Fixed text that puts a token after an unclosed quote, inside a character
constant, or in the file name of `#include` (where C reads no escapes) is the programmer's own
wrong C (limit 2). `tests/unit/csource_tokens.py` puts every token of its corpus inside block
and line comments and requires the preprocessor to leave nothing behind.

`escape_c()` is unchanged: it still writes `*/` as it stands. Its output is a `string` that no
sink takes as C, and the lexer's stored text and both decoders (`lit_decode()` here,
`lit_bytes()` in the native backend) are therefore untouched. So `c_string(lit_decode(s))` is
no longer `"` + `s` + `"` for every stored text `s`: it is that except where `s` has a `/`
after a `*` or a `*` after a `/`, which now appear in octal. The generated C of a program
changes in exactly the string literals that hold `*/` or `/*` (and stays the same bytes at run
time): in the compiler's own generated C that is the literals of its comment fragments.

### 2.1 Why there is no constructor from escaped text

The first version had a fourth builtin, `c_escaped(body)`: it took a string said to be in
`escape_c()` form, checked it at run time, and put quotes around it. The emitter used it because
the syntax tree holds each literal as the escaped text the lexer made, and `c_string(t)` was
rewritten by the checker to `c_escaped(escape_c(t))`. It is removed, for three reasons.

1. **It was a validator, and nothing proved it.** If it accepted one form that `escape_c()`
   cannot produce (a short octal escape that takes in the digit after it, a backslash at the end,
   a `?` that completes a trigraph) a crafted string became C. `c_string` has no such question:
   it takes bytes, and every byte has exactly one spelling.
2. **It made a run-time stop of what the types can rule out.** Whether a `string` is a
   well-formed body is not a property the checker can see. With no function from a body to
   `CSource`, there is nothing to get wrong: a program cannot say "this is already escaped".
3. **The emitter did not need it.** `lit_decode()` in `compiler/codegen.cap` turns the stored
   text back into the literal's bytes, and `c_string()` escapes them again. `escape_c()` writes
   each byte in exactly one way, and `lit_decode()` reads exactly that language (a printable
   ASCII character other than `"`, `?` and `\` as itself; those three after a backslash; any
   other byte as a backslash and three octal digits, and only those bytes), so
   `c_string(lit_decode(s))` is `"` + `s` + `"` for every text it accepts that holds no `*/` or
   `/*` (those two are written in octal since the review; see "Comments" in section 2), and the
   generated C was byte for byte what it had been. Any other text is not something the lexer produced from any source
   file: the stored text of every `N_STR` node and every test name is the output of
   `escape_c()` (`lexer.cap`, the four places that make a `T_STR` token; `checker.cap`, the
   pieces of an `html"..."` literal) or the empty string. So it is reported as an internal
   compiler error and the compiler stops (exit 70) without writing C. No source program can
   reach that stop; a later change to the compiler that built a literal node some other way
   would, and would be told at once.

The length in `CAP_LIT(literal, n)` is now the length of the same decoded bytes, so the literal
and its length cannot disagree (open question 4 of the first version).

## 3. The property, and its limits

**Every byte of a `CSource` value was written by the programmer as fixed text or produced by a
constructor that returns one token of a known class.** So data (a name from the source program,
the contents of a string literal, a file path, a number) cannot end a token early, start a new
one, or otherwise change the structure of the generated C around it. It follows from the
text-type rule (nothing is tracked: each rule looks at the expression in front of it) and from the
three constructors, which are the trusted part: about 55 lines in `runtime/capstan_rt.h`, 45 in
`lib/native/rt.cap` and 17 in `bootstrap/capstan0.py`, plus `c_prefix_fault` in the checker.
`lit_decode()` is not part of it: C never sees the text it reads, only what `c_string()` makes of
the bytes it returns, so a wrong decoder gives a wrong string in the program, not different C.

Limits, plainly:

1. **It does not show the C is the right C.** A wrong fixed fragment, a wrong name, a length
   that does not match its literal, or a call with its arguments in the wrong order is still a
   compiler bug. Translation validation is a separate line of work.
2. **Fixed text is trusted as written, but not next to a token.** Fixed text that makes no
   sense in C is still the programmer's own, fixed text joined to fixed text is unrestricted,
   and data can still choose which fixed fragments are joined, in what order and how often
   (`if (x) { c += "("; }`, a `bool` in an interpolation, `c_op()`): a program that maps input
   to one-character fragments can spell anything, and that is the program's own doing. What
   fixed text can no longer do is change a token made from data: `"u_" + c_digits(n)`,
   `"0" + c_digits(17)` and `"L" + c_string(s)` are refused (v0.2), because fixed text meets a
   `CSource` value only with a separator on its own side. Fixed text still decides where code
   is: a constructor result that it places inside a comment, a literal or a directive is not a
   token there.
3. **One token each, and the type keeps them apart** ([CSOURCE-V0.2.md](CSOURCE-V0.2.md)). The
   first form of this limit was a rule about adjacent calls in one expression
   (`c_digits(0) + c_digits(17)` is `017`), and it said plainly what it did not see: a result
   kept in a variable, returned from a function or stored in a list and joined later, and
   fixed text that separates nothing (`c_digits(0) + "1"`). A second review turned each of
   those into a program that compiled. The rule is now carried by the type: a `CSource` value
   may begin and end with a token, so wherever two pieces of C text meet, in `+`, `+=`, an
   interpolation or `join()`, one of the two bytes that meet must be a separator the compiler
   can see (at an end of fixed text written in the join, or at the end of a `CChunk`), unless
   both are fixed text. A variable, a field, a function result and a constructor call show
   nothing, so two of them never meet. A number is no longer the tail of a name written as
   fixed text: `_t12` is `c_ident("_t", int_to_str(12))` and `v_Some_0` is
   `c_ident("v_", name + "_" + int_to_str(0))`, each one token. The emitter was rewritten to
   build under the rule, with the same output. `CsvText` keeps the first form
   (`escape_csv(a) + escape_csv(b)` is refused where the two calls are adjacent): in CSV fixed
   text and numbers are legitimately parts of a field, so the idea needs its own design there.
4. **Lexical, not semantic.** `c_ident` returns one identifier that is not a keyword. It does not
   know what that identifier names in the C environment: `c_ident("INT64_", "MAX")`,
   `c_ident("cap_", "panic")` and `c_ident("EXIT_", "FAILURE")` are a macro of `<stdint.h>`, a
   function of the runtime and a macro of `<stdlib.h>`. Choosing a prefix that the runtime and the
   headers leave free is the emitter's job. One of its prefixes was not free: the runtime
   includes `<sys/stat.h>`, whose macros begin with `S_` (a prefix POSIX reserves for that
   header), so a Capstan struct named `IFMT`, `IFDIR` or `IRUSR` (about thirty such macros with glibc)
   became `S_IFMT`, a number, and the generated C did not compile. Structs are now `St_Name`,
   and `tests/unit/emitter_prefixes.py` holds the emitter to it on every machine the suite
   runs on: it takes the prefixes from the `c_ident()` calls in `codegen.cap`, preprocesses
   the runtime header with the C compiler, and requires that no macro begins with any of them
   and that no other identifier of the headers begins with a prefix the emitter uses at file
   scope. Two prefixes are used only where a system name cannot be met: `f_` names struct
   members (glibc declares the member `f_handle` and the tag `f_owner_ex`, in other name
   spaces), and `u_` names locals and parameters, which may shadow the BSD typedefs `u_char`,
   `u_int` and `u_long` in the one function that declares them.
5. **Each constructor can be wrong**, and the guarantee is conditional on each, by name (SINK-TYPES
   section 6.1). They are small and total, and the tests give each its hostile inputs on all three
   implementations.
6. **Stage 0 does not enforce the rule.** `bootstrap/capstan0.py` has no static types. It accepts
   the type name and implements the constructors, so it prints the same bytes; the self-hosted
   checker is what refuses a program.
7. **`c_ident` and `c_digits` stop the program** on a name that is not one or a negative number,
   as an index out of range does. For the compiler that is right: such a value is a compiler bug,
   and the stop names it instead of emitting C. A program that builds C from input validates
   first (`validate_ident`); `c_ident` therefore takes `string`, not `Tainted`. `c_string` takes
   either and stops on nothing.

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

### 4.1 Literals after the revision

`gen_expr()` decodes a literal's stored text (`lit_decode()`, which allocates nothing when the
text holds no escape, as 93% of the compiler's own literals do) and passes the bytes to
`c_string()`, which measures first and allocates the exact size. Done naively this was slower:
7,168 M instructions against 6,974 M (+2.8%), most of it one more collection. The reason was not
the decoding but that `generate_lines()` runs the generator up to twelve times (eleven passes
that collect range facts and discard their text, then the one that is kept), so each of the
5,504 literals was decoded and escaped twelve times, as it had been validated twelve times
before. A collection pass now writes an empty literal in its place: the facts do not depend on
what a literal holds, and only the pass that is kept pays. Measured the same way as above, the
compiler before the revision against the compiler after it, same input, identical output:

| | before the revision | after | |
|---|---|---|---|
| instructions, `valgrind --tool=cachegrind --cache-sim=no` (cloud, x86-64) | 6,974 M | 6,751 M | -3.2% |
| bytes allocated, C-built compiler (`CAPSTAN_GC_STATS`) | 555.8 MB | 521.0 MB | -6.3% |
| bytes allocated, native compiler | 814.9 MB | 770.1 MB | -5.5% |
| peak heap, native compiler under `CAPSTAN_MAX_HEAP=64M` (N5) | 51.2 MB | 51.2 MB | none |
| user and system CPU time, 20 runs each, alternating (aarch64 VM on the MacBook) | median 0.583 s (0.552 to 0.704) | median 0.558 s (0.514 to 0.585) | -4% |

## 5. Evidence

- Generated C is byte-identical before and after the first version for the compiler itself
  (build, `--keep-checks` and test mode), the language server, and every `.cap` file in the
  repository outside `tests/reject` and `tests/diagnostics`, in build and test mode: 787 outputs
  compared. The revision was compared the same way against the first version: the same 787
  outputs of the base sources are identical, and so are the 795 outputs of the revised tree
  except in six that call `c_string()` themselves (the compiler in four configurations, four
  calls each, and `tests/accept/csource.cap` in two, twenty calls each), where
  `cap_c_escaped(cap_escape_c(x), loc)` is now `cap_c_string(x, loc)` and nothing else differs.
  No literal changed its spelling: the lexer's escaping is canonical, and the decoder refuses
  anything that is not.
- `lit_decode()` was run outside the compiler against an independent model: the inverse of
  `escape_c()` on every 1-byte and 2-byte string and 20,000 random ones; and on every text of up
  to four symbols (and a sample of five) over a hostile alphabet, accepted exactly when it is
  `escape_c()` of something and otherwise the internal error (32,232 rejections).
- `tests/unit/csource_tokens.py` (run by `tests/run.sh`): the three constructors on the C
  backend, stage 0 and, with `--native`, the native backend, against a model and against C
  compilers. `c_string` on every 1-byte and 2-byte string, about 900 hostile strings and random
  ones: the same token from each implementation, and a C program built from the tokens, compiled
  with `-Wall -Wextra -Werror` as ISO C11 (trigraphs on), GNU C11, GNU C11 with `-trigraphs` and
  the C23 modes, writes back exactly the input bytes and lengths. `c_ident` on keywords, reserved
  spellings and long names after five prefixes; every byte outside `[A-Za-z0-9_]` at the start,
  middle and end of a name stops the program. `c_digits` at the edges of `int64`. The refused
  prefixes are derived from the keyword sets.
- `tests/accept/csource.cap`: every position and every constructor's edge cases, the same bytes
  from the C backend, the native backend and stage 0. `tests/accept/csource_separated.cap`:
  separated results, and `c_string()` inside a comment. `tests/reject/text_csource_adjacent_*.cap`
  and `text_csv_adjacent_*.cap`: two constructor results with nothing between them.
  `tests/reject/text_csource_*.cap` (49 others):
  every position refuses computed text; the prefix rules; no number hole; `escape_c()` output is
  not `CSource`; `c_escaped()` is not a function. `tests/runtime/csource_*.cap` (3): `c_ident`
  and `c_digits` stop on a hostile value.

## 6. Open questions for David

1. `escape_c` stays `string` (section 2), where SINK-TYPES section 4 said it would give `CSource`.
   If you agree, that line of the inventory wants a one-line amendment by the docs lane.
2. `c_ident` and `c_digits` stop the program on a bad value. The alternative is `CSource?`, which
   the emitter would unwrap in about a hundred places for a case that is a compiler bug.
3. `join(List<CSource>, fixed)` gives `CSource`. `CsvText` and `LogText` could have the same rule;
   this pull request does not add it.
4. Answered by the review: the emitter's struct prefix is `St_` (limit 4), which changes every
   generated file that names a struct.
5. A program may declare `struct CSource` (or `Html`, `LogText`, `string`): the builtin type wins
   wherever the name is used as a type, so nothing reaches `CSource` that way, but the
   declaration is accepted and the diagnostics read "expected CSource, found CSource". Refusing
   a declaration named like a builtin type, as one named like a builtin function already is
   (CWE-694), would be a checker change outside this work.
6. The generator runs up to twelve times for one compilation (section 4.1). Literals no longer
   pay for the discarded passes; names and numbers still do, and a collection pass that built no
   text at all would save more than this revision did.
7. Answered by the review: a join of two constructor results with no fixed text between them
   is refused (limit 3). The stronger property, across variables and lists, is now carried by
   the type (CSOURCE-V0.2.md).
