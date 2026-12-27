# Not yet stable

The features on this page exist in the implementation, or are being designed, and are **not
part of the stable core**. This document gives no rules for them, and they may change before
version 1.0. Where their syntax appears in the grammar (§A.7) it is marked. The repository's
`docs/SPEC.md` describes them as they are today.

| Feature | In one line |
|---|---|
| Text for an output context | the types `Html`, `Url`, `LogText` and `CsvText`, the `html"..."` literal and the functions that escape text for a context |
| Sink types | types for values passed to a command, a query or generated source (`Arg`, `CSource`, `Bytes` with its element `ByteInt`, and others under design) and constant parameters (`const string`) |
| Output and the print rule | `print`, `println`, `flush` and the rule for what may be printed |
| Untrusted input | the type `Tainted`, the labelled scalars `Tainted int` and `Tainted bool`, the validators that convert it, and `taint` |
| Secrets | the type `Secret`, `secret_env`, `secret_eq` and the detection of hard-coded credentials |
| Files, directories, network and processes | the capability types (`Directory`, `TcpStream` and the other host handles), their issuers and built-in functions, the path types `RelPath` and `PathName` and their validators, `run` and `sql_query` |
| Program arguments | `args()` |
| Modules | `import`, how names are resolved between source files, `export` beyond the fact stated in §7.1, the visibility of struct fields (`public` and `private` before a field), `opaque` structs and `opaque` enums |
| Authorisation | `policy`, `protected`, `authorize`, `Grant`, `access`, `route`, `sensitive` and `public` declarations, and the tests `test`, `assert_denied` and `assert_granted` |
| Concurrency | `actor` and `actor struct`, `behaviour` methods, `spawn`, links and credits, replies, the sendable classification and the rules for constants and waiting in actors (design: `docs/proposals/CONCURRENCY-IMPLEMENTATION-PLAN.md`) |
| Inheritance | `open struct`, `extends`, `offering`, `as` and the result type `Self` (design: `docs/proposals/INHERITANCE-V0.1.md`) |
| Data enums | `data enum`, an enum whose values are data rather than results (§12.4), so a program may drop one unread |
| Linear and lockable structs | `linear`, `lockable`, `locking`, `lock_order`, `destroy` and `take` |
| Hashing, passwords and cryptography | `hash`, `hash_password`, their verifiers and the cryptographic module |
| Other built-in functions | `exit`, `assert`, `join`, `to_text` called by name, and every built-in function not listed in §14 |
| Interpolation of other types | holes of an interpolated string whose type is not `int`, `bool` or `string` |
| The standard library | the modules under `lib/std` |
| Warnings and compiler modes | which warnings exist, and the modes `--strict` and `--release` |
| Tools | the formatter and the language server |
| Backends | the C backend, the native backend, range analysis and how checks are omitted |
| Diagnostics | the text of messages, error recovery and how many errors are reported |
