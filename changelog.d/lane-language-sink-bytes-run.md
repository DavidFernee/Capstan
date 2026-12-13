- **`Bytes` never become trusted text (review rv7).** What is read out of `Bytes` or a `ByteBuffer`
  (`at()`, `len()`, and arithmetic on them) now has the new type `ByteInt`: the same integer as
  `int`, into which an `int` converts and which never converts to `int`, whatever holds it. Text
  made from one is `Tainted` (`char_str()`, `taint_char()`) or `LogText` (`int_to_str()`, an
  interpolation), never `string`, and a `ByteInt` does not choose trusted text by position. The
  new decoder `text_of_bytes(Bytes) -> Tainted?` (well-formed UTF-8 with no NUL; C runtime, native
  runtime and stage 0, agreeing byte for byte) is the one way from bytes to text. This closes the
  route `bytes_of_text(t)` then `char_str(b.at(i))`, which rebuilt untrusted input as a `string`
  and reached a path. **Source change:** a variable that holds `b.at(i)` or `b.len()` is declared
  `ByteInt`, and `int_to_str()` of one is `LogText`.
- **`run()`: data stands only as the value of an option (review rv7).** An argument is fixed text,
  or a join that begins in fixed text with `--name=`; a number computed at run time,
  `validate_ident()` output and every other `Arg` value stand only after that `=`, never as an
  argument by themselves, before `"--"` or after it. `run("id", who)`, `run("kill", "--", pid)`
  and `run("sleep", "--", n)` are now refused (CWE-88); write `run("id", "--user=" + who)`. The
  rule no longer depends on the list of launchers, which stays as defence in depth for the program
  position, now matches a name both as written and without its version suffix (`i386`, `x86_64`,
  `uname26`), and gains the review's names (`ssh-agent`, `ccache`, `git`, `ninja`, `cargo`, `npm`,
  `java`, every `ld-linux…`/`ld64.so…` loader, `qemu-…`, `wine…` and others). Positional data
  arguments return with a declared program interface.
- **Review rv10:** `ByteInt main()` is refused (CWE-20), as `exit()` of a `ByteInt` already was:
  the exit status leaves the program. The launcher list now matches a name with architecture and
  build suffixes taken off as well as version suffixes (`busybox-x86_64`, `toybox-x86_64`,
  `python3.12-amd64.static`), and adds `py`, `R`, `sqlite3`, `lldb`, `psql`, `mysql`, `mariadb`,
  `duckdb` and the editors `vi`, `vim`, `nvim`, `gvim`, `ex` and `emacs`.
- **`run()`: data is only a number until programs declare their interfaces (decision S3a).** In an
  option's value (`"--name=" + …`) the data is `int_to_str(n)` or an interpolated `int`, checked
  when the argument is made: a negative number stops the program (CWE-88). A `validate_ident()`
  result and every other `Arg` value whose text the call does not show are refused in every
  position (CWE-88), because a word can name a program that the program runs
  (`tar --to-command=`, `sort --compress-program=`, `rsync --rsh=`, `man --pager=`). **Source
  change:** `run("id", "--user=" + who)` no longer compiles.
