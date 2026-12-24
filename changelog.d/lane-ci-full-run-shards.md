- The full CI run (the nightly, merge trains, and `ci` dispatched with `full: true`) now runs as
  parallel shards, as pull requests already do, and no longer as one job per platform. On each
  Linux platform it runs `linux1` to `linux5`, which recent runs' timings put at about an hour each
  (the native-backend section alone, `linux1`, takes 55 to 80 minutes). On macOS it runs `macos1`
  to `macos3`, about 1¼ hours each, so that it never needs more than three macOS runners at once.
  The unsharded jobs took 4 to 5½ hours on Linux and 3½ on macOS. Each block of `tests/run.sh` now
  belongs to a part, and each shard (`shard_parts`) is a set of parts. The pull-request shards run
  exactly the sections they did before.
  `tests/unit/run_shards.py` now checks that each family (pull requests, full runs on Linux, full
  runs on macOS) runs every part, and so every section and every full-only step, exactly once. It
  also checks that ci.yml's matrix and its excludes give each platform exactly its own family,
  that the coverage evidence is uploaded by the shard that runs coverage, and that nothing else
  in `tests/run.sh` or the scripts it runs reads the shard. The merge train waits for all thirteen
  full-run shard jobs (`FULL_SUITE_JOBS`). The `test (<os>, <cc>)` gate jobs keep their names and
  still pass only when every shard job has passed.
