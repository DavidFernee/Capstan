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
- Every program on Linux is built with `_FORTIFY_SOURCE=3` again (David's decision of 20 December
  2026): musl has no fortified functions, so `tools/capstan-cc` puts the vendored fortify-headers
  3.0.2 (Alpine's, `third_party/fortify-headers`, 0BSD, pinned with each file's sha256 in its
  `VENDORED.json`, listed in the SBOM and in NOTICE) before musl's headers, with GCC and Clang.
  `tests/platform/fortify.py` checks the pin, that a `memcpy`, `memset` and `read` past a 16-byte
  buffer stop a program linked by `tools/capstan-cc` with a trap while 16 bytes do not, and that
  generated C takes its headers from fortify-headers at level 3.
- In place of AddressSanitizer for Capstan programs: the C runtime gains `CAPSTAN_GC_VERIFY=1`, as
  the native runtime has, quarantining every freed block (poisoned, never reused, checked for writes
  at every collection and at exit, CWE-416; the collections `CAPSTAN_GC_STRESS` forces check only
  once the quarantine has doubled since the last check, so collecting at every allocation stays
  linear rather than quadratic); the suite runs the conformance programs, the examples
  and the compiler's self-compilation with it under UBSan. The runtime's ASan unit tests cover the
  paths those programs took: packed and integer lists, bytes and byte buffers, text conversions,
  sorting, map compaction, output and input, collector churn, the quarantine itself, and the fs,
  net (IPv6 loopback TCP and UDP) and display (Unix socket, descriptor passing) host operations.
- `tests/unit/runtime_faults.py` builds its seccomp launcher, a C harness that needs the kernel's
  headers (`linux/audit.h`), with the suite's host compiler (`CAPSTAN_HOST_CC`), not with
  `tools/capstan-cc`, whose musl include path has none of them.
- On macOS the collector scans the main thread's stack only up to the top of `main`'s frame,
  found at initialization as the frame of `main` called from dyld's `start` (`cap_gc_main_frame_top`): dyld's
  frames above `main` never reference the heap, and the stale words they hold no longer keep dead
  objects, secrets among them, alive. Initialization before `main`, a scan starting above it (an atexit
  handler) or any doubt in the walk scans to the stack top as before; Linux is unchanged.
