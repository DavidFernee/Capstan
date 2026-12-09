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
- **`"--"` ends the options only where the program is sure to read it so**: as the first argument after the program, or
  directly after an option written with its value (`"--file=" + name`, `"--depth=3"`). An independent review found that
  `run("prog", "-c", "--", n)` accepted a negative `n` although that `"--"` may be the value of `-c`. **Behaviour change
  within this branch:** a number after a `"--"` that follows `-c`, `--file`, a plain word, an `Arg` value or a constant
  parameter is refused (CWE-88); `tests/accept/run_args.cap` moves one opaque `Arg` away from before `"--"` for that
  reason.
- An `int` literal that is not negative is a bare argument of `run()` anywhere (`run("nc", "-l", 8080)`): it is fixed
  text that cannot begin with `-`. `-9`, computed integers and every argument of a listed launcher keep their rules.
- The launcher list gains `toybox`, `busybox.static`, `tini`, `dumb-init`, `chronic`, `eatmydata`, `unbuffer`, `entr`,
  `faketime`, `gosu`, `su-exec`, `npx`, `pipx`, `uvx`, `bunx` and the shells `yash`, `elvish`, `nu`, `xonsh`, `osh`,
  `posh`, `pdksh`, and matches every listed name with Homebrew's `g` prefix as well (`genv`, `gnice`, `gxargs`,
  `gtimeout`, `gsed`, ...), derived from the list so the two cannot drift apart. `docs/SPEC.md` now says what `Arg`
  promises and what a deny-list of program names cannot.
