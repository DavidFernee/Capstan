- Seachest's noise source calibrates once per process: the first source keeps its walk length
  in a write-once, Seachest-only word (`seachest_jitter_steps`, CWE-284 elsewhere; cleared at
  native start-up), and later sources reuse it. `hash_password()` and `seachest_open()` no
  longer pay the calibration cost on every call (about 0.2 to 0.35 s on slow-jitter machines).
  The health tests still check every sample.
