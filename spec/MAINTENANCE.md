# Maintaining the specification

- **When a deviation is fixed.** Annex E (`annex-e-deviations.md`) records where the
  implementations differ from this document. When a defect listed there is fixed in the
  compiler, remove its entry, and move its program from `examples/deviations/` to
  `examples/reject/` with a `// expect:` line naming the new diagnostic (or, if the fix makes
  it a defined program, to `examples/` with its `.out` file), shown from the clause it
  concerns. `tests/spec/examples_test.py` already reports, without failing, any deviation
  program that the compiler no longer accepts, so the suite's output says when an entry is
  out of date. When the read of an uninitialised constant (E.1.1) is fixed, also replace the
  open issue in clause 7.3, the exception in clause 4.3 and the last paragraph of `index.md`.
- **When the language changes.** Change the clause, its examples and `grammar.ebnf` together;
  the grammar, example and site tests (`tests/spec/`) check each against the compiler.
- **When the draft is re-verified.** Update `date` and `verified_commit` in `document.json`,
  and the commit named in clause 4.5 and Annex E.0.
