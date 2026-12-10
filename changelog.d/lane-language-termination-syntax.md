- Termination, first stage of the rollout (T8, docs/proposals/TERMINATION-V0.1.md): `decreases M`
  (an int, or a tuple compared lexicographically) after a loop's `)` or a function's or method's
  parameters, and the range `for (int i in a..b)`, whose bounds are evaluated once and whose
  variable cannot be assigned (CWE-835). Measures produce no code and may call nothing (CWE-835 on
  a loop, CWE-674 on a function); `decreases` is a keyword. Lexer, parser, checker, stage 0, the
  formatter and the grammar (`spec/grammar.ebnf`, marked not yet stable) know the syntax.
- `capstanc check --termination` (compiler/termination.cap) prints every loop and recursive call
  cycle of the checked program with the measure that proves it terminates, inferred or written, or
  "unproved" and which obligation failed (O1 to O3, R1 and R2). It refuses nothing yet.
  `tools/termination/ratchet.py` runs it over the repository, and the test suite fails if more
  loops or cycles are unproved than `tools/termination/baseline.txt` allows (today 1,253 of 3,238
  loops and 190 of 228 cycles, in the 412 of 558 programs that check on their own), or if a
  program stops checking on its own; the 146 built by concatenation, such as Shroud's, Aldis's
  and Seachest's tests, are listed in the baseline and not covered yet.
