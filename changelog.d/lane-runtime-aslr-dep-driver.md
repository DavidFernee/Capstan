- The driver enforces ASLR and DEP at build time (decisions 4 and 5 of 15 December 2026): `bin/capstan`
  and the Makefile always link with `-fPIE -pie -Wl,-z,noexecstack -Wl,-z,relro -Wl,-z,now` on Linux
  (PIE is macOS's default), and every executable the driver links, for `build`, `run`, `test` and both
  native routes, is checked before it is kept or run (`tools/aslr_dep_check.py`): it must be
  position-independent (native executables: static and loading nothing), with a non-executable
  `PT_GNU_STACK` (or, on macOS, no `MH_ALLOW_STACK_EXECUTION`) and no writable and executable
  segment, and so must every library the dynamic loader would load for it. Otherwise no executable is
  produced. Tested with C compilers that add `-no-pie`, `-z execstack` or a library without DEP.
- The driver's library check no longer reads the dynamic loader's `--list` text (a library path
  holding a newline could forge a line of it, and GitHub's runners print an unexplained unnamed
  line): it finds the libraries itself from the DT_NEEDED entries of the executable and of each
  library, checking every file the loader could choose (search paths, `/etc/ld.so.cache`, the
  system directories, `/etc/ld.so.preload`), and refuses a name or search path with a control
  character (review of #1161). Tested with such a path, and with native executables that would load
  libraries.
