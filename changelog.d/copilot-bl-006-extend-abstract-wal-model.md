- Bosun: a bounded reference model of write-ahead-log crashes and recovery
  (`verification/bosun_wal_crash.cap`). Recovery replays the complete durable log prefix, and
  the tests check it against an independent replay for every crash point within the bound.
  Page values and torn tails are ignored by recovery, so enumerating them adds no evidence
  beyond replay invariance, and with this recovery the explorer cannot return REJECT. Part of
  #323.
