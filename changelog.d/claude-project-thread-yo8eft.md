- The runtime unit test for the collector's verify mode under stress works out how much it must free
  before a forced collection checks the quarantine again, instead of freeing a fixed 6.4 MB. When an
  earlier test had left several megabytes of garbage the fixed amount was too little, and the test
  failed by chance.
- Record David's language decisions of 27 December 2026 (`docs/architecture/DECISIONS-2026-12-27.md`)
  and add a draft proposal for fixed-point numbers in the standard library
  (`docs/proposals/FIXED-POINT-V0.1.md`). Documents only; nothing in the language changes.
- Bosun's Locker: the records that pass between a program's actors and a `LockerKeeper`
  (`LockerFile`, `LockerWork` and `LockerReceipt`) have public fields, now that a struct's fields
  are private to their file unless marked, and a struct with a private field cannot be sent.
