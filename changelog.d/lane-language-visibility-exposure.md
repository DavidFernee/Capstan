- Module visibility: an exported struct's methods are now held to the rule that an exported
  declaration exposes no private type. Before, a method of an exported struct could return a
  private struct or enum of its file, and another file could then call its methods, read and
  write its fields and match on it. Methods are exported with their struct; bounds of type
  parameters and impls other files can select are checked too. The fields of an `opaque` struct
  and `private` fields may now have private types, since no other file can reach them.
- Module visibility is also checked where names are resolved and values are used: a method call,
  field read or write, `new`, enum value or `match` on a value whose type is private to another
  file is `error[CAP-PRIVATE]`, however the value arrived. A program that exposes a private type
  is reported at the exported declaration and at each such use.
- A local variable, parameter, closure parameter, `if (let ...)` name, pattern binding or type
  parameter named like another file's private constant, function or type no longer gives
  `error[CAP-PRIVATE]` (or `CAP-SHADOW` for a constant): the local name is what the name means.
- `fn(Html, Flow) -> int` (with a struct called `Flow`) and `fn(Html<Flow>) -> int` no longer
  clash (`error[CAP-CLOSURE]`): `Html<C>` is spelled `Html$0C` in generated names.
- `docs/proposals/MODULE-PRIVATE-NAMES-V0.1.md` proposes module-scoped private names (a private
  declaration may be redeclared in another file). Proposal only.
