- Inheritance without overriding: `open struct Person`, `struct Athlete extends Person`, `a as Person` for the parent
  inside, and `Self` for methods that give back the object they were called on. A child holds one whole
  parent, made new for it; it adds and never replaces, and nothing converts between the two. A child with private
  state lists the inherited methods that other files may use, with `offering`. It is rewritten into ordinary structs in
  the checker, so both backends and every existing rule are unchanged
  (`docs/SPEC.md`, `docs/proposals/INHERITANCE-V0.1.md`). `Self` is now a reserved type name.
