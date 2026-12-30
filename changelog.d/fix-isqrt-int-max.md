- Shroud's `isqrt()` no longer stops with an integer overflow when given the largest `int`: its
  first estimate is computed without adding 1 to the argument. Its results are unchanged.
