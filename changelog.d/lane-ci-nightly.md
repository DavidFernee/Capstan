- Nightly run: the compiler mutation campaign builds its mutants again. `tests/mutate_compiler.py`
  kept its own list of the compiler's source files, which lacked the Seachest files the compiler
  has been built with since 2 December, so its baseline failed ("the compiler's own sources no
  longer pass --strict --release") and no mutant could be built. It now uses the Makefile's list
  and `--seachest-tests`; `tools/assurance/test_mutation_campaign.py` fails if the lists differ.
- Nightly run: the coverage stanza runs to completion again. `tests/coverage.py` still ran
  `tests/crypto/check.py`, retired on 2 December, and stopped there; it now runs its successor,
  `tests/seachest/check.py`. Its copy of the compiler's source list was stale in the same way as
  the mutation tool's, so the compiler's self-compilation probes were being rejected and accepted
  as rejected; they now use the Makefile's list and must succeed.
- Nightly coverage measures the suites added since the floors were last met: `tests/coverage.py`
  now compiles and runs the host-directory, network, inbound-descriptor, kernel-image, std import
  root and native path-option tests, which `tests/run.sh` drives from directories the coverage run
  never visited. No floor changes.
- Tests for diagnostics no test reached: the HTML literal's lexical errors, an unclosed hole in an
  interpolated string, an unknown HTML category, more than 8 type parameters, `export` with
  `private` or written twice, an exported test, a private struct, and repeated or conflicting
  struct modifiers.
