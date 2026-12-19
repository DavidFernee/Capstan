- `capstan debug` starts gdb (lldb on macOS, or with `--debugger lldb`) on a program built from
  `.cap` files with debugging information, or on a built executable once the driver's post-link
  check passes it, with address randomisation switched back on: it never turns ASLR or DEP off
  itself, and the program's own start-up check stays the backstop (decision 12 of 15 December
  2026). Under gdb the program runs through `bin/capstan-launch` as gdb's exec-wrapper, so
  preopened directories work as under `capstan run`; under lldb none are passed (decision 14).
  `--batch` reads no init file, runs to the end with a backtrace on a signal and returns the
  program's status. `capstan profile` wraps `perf record -g` and `perf report` on Linux and
  refuses elsewhere for now. Both have `--dry-run`, which prints the exact command and compiles
  nothing. CI installs gdb for these tests on Linux.
