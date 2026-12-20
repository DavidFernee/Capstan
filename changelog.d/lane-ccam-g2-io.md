- CCAM v0.2-M amendment 1, G1-11 and G2-2a (approved, decision 2 of 14 December 2026):
  capabilities are the language's authorities, of kinds `stdout`, `stderr`, `stdin`, `args`,
  `env`, `exit` and `random` (the kinds `out`, `in`, `fs_read` and `fs_write` are refused).
  Output is split as in the language: `print` takes `log` text (computed parts encoded by the
  compiler) and `write` takes only `trusted` text, on standard output and standard error alike.
  `arg(i, max)`, `read_line(max)` and `read_bytes(n)` give `bytes tainted?`: `None` out of range
  or at end of input (but `read_bytes(0)` is always `""`, as in SPEC and the runtime), and
  `effect_failed` (CWE-789) for a bound of `arg` or `read_line` outside 0..2^20, a count of
  `read_bytes` outside 0..2^30, or an argument or line longer than its bound. The input record gains standard input. `env` and `random_bytes`
  wait for G2-2c, directories and preopened files for G2-2b; authorities become linear with A10.
- CCAM v0.2-M amendment 1, G2-17 (approved, decision 2 of 14 December 2026, matching the
  language's decision 3 and #1134): `exit(code)` with a code outside 0..255 traps `exit_status`
  (CWE-681; the fixed trap code is the proposed refinement in amendment 1, awaiting David's
  confirmation), reported as `runtime check failed: exit status outside 0..255 [CWE-681 prevented]`
  with status 101, where it was `effect_failed` (`undecided:Q-E3`). `Halt` keeps main's whole
  result, and the new `ccam_m_status` gives the process status: main's result in 0..255, or
  `main returned an exit status outside 0..255` (CWE-681, status 101). The freestanding x86-64
  backend's check is main's (#1134), so this branch no longer changes the backend; the
  assembler-path test on `main` gains INT_MAX beside 256, -1 and 2^32. Vectors use the
  language's values: 0, 255, 256, -1, 2^32 and INT_MAX.
  After the re-review: the profile (§8 and §10) marks the fixed `exit_status` trap code as
  proposed, awaiting David's confirmation, as amendment 1 does.
