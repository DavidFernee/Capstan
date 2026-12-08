- The untrusted-bytes analysis (CWE-20) now follows control dependencies as well as data flow: a
  variable compared with an input byte is derived, and so is everything written, or returned,
  under a branch or loop steered by input bytes. Lengths alone do not steer, so walking input and
  lexing against a fixed vocabulary still compile. Five new reject tests
  (`tests/reject/launder_implicit_*.cap`) and an accept test. The compiler's lexer now decodes
  escapes with `taint_char()`; the new rule found its `char_str()` calls. SPEC gains "Bytes of
  untrusted input", which also states the remaining limit (rebuilding text from literals chosen by
  branches).
