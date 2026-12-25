- Bosun's Locker: the transactional core (`lib/bosun/locker.cap`,
  `docs/database/LOCKER-CORE-V0.1.md`). Typed tables with no query text, strictly serializable
  transactions that cannot be reused, repeated or forgotten, and an encrypted, authenticated log
  from which a database is opened again. In memory only: writing the log to a file needs a compiler
  change. `tests/bosun/` runs every interleaving of small transactions against the independent
  history checker, cuts and damages the log at every byte, and checks that 18 misuses do not
  compile.
