# Annex E (informative) Known deviations of the implementations

## E.0 General

This annex records where the implementations in the repository, at commit `042a197b`, were
found to differ from this document or from each other while the document was written. Each
entry was reproduced with the program shown (the test suite reports when one of the programs
shown is no longer accepted, so that its entry can be removed), using the self-hosted compiler with its C backend
("the compiler") and the stage 0 translator ("stage 0"). The native backend runs only on
x86-64 Linux and was not run; statements about it come from reading `compiler/native.cap`.

Nothing here is normative. An entry is a defect in an implementation, an undecided point of
the language, or a place where this document chose the stricter of two readings; which of the
three is for the language's owner to decide.

## E.1 The compiler accepts or does something this document does not allow

**E.1.1 A constant read before it is initialised (§7.3).** An initialiser may call a function
that reads a constant declared later. The compiler accepts the program; the constant is read
before it has a value. For an `int` the value read is 0. For a struct, list or string the
program ends with "internal error: invalid memory access" and status 105, which is not a stop
of §B. Stage 0 ends with an uncaught Python `NameError`.

{{example: deviations/const_read_early.cap}}

**E.1.2 Holes of interpolated strings are not delimited as expressions (§5.9).** The compiler
replaces an interpolated string by tokens before parsing, so a hole whose text is not one
expression can change the structure around it. The compiler and stage 0 both accept the
following and print `12`.

{{example: deviations/hole_not_expression.cap}}

**E.1.3 A variable named `to_text` captures interpolation (§5.9).** The conversion of a hole is
a call of the built-in `to_text` by name, and a variable of a function type with that name
takes precedence (§13.4). Both implementations print `pwned`.

{{example: deviations/to_text_variable.cap}}

**E.1.4 Character literals (§5.7).** The compiler accepts `'''` (value 39) and a character
literal whose byte is a line feed (value 10). After the second, the lines of later diagnostics
are counted one short. Stage 0 rejects `'''`.

**E.1.5 Trailing commas.** The compiler and stage 0 accept a trailing comma in parameter lists,
argument lists, field initialisers, variants, payloads and type-argument lists:
`int f(int a, int b,)`, `f(1, 2,)`. The grammar does not.

{{example: deviations/trailing_comma.cap}}

**E.1.6 The arrow (§5.10).** The compiler and stage 0 accept white space between the `-` and
`>` of an arrow: `fn(int) - > int`.

{{example: deviations/arrow_space.cap}}

**E.1.7 Empty lists.** The compiler and stage 0 accept empty type arguments on a declaration
that is not generic (`P<> p = new P<>{x: 1}; g<>(1)`), and a variant with an empty payload
list (`enum E { A() }`, `E.A()`, `case A()`). The grammar requires at least one item in each.

{{example: deviations/empty_lists.cap}}

**E.1.8 `new List<T>?()` (§13.4).** The compiler accepts `new List<int>?()`, with type
`List<int>?`. Stage 0 rejects it.

**E.1.9 Names in closures (§11.2).** The compiler accepts a closure parameter, and a variable
declared in a closure body, with the name of a variable in scope at the closure; inside the
closure the name then refers to the closure's own. Everywhere else such a declaration is
rejected (§12.2).

{{example: deviations/closure_names.cap}}

**E.1.10 Type names as other names.** `int`, `bool`, `string`, `List` and the other built-in
type names can be used as the names of functions, parameters and variables
(`int string(int bool) { return bool + 1; }`). This document does not forbid it (§7.1 reserves
them only for types); it is recorded because it is easy to forbid now and hard later.

**E.1.11 A method is also a function.** A method `m` of struct `S` can be called as
`S__m(value, args)`. This document does not specify that name.

**E.1.12 The byte-order mark (§5.1).** `docs/SPEC.md` and a comment in `compiler/lexer.cap` say
that a byte-order mark is allowed as the first character of a file. The compiler rejects such
a file ("unexpected character (byte 239)"), and this document follows the compiler.

## E.2 Stage 0 differs from the compiler

Stage 0 performs no checking (§4.5), so it accepts programs the compiler rejects. For accepted
programs, these differences in execution were found:

**E.2.1** Subtraction that overflows reports `CWE-190`, not `CWE-191`. Its stop messages have
no file or line.

**E.2.2** In `a.f = e`, stage 0 evaluates `e` before `a`; the compiler evaluates `a` first, as
§12.3 requires. The two agree for `a[i] = e` and for `+=`.

{{example: deviations/field_assignment_order.cap}}

**E.2.3** Stage 0 has no check of call depth and no storage limit: unbounded recursion ends the
Python interpreter (a segmentation fault, status 139), where the compiler stops with
`CWE-674`.

## E.3 Rules outside the stable core that the compiler applies to core programs

§4.2 allows an implementation to reject a program under a rule of a part of the language that
is not yet stable. The compiler does so for these programs, which use only the stable core:

- **Hard-coded credentials (`CWE-798`).** A string literal in a known credential format, and a
  non-empty string literal that initialises or is assigned to a variable, field or constant
  whose name contains `password`, `passwd`, `secret`, `apikey`, `api_key`, `token`,
  `private_key` or `credential`. `string token = "abc";` is rejected.
- **Comparing credentials (`CWE-208`).** `==` or `!=` on strings where an operand is a variable
  or field with such a name, or one that looks like a password (`pwd`, `pass`, `passphrase`).
- **Credentials in comments (`CWE-615`).**
- **Names of banned functions** (`system`, `md5`, `strcpy` and others): a call of an undeclared
  function with one of these names gets a diagnostic of its own.

It also issues warnings, which do not reject a program unless the compiler is run in its
strict mode: `CWE-563` (a variable never read, unless its name begins with `_`), `CWE-561`
(unreachable statement, or an `else` clause of a `match` that names every variant), `CWE-570`
and `CWE-571` (a literal condition), `CWE-390` (an empty `else`), `CWE-1164` (assignment of a
variable to itself), `CWE-783` (`&&` inside `||` without parentheses), `CWE-547` (comparison of
a security-related name with a number) and `CWE-546` (a comment about unfinished security
work).

## E.4 Observations on stops

**E.4.1** `a - b` reports `CWE-191` (integer underflow) when the result is too large as well as
when it is too small (§B.2).

**E.4.2** When the compiler's runtime stops a program with `CWE-674`, output that the program
has written and that is still buffered is lost; for other stops it is written. Output is not
part of the stable core.

**E.4.3** The built-in `assert` stops with the identifier `test`, which is not a CWE
identifier, while the warning the compiler gives for `assert` outside a test cites `CWE-617`.
