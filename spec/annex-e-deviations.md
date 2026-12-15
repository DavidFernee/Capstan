# Annex E (informative) Known deviations of the implementations

## E.0 General

This annex records where the implementations in the repository, at commit `042a197b`, were
found to differ from this document or from each other while the document was written, and
were later kept up to date as defects were corrected. Each entry was reproduced, with the
program shown where there is one (the test suite reports when one of those programs is no longer
accepted, so that its entry can be removed; the stage 0 entries are reproduced by the examples
of §B that record them), using the self-hosted compiler with its C backend ("the compiler") and
the stage 0 translator ("stage 0"). The native backend runs only on
x86-64 Linux and was not run; statements about it come from reading `compiler/native.cap`.

Nothing here is normative. An entry is a defect in an implementation, an undecided point of
the language, or a place where this document chose the stricter of two readings; which of the
three is for the language's owner to decide.

## E.1 The compiler accepts or does something this document does not allow

**E.1.1 A method is also a function.** A method `m` of struct `S` can be called as
`S__m(value, args)`. This document does not specify that name.

{{example: deviations/method_as_function.cap}}

**E.1.2 The native backend's executables are not position-independent.** §15.1 requires the
addresses of a program's code and data to be randomised. The native backend (`capstanc native`,
`capstan native --x64`) writes a static `ET_EXEC` executable whose code and data are at fixed
addresses; its stack, heap and buffers are randomised, and its start-up check refuses every other
condition of §15.1.

**E.1.3 Code can run before the start-up check.** The C runtime checks §15.1 in a constructor of
the executable. On Linux, a library named in `LD_PRELOAD` or `LD_AUDIT`, and the IFUNC resolvers
and constructors of every library loaded at start-up, run before it; on macOS, so do the
initialisers of a library named in `DYLD_INSERT_LIBRARIES`. Such code can change what the check
sees (the personality, the stack's protection, its own listing among the loaded objects) before
the check runs, so §15.1 holds against the program's own code and the system's libraries but not
against a hostile environment that can set those variables.

**E.1.4 Native routes without a start-up check.** The CCAM route (`capstan native` without
`--x64`, through the assembler and linker) and `--direct` write executables that make no check of
§15.1 before they start.

Entries for the following were removed when the compiler was corrected: a constant read before
it had a value (§7.3, now `CWE-457`); holes of interpolated strings that were not one expression
(§5.9); a variable of a function type named like a built-in function or a function, `to_text`
among them, which a call or a hole then called (§11.3, now `CWE-694`, generic functions
included); character literals holding a quote or a line feed (§5.7); trailing commas, a space
in the arrow and empty lists, which the grammar does not allow; `new List<T>?()`; names declared
in closures that hid an enclosing variable (§11.2); built-in type names used as the names of
functions, parameters and variables (§7.1); and the byte-order mark, which earlier
documentation said was allowed (§5.1).

## E.2 Stage 0 differs from the compiler

Stage 0 performs no type checking (§4.5), so it accepts programs the compiler rejects. Since the
corrections above it refuses, with a message, the programs that the compiler's lexer and parser
are tested to refuse, and a parameter or variable whose written type is a function type and
whose name is that of a built-in function or of a function that its file can see (§11.3); a
function of Seachest is visible everywhere, and another file's private function is not, as in
the compiler. A binding of `if (let ...)` or `match` with such a name, whose type stage 0 cannot
know, makes the translated program stop with `CWE-694` when the binding receives a function
value, where the compiler refuses the program; that is the one difference in what the two
accept or stop on for these names. For accepted programs, these differences in execution were
found:

**E.2.1** Its stop messages have no file or line.

**E.2.2** Stage 0 has no check of call depth and no storage limit: unbounded recursion ends the
Python interpreter (a segmentation fault, status 139), where the compiler stops with
`CWE-674`.

**E.2.3** Stage 0 makes no check of address-space layout randomisation or data execution
prevention before a program starts (§15.1): a translated program runs in whatever process the
Python interpreter has.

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

The observations formerly recorded here are settled: the identifier that `a - b` reports when
the difference is too large, by §B.2; the identifier of a failed `assert`, `CWE-617` in every
implementation (§B.4); and output written before a stop with `CWE-674`, which the compiler's
runtime now writes out as it does for every other stop.
