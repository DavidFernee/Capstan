- The untrusted-bytes analysis (CWE-20) follows the control dependency that copies input
  directly: a variable compared (`==`, `!=`, `<`, `<=`, `>`, `>=`) with an input byte is derived, so
  copying input through a counter that equals it, counting up to it or stopping a loop at it is
  refused. A bytes-only pass decides what is an input byte, so comparisons with a length, a
  literal or a constant mark nothing, and walking input and lexing against a fixed vocabulary
  still compile. Three new reject tests (`tests/reject/launder_implicit_*.cap`), one accept test.
  The compiler's lexer now decodes escapes with `taint_char()`; the new rule found its
  `char_str()` calls. SPEC gains "Bytes of untrusted input", stating the limit: values the program
  chooses under branches on input (literals, bit weights, classification codes) are not derived.
- `verification/lean/CapstanVerification/InjectionControl.lean` models the comparison rule with its
  theorems; the source fixture and `check_injection_checker_source.py` are updated with it. A
  known mutation survivor whose context changed is removed from the list and killed by the new
  reject test `launder_string_reassign.cap`.
