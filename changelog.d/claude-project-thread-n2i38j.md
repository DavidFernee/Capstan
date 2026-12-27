- Concurrency S1 and S2: the exact rules for actors (`docs/architecture/CONCURRENCY-ACTORS-V1.md`)
  and a bounded reference machine that explores them (`verification/actor_machine.cap`).
- Concurrency A9: actor declarations. `capstanc check` accepts `actor struct` with one constructor,
  `behaviour` handlers and methods, and refuses any reference to an actor from outside it, a call of
  a behaviour, a parameter that cannot be sent, a wait, a read of a constant that is not Static, and
  a field left unset. Stage 0 refuses actors.
- Concurrency A10: links, credits and replies. In a program with actors, a message is sent only by
  using up a linear `Credit<A>` taken from a `Link<A>`, and its outcome must be matched, so an
  overfull mailbox and an ignored refusal cannot be written. `Reply<T>` is answered or refused exactly
  once. Actors may hold linear values in fields, and `stop()` requires that none are left. `notify()` says whether it could ask, and that may not
  be ignored.
- Concurrency A11 and A8: budgets, spawns and what only actor Main may do. `spawn A(args) with budget`
  uses up a linear `Budget`, which only the program makes, and its outcome must be matched, so a program
  cannot create an actor it has no budget for. An actor declares its limits (`limits { mailbox: 8 }`).
  Actor Main's constructor may wait and issue host authority as `main` does, but may not wait after its
  first spawn. An imported module cannot declare actor Main.
- Concurrency P1: the C runtime keeps what belongs to one thread (stack bounds, signal stack, test return
  point, collector entry) in a record of that thread, and one thread at a time holds the output buffer.
  A stack overflow on any thread is reported as one. Programs still run on one thread.
- Concurrency P2: the C runtime can hold several heaps, one for each actor to come, each with a quota
  taken out of `CAPSTAN_MAX_HEAP` and each collected by itself. Closing one clears it, wipes its secrets
  and gives its pages back. The collector's debug modes stop a program in which one heap refers into
  another. Programs still have one heap and run as before.
- Concurrency P3: the C runtime can copy a message from one actor's heap to another's, with its aliases
  and cycles, and shares only string literals. The room is promised out of the receiver's quota first, so
  a message that is accepted always fits.
- Concurrency P4: the C backend builds programs with actors and runs them on one thread. A handler that
  runs too long, an actor over its memory limit and a request never answered each stop the program with
  a report. An actor that nothing can reach any more is stopped and its memory reused.
  `CAPSTAN_SCHED_SEED` tries other orders of messages, and repeats them exactly. The runtime is tested
  against the reference machine.
- Concurrency: a message, a spawn or an answer may carry a `Secret` or a host handle when the compiler
  can see every name the sender has for it, and refuses any use of one after the send. The sender's
  copy of a secret is wiped, and its handle is left closed.
- Concurrency P5, first part: timers. `start_timer(clock, ms, reply_to(b))` never waits, and behaviour `b`
  gets the clock's reading when the time has passed. A timer uses a slot reserved before it starts, and
  stops with its actor. With `CAPSTAN_SCHED_SEED`, time moves only when a timer fires.
  `host_clock()` now gives a clock on macOS too, so that timers work there.
- Concurrency P5, second part: `start_read_line(max, reply_to(b))` asks for a line of standard input without
  waiting. Timers go on while a line is awaited.
- Concurrency P6, first part: the C runtime's heaps can be used by several threads at once, each heap by one
  of them. ThreadSanitizer checks it. Programs still run on one thread.
- Concurrency P5, third part: files. `start_dir_read`, `start_dir_write_log` and the like take what the call
  without `start_` takes, checked in the same way, and `reply_to(b)`. Up to four threads do the work. One
  actor's file operations are done in the order it started them, also if it stops.
- An `Answer` of an unknown or refused type is reported where it is written. The compiler stopped with an
  internal error.
- Concurrency P5, fourth part: the network. `start_tcp_connect`, `start_tcp_send`, `start_tcp_receive`,
  `start_udp_send` and `start_udp_receive` never wait. `tcp_open()` makes a stream to connect. What arrives is
  `NetBytes`, which only the network library can look into: `sealed_arrived()` (`lib/net/sealed_actor.cap`)
  gives the authenticated message. `udp_open()` and closing a stream no longer count as waiting.
- Concurrency P6: actors run on several threads, as many as the machine has cores or as `CAPSTAN_WORKERS`
  says. One actor is never run by two at a time, and actors share no memory. When several fail a check at
  once, one is reported. With `CAPSTAN_SCHED_SEED` one thread runs, as before. ThreadSanitizer checks it.
- Concurrency P7: the tests now try every small actor program against the reference machine, run the actor
  programs with many seeds, thread counts and collections, and refuse each reservation in turn. The memory of
  a used-up link, credit, budget or reply never becomes part of an actor's heap.
- Concurrency N1: the native backend can write the atomic instructions its actor runtime will use, with their
  effect proved in HOL (`lib/hol/x64atomic.cap`). No program uses them yet.
- Concurrency N2: the native runtime can give each actor a heap of its own, with its own limit, collected by
  itself.
- Concurrency N3: `capstanc native` builds programs with actors, timers, input, files and the network included,
  and runs them on one thread. With the same `CAPSTAN_SCHED_SEED` they handle the same messages in the same
  order as when built through C.
- Concurrency N4: native programs with actors run on several threads, as those built through C do: as many as the
  machine has processors, or as `CAPSTAN_WORKERS` says. `docs/NATIVE-BACKEND.md` says what order of memory accesses
  this relies on, and `tests/native/litmus.py` tries it. A program without actors is not slower for it.
- Concurrency G1 to G5: proofs about actors, in HOL: credits are conserved and a mailbox never overflows, a message is a
  separate copy and no heap refers into another, what one event causes is bounded, every actor that is ready gets its
  turn, and the same choices give the same run. They are about models of the rules; that the runtimes follow them is
  tested. `verification/actor_scheduler.cap` checks how workers wake each other, in every state of small systems.
- Concurrency L1: `std/actors`, a pool of workers that never sends more than they have room for, and a count of
  the requests that are still open.
- Input labels (CWE-862) follow what an actor learns without being sent it: which behaviour a branch on outside data
  asked, refused or stopped, and what a `start_` function's answer brings in.
- Text that input chooses, between actors: a behaviour counts as repeated code that input chose, because input can
  decide which message comes next and when. Fixed text that an encoder would change cannot be added to a text there.
- `Bytes` may be sent between actors, and an actor may read and build `Bytes`; they counted as waiting before.
- The unused bytes of an optional number no longer carry what lay on the stack, which a message could copy into the
  heap of another actor. No program could read them.
- Concurrency D1: the README, status page, design map and threat documents say what actors do, what is
  tested, what is proved about models, and what is not claimed.
- Two actor tests no longer fail by chance: `run_reach.cap` expected an order that several workers do not
  promise, and `running.py` could send a program only part of its input.
