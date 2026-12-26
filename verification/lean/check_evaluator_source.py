#!/usr/bin/env python3
"""Check that EvaluatorSource.lean is what the CCAM evaluator's Capstan source says.

    check_evaluator_source.py [--write]

The theorems in CapstanVerification/Source are about the syntax trees in
CapstanVerification/Source/EvaluatorSource.lean. `source_export.cap` writes those trees from the
evaluator's source with the compiler's own lexer and parser. This script runs it again and fails if
the committed trees differ, so that a change to the evaluator cannot leave the theorems about older
code. `--write` renews the file; `lake build` then says which proofs the change affects.

Needs `bin/capstan`; does not need Lean.
"""
import pathlib
import subprocess
import sys

LEAN = pathlib.Path(__file__).resolve().parent
ROOT = LEAN.parent.parent
COMMITTED = LEAN / "CapstanVerification/Source/EvaluatorSource.lean"
TOOL = ["compiler/ast.cap", "compiler/lexer.cap", "compiler/parser.cap",
        "verification/lean/source_export.cap"]
SOURCES = ["verification/ccam_core.cap", "verification/ccam_calls.cap",
           "verification/ccam_memory_unwind_model.cap", "verification/ccam_memory_store_model.cap",
           "verification/ccam_memory_reservation.cap"]


def main():
    if sys.argv[1:] not in ([], ["--write"]):
        print(__doc__)
        return 2
    run = subprocess.run([ROOT / "bin/capstan", "run", *TOOL, "--", *SOURCES], cwd=ROOT,
                         capture_output=True, text=True)
    if run.returncode != 0:
        print((run.stdout + run.stderr)[-2000:])
        return 1
    if sys.argv[1:] == ["--write"]:
        COMMITTED.write_text(run.stdout)
        return 0
    same = COMMITTED.exists() and COMMITTED.read_text() == run.stdout
    print(f"{COMMITTED.name} is " + ("up to date" if same else
          "out of date: run check_evaluator_source.py --write, then lake build"))
    return 0 if same else 1


if __name__ == "__main__":
    sys.exit(main())
