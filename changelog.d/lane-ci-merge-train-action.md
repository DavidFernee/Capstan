- Merge train: `.github/workflows/merge-train.yml` runs the train every half hour and on demand,
  on `main` only, as two jobs. The `prepare` job has no secret: it trial-merges the next train,
  regenerates the reports and hands them on as a git bundle. The `train` job holds
  `MERGE_TRAIN_TOKEN`, a fine-grained token of the owner's account kept in the `merge-train`
  environment, and runs only `main`'s copy of the tool. It redoes the merges in pure git and
  requires the tree to be identical to the bundle's. It takes only the generated reports from the
  bundle, then pushes and lands. No member's code ever runs where the token is.
- The tool:
  - gains `--as-action` (it writes as `**Merge train (GitHub Action):**`), `--prepare-dir`,
    `--prebuilt` and `--summary`;
  - refuses to act outside the Action unless given `--emergency-manual-run`;
  - warns 14 days before the token expires;
  - reports a run that keeps failing once on #1033;
  - deletes only orphaned branches that the Action itself created (`train/<date>-<n>`, carrying
    its trailer), and leaves older ones alone;
  - refuses symbolic links on the paths it reads or writes in a merged worktree;
  - checks the hand-on bundle's type, size and header before fetching it, with
    `transfer.fsckObjects`;
  - accepts `supply-chain` only from GitHub Actions;
  - sets its own workflow's runs aside on `main`'s tip.
- `tools/merge_train/` joins the paths only David merges.
- `tests/supply/workflows.py` forbids the Actions cache (`actions/cache`, and caching by setup
  actions) in every workflow.
