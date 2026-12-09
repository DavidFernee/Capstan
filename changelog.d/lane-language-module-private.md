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
  struct's methods). Six tests that expected a private name of another file to be refused
  (`tests/diagnostics/visibility_duplicate_{generic_and_plain,generic_method,interface,interface_and_struct,plain_and_generic,plain_functions}.cap`)
  are replaced by `tests/accept/module_private_kinds.cap`, which runs the same programs and
  shows each file's call reaching its own declaration.
- Fixed: a generic declaration named like a builtin (`T escape_html<T>(T x)`) was accepted and
  replaced the builtin where the call's type arguments were inferred; the builtin-name rule
  (CWE-694) now reads the name as written, for generic and module-scoped declarations alike.
- Stage 0 accepts `private`, refuses two declarations it would give one Python name, and finds
  an impl's methods through the file that wrote the call when several files have one.
