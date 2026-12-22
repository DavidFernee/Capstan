- CCAM v0.2-M amendment 1, G2-14 part b (approved, decision 2 of 14 December 2026; the borrowed
  mode approved by the coordinator as proposed): linear fields move out of a record and back in
  (SPEC's open records: an open record is not used or lent whole, a field moves out once and back
  once, `destroy` needs every linear field out); a linear enum's variant records are built, and
  their payloads bound and ended, in any module; and functions list the parameters they borrow
  (SPEC: a method borrows its receiver), which may be read and lent but never released, stored,
  overwritten or opened (CWE-1341), and which a call may not lend and move at once. `Secret` and
  host authorities as Move values arrive with A10. The canonical fragment includes the borrowed
  list (spec, Python encoder and vector pins updated).
  Also: a run-time vector for the protected re-check (CWE-367), and the migration plan records
  binding for bool, optional and enum roles as a gate on step 2, with a design sketch.
  The enum-payload exemptions apply only to records marked `variant` in their own module's group, never to a linear struct (review of #1137).
