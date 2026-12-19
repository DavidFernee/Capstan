- The CCAM native routes make the ASLR and DEP start-up check too (decision 17). Those routes are
  `capstan native` without `--x64` (through the assembler) and `--direct`. The check is
  `runtime/capstan_startup_x64.s`: the personality allow-list, `randomize_va_space` equal to 2, the
  program headers from the auxiliary vector, and `/proc/self/maps`. It refuses with status 104 and
  says how to fix the problem. `bin/capstan` links it as the assembler route's entry point and
  appends its machine code (`tools/ccam_startup_x64.hex`) to a `--direct` image as its entry point.
  The post-link check (`tools/aslr_dep_check.py --ccam`) refuses a CCAM executable that does not
  start with it. The emitters are unchanged. Each check is tested directly, and removing any of the
  15 makes the test fail (`tests/platform/mutate_ccam_startup.py`). Both routes are refused under
  `setarch -R` and with patched headers. Annex E.1.3 is removed; the routes' `ET_EXEC` joins E.1.2.
