- `tests/unit/ranges_props.py` now builds its driver with `$CAPSTANC` when it is set, as the other mutation
  oracles do. Since privileged modules have been identified by content (10 December), building a mutant's
  `checker.cap` with the tree's own compiler failed, so compiler mutation testing counted every checker
  mutant as killed: it reported no checker survivors, and the gate failed whenever it sampled a listed one.
