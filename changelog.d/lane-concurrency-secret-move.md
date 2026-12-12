- Concurrency A4, revised for decision 1 of 11 December 2026: `Secret` is Move, not Copy, when sent
  between actors, so only one copy of the key material exists (the sender gives it up; A10 enforces
  the move). As for host authorities, a `Secret` reached through a struct, `List` or `Map` is
  NotSendable (another name for the container would keep it); `Secret?` and an enum carrying a
  `Secret` directly are Move. `tests/sendable/table.cap` gains rows for each case; docs/SPEC.md and
  the concurrency plan's D25 row record the revision.
