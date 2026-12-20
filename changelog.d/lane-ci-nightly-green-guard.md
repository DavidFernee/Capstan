- A merge train now runs exactly what the nightly runs (David, 20 December 2026: "We're not to
  make the nightly red again"). `ci` gives the schedule, every `train/*` pull request and a
  `workflow_dispatch` with `full: true` the same full run, decided by one condition: `tests/run.sh
  --full` unsharded on ubuntu-24.04 gcc and clang and macOS clang, with the same xkb header rule.
  `tests/unit/run_shards.py` checks that nothing in `ci.yml` is decided by the schedule event
  alone, in any quoting or form (`'schedule'`, `"schedule"`, `github.event.schedule`, a shell
  test), that no step is given the bare event name, and that no script reads
  `GITHUB_EVENT_NAME` or `GITHUB_EVENT_PATH` except where it lists why; `tests/shroud/check_xkb.py`
  now keys only on `XKB_REQUIRE_PINNED_HEADERS`, which `ci.yml` sets from the full-run condition.
  The merge train lands a train only when `test (<platform>, all)` passed on its exact head on
  all three platforms, judged on every attempt (check runs fetched with `filter=all`): a failed,
  timed-out or action-required attempt fails the train even if a re-run passed, and only a
  cancelled attempt may be superseded. A cancelled one is re-run and never waived under the macOS
  capacity rule; a skipped one closes the train without blame instead of being waited for.
  `tools/merge_train/README.md` says how a direct merge meets the same rule.
