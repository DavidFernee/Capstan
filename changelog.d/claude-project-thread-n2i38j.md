- Concurrency S1 and S2: the exact rules for actors (`docs/architecture/CONCURRENCY-ACTORS-V1.md`)
  and a bounded reference machine that explores them (`verification/actor_machine.cap`). Nothing
  runs actors yet.
- Concurrency A9: actor declarations. `capstanc check` accepts `actor struct` with one constructor,
  `behaviour` handlers and methods, and refuses any reference to an actor from outside it, a call of
  a behaviour, a parameter that cannot be sent, a wait, a read of a constant that is not Static, and
  a field left unset. Programs with actors cannot be built yet, because no runtime runs them. Stage 0
  refuses them.
- Concurrency A10: links, credits and replies. In a program with actors, a message is sent only by
  using up a linear `Credit<A>` taken from a `Link<A>`, and its outcome must be matched, so an
  overfull mailbox and an ignored refusal cannot be written. `Reply<T>` is answered or refused exactly
  once. Actors may hold linear values in fields, and `stop()` requires that none are left. A message
  cannot carry a host handle or a `Secret` yet. As before, `capstanc check` accepts such programs and
  nothing builds them.
