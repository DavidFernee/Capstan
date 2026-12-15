- Merge train: an approval must now be an anchored line that says exactly `OK to merge at <sha>`,
  either right after the approving session's name or on a line of its own. A lead comment that
  matches the withdrawal pattern always withdraws. Before this, "Withdrawn: my OK to merge at
  <sha>" and "it will be OK to merge at <sha>" each counted as a fresh approval.
