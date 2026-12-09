- Faster CI with the same tests. `tests/run.sh` now runs as five shards (`CAPSTAN_SHARD=hol`,
  `hol2`, `native`, `rest`, `rest2`): the HOL libraries, the longest part (35 minutes on Linux, 60
  on macOS), are shared between `hol` and `hol2`, and `rest` is split at the Seachest section.
  `tests/unit/run_shards.py` checks that every section and every HOL library is in exactly one
  shard. The shards print how long each HOL library took, for balancing them later.
- `native systematic assurance` bootstraps the compiler once per run and hands it to its eleven
  groups as an artifact of the same run, checked against the tree each group tests, and runs six
  groups at a time, not three.
- The `ci` gate jobs say when they failed only because the shard jobs were cancelled.
  `native-memory-lifecycle` no longer cancels a run on `main` when a newer commit arrives.
- `docs/proposals/CI-SCOPE-V0.1.md` lists what CI does not run and where each piece belongs.
