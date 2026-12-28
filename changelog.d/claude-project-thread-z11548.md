- Untrusted input that is printed or logged is escaped by the compiler: `println("hello " + line)` with
  a `Tainted` line compiles, and the line passes through `escape_log()`, as a computed `string`
  already did. The same holds wherever `Tainted` text meets `LogText` (`dir_write_log()`, `+`, `+=`, a
  `return`, a field, an element, an argument). It used to be refused (CWE-117, CWE-116, CWE-20), with
  `escape_log()` as the only answer. `Html`, `CsvText` and every other place still refuse input that is
  not encoded, and programs that call `escape_log()` mean what they did.
- Text that holds a variable or field named as a password is refused where it would be printed or
  logged (CWE-532), `escape_log(password)` included.
- The language server answers `textDocument/semanticTokens/full`: it marks the names that hold
  untrusted input, and those the compiler escapes for a terminal or a log.
- Stage 0 encodes the computed parts of `dir_write_log()`'s text, as the compiler does.
