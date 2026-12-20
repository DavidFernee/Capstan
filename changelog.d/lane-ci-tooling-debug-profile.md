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
- `capstan debug` and `capstan profile` build through `tools/capstan-cc` and the driver's
  post-link check, always, as `capstan build` does. A ready-built program is checked before it
  starts, as a native image only if `tools/native_image.py` recognises the native backend's exact
  layout, so a C program linked `-static -no-pie` is refused. A missing gdb, lldb or perf is
  reported with how to install it. Tests show that a hostile `~/.gdbinit` or `~/.lldbinit` used
  interactively gets the program refused by its own start-up check (status 104).
