- The compiler mutation campaign runs every test that passes `--privileged-tests` or
  `--seachest-tests` with the test toolchain, as `tests/run.sh` does, and builds each mutant as
  both toolchains from the same mutated modules. Since option B its baseline had stopped at the
  first such test, so the nightly scored no mutants. The production compiler's refusal of those
  options (exit 2, no output) is now also one of its oracles.
