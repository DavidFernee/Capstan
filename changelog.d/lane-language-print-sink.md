- The terminal and `LogText` are sinks, and the compiler does the encoding (sink types, S1):
  every part of a `print()`/`println()` argument that is computed at run time passes through
  `escape_log()`, and so does a `string` joined to, returned as or assigned to `LogText`. Fixed
  text is written as it stands, so programs need no change, and `s + escape_log("")` no longer
  makes `LogText` out of `s` unencoded. `CsvText` joins only with fixed text and `CsvText`.
- `escape_log()` doubles a backslash where it would otherwise read as one of its own escapes, so
  its output reads back without ambiguity; ordinary backslashes are unchanged.
- The demonstration sinks `sql_query()` and `run()` print their literal text through
  `escape_log()` too.
- `host_stdout()` and `stdout_write(out, data)`: standard output as a data channel, for output
  another program reads. It writes bytes as given, and takes a `StandardOutput` that only `main`
  can issue. The language server sends its JSON-RPC stream through it, so no file is exempt from
  the print rule.
