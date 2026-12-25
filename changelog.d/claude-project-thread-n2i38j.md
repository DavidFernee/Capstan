- Concurrency S1 and S2: the exact rules for actors (`docs/architecture/CONCURRENCY-ACTORS-V1.md`)
  and a bounded reference machine that explores them (`verification/actor_machine.cap`). Nothing
  runs actors yet.
- Concurrency A9: actor declarations. `capstanc check` accepts `actor struct` with one constructor,
  `behaviour` handlers and methods, and refuses any reference to an actor from outside it, a call of
  a behaviour, a parameter that cannot be sent, a wait, a read of a constant that is not Static, and
  a field left unset. Programs with actors cannot be built yet, because no runtime runs them. Stage 0
  refuses them.
