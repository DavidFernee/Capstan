- Coverage gate (`tests/coverage.py`): workloads for features merged since late November, which had
  tests in `tests/run.sh` but none in the coverage run. The concurrency query flags (`--blocks*`,
  `--const-reads*`, `--sendable` misuse) and the blocks and constants-confined tables;
  `tests/unit/path_names_agree.py` with the instrumented compiler; an instrumented production
  compiler (`build/stage3.c`), which must refuse the test options, merged into the compiler group;
  `tests/fs/fs_names.py` (folding lookups simulated), `tests/fs/fs_ops.py --walk --no-rename2`,
  `tests/unit/csource_tokens.py` and `tests/crypto/password_schemes.py` with the instrumenting C
  compiler; and generational verification of the GC programs at stress 1, 3 and 50. Each new
  workload fails if its driver reports that it skipped part of its work. Floors unchanged.
- New tests for checker paths no test reached: typed HTML attribute values and errors, linear
  fields after release or move, policy witnesses the compiler cannot evaluate, labelled lists
  (insert, filled lists), canonical iteration through a match or a block, Seachest-internal
  builtins, routes and access conditions, interface impls, paths, `env_get()` in tests, ignored
  results in generic bodies, deep CSource text, and long chains in `--blocks-as-actor` reasons
  (`tests/blocks/long_chains.cap`, also checked by `tests/run.sh`).
