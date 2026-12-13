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
