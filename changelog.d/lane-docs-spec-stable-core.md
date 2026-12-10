- Specification: `spec/` holds *The Capstan Language Specification: stable core, working draft*, the
  part of the language that will not change before 1.0, written to the form of a language standard
  (scope, terms, conformance, language clauses, and annexes for the grammar, every stop, everything
  implementation-defined, the conformance areas and the known deviations of the implementations).
- Specification: the grammar (`spec/grammar.ebnf`) is checked against the lexer's token tables and
  against the test corpus (`tests/spec/grammar_test.py`), and every example in the text is a program
  that the suite compiles and runs (`tests/spec/examples_test.py`).
- Specification: `tools/site/build.py` builds the specification into a self-contained static site
  (`tests/spec/site_test.py`), and the workflow `pages.yml` publishes it with GitHub Pages; the
  workflow policy allows that workflow's deploy job `pages: write` and `id-token: write`.
- Specification: `spec/MAINTENANCE.md` says how Annex E and the deviation examples are updated as
  each recorded defect is fixed.
