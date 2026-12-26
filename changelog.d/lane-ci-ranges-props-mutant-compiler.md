- `tests/unit/ranges_props.py` now builds a mutant's sources the way `tests/mutate_compiler.py` builds a mutant:
  with the test compiler and `--privileged-tests`. Since privileged modules have been identified by their
  content (10 December), a mutated `checker.cap` or `codegen.cap` lost its privilege and the driver never
  compiled. Compiler mutation testing therefore counted every checker and codegen mutant that got that far as
  killed: it could report no survivor there, and the gate failed whenever it sampled a listed one.
