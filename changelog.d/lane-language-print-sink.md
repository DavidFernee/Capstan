- `print()` and `println()` are sinks (sink types, S1): text computed at run time must go through
  `escape_log()`; literals, numbers and `LogText` need nothing. `warning[CAP-SINK]` for now, an
  error once every lane has migrated. 430 call sites in the repository are migrated, including
  the compiler's own diagnostics and `capstan fmt`, which printed file names and messages
  unescaped.
