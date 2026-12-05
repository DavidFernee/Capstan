- Native executables zero every run-time fixed word at entry (heap and free-list pointers, the
  map hash key, the output and input buffer state, collector settings and statistics,
  Seachest's flags and jitter calibration), so a value preset in the executable file never
  takes effect; before, a preset map key was used as-is and a preset output length wrote
  stray bytes. `tests/native/runtime_words.py` presets each word in turn.
