- Whole-program pins (decisions 10 and 16 of 13 December 2026): `build_source_pins()` writes the
  SHA-256 of each source file of the program being built into it, so the compiler carries the
  pins of its own sources. `unmark()` is allowed only when the program being compiled is exactly
  those files, and that is the program that decision 16 treats as one audited decoder. Programs
  that include compiler files verbatim alongside anything else get neither; tests cover the
  compiler's sources plus a file, the genuine lexer in another program, and an edited compiler.
