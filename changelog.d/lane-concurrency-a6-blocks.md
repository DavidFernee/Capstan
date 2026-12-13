- Concurrency A6, the blocks effect: every builtin is classified as blocking (it may wait for a
  terminal or standard stream, a file, a process or database, the display server, the network,
  the entropy source, or the end of the process) or not (computation, memory, clock reads); a
  builtin not classified counts as blocking, so the rule fails closed. The checker computes which
  functions and policies may block, through calls, methods, generic instances, interface methods,
  closures (counted where they are created), policies, protected functions and Seachest's
  functions behind the hash builtins, to a fixed point (`blocks_summaries`). Nothing is refused
  until actor declarations exist, and sequential programs keep their blocking builtins (D23): A9
  calls `check_no_blocking` for every actor's constructor and behaviours (`error[CWE-833]`).
  `capstanc check --blocks` reports the classification and the summaries; `tests/blocks/` pins
  the class of every builtin and covers every way a blocking call is reached.
- A6 after review: a read of a constant whose type can hold a function value counts as running
  everything its initialiser may run, so a blocking closure kept in a constant (which actor Main
  may read) is not missed. Actor Main's constructor is exempt from the rule, since it runs before
  any other actor exists (David's decision 17 of 13 December 2026 narrows this; see below).
  `--blocks-as-actor` and `--blocks-as-main-new` apply the rule to one function through
  `check_no_blocking`; the fail-closed default for unclassified builtins is tested; only one query
  flag is accepted at a time.
- A6 after re-review: no actor, actor Main included, may read a constant that can hold a function
  value (code other than its initialiser can store a closure into it); actor Main's constructor
  may wait itself, but every closure it creates must not block, and no wait may be reachable after
  its first spawn (A11 checks that once spawn exists): David's decision 17 of 13 December 2026.
