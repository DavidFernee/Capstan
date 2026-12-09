- `Result` and `?` (V0.5-DESIGN.md section 5): `e?` on an instance of the program's
  `Result<T, E> { Ok(T value), Err(E error) }` yields the `Ok` value or returns the `Err` from a
  function returning a `Result` with the same error type. It is rewritten before checking into a
  local, a `match` and an `Ok` arm continuing the block, so there is no hidden control transfer.
  Refused on optionals, in functions without a compatible `Result`, in loop conditions and steps,
  and where hoisting the operand would reorder evaluation. Stage 0 implements it with a raised
  `Err` caught by the function. SPEC "Result and ?", area `decl.try`; accept test
  `try_operator.cap` (C, native and stage 0 agree), five diagnostics tests.
