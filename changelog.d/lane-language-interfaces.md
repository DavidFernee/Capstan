- Interfaces (V0.5-DESIGN.md section 3): `interface I<T> { R m(T self, ...); }`, `impl I<A> for X
  { ... }` and constrained type parameters `T: I<T>` (several with `+`). In a generic body,
  `x.m(...)` on a constrained type parameter is resolved per instance to the one impl for its
  type and called directly. Instantiations check their constraints; overlapping impls, impls
  with missing, extra or mismatched methods, and methods not supplied by a constraint are
  errors. Impls are not generic yet. Stage 0 dispatches impl methods on the receiver's runtime
  type; `capstan fmt` keeps constraints tight. SPEC "Interfaces", area `decl.interface`; accept
  test `interfaces.cap`, eight diagnostics tests and a reject test.
- Interface methods borrow their receiver unless the interface marks it `take`
  (`void close(take T self);`), as ordinary methods borrow `self`. For a linear type a borrowing
  call leaves the value with its owner and a `take` call releases it; impls must repeat `take`
  exactly where the interface has it. Accept test `interface_take.cap`, six reject tests.
