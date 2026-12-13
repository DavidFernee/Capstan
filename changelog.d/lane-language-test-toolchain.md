- Option B (CSOURCE-V0.2 section 12, review GPT-6.2): test authority exists only in a separately
  built test toolchain (`make test-toolchain`: `build/capstanc-test`, `build/capstan-lsp-test`,
  `bin/capstan-test`), built with `compiler/authority_test.cap` and a test table that also pins
  Seachest's tests and the 310 fixed test modules of the compiler's own tests
  (`tests/privileged-test-modules.txt`). The production compiler, native compiler, CLI, native
  drivers and language server are built with `compiler/authority_production.cap`: they refuse
  `--seachest-tests`, `--privileged-tests` and `privilegedTests` in every mode, and their table
  pins no test text. The compiler's own Seachest role is a production privilege by pinned text, so
  the compiler builds itself with no test option. `tests/unit/production_authority.py` and
  `privileged_modules.py` check both toolchains.
- The test table's fixed test modules and the network client tests are gated: the test compiler
  grants them only under `--privileged-tests` (the byte of a table row above the privileges a text
  always has). No production list names a test file; the network client tests left the
  production table. The test toolchain is no longer built by `make all`.
