# CSource v0.2: tokens are kept apart by the type

**Status:** implemented on `lane/language/ctoken`, for David's review.
**Direction it answers:** David, 9 December 2026: "by type", asked whether "data cannot change
the token structure of generated C" should stay a rule about one spelling
([CSOURCE-V0.1.md](CSOURCE-V0.1.md), section 3, limit 3) or become a property of `CSource`.
**Author:** Claude (review session, CToken sub-agent).

## 1. What was wrong

v0.1 refused `c_digits(0) + c_digits(17)` (it is `017`, octal 15) when the two calls stood next
to each other in one expression. An independent review showed that the rule read a spelling,
not a value. All of these compiled and gave `017`, `1e9`, a wide literal or one name from two:

- a helper `CSource one(int n) { return c_digits(n); }` used as `one(0) + one(17)`; a generic
  identity; a field, a variable or an unwrapped optional joined to a constructor result;
- `c += c_digits(0); c += c_digits(17);`
- `join(parts, "")`, and `join(p, "") + c_digits(1)`;
- an empty named constant between two results;
- fixed text that separates nothing: `c_digits(0) + "1" + c_digits(7)`,
  `c_digits(1) + "e" + c_digits(9)`, `"0x" + c_digits(10)`, `"0" + c_digits(17)`,
  `"L" + c_string(s)`, `"u8" + c_string(s)`.

## 2. The rule, as a programmer reads it

*(Sections 2 to 7 are the history. Since round 7 the rule is the one of section 8 and of
`docs/SPEC.md`, "Fixed text of C source": the set of separators below is narrower there, and two
pieces of fixed text no longer meet freely.)*

A `CSource` value is a piece of C text that may begin and end with a token made from data. So:

> **Wherever two pieces of C text meet, one of the two bytes that meet must be a separator
> that the compiler can see. Two pieces of fixed text meet freely.**

"Meet" is every way text is joined: `+`, `+=`, an interpolation, and `join()`.

**A separator** is white space (space, tab, line break, carriage return) or one of
`( ) [ ] { } , ; = * & | ^ ! ~ ? : < > / %`. A `+` or `-` also separates what follows a piece;
before a piece, it separates only when the same fixed text shows a separator just before it
(`"(-"`, `" -"`: `1e+5` is one number, so a sign alone says nothing). Letters, digits, `_`, `$`,
`.`, quotes, `\`, `#`, `@`, a backquote and bytes outside ASCII are not separators.

**The compiler can see a separator in two places only:**

1. at the beginning or the end of **fixed text written in the join**: a string literal, or a
   `const` whose value is a literal (the compiler reads the value). An empty literal or constant
   is nothing: the pieces on its two sides meet.
2. at the end of a **`CChunk`**. `CChunk` is a second type: C source that is empty or ends with
   a separator. Anything may follow a `CChunk`. It says nothing about how it begins.

Everything else of type `CSource` shows nothing at either end: a constructor call, a variable,
a parameter, a field, a list element, a map value, an unwrapped optional, a function or closure
result, a generic value. Two of them never meet, whatever they hold, and fixed text meets one
only with a separator on its own side:

```
c_digits(0) + c_digits(17)            refused            a + b               refused (two variables)
c_digits(1) + "e" + c_digits(9)       refused            a + ", " + b        accepted
"0" + c_digits(17)                    refused            "f(" + a + ")"      accepted
"L" + c_string(s)                     refused            c += x              refused
"x = " + c_digits(17) + ";"           accepted           c += ", " + x       accepted
```

**`CChunk`.** A value becomes a `CChunk` (an initialiser, an assignment, an argument, a
`return`, a field, an element, a type argument) only when the expression shows that it ends
with a separator: it ends with fixed text whose last byte is one, or with a `CChunk`. A
`CSource` variable is never a `CChunk`; a `CChunk` is a `CSource` wherever one is wanted.
`k += x` must leave `k` a `CChunk`. `List<CChunk>` and `List<CSource>` are different types, as
are `CChunk?` and `CSource?`.

**`join(list, sep)`.** For a `List<CSource>` the separator is fixed text that is not empty and
begins and ends with a separator (`", "`, `"\n"`); the result is `CSource`. For a `List<CChunk>`
the separator is empty or ends with a separator; the result is a `CChunk`.

**Fixed text is read, so it must be visible, and two things may not be in it.** A constant
parameter (`const string p`) is not fixed text for `CSource`: its text is written by the caller.
A piece of fixed text may not hold a backslash that ends a line (a backslash followed by a line
break, or by the end of the piece, with or without blanks between), because C joins the next
line to it before it reads tokens: `"0\\\n" + c_digits(17)` would be `017` although a line
break is a separator. And it may not hold `??` or end with `?`: `??/` is that backslash in ISO C
before C23.

**Numbered names.** `"_t" + c_digits(n)` is fixed text that ends in a letter meeting a token,
so it is refused; the name is built as one token instead: `c_ident("_t", int_to_str(n))`. When
the name argument is `int_to_str(...)`, the prefix need not end in an underscore: it is a
letter, or an underscore and a lowercase letter, followed by letters, digits or underscores
(`_t`, `a`, `cap_test_`). The result is the prefix and decimal digits (a negative number has a
`-`, which stops the program as any bad name does). No keyword of C or C++ has that shape:
every keyword that ends in a digit begins with an underscore and a capital (`_Decimal32`), and
`tests/unit/csource_tokens.py` derives this from the keyword sets. A name with a part and a
number is `c_ident("v_", name + "_" + int_to_str(i))`. Neither needs a new builtin: the runtimes
and stage 0 are unchanged, and all three implementations give the same bytes as before.

`CToken`, the type the review suggested for constructor results, is not added. It would be a
type that can only stand between two pieces of fixed text, and the emitter returns bare names
and numbers from functions that also return whole expressions (`gen_expr`), so the obligation
has to travel with every `CSource` value anyway. Making `CSource` itself the type that cannot
meet its own kind is the same guarantee with one type fewer.

## 3. Why it is sound

Two facts about every value, by induction over the ways a value is made.

**(J) In any `CSource` or `CChunk` value, the byte before a constructor result, if there is
one, is a separator or a sign that follows a separator; the byte after it, if there is one, is
a separator or a sign.**
**(K) A `CChunk` value is empty, or ends with a separator, or with a separator and a sign.**

A value is made by a constructor (one token: J holds, nothing before or after), by fixed text
(no token), or by joining two values `x` and `y`. A join adds exactly one new pair of
neighbours: the last byte of `x` and the first byte of `y`, when neither is empty. The checker
computes for each side a set of what that byte may be (`c_edge` in `compiler/checker.cap`):
*separator*, *fixed text that is not one*, *open* (a token, or unknown), and *may be empty*, in
which case the set also holds whatever is beyond the empty piece. Literals are read byte by
byte; a `CChunk` is *separator or empty* on the right by K and *open or empty* on the left;
every other `CSource` expression is *open*. The join is accepted only if no combination pairs
*open* with *open* or with *fixed* (`c_edges_meet`). So in an accepted join either both bytes
are fixed text, and no token has a new neighbour, or one of them is a separator the checker
read, and J holds for a token on the other side. K is kept the same way: a value is given the
type `CChunk` only where the set for its right end holds nothing but *separator* and *empty*.
`+=` is the join of the target, taken at its type, with the right side; `join()` is the join
of element, separator, element, with the element taken at its type; an interpolation is a `+`.
Nothing is tracked across statements, and nothing needs to be: what a variable shows is its
type, and its type shows either nothing or K.

Every route by which a value moves keeps its type, so none can add knowledge the checker does
not have: variables, parameters, fields, elements, map values, enum values, optionals, type
arguments, closures and function results are `CSource` (open at both ends) or `CChunk` (K, which
was shown where the value entered the type). There is no conversion from `CSource` to `CChunk`
except through an expression that shows the separator, and containers of one are not
containers of the other.

**From J to tokens.** No line splice and no trigraph exists anywhere in the output: a fixed
backslash is always followed, in its own piece, by a byte that is neither a blank nor a line
break; `c_string()` writes a backslash only before `\`, `"`, `?` or a digit; fixed text has no
`??` and no final `?`, and `c_string()` writes every `?` as `\?`. So the bytes C tokenises are
the bytes of the value. Take a constructor result in code (see the limits for what "in code"
excludes). The byte before it is a separator, which is part of no identifier, number, literal
or prefix, or a sign after a separator, which is not part of a number (a sign continues a
number only after `e`, `E`, `p` or `P`): so a new token begins at the result. An identifier
ends where the next byte is not a letter, a digit, `_`, `$`, a backslash or a byte outside
ASCII; a number, which is digits only, ends where the next byte is none of those and not `.`
or `'` (a sign cannot continue it: it has no exponent letter); a string literal ends at its
own closing quote, takes no encoding prefix (`L`, `u`, `U`, `u8`, `R` are letters and digits)
and no suffix (C++). A separator or a sign is none of the continuing bytes. So the result is
exactly one preprocessing token, of its own class, whatever data it was made from.

Two literals with white space between them (`c_string(a) + " " + c_string(b)`) are accepted:
each is one token, and C then concatenates adjacent literals into the bytes of `a` followed by
the bytes of `b`. That is exact for these tokens, because no escape `c_string()` writes can
take in a following byte (octal escapes are three digits). Two literals with nothing between
are refused by the general rule, although C would read them the same way.

## 4. What it still does not promise

1. **That the C is the intended C.** Wrong fixed text, a wrong name, arguments in the wrong
   order are still compiler bugs.
2. **Fixed text is trusted as written, and it decides where "code" is.** A result placed by
   fixed text inside a comment, a string or character literal, an `#include <...>` or another
   directive is not a token there, or is read by the preprocessor's rules. `c_string()` cannot
   close a comment it stands in (v0.1); the other two are inert in one. Fixed text can define a
   macro that pastes or stringifies its arguments. The property is about how C divides the
   text into preprocessing tokens (translation phases 1 to 3), not about what macros and the
   compiler then do with them.
3. **Fixed text meets fixed text freely**: `"0" + "17"`, `"cap_" + "add"`, a `CSource` variable
   holding `"1e"` followed by `"+5"` are the programmer's own text. Data can still choose which
   fixed fragments are joined and how often.
4. **Lexical, not semantic** (v0.1, limit 4): `c_ident()` returns one identifier that is not a
   keyword; what it names is the emitter's business. A numbered name whose prefix begins with
   an underscore is reserved at file scope (C11 7.1.3); the emitter uses `_t` for locals.
5. **The constructors can be wrong**, and stage 0 enforces no checker rule (v0.1, limits 5, 6).
6. **`CsvText` keeps the v0.1 rule** (two `escape_csv()` results may not be adjacent in one
   expression). The idea does not carry over cheaply: in CSV, fixed text and numbers are
   legitimately parts of a field (`"n=" + int_to_str(n)`, which `tests/accept/text_types.cap`
   uses), so "fixed text that is not a separator may not meet a field" is false there, and only
   quoted fields are atomic. It needs its own design (a field type and a row type).

## 5. What it costs the emitter

`compiler/codegen.cap` builds under the rule and its output is byte for byte what it was (831
outputs of the corpus compared, section 6). What changed:

- **Lists joined with nothing between** hold `CChunk`: the output pieces (`Gen.out`, the
  chunks, the indentation pads), the hoisted declarations (`Seq.pre`) and the parts of a
  statement expression (`"({ "`, `"__auto_type _t1 = x; "`, `"_t1; })"`), which all end with a
  separator already.
- **`emit()` takes a `CChunk`**: nearly every line ends with `;`, `{`, `}` or `)` in the
  expression that builds it, and is pushed as before, with no allocation. `emit_open()` takes
  the five lines that end with a word or a name (`else`, `} else`, the two `#` lines) and
  joins the line break to them. `#line` directives are pushed as `"#line "` and the number
  with its line break joined on.
- **A function name with its parenthesis** is a `CChunk` (`"cap_neg("`, `"cap_str_at("`), so
  the argument follows it directly. Names that were assembled from fixed parts in variables
  (`fname + "_proved"`, `"cap_list_get" + u + "("`) are chosen whole instead (`arith_call()`,
  and an `if` beside each use): a variable shows nothing, so fixed text may not meet it
  without a separator, even when both are fixed.
- **Numbered names** are `c_ident()` results: `_t12`, `a0`, `cap_test_3`, `v_Some_0`.
- One line that joined a variable holding `" == NULL"` to an expression is two lines.

A collection pass (v0.1, section 4.1) now writes no `#line` directive: its text is discarded.
The measurements are in section 6.

## 6. Evidence

- `tests/unit/csource_tokens.py`, "joins": random functions that build C source from
  constructor results, fixed fragments (separators, and letters, digits, dots, signs, quotes,
  prefixes, backslashes, trigraphs), constants, `CSource` and `CChunk` variables, fields,
  optionals, generic boxes, lists and `join()`, helper functions, a generic identity, `+=` and
  interpolations. The checker says which it accepts; those are run, their text must equal a
  model's, and an independent C tokeniser (trigraphs, splices, comments, `$` and universal
  character names, preprocessing numbers, every literal prefix, raw strings, literal
  suffixes) must read every constructor result as exactly one token of its class. A list of
  gluing attempts, which holds every route of section 1, must each be refused; a list of
  emitter shapes must each be accepted; planted glued texts must each be noticed by the
  tokeniser check. Eight versions of the checker with one part of the rule removed were each
  reported by it.
- `tests/reject/text_csource_glue_*.cap`: one program for each route and each kind of fixed
  text that separates nothing. The ten `text_csource_adjacent_*` programs of v0.1 are refused
  as before.
- `tests/accept/csource_chunk.cap`: the legitimate shapes, on the C backend, the native
  backend and stage 0.
- **Byte identity.** The base branch's sources do not meet the new rule (its emitter is the
  code that was rewritten), so no single compiler takes both trees. The comparison therefore
  uses the new compiler with the four join checks switched off (a local patch, not
  committed), which has the new emitter and accepts everything. On the base tree, the old
  compiler against it: every `.cap` file outside `tests/reject` and `tests/diagnostics` in
  build and test mode, and the compiler (build, `--keep-checks`, test mode), the language
  server and the library test programs: 831 C outputs, all identical, and every log
  identical. On the new tree, the new compiler against the same patched one: 833 outputs
  and every log identical, so the checks change no output and refuse nothing in the tree that
  was accepted before, apart from the three accept tests this change rewrote. `make` and
  `make native` reach their fixpoints.
- **Cost**, compiling the compiler (`capstanc build`):

  | | before | after | |
  |---|---|---|---|
  | instructions, `valgrind --tool=cachegrind --cache-sim=no` (cloud, x86-64), base sources, old compiler against the new emitter with the checks off, identical output | 6,942.8 M | 6,796.5 M | -2.1% |
  | the same, new sources, checks off against checks on | 6,927.3 M | 6,929.1 M | +0.03% |
  | user and system CPU time, medians of 20 alternating runs (aarch64 VM on the MacBook, shared): base sources, old against the new emitter | 0.546 s (0.524 to 0.625) | 0.539 s (0.519 to 0.743) | within noise |
  | the same, new sources, checks off against checks on | 0.554 s | 0.562 s | within noise |
  | bytes allocated, C-built compiler, base sources (`CAPSTAN_GC_STATS`, aarch64) | 539.6 MB | 534.7 MB | -0.9% |
  | peak heap, native compiler compiling the new sources under `CAPSTAN_MAX_HEAP=64M` (N5) | | 50.4 MB | |

  The emitter is not slower: a numbered name costs what the join it replaces cost (one
  number-to-text and one join), `emit()` still pushes three pieces a line, and the lines that
  end with a word are five. The saving is the `#line` directives no longer built in the
  passes whose text is discarded, eleven of the twelve passes of a self-compilation. The
  checks read each literal of a C join once or twice and are not measurable.

## 7. After review: fixed text is read as C (rounds 4 to 6, December 2026)

The rule of section 2 keeps two tokens apart. Three rounds of independent review showed that
fixed text can undo it without joining any two tokens, by changing what C reads the next piece
as. The rule that answers all of them is one sentence: **every literal of fixed text is read
as C from its first byte, in code, and must end in code**. A constructor result is one whole
token, so if no literal ends anywhere else, every literal begins in code, and the reading is
exact. `c_lit()` in `compiler/checker.cap` is that reader; `docs/SPEC.md` (the `CSource` row)
states each rule with its diagnostic. In the order they were found:

- **Depth.** Fixed text nested more deeply than the checker reads was accepted unread. Every
  limit in the sink rules now fails closed.
- **Control bytes.** Only a tab and a line feed stand in fixed text. GCC passes over a NUL
  between a backslash and the line break, and GCC and Clang splice a line at a backslash before
  a lone carriage return, which is therefore not a separator either.
- **Comments.** A comment exists only whole inside one literal, and fixed text never ends with
  `/`. `l + "/" + r` with `"*" + p` after it had written `v_a/*v_p; check(1); /* done */`.
- **String and character literals.** A literal exists only whole inside one piece and closes
  on its line: `"puts(\"hello " + c_string(t) + " \");"` let the input close the string and
  write code after it. Raw strings are refused, and a quote after a word that is no prefix.
- **Directives.** A directive exists only whole, with its line break, inside one literal, so no
  constructor result stands on a directive's line; `#line` alone may be continued. `#include`
  names a header on a list kept in the checker (the runtime's headers and the system headers
  they include), so that no macro exists which the checker cannot know of. A macro defined in
  fixed text may not hold `#` or `##`.
- **Macros that quote or join.** No constructor result stands inside the parentheses of
  `assert`, `offsetof`, the `va_` family, `asm`, `_Pragma` or any name reserved for the C
  implementation. The one exception is the `INTn_C` family with exactly one `c_digits()` result
  as its argument, which is how `c_int()` writes a constant: digits joined to the macro's
  fixed suffix are one integer constant.
- **Words across two literals.** Two pieces of fixed text join freely, so a join may not write
  `asm`, `_Pragma`, a tabled macro's name, a reserved name or a word before a quote across two
  literals.
- **Names.** Every `c_ident()` result has an underscore in it (a numbered prefix must hold
  one), so none is `i386`, `unix` or another name a target predefines; no prefix begins a
  tabled macro's name. The emitter's member `a<n>` of a policy's saved arguments is `a_<n>`.

What it cost the emitter: the three lines it wrote as a directive or a comment without their
line break are whole literals now, and `a<n>` is `a_<n>`. Apart from that member's name the
generated C of the corpus is byte for byte what it was.

What it refuses that C accepts is listed in the SPEC row. Section 4 above still holds for what
is not promised, with one item fewer: the macros of included headers are no longer outside
the rule, because the headers are listed.

## 8. After review round 7: fixed text is whole tokens of a listed set (December 2026)

Rounds 4 to 6 added rules that refuse known bad shapes, and each review found a spelling the
rules did not name: a C23 digit separator (`0.'0`, after which the quotes pair differently),
`%` and `:` in two pieces (the digraph for `#`), an attribute or `asm` reached through a macro
or with no macro at all (`__attribute__((weakref("system")))`), `#define v_x abort` before a
name chosen by data. Section 7's reader is therefore replaced by a rule in the positive form.
`docs/SPEC.md` ("Fixed text of C source") is the normative text; this is why it holds.

**The rule.** (1) A piece of fixed text is a sequence of whole tokens of a listed set, read by
one lexer (`c_lex`) from its first byte to its last; what the lexer does not recognise is
refused. The set is the union of C11, C17, C23, GNU C and C++ to C++23 read conservatively:
whatever is one token in any of them is one token in the set or is refused outright (digraphs,
`::`, `.*`, `->*`, `<=>`, digit separators, raw strings, literal suffixes, `$`, universal
character names, bytes outside ASCII), so no two dialects divide accepted text differently.
(2) Two pieces of fixed text that an expression puts side by side are read again as one text,
which must be accepted and have exactly the tokens of the first followed by the tokens of the
second. (3) Fixed text beside a constructor result shows a punctuator or a blank; beside a
value the checker cannot read it shows a blank or a closed punctuator, one that begins and
ends no longer token: `( ) { } ] ; , ~`, and `[` at the start of fixed text. A `CChunk` is
empty or ends with a blank or one of those.

**Why it is sound.** Invariant: every `CSource` value is a sequence of whole accepted tokens,
constructor results and blanks, and reading it as C from its first byte gives exactly those
tokens, in code state at each boundary between pieces. A piece alone satisfies it by (1): the
lexer accepts no piece that ends inside a literal, a comment, a number it could extend, or a
directive's line. A join adds one boundary. If both sides are fixed text the checker can read,
(2) compares the joined reading with the separate ones, which is the property itself. If one
side is a constructor result, its neighbour is a blank or a punctuator: an identifier, a digit
sequence and a string literal with no prefix each end at any punctuator or blank and begin
after one (digits excepted beside `.`), and the result holds no byte that changes the state
(`c_string()` writes `?`, `'`, the comment pairs and every byte outside printable ASCII as
escapes). If one side is a value of unknown text, the fixed side shows a blank or a closed
punctuator, and no token of the set begins or ends by joining one of those. Two unknown values
meet only after a `CChunk`, which ends the same way. Rules that are about more than one token
are local to a piece, so that no join can undo them: a directive is whole in its piece; the
token after a tabled or reserved name is in the same piece, and its parentheses close there;
the token after `[` is in the same piece and is not `[`. A blank piece between two values
therefore separates nothing that matters.

**Decisions.**

- *Macros.* Fixed text defines only object-like macros named `CAPSTAN_` and capitals, digits,
  underscores, and no `c_ident()` prefix begins with `CAPSTAN_`: so no result is the name of a
  macro of the program, and no such macro is a keyword or a header's macro. The body holds no
  `#`, no tabled and no reserved name, so it cannot stand for `__asm__` or `INT64_C`. A
  function-like macro is refused: tracking its uses through every piece of a program cannot be
  done by a rule that looks at one expression, and a function does the same work. A macro that
  stands for `(` does not make a call of the name before it (C11 6.10.3p10: the `(` must be
  the next preprocessing token), which the attack pass confirmed on GCC.
- *Reserved names* (`__x`, `_X`) are treated as macros that may quote or join, as in round 6,
  and that now covers `__asm__`, `__attribute__`, `_Pragma`, `__declspec`, `__builtin_...`,
  `_Generic`, `__typeof__` and `__extension__` without a table: their parentheses close in
  the piece, so they take no constructor result. The emitter's `__auto_type` and four other
  plain keywords are listed as taking no parentheses.
- *Directives.* `#pragma`, `#ident`, `#warning`, `#assert`, `#sccs`, `#embed`,
  `#include_next`, `#import`, line markers and the null directive are refused: the emitter
  needs none (it writes `#include "capstan_rt.h"`, `#define CAPSTAN_NET_IPV4 1` and `#line`).
- *What a directive's line or a macro hides* (found by the review session's check of this
  round). The rules about neighbouring tokens read the text as it is written, and C reads it
  after the preprocessor: a directive's line is taken out, a conditional takes out the lines
  it skips, and a macro puts its body in. Three spellings used that gap: `#if 0` around a `)`
  left `asm (` open for a constructor result as an operand constraint, and around a `]` made
  `a[` and `[deprecated(...)]]` one attribute; `#define CAPSTAN_L [` used twice is `[[`; and
  `#define CAPSTAN_O "r" (0), "r" (0 + f (` hid a `(` that took the `)` the text shows closing
  `asm`. So the conditionals are refused (the emitter needs none); a macro body holds no `[` or
  `]` and closes the parentheses it opens, so its uses neither open an attribute nor move a
  parenthesis; no directive stands between a tabled or reserved name and the end of its
  parentheses; and a directive's tokens are not the token before or after anything, so
  `[`, a directive, `[` is `[[`. With conditionals gone, every line the lexer reads is a line C
  reads, and every token C reads is one the lexer read or the body of a `CAPSTAN_` macro, which
  holds no `#`, `[`, `]`, unbalanced parenthesis, tabled or reserved name.
- *`c_string()` writes an apostrophe as `\047`* in the C runtime, the native runtime and
  stage 0, so that no result holds a byte C23 could read as a digit separator.

**What it costs the emitter** (no exemption; `compiler/codegen.cap` is checked like any other
program): 21 joins of an operator with a value held in a variable are written with a blank or
parentheses (`" * " + t`, `t + " ->"`, `"(*(" + t + "))"`, `"(!(" + eq + "))"`), and the two
forms of `#line` are one expression each. So the generated C differs from the previous
commit's in blanks and parentheses at those places and in `\047` for `'` inside string
literals; nothing else changes.

**Evidence.** `tests/unit/csource_tokens.py`: the model of the rule written again with
regular expressions agrees with the checker on random pieces and random joins of two pieces
(12,000 at the suite's setting); every random function the checker accepts is read token by
token by the independent C tokeniser, with no class of fixed text left out; 121 listed
attempts are refused (128 with the seven above). `tests/reject/text_csource_lex_*.cap`: one
program for each reproducer of review round 7, each family of the attack pass and each of
the seven (`_conditional_*`, `_directive_after_macro`, `_directive_between_brackets`,
`_macro_bracket`, `_macro_open_paren`, `_macro_close_paren`).

**After review rv13: no identifier is a macro the checker has not read.** Rounds 5 to 7 each
closed a shape that a macro made: a function-like macro, a macro standing for `asm`, a macro
standing for `[` or `(`. Review rv13 found the class behind them: an empty macro vanishes, so
`[` + `CAPSTAN_E` + `[` with `#define CAPSTAN_E`, or with the runtime's own empty header guard
`CAPSTAN_RT_H` and no `#define` at all, is `[[` to C, and `__builtin_cpu_supports CAPSTAN_E (`
moves the parentheses to the next piece; and ordinary names such as `CAP_NO_SANITIZE` and
`CAP_UNLIKELY` stand for `__attribute__` and `__builtin_expect`, reachable through
`c_ident("CAP_", t)`. The rule is now that every identifier in fixed text or a constructor
result means to C the token the checker reads, or a token sequence the checker has checked:

- *The macro environment is known.* `c_macro_rows()` in `compiler/checker.cap` is every macro GCC
  and Clang define with the listed headers and the runtime's headers included, with each
  standard from C11 to C23 (GNU and ISO) and the build's flags (optimised and fortified,
  sanitised, the network switch on), generated by `tools/gen_c_macros.py`; `tests/run.sh`
  regenerates it on the CI host and fails on any difference.
- *Fixed text names no macro*, except the tabled ones (which keep their own rule) and
  `C_MACRO_ALLOW`, a short hand-written list whose expansions the same tool checks with both
  compilers in every configuration: not empty, no `[`, `]`, `#`, steering word or reserved
  name (with the named exceptions: `main`'s fixed `_Pragma`, `bool`'s `_Bool`, the fortified
  `printf`'s `__printf_chk`), parentheses closed, each argument used once.
- *A macro of C source stands for one token.* The body of `#define CAPSTAN_...` is one number
  or one literal; an empty body is refused, and so is a name the headers define.
- *No `c_ident()` result is a macro.* A prefix that begins any macro of the table is refused,
  and a numbered prefix that some macro is followed only by digits. The emitter's prefixes
  were already clear of every macro (`tests/unit/emitter_prefixes.py`); two tests that used
  `S_` (which begins `S_IFMT`) use `St_`.
- *The cross-piece case* needs no rule of its own: with every macro either refused or
  non-empty, a piece that ends `[` and macro names ends with a token after `[` that is not
  `[`.

What it did not cover (section 9 replaces the table): a macro only another C library or another target defines (the table
is the CI host's; on another host the drift check says so and does not compare), and macros
given on the C compiler's command line.

**Decision (David, 10 December 2026):** conditional directives (`#if`, `#ifdef`, `#ifndef`, `#elif`, `#else`, `#endif`) stay refused in CSource, so every line the checker reads is a line the C compiler reads.

## 9. After review rv15: a positive vocabulary (December 2026)

Review rv13's answer (section 8, last part) was a table of every macro GCC and Clang define on the
CI host, and a refusal of the names in it. Review rv15 showed that a table describes one host and
refuses only what it lists, so anything it lacks is allowed:

- an empty implementation macro the table did not hold made `[[` with the `[` after it:
  `int u_v [__ARCH_WANT_RENAMEAT[deprecated(" + c_string(t) + ")]] = 0;` with `<sys/syscall.h>`
  on aarch64 Linux, and `[_GLIBCXX_TXN_SAFE[using gnu : section(...)]]` in C++ mode on the CI host;
- `printf(" + c_string(t) + ")` and `fprintf(stderr, " + c_string(t) + ")` (CWE-134), and
  `system(c_string(t))` (CWE-78), were accepted;
- `c_ident()` prefixes such as `sve_`, `ITIMER_` and `sigcontext_` begin aarch64 macros the table
  lacked;
- the expansion check covered 8 configurations, not the 48 it claimed; the drift check keyed only
  on `Linux-x86_64`; the independent model read the table from the checker.

**Decisions (David, 10 December 2026).**

1. *CSource names only a positive vocabulary.* Every identifier in fixed text is one of three
   kinds: a word of the C vocabulary, `c_vocab_rows()` in `compiler/checker.cap` (238 words, 219 since review rv17 dropped the keywords the emitter does not write;
   each with a one-line reason: the C11 keywords, `__auto_type`, `int64_t`, the runtime's types
   and the 174 runtime functions the emitter calls, the macros `NULL`, `bool`, `true`, `false`,
   `INT64_C`, `INT64_MIN`, `stdout`, `main`, `CAP_LIT`, the function `fflush`, and the ten names
   the emitted C declares: `argc`, `argv`, `args`, `i`, `len`, `p`, `r`, `recheck`, `tag`, `x`);
   a name that begins with `cv_`; or a `CAPSTAN_` macro of the program's own, which is any
   `CAPSTAN_` name but the runtime's header guards `CAPSTAN_RT_H` and `CAPSTAN_GC_H`
   (`C_RUNTIME_MACROS`; `tests/unit/emitter_prefixes.py` checks that the runtime defines no other).
   Not in the vocabulary, so refused on every host: `system`, `popen`, the `exec` family, every
   reserved `__x` or `_X` name but `__auto_type`, `assert`, `offsetof`, `_Pragma`, `__asm__`,
   `__builtin_expect`, and the other `INTn_C` macros.
2. *Every name made from data is in one namespace, `cv_`.* A `c_ident()` prefix must begin with
   `cv_` (CWE-94 otherwise). No C implementation, header or the runtime defines a name in it:
   `tests/unit/emitter_prefixes.py` checks the runtime's headers (preprocessed and as written)
   and `tools/gen_c_macros.py --check` every macro and identifier of the listed headers in all 48
   configurations. The emitter's prefixes moved into it: `u_` is `cv_u_`, `fn_` `cv_fn_`, `St_`
   `cv_St_`, `E_` `cv_E_`, `g_` `cv_g_`, `f_` `cv_f_`, `v_` `cv_v_`, `pol_` `cv_pol_`,
   `CapPolArgs_` `cv_CapPolArgs_`, `a_` `cv_a_`, `cap_recheck_` `cv_recheck_`, `cap_test_`
   `cv_test_`, and the numbered temporaries `_t` are `cv_t`; the emitter's fixed `fn_main` is
   `cv_fn_main` and the member of an empty struct `_empty` is `cv_empty`. So every name in the
   generated C changes, and nothing else does.
3. *printf, fprintf and puts are dropped* from the vocabulary entirely: the emitter needs none of
   them, and a fixed-format rule would be one more rule to get right.

**C++ is not in the promise.** The emitter produces only C, so `docs/SPEC.md` promises the token
structure in C11, C17, C23 and GNU C. The lexer still refuses what C++ reads differently (`::`,
literal suffixes, `[[`), which costs nothing and keeps the rule conservative.

**The macro check is live and keyed.** With the vocabulary positive, what a host's headers define
outside it does not matter, and the checker holds no macro table. `tools/gen_c_macros.py --check`
now shows the two things that do matter, with the compilers of the host it runs on, in every
configuration (GCC and Clang; `gnu11`, `c11`, `gnu17`, `c17`, `gnu2x`, `c2x`; plain, optimised and
fortified, sanitised, and with the network switch: 48, each preprocessed): every macro of the
vocabulary expands to tokens the rules allow (with three named exceptions: `main`'s fixed
`_Pragma`, `bool`'s `_Bool`, `INT64_C`'s `##`), and no macro or identifier of the headers begins
with `cv_`. Its result names the host, both compiler versions and the C library version. Where it
cannot run every configuration (a compiler missing, a host that is not Linux, a C library that is
not glibc, a standard not supported) it says NOT CHECKED and exits with status 2, which
`tests/run.sh` reports as a skip on a workstation and as a failure in CI. It has negative
controls for the shapes rv13 and rv15 used. Its output is deterministic.

**The model is independent.** `tests/unit/csource_tokens.py` holds its own copy of the vocabulary
and of the namespace and runtime-macro rules, written there and not read from the checker; random
pieces that use vocabulary words, `cv_` names, `system`, `printf` and the runtime's guards must be
judged the same way by both. Every rv15 reproducer is a `MUST_REFUSE` case there and a program in
`tests/reject/text_csource_vocab_*.cap`, together with the shapes the accept tests used to show
(`_Pragma`, `__asm__`, `assert`, `offsetof`, `__builtin_expect`, `printf`, `puts`).

**Reporting.** A name outside the vocabulary is reported as its own diagnostic ("names '...',
which is not in the C vocabulary of CSource"), beside any other fault of the piece and without
stopping the reading of the join it stands in, so the rules of sections 7 and 8 still speak where
they apply and their tests keep their diagnostics. The runtime's guards keep the diagnostic of
round rv13 ("names 'CAPSTAN_RT_H', a macro of the C headers").

**What it cost.** The emitter's fixed text was already inside the vocabulary (it was derived from
what `compiler/codegen.cap` writes); its 58 `c_ident()` prefixes and two fixed names moved into
`cv_`. Of the tests, about 30 pieces of fixed text in the seven accept programs and one runtime
program used names outside the vocabulary (`a`, `y`, `name`, `printf`, `_Pragma` ...): they use
`cv_` names now, and the five steering shapes moved to reject programs. Two reject programs
changed their expected diagnostic (`text_csource_ident_runtime_macro.cap`, whose prefix `CAP_` is
now refused as outside `cv_`, and `text_csource_lex_runtime_macro.cap`, whose `CAP_UNLIKELY` is
now outside the vocabulary); 41 test programs had their `c_ident()` prefixes moved into `cv_` so
that each still fails only for its own reason.

**What it does not cover.** Macros given on the C compiler's command line (a `-D` of a vocabulary
word); a host where the check says NOT CHECKED; and what a listed function does with the values it
is given (a listed runtime function called with the wrong arguments is a wrong program, not a
changed token structure).

## 10. After review rv17: generated C that does what the source language forbids (options, for David)

Review rv17 found the token structure held under every attack, and one finding that is not about
tokens. With only listed words and keywords, a program that writes C can still let data choose
*values* in places where the source language would never allow it:
`cap_write_file(CAP_LIT(c_string(t), INT64_C(c_digits(m))), ...)` writes a path the data names
(path traversal) and gives `CAP_LIT` a length the data names (an out-of-bounds read);
`cv_b[(" + c_digits(n) + ")] = 1` writes out of bounds; `((void (*)(void))(" + c_digits(n) + "))()`
lets the data choose a jump target with keywords alone. The vocabulary also lists words that make
authority or skip checks because the emitter needs them: `cap_write_file`, `cap_read_file_max`,
`cap_workspace_*`, `cap_host_directory`, `cap_dir_*`, `cap_host_tcp`/`udp`(`4`), `cap_tcp_connect`,
`cap_udp_open`, `cap_secret_env_bounded`, `cap_seachest_unsealed`, `cap_seachest_process_flags`,
`cap_exit`, every `*_proved` variant (which checks nothing), `CAP_LIT`, `cap_alloc`, `cap_vp`,
`cap_gc_root`, and the writable globals `cap_argc`, `cap_argv`, `cap_files`. The same review found
that fixed text could `#define CAPSTAN_NET_IPV4 1` and turn on IPv4, which Schooner forbids
(fixed below, L1). In each case the C is a valid program built from allowed tokens: what is wrong is
what it means. No rule about tokens can see that.

**(A) Only the compiler writes C.** `CSource`, its constructors and `write_c_file()` become a
privilege of the compiler's own modules (`compiler/`, as Seachest's internals are a privilege of
`lib/seachest/`; `path_in_seachest` and `seachest_internals_granted` in the checker are the
pattern), or of a build that passes a capability flag, as `--seachest-tests` does. An ordinary
program cannot write C at all, so none of the shapes above can be written by one. The compiler is
then the one program whose generated C must be right, which is already its obligation: the
vocabulary is, by construction, exactly the words `compiler/codegen.cap` writes (section 9). The
token rules stay as a defence in depth for the emitter itself.
*Cost, measured on 79ffcb6c:* outside `compiler/`, the programs that use `CSource` are tests only:
7 accept programs, 294 reject programs and 3 runtime programs, and the programs
`tests/unit/csource_tokens.py` generates (its driver, 154 refusal attempts, about 20 accepted
shapes, and 3,000 random functions a run). No program in `lib/`, `tools/`, `examples/`, `bench/` or
`verification/` uses it (`lib/native/rt.cap` implements the constructors, which is the runtime, not
a user). With a test flag (for example `--csource-tests`, which the tests pass as Seachest's tests
pass `--seachest-tests`) none of them breaks; without one all of them do, and the reject programs
would be refused for the privilege instead of their own reasons. The spec moves `CSource` out of
the user-facing types (`docs/SPEC.md` rows `CSource`, `CChunk`, `write_c_file`, `c_ident`,
`c_digits`, `c_string`) and into the compiler's internals.

**(B) A semantic rule about where data may stand, and no authority-minting words.** The checker
would have to know, for C, that a constructor result is never an index, a size, a length, an
address, a pointer converted to a function, or a path; that is, it would have to type the C it
reads, through casts, macros and the runtime's signatures. And the words cannot simply be removed:
the emitter writes `cap_write_file`, the `*_proved` variants, `CAP_LIT` with its length and the
rest, because the program it compiles asked for them and the checker of *that* program already
authorised them. The emitter's own output also puts `c_digits()` results in index, length and
argument positions (`[(" + c_digits(3) + ")]`, `CAP_LIT(..., c_digits(n))`). So B either breaks the
emitter or needs exemptions for it, which is A with more rules. It is the largest change and the
least certain to be complete: each review round has found a shape the previous rules did not name.

**(C) Generated-C behaviour is out of scope.** The promise stays what section 8 says: data is one
whole token. What the C means is the writer's responsibility, as it is for a program that writes a
file another program executes. Cost: nothing to build. But a Capstan program could then produce,
from data, a C program with exactly the vulnerabilities Capstan exists to make inexpressible, and
"vulnerabilities must be inexpressible" would hold for Capstan programs and not for the C they are
allowed to write.

**Recommendation: A, with a test flag.** The only program that needs to write C is the compiler,
and the vocabulary already is the compiler's vocabulary. A removes the class rather than its
instances, costs no test (with the flag), and leaves the token rules of sections 7 to 9 in place
for the emitter. C is honest but gives up the governing rule for one sink; B is the most work and
still needs A for the emitter.

**L1 meanwhile.** The runtime's switch `CAPSTAN_NET_IPV4` is one of its own CAPSTAN_ names now
(`C_RUNTIME_MACROS`, with the header guards): fixed text may not name, `#define` or `#undef` it.
Because nothing in C text can tell the emitter from any other program that writes C (the point of
A), the emitter no longer writes the `#define` either: `capstanc --net-ipv4` writes a comment, and
the C compiler is given `-DCAPSTAN_NET_IPV4=1` (`tests/net/` does). Without it the IPv4 calls do
not exist and the program does not compile, so the switch fails closed. Under A the emitter could
write the `#define` again.

## 11. Decision (David, 10 December 2026, afternoon)

Option A is adopted: only the compiler itself may write C. `CSource` and `write_c_file()` (and the other privileged constructors `c_source()`, `json_text()` and `file_bytes()` introduced with the path types) are a privilege of the compiler's own module set, identified by pinned content as Seachest membership is (PR #1050), never by a path or directory name. A test-only build flag lets the existing CSource tests run. The behaviour of generated C is then the compiler's responsibility, reviewed with the compiler.

**Implemented** on `lane/language/sink-integration` (the integration of the sink-type stack with the
path types), as section 12 describes. Two things changed from the wording above in implementation:
`write_c_file()` no longer exists (the path types removed every file builtin that takes a string;
C is written by `dir_write_c()` and `arg_write_c()`, which are privileged in its place), and
`c_source()` was removed rather than restricted: the emitter builds `CSource` itself, so no caller
was left, and a constructor from `string` that does not exist cannot be reached.

## 12. How option A is built (December 2026)

**What is privileged.** Three privileges, each a bit of a module's privilege set (`PRIV_*` in
`compiler/checker.cap`):

| Privilege | What only a module that has it may do |
|---|---|
| `PRIV_CSOURCE` | have `CSource` or `CChunk` in any type it declares (a variable, a parameter, a result, a field, a type argument: `List<CChunk>` too) or any expression it contains, so also call `c_ident()`, `c_digits()` and `c_string()`, join C, or take C that another module built; and call `dir_write_c()` or `arg_write_c()`, even with a literal (CWE-94) |
| `PRIV_FILE_BYTES` | call `file_bytes()` (CWE-434) |
| `PRIV_JSON_TEXT` | call `json_text()` (CWE-434) |

A file without `PRIV_CSOURCE` therefore cannot build C, hold it, or write it: C does not exist
outside the privileged set. In particular a program that imports a byte-identical copy of the
compiler's code generator (which is privileged, by its content) cannot take the C it returns:
the result's type mentions `CSource`, and the program's own file may not.

**Who has them: identified by content.** The build pins the modules (the Makefile's lists):

- `PRIV_COMPILER`, the compiler's own modules (exactly the Makefile's `SRC` without the table
  itself, which `tests/unit/privileged_modules.py` checks), with every privilege;
- `PRIV_FILE_BYTES`: the formatter (`tools/fmt.cap`), the native drivers
  (`tools/native_driver.cap`, `tools/native_aggregate_driver.cap`, and the verification modules
  `bin/capstan native` builds into them: `verification/ccam_native_x64.cap`, and the fifteen CCAM
  aggregate programs that `ccam_aggregate_native_checked_entry.cap` imports and that write their
  output with `file_bytes()`),
  Shroud's PNG encoder (`lib/shroud/png.cap`) and Halyard's WAV encoder
  (`lib/halyard/wave_write.cap`), with `file_bytes()` only;
- `PRIV_JSON_TEXT`: Shroud's accessibility encoder (`lib/shroud/a11y.cap`), with `json_text()` only.

The decision above names the compiler's own module set. The other modules are the remaining
callers that section 5.5 of [SINK-TYPES-PATHS-V0.1.md](SINK-TYPES-PATHS-V0.1.md) lists. Each is
pinned for its one constructor, by the same mechanism, so that none needs its path. Taking the
privilege away from them would remove Shroud's PNG and accessibility output, the formatter's
write-back and the native drivers' output. Making them compiler-only is possible once S2's
declared formats exist (`FileFormat<T>`, section 3.2 of the S2 design), and it is a question for
David. The other CCAM verification programs that call `file_bytes()` and the tests listed in 5.5 are tests.
They are not pinned: they use the test flag below.

`tools/privileged_table.py` writes `build/privileged_table.cap` for every build. It is a module of
`SRC`, compiled into the compiler. It holds each pinned text's SHA-256 with its privileges, and the
set of pinned lengths. It is generated, never committed: a committed table would change with
every change to the compiler, and every pull request that touched `compiler/` would conflict over
it. The table cannot pin itself (it cannot hold its own digest; the generator refuses), and it needs
no privilege. The loader (`compile()` in `compiler/main.cap`; the language server in
`tools/lsp.cap` likewise) gives each loaded file the privileges pinned for its text
(`privileged_member()` in `compiler/privileged_pin.cap`: a file is hashed only if its length is a
pinned length) and passes them to the checker (`Checker.privileged_files`), as it passes Seachest
membership (#1050). A checker that no loader told has no privileged file. The native drivers build
their checker without it, so a program they compile has no privilege.

This is the three layers of #1050 again:

1. **Identity is the text.** A file is privileged when its SHA-256 is pinned, wherever it is and
   however its path is spelt. `proj/compiler/evil.cap` (review rv22 B1) is an ordinary program.
   So is a copy of `compiler/codegen.cap` with one byte changed. An unchanged copy in another
   directory is privileged, because it is the compiler's text.
2. **The loader decides, once.** Membership is computed when the file is read, from the bytes that
   are then lexed and checked. No later step looks at a path.
3. **The checker enforces it at every use.** It checks every declared type (`check_type`) and
   every expression's type (`check_expr`), and the C writers and the encoders where they are
   called. One refusal is reported per line.

**The test flag.** `capstanc --privileged-tests` gives every privilege to the files named on its
command line, and to no file they import (the native `--rt` file is not one of them). It is for the
compiler's own tests. The CSource tests (`tests/accept/csource*.cap`, `tests/reject/text_csource_*`
and the other tests that build C, which say `// flags: --privileged-tests`), the generated programs
of `tests/unit/csource_tokens.py`, the tests and CCAM verification programs that call
`file_bytes()`, and the mutation campaign's mutant builds (a mutated module's text is not pinned). The
language server takes the same grant as the initialisation option `privilegedTests` (for the
document it checks, never for its imports, never with `release`), so that `tests/lsp/sessions.py`
can compare it with capstanc on those tests.
Why a user program cannot turn it on:

- it is a command-line option of the compiler and nothing else: no source text, pragma, import or
  environment variable sets it. Capstan has no build file, and `bin/capstan` only passes on what
  its own operator typed;
- `--release` refuses it (exit 2, "--privileged-tests is for the compiler's own tests and cannot be
  used with --release"), so no release build of anything contains code that it made privileged;
- it reaches only the files named on the command line. A library a program imports, the standard
  library, Seachest and the native runtime are judged by their content, flag or not. So a program
  built with it cannot lend the privilege to code it did not name;
- an operator who passes it is writing C on purpose, with the same authority as one who edits and
  rebuilds the compiler. The flag adds nothing a program could not already get with operator
  authority, and nothing a program could get without it.

**Stage 0.** `bootstrap/capstan0.py` has no checker: it translates the compiler once, without
types, and decides no privilege (its `file_bytes()` and `json_text()` are identity functions, as
before). It runs only to build the first compiler. That compiler (stage 1) checks its own sources,
and they must be privileged by their content: stage 1 is built from `SRC`, which holds the table
written from those same sources. From stage 1 on, every compiler in the chain decides privileges
from its own table. Stage 1 hashes the compiler's 1.2 MB of source with Seachest's SHA-256 under
Python, which adds about 8 seconds of CPU time to the bootstrap. The C fixpoint (stage 2 = stage 3)
and the native fixpoint both include the table, which is the same text in each step.

**Tests.** `tests/unit/privileged_modules.py` (shard rest, with the C-built compiler, and shard
native, with the natively compiled one) checks:

- `proj/compiler/evil.cap` is refused for each privilege;
- a one-byte change to `codegen.cap` is refused, and the unchanged sources are privileged in
  another directory;
- `--privileged-tests --release` is refused, and the flag reaches named files only;
- the table pins every module of `PRIV_COMPILER`, which is exactly `SRC` without the table.

`tests/reject/privileged_*.cap` and `tests/reject/file_format_constructor.cap` are refused without
the flag. The bootstrap fixpoint (C and native) shows the real compiler builds.

**Seachest's test authority, by content as well.** `--seachest-tests` used to grant Seachest's
internals to any file under a `compiler/` or `tests/seachest/` path, the same class of path rule as
rv22 (`tests/seachest/evil.cap` reached the internals, the nanosecond clock and the failure-test
service). It is now pinned by the same table ([SEACHEST-TESTS-PIN-V0.1.md](SEACHEST-TESTS-PIN-V0.1.md)),
with two roles of its own, apart from `PRIV_ALL`:

- `PRIV_SEACHEST_INTERNAL` (8), for the Makefile's `PRIV_SEACHEST_COMPILER`: the compiler modules
  that call Seachest's internals (`compiler/native.cap`, `compiler/seachest_pin.cap`,
  `compiler/privileged_pin.cap`, each of which calls `sc_sha256`);
- `PRIV_SEACHEST_TESTS` (16), for `PRIV_SEACHEST_TESTS`: the 22 Seachest tests that need its
  internals, its test services (`seachest_open_known_answer_test`, whose DRBG the caller seeds,
  `seachest_open_for_failure_test`, the `*_for_test` indicators) or
  its clock and jitter controls. The seven tests that use only `api.cap` are not listed.
- `PRIV_SEACHEST_TEST_SERVICES` (128), for the Makefile's `PRIV_SEACHEST_TEST_SERVICES`: the five
  Aldis known-answer tests, which need the known-answer-test handle for reproducible keys. It
  grants Seachest's test services alone, not its internals, clock or jitter controls; what those
  tests run of Aldis is pinned with them in the test table as dependencies without privilege
  (`PRIV_SEACHEST_TEST_DEPENDENCIES`), so that the closure rule keeps their role.

Either role counts only in a build that passes `--seachest-tests`, and `--release` refuses that
flag (exit 2) for every command that makes a program; `check`, which makes none, keeps it, so that
the compiler's sources still pass `check --strict --release --seachest-tests` (tests/run.sh). Test services, the clock and the jitter calibration need `PRIV_SEACHEST_TESTS`; the
compiler's role does not include them. `--privileged-tests` adds `PRIV_SEACHEST_INTERNAL` (never the
test role) to the files it names, so that a mutant of `compiler/native.cap` still builds in the
mutation campaign; it already grants `PRIV_ALL`, which is the stronger privilege. The table test
(`tests/unit/privileged_modules.py`) checks both lists exactly and that no other text holds a
Seachest role, and refuses a forged `tests/seachest/evil.cap`, `compiler/evil.cap` and
`ordinary/evil.cap`, a one-byte change to `tests/seachest/timer/timer.cap`, and the genuine timer
test without the flag, or built or tested with `--release`.

**The closure rule (review rv37, B1).** Names are global, so a pinned module runs whatever
declaration of a name the program supplies. An unchanged copy of `tools/native_driver.cap`, placed
beside a program's own `ccam_x64_emit_linux_elf()` (or beside a changed copy of
`verification/ccam_native_x64.cap`), wrote that program's bytes as `FileBytes`. The same was true
of `lib/shroud/png.cap` beside a program's own `Pixmap`, and of the compiler's modules beside a
changed `compiler/ranges.cap`. A pinned module now keeps a privilege only while everything it runs is
pinned too.

- `privilege_closure()` in `compiler/checker.cap` runs after monomorphisation. By then interface
  calls are direct calls, generic code is instantiated, and every closure call goes through a
  generated dispatcher that names every closure body of its type.
- From every declaration of a privileged file, it follows each function, policy and constant used,
  then theirs, through the generated dispatchers. It looks at every struct, enum and interface named
  on the way.
- Every declaration reached must live in a file pinned compatibly, or in Seachest:
  - the C source privilege, `PRIV_CSOURCE`, needs `PRIV_CSOURCE`;
  - `PRIV_FILE_BYTES` and `PRIV_JSON_TEXT` need the same privilege or `PRIV_DEPENDENCY`;
  - the Seachest and network roles need any pin.
- Otherwise the file loses the privilege. Each use is then refused with a message that names the
  unpinned declaration and its file.
- So a pinned module that would run the program's own function, or a closure the program passes it,
  loses its privilege. A program may still *call* a pinned module's API with its own data.
- Privileges that `--privileged-tests` grants by name are not taken away.
- One exception: `build/privileged_table.cap` cannot pin its own digest. Its two functions are what
  `privileged_pin.cap` reads to build a compiler, and they grant nothing in the compilation, so using
  them takes nothing away. The table a compiler is built with is an input of that build, as the
  Makefile's lists are.

The legitimate builds need their dependencies pinned. `PRIV_DEPENDENCIES` (`PRIV_DEPENDENCY`, 64,
with no privilege of its own) holds:

- the 53 `verification/` modules that the native drivers and the CCAM aggregate modules use;
- every other `lib/shroud/*.cap`, which `png.cap` and `a11y.cap` use.

`tests/unit/privileged_modules.py` checks these cases:

- refused: the driver copy beside a changed `ccam_native_x64.cap`; the `png.cap` copy beside a
  program's `Pixmap`; the compiler beside a changed `ranges.cap`;
- accepted: unchanged copies of the driver and of the compiler in another directory.

**The network receive (rv37, B2).** `tcp_receive()` and `udp_receive()` used to be granted to any
file whose path contained `lib/net/` or `tests/net/`, so `proj/lib/net/x.cap` reached raw network
bytes. They are now pinned by content in `PRIV_NET_RECEIVE` (32), with the closure rule. That list
holds `lib/net/address.cap`, `net_errors.cap` and `sealed.cap`, and the three network client
tests. A reject test checks `proj/lib/net/x.cap`.

**Option B: test authority exists only in the test toolchain (review GPT-6.2, 11 December 2026).**
The second review asked for production and test authority to be separated so that a production
compiler cannot grant test authority at all, in any mode. It is built that way. The two toolchains
are built from the same sources except for one module and one table:

| | production toolchain | test toolchain |
|---|---|---|
| compiler | `build/capstanc` (stage 2/3 fixpoint), `build/capstanc-native` | `build/capstanc-test` (`make test-toolchain`) |
| language server | `build/capstan-lsp` | `build/capstan-lsp-test` |
| CLI | `bin/capstan` | `bin/capstan-test` (it sources `bin/capstan`, which selects the test binaries by the name it is run as) |
| authority module | `compiler/authority_production.cap` | `compiler/authority_test.cap` |
| table | `build/privileged_table.cap` | `build/privileged_table_test.cap` |

The production table pins `compiler/authority_test.cap` with the compiler's privileges because the
production compiler compiles the test compiler, and that module writes no C and declares nothing
any production build links; pinning it grants nothing to a production build, since `SRC` never
names it, and it is what lets the production compiler build `build/capstanc-test` without a test
option. Every pin of a test file (Seachest's tests, the network client tests and the fixed test
modules) is in the test table only, and the last two are *gated*: held only under
`--privileged-tests`, in the byte of the row above the privileges a text always has
(`privileged_gated` in `compiler/privileged_pin.cap`; `authority_production.cap` grants none of it).

- `compiler/authority_production.cap` is the production toolchain's only source of test authority,
  and it has none. Its `test_option()` refuses `--seachest-tests` and `--privileged-tests` (the
  compiler exits 2: "exists only in the test toolchain") and sets nothing.
  `test_named_privileges()` is 0 and `test_toolchain()` is false, so the language server refuses
  `privilegedTests`: it logs that, and checks as without the option.
- `bin/capstan`, run as `capstan`, refuses both options before running anything.
- The native drivers refuse both options.
- The production table pins no Seachest test and no test module.
- The compiler's own Seachest role (`PRIV_SEACHEST_INTERNAL`: `native.cap`, `seachest_pin.cap` and
  `privileged_pin.cap` call `sc_sha256`) is a production privilege, by pinned text like the C source
  privilege. So the compiler builds itself, its language server and its native drivers with no
  test option.
- `compiler/authority_test.cap` is the only implementation of a test grant:
  - `--seachest-tests` marks the build as Seachest's own tests, so the texts the test table pins
    for Seachest's tests (`PRIV_SEACHEST_TESTS`) reach its internals, test services, clock and
    jitter controls. `seachest_test_build()` is then true, so no result is approved.
  - `--privileged-tests` gives the files named on the command line every option-A privilege and
    the compiler's Seachest role, never Seachest's test role. The test language server's
    `privilegedTests` option does the same for the open document.
- The test table pins everything the production table pins, and also:
  - Seachest's tests;
  - the fixed test modules of the compiler's own tests: `tests/privileged-test-modules.txt`, 310
    programs, every option-A privilege, by content and with the closure rule, held only under
    `--privileged-tests`;
  - the five network client tests (`PRIV_NET_RECEIVE_TESTS`), the raw receive, held only under
    `--privileged-tests`.
  Programs made while a test runs cannot be pinned, so they are confined to the test toolchain and
  named with `--privileged-tests`. These are the mutation campaign's mutants, the drivers and random
  joins of `csource_tokens.py`, `privileged_modules.py`'s `NAMED`/`HELPER` programs, and the test
  compilers of `password_schemes.py`.
- `tests/run.sh` builds the test toolchain (`make test-toolchain`). It compiles a test whose
  `// flags:` line holds a test option with the test compiler (`cfor`). Seachest's suites, the
  CSource token test, the PNG budget test, the password-scheme test and `capstan-test` runs of the
  CCAM verification tests also use the test toolchain. The coverage campaign instruments the test
  compiler (`build/stage-test.c`), which is the production compiler's code plus the test module,
  so the programs it measures are unchanged. The native shard builds a native test compiler for N2
  and for `privileged_modules.py`.

Checks:
- `tests/unit/privileged_modules.py` checks both tables against the Makefile's lists exactly. It
  checks that `tests/privileged-test-modules.txt` is exactly the flagged programs and the
  `capstan-test --privileged-tests` verification tests. It checks that the production compilers,
  C-built and native, refuse both options in `check` and `build`, with and without `--release`.
  On the test compilers it checks the option-A and Seachest grants as before.
- `tests/unit/production_authority.py` checks that `capstan` refuses both options in `check`,
  `build` and `test`, with and without `--release`. It checks that the production language server
  refuses `privilegedTests`, that `build/stage2.c` and `build/stage3.c` (the reproducible release
  artefacts) are built from `authority_production.cap` and name no test-toolchain file, and that
  `capstan-test` and the test language server do grant.

*The exact scope of the exclusion claim:*
- *Claimed.* No input to the production compiler, CLI, native drivers or language server can grant
  a test privilege: no option, initialisation option, environment variable, source text or file
  path, in any mode. Test grants are implemented only in `compiler/authority_test.cap` and given
  only to texts the test table pins, or to files named under a test option of the test toolchain.
  The production binaries contain the code that *enforces* the test roles (the checker refuses
  Seachest's test services and the privileged constructors). They contain no code that *grants*
  a test role.
- *Not claimed.*
  - The source tree contains the test toolchain, and anyone who can build from it can build and run
    `build/capstanc-test`. The claim is about the production binaries and the released artefacts,
    not about who may build what.
  - Stage 0 (`bootstrap/capstan0.py`) has no checker and grants or refuses nothing. It translates
    the production compiler once (section 12 above).
  - `bin/capstan` is one script for both CLIs. Run as `capstan` it uses only the production
    binaries and refuses the options. The test CLI is the same text run by another name, and its
    authority is the test binaries', which a release does not contain.

**The approved inventory of non-compiler privileges** (production table, each pinned by content
with the closure rule; adding a file to a list is an authority change):
- `file_bytes()` (`PRIV_FILE_BYTES`): the formatter `tools/fmt.cap`; the native drivers
  `tools/native_driver.cap` and `tools/native_aggregate_driver.cap`, the CCAM modules built into
  them (`verification/ccam_native_x64.cap` and 15 `ccam_aggregate_native_*` modules); and Shroud's
  PNG encoder `lib/shroud/png.cap`.
- `json_text()` (`PRIV_JSON_TEXT`): Shroud's accessibility encoder `lib/shroud/a11y.cap`.
- Raw network receive (`PRIV_NET_RECEIVE`): `lib/net/address.cap`, `net_errors.cap` and
  `sealed.cap` (the network client tests are in the test table only).
- Pinned dependencies without a privilege (`PRIV_DEPENDENCY`): the 53 `verification/` modules the
  drivers and CCAM modules use, and the rest of `lib/shroud/`.
- Seachest's internals (`PRIV_SEACHEST_INTERNAL`): the three compiler modules above.

Test table only: Seachest's 22 tests (`PRIV_SEACHEST_TESTS`) and Aldis's five known-answer tests
(`PRIV_SEACHEST_TEST_SERVICES`, the test services alone), both under `--seachest-tests`, the five
network client tests (`PRIV_NET_RECEIVE`, under `--privileged-tests`) and the 310 fixed test
modules (`PRIV_ALL`, under `--privileged-tests`).

**For David.** Beyond the compiler's own modules, the table pins: the formatter
(`tools/fmt.cap`), the native drivers and the CCAM modules built into them, and Shroud's PNG
encoder (`file_bytes()`); Shroud's accessibility encoder (`json_text()`); and now the 22 Seachest tests and the five Aldis
tests. Each of these lists is an authority decision. A change to any listed file changes its
digest, so the table is rebuilt from the Makefile on every build and is never committed.
