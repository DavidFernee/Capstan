- CCAM v0.2-M amendment 1, G1-11 and G2-2a (approved, decision 2 of 14 December 2026):
  capabilities are the language's authorities, of kinds `stdout`, `stderr`, `stdin`, `args`,
  `env`, `exit` and `random` (the kinds `out`, `in`, `fs_read` and `fs_write` are refused).
  Output is split as in the language: `print` takes `log` text (computed parts encoded by the
  compiler) and `write` takes only `trusted` text, on standard output and standard error alike.
  `arg(i, max)`, `read_line(max)` and `read_bytes(n)` give `bytes tainted?`: `None` out of range
  or at end of input, and `effect_failed` (CWE-789) for a bound outside 0..2^20 or an argument or
  line longer than its bound. The input record gains standard input. `env` and `random_bytes`
  wait for G2-2c, directories and preopened files for G2-2b; authorities become linear with A10.
- CCAM v0.2-M amendment 1, G2-17 (approved, decision 2 of 14 December 2026, matching the
  language's decision 3 and #1134): `exit(code)` with a code outside 0..255 traps `exit_status`
  (CWE-681), reported as `runtime check failed: exit status outside 0..255 [CWE-681 prevented]`
  with status 101, where it was `effect_failed` (`undecided:Q-E3`). `Halt` keeps main's whole
  result, and the new `ccam_m_status` gives the process status: main's result in 0..255, or
  `main returned an exit status outside 0..255` (CWE-681, status 101). The freestanding x86-64
  backend (`capstan native` without `--direct`) used to pass main's result to the kernel
  unchecked, so 256 reported success; it now stops with that message and status 101. Vectors
  use the language's values: 0, 255, 256, -1, 2^32 and INT_MAX.
