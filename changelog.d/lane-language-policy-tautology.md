- A non-public policy that grants every request whatever its arguments is `error[CWE-863]`, even
  when it mentions every parameter: `u.id == u.id || d.owner == d.owner`, a condition joined to its
  opposite, or branches that all grant. The checker treats each comparison as a truth value and
  tries every combination (bodies of `return`, `if`/`else` and `bool` locals, up to 12
  comparisons). Three reject tests; SPEC's policy analysis list updated.
