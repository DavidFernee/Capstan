- Range prover (C backend): facts about a function's result. A private, non-generic function's
  result gets an interval (the union of its returns) and, for a recursive sum whose parts
  telescope (`f(lo, mid) + f(mid, hi)`), a bound proportional to the difference of two parameters,
  established by its base cases where that difference is known to be at least 1. Both are
  assumptions checked by the collection passes, like parameter facts, and are dropped if they do
  not settle. `bench/calls.cap`'s last overflow check is proved: 739 M to 476 M instructions
  (1.26× to 0.81× of C). New tests show the check kept where a result can be large (a base case
  returning a parameter, a non-telescoping sum, mutual recursion) and a run-time stop.
- Strings (C backend): `text + int_to_str(n)` is built in one allocation
  (`cap_str_concat_int`), with the same checks. `bench/strings.cap` falls from 1,906 M to 1,498 M
  instructions (1.39× to 1.09× of C). See `docs/architecture/RUNTIME-PERFORMANCE-V04.md`, section 9.
