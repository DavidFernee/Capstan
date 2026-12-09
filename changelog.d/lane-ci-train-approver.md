- **Merge train: the approving session is the review session.** David gave one session all work on
  the repository and every merge on 9 December 2026 (#25), so `tools/merge_train` now takes its
  `OK to merge at <sha>` comment as the approval, in place of the native-path lead session's. Every
  other rule is unchanged.
