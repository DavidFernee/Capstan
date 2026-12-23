- Tests: the native concurrency challenge (`tests/concurrency_challenge/`, workload and FIFO
  reference model written by GPT, integrated after review). A Watch inventory workload built
  natively by both compilers must agree with an independent model on every four-action trace,
  seeded 16,000-submission campaigns, alternate collector settings and generated C, refuse
  malformed command lines, and catch seven compiled mutants (two added on integration that only
  the model comparison can see). Every pull request runs it in the native shard (about 12 s);
  `tests/run.sh --full` (the nightly and merge trains) adds a million submissions and four
  concurrent processes. Single-threaded and cooperative: no parallel or data-race claim.
