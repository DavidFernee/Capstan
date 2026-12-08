- The untrusted-bytes analysis (CWE-20) now follows control dependencies as well as data flow: a
  variable compared with an input byte is derived, and so is everything written, or returned,
  under a branch or loop steered by input bytes. Lengths alone do not steer, so walking input and
  lexing against a fixed vocabulary still compile. Five new reject tests
  (`tests/reject/launder_implicit_*.cap`) and an accept test. The compiler's lexer now decodes
  escapes with `taint_char()`; the new rule found its `char_str()` calls. SPEC gains "Bytes of
  untrusted input", which also states the remaining limit (rebuilding text from literals chosen by
  branches).
- `verification/lean/CapstanVerification/InjectionControl.lean` models the control-dependency
  rules (comparison refinement, steering by bytes not lengths, steered writes and returns) with
  their theorems; the source fixture and `check_injection_checker_source.py` are updated with it.
  A known mutation survivor whose context changed is removed from the list and killed by the new
  reject test `launder_string_reassign.cap`; `launder_implicit_bool_local.cap` covers steering
  through a Boolean local.
