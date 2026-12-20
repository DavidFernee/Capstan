- A merge train now runs exactly what the nightly runs (David, 20 December 2026: "We're not to
  make the nightly red again"). `ci` gives the schedule, every `train/*` pull request and a
  `workflow_dispatch` with `full: true` the same full run, decided by one condition: `tests/run.sh
  --full` unsharded on ubuntu-24.04 gcc and clang and macOS clang, with the same xkb header rule.
  `tests/unit/run_shards.py` checks this with allowlists. In `ci.yml`, every line that refers to
  how a run was triggered (the event name or payload, `head_ref`, `base_ref`, `github.ref`, the
  whole `github` context, the `GITHUB_EVENT_*`, `GITHUB_HEAD_REF`, `GITHUB_BASE_REF` and
  `GITHUB_REF*` variables, or any part of the word schedule), matched case-insensitively, must
  be one of a fixed list of exact lines. In `bench/`, `bin/`, `scripts/`, `tests/`, `tools/` and
  the `Makefile` (scripts, Capstan, C and JavaScript, scanned as bytes), those variables may be
  named only on exact lines listed with a reason (two in `bench/limits.py`, which choose the
  ledger's base revision). These are textual checks: a variable name assembled at run time is
  not caught and is left to review. `tests/shroud/check_xkb.py` now keys only on
  `XKB_REQUIRE_PINNED_HEADERS`, which `ci.yml` sets from the full-run condition.
  The merge train lands a train only when `test (<platform>, all)` passed on its exact head on
  all three platforms, judged on every attempt (check runs fetched with `filter=all`, every
  page): a failed, timed-out or action-required attempt fails the train even if a re-run passed,
  and only a cancelled attempt may be superseded. A cancelled one is re-run and never waived under
  the macOS capacity rule; a skipped one closes the train without blame instead of being waited
  for. `tools/merge_train/README.md` says how a direct merge meets the same rule.
