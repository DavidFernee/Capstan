- Exit status (decision 3 of 14 December 2026): a status outside 0..255, from `exit(code)` or as the
  value `main` returns, is now a failed run-time check, CWE-681 (status 101), in the C backend, the
  native backend and stage 0. Before, the C library kept only the low 8 bits, so `exit(256)` reported
  success and `return -1;` reported 255. A literal status outside 0..255 (`exit(256)`, `return 300;`
  in `main`) is refused when compiled with `error[CWE-681]`. Tests: `tests/runtime/exit_status_*.cap`,
  `tests/runtime/main_status_*.cap`, `tests/reject/*status_literal*.cap` and
  `tests/native/exit_status.cap` (0, 255, 256, -1, 2^32 and INT_MAX, both ways, on all three); the
  specification (§7.6, §15.2, Annex B and Annex C) says so.
- The CCAM native driver (`tools/native_driver.cap`) does not apply the compile-time rule for `main`,
  since CCAM's halt carries main's whole 64-bit result; G2-17 in CCAM is separate work. The CCAM
  differential fuzzer's programs now return a status in 0..255 (`(result % 256 + 256) % 256`).
