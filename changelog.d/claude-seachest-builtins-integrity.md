- Compiler: the hash and password builtins now run exactly the compiler's Seachest. Any file of a
  `lib/seachest/` directory that the builtins run (the compiler's built-in copy,
  `compiler/seachest_embed.cap`) must be byte-identical to that copy, or the program is refused
  (`error[CWE-494]`). Only an `api.cap` directly in a `lib/seachest/` directory selects a copy,
  and a program that loads two such directories is refused. Before, a dependency shipping its own
  `lib/seachest/api.cap` and `builtins.cap` could replace `verify_password()`. Tested by
  `tests/unit/seachest_builtins_integrity.py`; `tests/crypto/password_schemes.py` now builds a test
  compiler with the patched scheme table instead of loading a patched copy.
