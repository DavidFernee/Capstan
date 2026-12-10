- Lockable structs: a field's enum or optional type is now checked through every payload, at every
  depth and in generic instances such as `Result<int, Box>`, so a reference or a function value
  can no longer leave a lock inside an enum value (CWE-667). Before, any enum field was accepted,
  and a `Box` read out under the lock could be changed outside it. Optionals of plain values,
  previously refused, are accepted. SPEC.md's K1.2 paragraph says so, and no longer says that two
  names for one object can deadlock: `lock_order` already refuses nesting two locks of one type.
