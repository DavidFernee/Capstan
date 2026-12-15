- Nothing runs before the ASLR and DEP start-up check (decision 9 of 15 December 2026). On Linux,
  `bin/capstan` and the Makefile build every program, the toolchain included, static-pie against musl
  (`musl-gcc`, or the compiler named in `CAPSTAN_MUSL_CC`; Debian and Ubuntu: `apt-get install
  musl-tools`, now installed by every Linux CI job). There is no dynamic loader and no library, so
  `LD_PRELOAD` and `LD_AUDIT` have nothing to act on, and the check is the first constructor. The
  runtime finds its own ELF header through `__ehdr_start`. On macOS every program is signed with the
  hardened runtime (`codesign -s - -o runtime`), under which dyld ignores `DYLD_INSERT_LIBRARIES`. The
  driver's post-link check now requires static-pie (no `PT_INTERP`, no `DT_NEEDED`, `DF_1_PIE`) on
  Linux and the hardened-runtime flag on macOS, and no longer follows libraries. Every refusal, at
  build time and at start-up, says how to fix the environment (decision 12). Annex E.1.3, code before
  the check, is removed.
