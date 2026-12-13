- Concurrency A5, constants confined (D5 option (a)): the checker computes, for every function and
  policy, the constants that are not Static which running it may read, through calls, methods,
  generic instances, interface methods, closures (counted where they are created), policies and
  protected functions, to a fixed point (`const_read_summaries`). A constant is Static when its
  type is Static (A4) or its initialiser is a string literal. Nothing is refused until actor
  declarations exist: A9 calls `check_confined_constants` for the constructor and behaviours of
  every actor other than `actor Main` (`error[CWE-567]`). `capstanc check --const-reads` reports
  each constant's class and each function's summary; `tests/confined/table.cap` covers every way a
  read is reached. Of the repository's 1,836 constants, 46 are not Static, all in tests and
  specification examples; none in the compiler, libraries, tools or examples.
- `capstanc check --const-reads-as-actor FUNCTION` applies A5's rule to one function as if it were
  an actor's behaviour, so the rule and its message are tested before actors exist; only one query
  flag is accepted at a time. `tools/concurrency/const_census.py` reproduces the count of constants
  that are not Static. P2 must place every Static constant's value outside any actor heap.
