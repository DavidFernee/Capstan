- Proposal: concurrency to 1.0, a plan of work (`docs/proposals/CONCURRENCY-IMPLEMENTATION-PLAN.md`).
  Records where concurrency stands on `main`, two classes the current design leaves expressible
  under threads (a lockable struct's enum field can carry a reference out of its lock; constants
  of reference type are global mutable state), a chain of about 25 stacked pull requests across
  checker, C runtime, collector, native backend, proofs and specification, and fourteen decisions
  for David. Nothing is implemented by it.
