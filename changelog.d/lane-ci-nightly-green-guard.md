- A merge train now runs exactly what the nightly runs (David, 20 December 2026: "We're not to
  make the nightly red again"). `ci` gives the schedule, every `train/*` pull request and a
  `workflow_dispatch` with `full: true` the same full run, decided by one condition: `tests/run.sh
  --full` unsharded on ubuntu-24.04 gcc and clang and macOS clang, with the same xkb header rule.
  `tests/unit/run_shards.py` checks this with allowlists. In `ci.yml`, every line that refers to
  how a run was triggered (the `github` context in any form, GitHub's `GITHUB_` variables other
  than a few that say nothing about it, the event payload's file, `event_name`, `head_ref`,
  `base_ref`, `workflow_ref`, or any part of the word schedule), matched case-insensitively,
  must be one of a fixed list of exact lines, each appearing exactly as often and under exactly
  the keys expected (the concurrency group and `cancel-in-progress` directly under the top-level
  `concurrency:`). Every `uses:` must be a step's use of another repository's action pinned to a
  commit: no reusable workflows and no local or own-repository actions, which would get the
  caller's context unchecked. No permission may grant an OIDC token (`id-token`, or
  `write-all`), whose claims carry the ref and the event. YAML anchors, aliases and merge keys
  are refused. In `bench/`,
  `bin/`, `scripts/`, `tests/`, `tools/` and the `Makefile` (scripts, Capstan, C and JavaScript,
  scanned as bytes), those variables and the payload's file may be named only on exact lines
  listed with a reason (two in `bench/limits.py`, which choose the ledger's base revision).
  These are textual checks, and some run-time signals are beyond them: a name assembled at run
  time, one read by a program they do not scan (a third-party action), the checkout's git state
  (a branch versus a detached merge commit), the payload file reached by a run-time glob,
  GitHub's public API queried with curl, and an OIDC token. These are left to review. `tests/shroud/check_xkb.py`
  now keys only on `XKB_REQUIRE_PINNED_HEADERS`, which `ci.yml` sets from the full-run condition.
  The merge train lands a train only when `test (<platform>, all)` passed on its exact head on
  all three platforms, judged on every attempt (check runs fetched with `filter=all`, every
  page): a failed, timed-out or action-required attempt fails the train even if a re-run passed,
  and only a cancelled attempt may be superseded. A cancelled one is re-run and never waived under
  the macOS capacity rule; a skipped one closes the train without blame instead of being waited
  for. `tools/merge_train/README.md` says how a direct merge meets the same rule.
