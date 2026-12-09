- **Text types are one mechanism** (sink types, section 3.2 of `docs/proposals/SINK-TYPES-V0.1.md`): `Html`, `LogText` and
  `CsvText` follow one rule in the checker (`text_meets`, `text_joins`). A value of a text type is fixed text or its
  encoder's output wherever a `string` meets the type: `+`, `+=`, an interpolation, an initialiser, a `return`, an
  assignment, a field, a list element, a map value, an enum value, an optional, an argument, a closure, a type
  argument, a constant. Fixed text is now accepted in all of those (`List<LogText>.push("")`, `CsvText head = "a,b"`,
  `write_csv_file(path, "a,b")` and `Html h = "<p>x</p>"` were refused); computed text is refused with CWE-116 and a
  diagnostic that names the encoder, except for `LogText`, which the compiler encodes, now also in list elements, map
  values and optionals. A literal used as `Html` must be complete markup. Stage 0 follows declared `LogText` slots
  (parameters, fields, enum values, collections, closures) so that fixed text stays as written there, as in the
  compiled backends.
