- A merge train now runs exactly what the nightly runs (David, 20 December 2026: "We're not to
  make the nightly red again"). `ci` gives the schedule, every `train/*` pull request and a
  `workflow_dispatch` with `full: true` the same full run, decided by one condition: `tests/run.sh
  --full` unsharded on ubuntu-24.04 gcc and clang and macOS clang, with the same xkb header rule.
  `tests/unit/run_shards.py` checks that nothing in `ci.yml` is decided by the schedule event
  alone. The merge train lands a train only when `test (<platform>, all)` passed on its exact
  head on all three platforms; a cancelled one is re-run and never waived under the macOS
  capacity rule. `tools/merge_train/README.md` says how a direct merge meets the same rule.
