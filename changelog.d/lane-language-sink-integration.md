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
- Seachest's test authority is pinned by content too: `--seachest-tests` no longer grants
  Seachest's internals to any file under a `compiler/` or `tests/seachest/` path (a forged
  `tests/seachest/evil.cap` reached the internals, the nanosecond clock and the failure-test
  service). Only the compiler modules of the Makefile's `PRIV_SEACHEST_COMPILER` may call the
  internals, and only the Seachest tests of `PRIV_SEACHEST_TESTS` the internals, test services,
  clock and jitter controls, by their SHA-256 in the same table; `--release` refuses
  `--seachest-tests` for every command but `check`. Design and reject regressions by Codex
  (docs/proposals/SEACHEST-TESTS-PIN-V0.1.md).
- The closure rule (review rv37): a pinned module keeps a privilege only while every function,
  constant and type it reaches is pinned compatibly, so an unchanged copy of a privileged module
  beside a program's own declarations of the names it uses (or a changed module it uses) loses the
  privilege. The modules the privileged ones use are pinned as `PRIV_DEPENDENCIES`, without a
  privilege. `tcp_receive()`/`udp_receive()` are pinned by content (`PRIV_NET_RECEIVE`), no
  longer granted to a `lib/net/` or `tests/net/` path.
- The C emitter writes #1061's unboxed `int?` and `bool?` as `CSource`; the C vocabulary gains
  `CapOptI` and its members, `CAP_OPT_NONE`, `cap_opt_some`, `cap_opt_unbox` and the packed-list
  routines, and loses the boxed-optional routines the emitter no longer writes.
