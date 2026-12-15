- Merge train: `.github/workflows/merge-train.yml` runs the train every half hour and by hand, on
  `main` only, with a fine-grained token of the owner's account held in the `merge-train`
  environment (`MERGE_TRAIN_TOKEN`); without it a run does nothing. The tool gains `--as-action`
  (writes as `**Merge train (GitHub Action):**`, recognises trains and landings under either name,
  reports a run that keeps failing once on #1033) and `--summary` (a run summary), and sets its
  own workflow's runs aside on `main`'s tip. Its own comments, under either name, never count as
  an approval or as David's words.
