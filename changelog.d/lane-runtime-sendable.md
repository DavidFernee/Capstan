- Concurrency A4: the checker classifies every type as Static, Copy, Move or NotSendable for sending
  between actors, failing closed: an unclassified type, struct modifier or enum modifier is
  NotSendable. Grant, function values, lockable, linear, opaque and sensitive structs, structs with
  a private field, every Seachest struct (a copied SeachestModule would repeat its DRBG stream, a
  copied key would escape its use limit and zeroisation), host authorities inside structs or
  collections, and anything reaching one of these are never sendable. Heap strings are Copy and only
  string literals Static (D24); NetAddress is Copy (an address, not an authority). `capstanc check
  --sendable` reports the class of every parameter and local; `tests/sendable/table.cap` and
  `tests/sendable/seachest/probe.cap` cover every type kind. Not yet stable; nothing is sent until
  actors exist, and stage 0 performs no sendable checks.
- Not yet checked, required of A10: Move is sound only when a Move value is sent from a local binding
  that is dead afterwards with no other live alias (host handles and enums or optionals carrying one
  become affine), never from a field, a still-used parameter or a closure capture, and when close and
  ownership tracking move to the receiver. (Secret was Copy here; since decision 1 of 11 December
  2026 it is Move, see lane-concurrency-secret-move.)
- The plan's A4 row (`docs/proposals/CONCURRENCY-IMPLEMENTATION-PLAN.md` section 4.1) lists closure
  environments as Copy; as instructed, the implementation makes every function value NotSendable.
  The plan text is to be aligned.
