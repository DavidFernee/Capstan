- Native programs refuse to run without ASLR or DEP too (decisions 4 and 5 of 15 December 2026): before
  anything else, `rt_platform_check` (`lib/native/rt.cap`) refuses, with status 104, a personality with
  `ADDR_NO_RANDOMIZE` or `READ_IMPLIES_EXEC`, `randomize_va_space` other than 2, its own program
  headers with a writable and executable segment, an executable or missing `PT_GNU_STACK` or a dynamic
  loader, and any writable and executable mapping or executable stack in `/proc/self/maps`. Native
  executables are still `ET_EXEC` at fixed addresses (not yet position-independent; spec Annex E.1.2).
- The native check uses the C runtime's personality allow-list, refuses a maps file over 128 KiB
  with status 104 (before the start-up heap could run out), and works on values:
  `tests/platform/native_checks.py` runs 32 vectors through it and shows that removing any of its
  14 checks changes a verdict (review of #1162).
