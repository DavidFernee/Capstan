- Bosun's Locker: the transactional core (`lib/bosun/locker.cap`,
  `docs/database/LOCKER-CORE-V0.1.md`). Typed tables with no query text, strictly serializable
  transactions that cannot be reused, repeated or forgotten, and an encrypted, authenticated log
  from which a database is opened again and which is shortened when it fills. Each design has its
  own type, so using one database's table with another does not compile. A database is kept in
  memory or in a directory, where a commit is reported as applied only once its sealed file is on
  the disk, and where opening a database ends every earlier opening. `tests/bosun/` runs every
  interleaving of small transactions against the independent history checker, damages the log at
  every byte, fails and interrupts every disk operation, kills programs that share a database, and
  checks that 24 misuses do not compile.
- Bosun's Locker: a commit, or the whole database, could be lost when a program was killed between
  naming a file and flushing its directory, another program then opened the database, and the power
  went after that. Opening and making a database now flush what they found before they answer or
  remove anything. New: `tests/bosun/power_cut.py`, which records what real programs do to the disk
  and opens every disk that a power cut could leave (Linux).
- Bosun's Locker: several actors can share one database. Actor Main owns it and ends transactions
  with `locker_save()`, which never waits; a `LockerKeeper` (`lib/bosun/locker_keeper.cap`) writes the
  files, and nothing counts as applied before it has. Committing in a way that waits, or giving the
  open database to a second actor, does not compile (26 such misuses are now checked). Tested with up
  to 24 actors, kills, failing disk calls and power cuts.
- Bosun's Locker: `rest()` on a table gives the part of a range after a key, so that a list can go on
  where it stopped. It never leaves the range, so the key may come from outside.
