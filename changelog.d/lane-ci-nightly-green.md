- The C backend generates a left-associative chain longer than 16 terms (`a || b || ...`,
  `a + b - ...`, bitwise operators, text joins) flat, at a bracket depth that does not grow with
  its length, instead of one bracket level per term. Clang refuses C nested more than 256 brackets
  deep, so before this any program with such a chain failed to compile with Clang; the test
  toolchain's generated privilege table (310 terms) broke the nightly Clang builds. Evaluation
  order, short-circuiting, checked arithmetic and its source locations are unchanged; stage 0 does
  the same for the Python it generates (CPython allows 200 nested parentheses), text joined to
  LogText included, and `tests/accept/long_chains.cap` checks its agreement on each kind of chain.
- `tools/privileged_table.py` writes `privileged_length` as one statement per length.
