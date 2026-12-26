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
