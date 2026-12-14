- Ignored results (CWE-252), the follow-up to #1143: a call given a result, or a value holding
  one, together with a list, map or struct argument that can hold it (`store(xs, save(1))`,
  `set_saved(b, r)`, a closure created with both captured) gives the result to that argument,
  which the caller must then read whole; such a call in a condition, a `match` subject or a
  returned value is refused. A parameter (or capture) that holds a result the function stored in
  it is no longer read by passing it on to another function: only iterating over it, reading its
  fields or returning it reads it. A helper that only inspects both arguments is a false positive;
  reading the container after the call is the remedy. Documented in `docs/SPEC.md` and §12.4;
  seven reject tests and one accept test.
