- Nothing runs before the ASLR and DEP start-up check (decision 9 of 15 December 2026, and the
  ruling on P2 of 20 December 2026). Every Capstan program is linked by one script,
  `tools/capstan-cc`, which `bin/capstan`, the Makefile and the test suite all use: on Linux
  static-pie against musl (`musl-gcc`, or the musl compiler named in `CAPSTAN_MUSL_CC`, which is
  checked to be musl's; Debian and Ubuntu: `apt-get install musl-tools`, now installed by every
  Linux CI job; `tools/musl-clang` for Clang), on macOS signed with the hardened runtime. The check
  is a constructor of priority 101 in a program entry that only generated programs have
  (`CAP_PROGRAM_ENTRY`), so it runs before every other constructor and the runtime's unit tests
  still build under ASan. On Linux a program refuses to run if its executable has a `PT_INTERP` or
  a `DT_NEEDED` (a program linked dynamically is refused with status 104, `LD_PRELOAD` or not), its
  headers disagree with `AT_PHDR`, or its `PT_GNU_RELRO`, which the check makes read-only (musl's
  static start-up does not), is still writable. On macOS it refuses unless the kernel reports the
  hardened runtime (`csops`), the executable has a `__RESTRICT` segment (which `tools/capstan-cc`
  links in, so that dyld ignores `DYLD_INSERT_LIBRARIES` even where the hardened runtime is not
  enforced), and every other image is in the dyld shared cache or is dyld. The
  collector's stack bound covers the main thread's whole `RLIMIT_STACK` under musl
  (`ulimit -s 65536` stops deep recursion with CWE-674, not a crash). The driver's post-link check
  requires static-pie on Linux and the hardened-runtime flag in every code directory on macOS.
  Every refusal says how to fix the environment (decision 12).
- The test suite runs Capstan programs under UndefinedBehaviorSanitizer in trap mode, linked
  static, in place of ASan and UBSan: a program linked with ASan's runtime library is refused at
  start-up. The runtime's C unit tests still run under ASan and UBSan. The Seachest jitter
  source's simulated coarse clock is linked into its test program (`-Wl,--wrap=clock_gettime`)
  instead of being preloaded. The macOS part of the start-up check is compiled on every run,
  against stand-in Mach-O headers.
