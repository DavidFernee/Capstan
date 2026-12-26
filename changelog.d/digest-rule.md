- **What is computed from input may only be compared (decision 14b).** What arithmetic, a byte's value or a
  digest without a key makes of something input gave can no longer be printed, written to a file, sent, passed
  to a command or used as the exit status; `compiler/checker.cap` refuses it with CWE-916, through variables,
  fields, collections, closures and calls. Compare it, or use `seachest_cmac()` to store or send a digest. A
  program that prints a number it read plus one is refused too. `docs/SPEC.md` says what counts and what the
  rule does not see.
