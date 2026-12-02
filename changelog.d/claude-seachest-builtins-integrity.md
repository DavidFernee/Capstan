- Compiler: the hash and password builtins now run exactly the compiler's Seachest. Any file of a
  `lib/seachest/` directory that the builtins run (the compiler's built-in copy,
  `compiler/seachest_embed.cap`) must be byte-identical to that copy, or the program is refused
  (`error[CWE-494]`). Before, a dependency shipping its own `lib/seachest/api.cap` and
  `builtins.cap` could replace `verify_password()`. Tested by `tests/unit/seachest_builtins_integrity.py`.
