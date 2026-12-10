- Private names belong to their file. A private top-level declaration (struct, enum, interface,
  function, constant or policy, generic or not) may now have the name of a private declaration
  of another file, and each file's uses mean its own: adding a private helper to a library no
  longer breaks a program that has a helper of that name. Names other files share stay unique
  across the program: exports, `main`, the methods of one struct, and the names of the
  compiler's runtime. A private name may not hide an exported one, in whichever file either is
  (`error[CAP-SHADOW]`); a use of another file's private name is still `error[CAP-PRIVATE]`.
- How: a module's identity is the 64-bit FNV-1a hash of its normalised path. A private name
  declared in more than one file is spelled `name$<24 digits>` inside the compiler, a spelling
  no program can write and no other generated name can have; two modules with one identity
  are refused (a real hash collision is among the tests). A program whose names were already
  unique compiles to exactly what it did before. Both backends and stage 0 follow the same
  rule; the C backend now spells constants and policies through the same escape as every other
  generated name.
- "declared more than once" now ends with the reason (same file, two exports, one `main`, a
  struct's methods). Five tests that expected a private name of another file to be refused
  (`tests/diagnostics/visibility_duplicate_{generic_and_plain,interface,interface_and_struct,plain_and_generic,plain_functions}.cap`)
  are replaced by `tests/accept/module_private_kinds.cap`, which runs the same programs and
  shows each file's call reaching its own declaration.
- A method's name (`Struct__method`) is shared whether or not its struct is exported: a private
  function of that name in another file is refused. A private declaration never changes a name
  in another file: beside a module's private `run` (or a private interface named like a
  builtin), `run(...)` elsewhere is the builtin. `lock_order` and `access` blocks may name only
  structs their file can see. A type nested more than 64 levels deep is refused instead of
  left unchecked (`error[CWE-674]`). A message that names two declarations spelled alike says
  which file each is in.
- Fixed: a generic declaration named like a builtin (`T escape_html<T>(T x)`) was accepted and
  replaced the builtin where the call's type arguments were inferred; the builtin-name rule
  (CWE-694) now reads the name as written, for generic and module-scoped declarations alike.
- Stage 0 accepts `private`, refuses two declarations it would give one Python name, and finds
  an impl's methods through the file that wrote the call when several files have one. Each
  kind of declaration has a Python prefix of its own (a policy `May` was spelled like a
  function `pol_May`, and an impl's method like the struct's own method or a function
  `Type__method`; `?` used a helper a function named `_try` replaced). A struct's own method is
  called before an impl's; a program with both under one name is refused by stage 0, which
  cannot tell a direct call from one through a bound. A user function `run` is called instead
  of the builtin.
- With Seachest membership and the CWE-694 local-name rule from `main`: Seachest's names keep
  their spelling only for a file that is Seachest by its pinned text (`file_in_seachest`), not
  by its path, in the compiler and in stage 0; one visibility test (`visible_from`, with the
  Seachest files carried in the module table) serves name resolution, the exposure rule and
  the uses the checker asks about again. A variable of a function type may not take the name
  of its own file's function or policy, also where other files declare private ones of that
  name (the checker looks it up under its module-scoped name; stage 0 resolves the name through
  the file's own declarations instead of a program-wide table of function names).
