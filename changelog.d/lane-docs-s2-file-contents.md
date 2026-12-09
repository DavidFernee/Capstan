- `docs/proposals/SINK-TYPES-S2-FILE-CONTENTS.md`, proposed for David's approval: how decision S2 of
  the sink-types proposal (no format-agnostic write) can be built while staying strict. It
  classifies all 106 calls of the write builtins; defines `Bytes` and `ByteBuffer` as data that no
  write accepts; has binary output written through declared formats (an opaque struct whose own
  file builds it, listed by the audit); gives `CSource` token constructors and measures the change
  to `compiler/codegen.cap`; adds `TokenText` for listings, maps and dumps; narrows
  `stdout_write` to the same content types as a file; and lists nine decisions, S2-1 to S2-9.
  Nothing is implemented.
