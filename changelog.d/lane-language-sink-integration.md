- Sink types integrated: the sink-type stack (text types, `Arg`, `CSource` with its positive C
  vocabulary, `Bytes` and `ByteBuffer`) and the path types (`RelPath`, `PathName`, `Directory`
  sinks) are one language. `CSource` is the text type of the stack, written by `dir_write_c()` and
  `arg_write_c()`; `write_c_file()` went with the other string file builtins. `c_source()` is
  removed: the emitter builds `CSource` itself, so no constructor from `string` remains. The path
  types' writable binary format is renamed `FileBytes` (made by `file_bytes()`), because `Bytes`
  is the data type that no sink accepts (S2-1). `run()` keeps the `Arg` rules and refuses a path
  (CWE-88). The C vocabulary gains the path and directory runtime functions (237 words).
- Option A (David, 10 December 2026): only the compiler writes C. `CSource` and `CChunk` in any
  type or expression, the C token constructors, `dir_write_c()` and `arg_write_c()` (CWE-94), and
  the encoders `file_bytes()` and `json_text()` (CWE-434), are a privilege of the modules the
  compiler's build pins by SHA-256 (`tools/privileged_table.py` writes `build/privileged_table.cap`
  from the Makefile's lists; `compiler/privileged_pin.cap`), never by path: review rv22's
  `proj/compiler/evil.cap` and a copy of a compiler module with one byte changed are refused.
  `capstanc --privileged-tests` grants the files named on its command line for the compiler's own
  tests; `--release` refuses it. `tests/unit/privileged_modules.py` checks both compilers;
  docs/proposals/CSOURCE-V0.2.md section 12 says how it is built and why the flag cannot be turned
  on by a program.
