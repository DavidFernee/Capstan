- Proposal: concurrency to 1.0, a plan of work (`docs/proposals/CONCURRENCY-IMPLEMENTATION-PLAN.md`).
  Records where concurrency stands on `main`, two classes the current design leaves expressible
  under threads (a lockable struct's enum field can carry a reference out of its lock; constants
  of reference type are global mutable state), a chain of about 25 stacked pull requests across
  checker, C runtime, collector, native backend, proofs and specification, and fourteen decisions
  for David. Nothing is implemented by it.
- Concurrency plan: David's decisions D1–D4 recorded (deep copy across actors; Pony-style actors that never
  block, on an M:N scheduler with per-actor heaps; a trap stops the program; no session types).
- Concurrency plan: David's decision D15, credits and four bounds make mailbox exhaustion inexpressible.
- Concurrency plan: David's decision D16, termination checking, handler step budgets and message hop
  budgets make infinite loops (CWE-835), unbounded recursion and livelock inexpressible, language-wide.
- Concurrency plan: sections 3–5 rewritten for actors. The pull-request chain drops the
  stop-the-world collector, runtime locks, blocking channels, task handles and knot detection, and
  adds per-actor heaps, copy-on-send, mailboxes with linear credits, spawn/heap/step/hop budgets,
  actor-safe I/O, a seeded single-worker scheduler as the C/native oracle, an M:N work-stealing
  scheduler, ThreadSanitizer and stress runs, and proofs of copy separation, credit conservation,
  scheduler exclusion and fairness, and hop-budget termination; maps every threat-matrix class;
  lists decisions D17–D29 for David.
