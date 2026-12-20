- Merge train: an approval must now be an anchored line that says exactly `OK to merge at <sha>`.
  The line is either the rest of the line after the approving session's name, or a line of its
  own, outside fenced code blocks.
- A lead comment that matches the withdrawal pattern always withdraws. Before this, "Withdrawn:
  my OK to merge at <sha>" and "it will be OK to merge at <sha>" each counted as a fresh approval.
- A later lead comment that names the phrase in any other form now cancels the earlier approval
  instead of letting it stand.
- When a pull request has no approval, the tool says why: "withdrawn by comment <id>", or
  "approval not in the anchored form".
