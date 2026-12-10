- Watch (`lib/watch/watch.cap`), concurrency slice C1: a single-threaded event loop for running
  network I/O beside a UI loop, with one-shot timers (Chronometer deadlines), a bounded FIFO
  mailbox and nested, cancellable scopes that close only when empty. Every table is bounded and
  allocated up front, and a refused operation changes nothing. One thread means no data races by
  construction; deadlock freedom, fairness and freedom from logical races are not claimed. The
  design and its limits are in `docs/architecture/CONCURRENCY-C1-EVENT-LOOP.md`. Tested with unit
  tests, a randomised invariant test that accounts for every message, and a messenger-loop scenario
  that both backends must print identically.
