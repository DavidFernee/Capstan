- Seachest policy check: a private helper's parameter counts as a caller's argument only when some
  call site within the service passes it one. A length every caller fixes with a literal or a named
  constant needs no stated bound (the KEM-to-AEAD services showed the old reading demanding bounds
  on a length they do not take). A self-test on a synthetic source shows both directions.
