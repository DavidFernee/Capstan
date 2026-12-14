- CCAM v0.2-M amendment 1, G1-11 and G2-2a (approved, decision 2 of 14 December 2026):
  capabilities are the language's authorities, of kinds `stdout`, `stderr`, `stdin`, `args`,
  `env`, `exit` and `random` (the kinds `out`, `in`, `fs_read` and `fs_write` are refused).
  Output is split as in the language: `print` takes `log` text (computed parts encoded by the
  compiler) and `write` takes only `trusted` text, on standard output and standard error alike.
  `arg(i, max)`, `read_line(max)` and `read_bytes(n)` give `bytes tainted?`: `None` out of range
  or at end of input, and `effect_failed` (CWE-789) for a bound outside 0..2^20 or an argument or
  line longer than its bound. The input record gains standard input. `env` and `random_bytes`
  wait for G2-2c, directories and preopened files for G2-2b; authorities become linear with A10.
