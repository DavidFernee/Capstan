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
