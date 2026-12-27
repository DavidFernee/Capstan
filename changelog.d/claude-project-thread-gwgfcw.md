- **Struct fields are private by default.** A field may be read, written or initialised only in the
  file that declares its struct, unless it is marked `public` before its type. `private` stays legal
  and states the default. This breaks source compatibility: a program whose files use each other's
  fields must mark those fields. The error names the field, its file and line, and what to write.
  `python3 -I tools/migrate/public_fields.py` asks the compiler which fields other files use and marks
  only those.
- A struct can be sent to another actor only if every one of its fields is `public`, and only a
  `public` field of an exported struct may not expose a private type. A field's `public` is about
  files alone: it never lets a public route serve the struct, and `public struct` opens no field.
