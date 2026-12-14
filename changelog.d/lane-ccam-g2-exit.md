- CCAM v0.2-M amendment 1, G2-17 (approved, decision 2 of 14 December 2026, matching the
  language's decision 3 and #1134): `exit(code)` with a code outside 0..255 traps `exit_status`
  (CWE-681), reported as `runtime check failed: exit status outside 0..255 [CWE-681 prevented]`
  with status 101, where it was `effect_failed` (`undecided:Q-E3`). `Halt` keeps main's whole
  result, and the new `ccam_m_status` gives the process status: main's result in 0..255, or
  `main returned an exit status outside 0..255` (CWE-681, status 101). The freestanding x86-64
  backend (`capstan native` without `--direct`) used to pass main's result to the kernel
  unchecked, so 256 reported success; it now stops with that message and status 101. Vectors
  use the language's values: 0, 255, 256, -1, 2^32 and INT_MAX.
