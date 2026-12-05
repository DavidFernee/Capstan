- Bosun: a bounded model of write-ahead-log crashes and recovery (`verification/bosun_wal_crash.cap`).
  Recovery replays the complete durable log prefix; the tests check it against an oracle for
  every crash point within the bound, and catch seeded mutations of recovery. Page values and
  torn tails are ignored by recovery, so enumerating them adds no evidence beyond replay
  invariance. Part of #323.
