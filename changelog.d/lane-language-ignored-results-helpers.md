- Ignored results (CWE-252), the follow-up to #1143: a call given a result, or a value holding
  one, together with an argument that can take it (`store(xs, save(1))`, `set_saved(b, r)`, a
  closure created with both captured) gives the result to that argument, which the caller must
  then read whole; such a call in a condition, a `match` subject or a returned value is refused.
  A parameter (or capture) that holds a result the function stored in it is no longer read by
  passing it on to another function: only iterating over it, reading its fields or returning it
  reads it. A helper that only inspects its arguments is a false positive; reading the container
  after the call is the remedy. Documented in `docs/SPEC.md` and §12.4.
- The same rule closes the shapes #1188 lists (B1-B6). An argument can take a result when its
  type can hold, at any depth, an obligation type the result's type can hold at any depth (a
  part stored, `q.push(b.s)`, or one taken out by a `match`); optional containers count; a
  container written as another expression (`store(same(xs), r)`, `store(copy_of(xs), r)`) may be
  new or a copy, so the call is refused; a function value called or passed with a result is
  given it with what its closure captured (a parameter, or one a call made, must then be read);
  passing on a copy of a parameter (an optional one too), a new value holding it or a closure
  that captured it reads nothing; and a
  value that can move a result within itself (`struct Bag { Saved s; List<Saved> xs; }`) is not
  read by passing it. Data enums (#1205) are looked into by their payloads. 27 reject tests and
  one accept test.
