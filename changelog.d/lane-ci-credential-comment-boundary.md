- A new reject test, `tests/reject/credential_comment_long.cap`, puts a 256-byte credential in a comment. The
  comment scan examines words of up to 256 bytes, and until now no test covered a word of exactly that length, so
  the mutation `<=` → `<` at `compiler/lexer.cap` line 123 went undetected.
