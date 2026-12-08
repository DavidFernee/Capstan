- `tests/spec_signatures.py` (run by `tests/run.sh`) compiles a call for every built-in signature
  in SPEC.md's table and fails when the compiler takes a different number of arguments. It found
  four that had drifted, now corrected in SPEC: `args(max_count, max_bytes, max_total)`,
  `read_file(path, max)`, `read_line(max)` and `secret_env("NAME", max)`, with their bounds.
