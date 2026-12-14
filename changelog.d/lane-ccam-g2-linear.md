- CCAM v0.2-M amendment 1, G2-14 part a (approved, decision 2 of 14 December 2026): the validator
  checks linearity. A linear value (a reference to a linear record, or to a variant group with a
  linear member) is released exactly once on every path: moved by a call, a return, `move`, a
  store into a new linear record or a variant, `match_tag`, or the new `destroy` in its module.
  Kept at a return or overwritten is refused (CWE-772), released twice (CWE-1341), used after
  release (CWE-672), and so are paths that disagree at a join, including a release inside a loop.
  A linear value may sit only in a register or a linear record's field, never in a plain record,
  an array or a constant. The review's two programs for #1131 are now these errors, and the
  construction vector is back. Moving linear fields, destroying records that hold them, `Secret`
  and authorities as Move values are part b.
  After review: a linear optional that may be none (after `const_none`, or a linear optional
  parameter) is a third state that `branch_none` and `unwrap` accept, as SPEC's if-let does; and a
  value held on a path that stops (a trap) is documented as accepted.
