- `docs/architecture/CCAM-V02-LABEL-STEP.md`: design notes, not implemented, for how CCAM carries
  the approved answers R1, R2 and G2-15 of amendment 1 (decision 2 of 14 December) in the label
  step of the implicit-flow stack: integer and boolean labels and an origin mark (none, marked,
  derived) on scalars and byte strings; intrinsics that keep the mark and refuse derived
  operands; derived values compare-only (decision 14b); the pc rule (R4, I5) as a flow analysis
  with regions ending at post-dominators; and decision 16's exemption keyed to the digest of the
  compiler's own pinned lowered document, which no document can ask for. The migration plan gains
  explicit gates on step 3.7 for every feature the validator still rejects (display, shared
  memory, network, locks, concurrency).
