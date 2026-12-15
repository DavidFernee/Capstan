- `capstan debug` starts gdb (lldb on macOS, or with `--debugger lldb`) on a program built from
  `.cap` files with debugging information, or on a built executable, with address randomisation
  left on, so the program's ASLR and DEP check passes (decision 12 of 15 December 2026). Under
  gdb the program runs through `bin/capstan-launch` as gdb's exec-wrapper, so preopened
  directories work as under `capstan run`. `--batch` runs it to the end with a backtrace on a
  signal and returns its status. `capstan profile` wraps `perf record -g` and `perf report` on
  Linux and refuses elsewhere for now. Both have `--dry-run`, which prints the exact command.
