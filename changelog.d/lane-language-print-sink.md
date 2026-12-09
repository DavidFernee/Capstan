- The terminal and `LogText` are sinks, and the compiler does the encoding (sink types, S1):
  every part of a `print()`/`println()` argument that is computed at run time passes through
  `escape_log()`, and so does a `string` joined to, returned as or assigned to `LogText`. Fixed
  text is written as it stands, so programs need no change, and `s + escape_log("")` no longer
  makes `LogText` out of `s` unencoded. `CsvText` joins only with fixed text and `CsvText`.
- `escape_log()` doubles every backslash, so encoded pieces can be joined and still read back: no
  escape can form across a join. `escape_log()` of `LogText` is that text unchanged. `+=` on
  `LogText` and `CsvText` follows the same rule as `+` (it used to take computed text as it stood).
- Compiler diagnostics quote source lines and names as written, backslashes included, with only
  the bytes that could drive a terminal shown as `\xNN`.
- A closure parameter may not reuse a name from the enclosing function (`CAP-SHADOW`).
- `stdout_write()` reports a failed write on the native backend and in stage 0, as the C runtime
  already did.
- The demonstration sinks `sql_query()` and `run()` print their literal text through
  `escape_log()` too.
- `host_stdout()` and `stdout_write(out, data)`: standard output as a data channel, for output
  another program reads. It writes bytes as given, and takes a `StandardOutput` that only `main`
  can issue. The language server sends its JSON-RPC stream through it, so no file is exempt from
  the print rule.
