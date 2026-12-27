- **`unmark()` is removed from the language** (G1-C14, David's decision of 27 December 2026, which
  withdraws decision 10 of 13 December). It turned a `Tainted int` or `Tainted bool` into a plain
  one, only in the compiler's own whole pinned program, and nothing called it. Every call is now
  refused (CWE-20) and the name stays reserved. The ceiling file `tests/unmark_ceiling.txt` goes
  with it. Decision 16's exemption for the compiler's own exact program is unchanged.
