- Generic enums: `enum Option<T> { Some(T value), Nothing }`, `enum Result<T, E> { ... }`, values
  written `Option<string>.Some("ada")`, matched as before. Instantiated like generic structs
  (`Result__int__string`), so payload types keep their meaning (reject test
  `generic_enum_tainted_payload.cap`). Stage 0, the formatter and SPEC "Generics" follow.
