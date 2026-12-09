- **`run()` arguments are `Arg` only** (decision S3 of `docs/proposals/SINK-TYPES-V0.1.md`): no `string` computed at run
  time and no `Tainted` value is an argument of `run()` in any position, after `"--"` too (CWE-88). `Arg` is a new text
  type with three sources and no constructor from `string`: fixed text (a literal, a `const`, a constant parameter); a
  number (an `int` passed to `run()` after `"--"` is converted by the compiler, and `int_to_str(n)` joins after
  non-empty literal text, `"--lines=" + int_to_str(n)`); and `validate_ident()` output taken where it is made
  (`Arg? a = validate_ident(t);`). `Path`, the fourth source, arrives with directory capabilities; until then a file
  name from input is refused. **Behaviour change:** `run("convert", "--", tainted, "out.png")` and every other computed
  argument after `"--"` was accepted and is now an error; `tests/accept/untrusted.cap` is changed to the new rule, and
  `run("ls", 5)` is now refused because a number must follow `"--"` (the diagnostics test uses a `bool` instead).
- The launcher list (`sh`, `env`, `nice`, ...) no longer carries the guarantee: the `Arg` rule applies to every program
  and is checked for listed programs as well. The list stays as defence in depth against a validated identifier or a
  number read as a command; it now ignores letter case and version suffixes (`eNv`, `SH`, `tclsh8.6`, `node18`,
  `bash-5.2`) and gains `ionice`, `taskset`, `chrt`, `setpriv`, `fakeroot`, `valgrind`, `parallel`, `rbash` and others.
