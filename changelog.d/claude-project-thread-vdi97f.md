- A program nested as deeply as Capstan allows (1,000 levels) now builds with Clang as it does with
  GCC. Clang refuses C nested more than 256 brackets deep, and can run out of stack on deeper C, so
  a program with, for example, 300 nested blocks or a 300-branch `else if` chain was accepted and
  then failed to build. `tools/capstan-cc` now raises both limits. Generated C is unchanged.
