#!/usr/bin/env python3
"""Layer 1 of Q-M1 (amendment 1, G2-4c; CCAM-V02-MIGRATION-PLAN.md step 2.1): no production entry
point accepts a CCAM v0.2-M document it did not lower itself.

The production programs are found from the Makefile itself: `make -n -B` for the production
targets (the compiler and its bootstrap stages, the native compiler, the formatter and the
language server) lists every command that compiles Capstan, and each one's .cap arguments are the
program's roots. Every module they import, transitively (`import "x.cap";` relative to the
importing file, `import std "name";` from lib/std), is a production module. None may mention the
v0.2-M document or validator: `ccam_m` as a name or path part (ccam_m_validate, an import of
verification/ccam_m.cap) or `CCAMM` anywhere in its text fails this test. The lowering of step 2.1
(verification/ccam_lowering_m.cap) builds documents in memory, but no production program takes it in
yet; when one does (step 3), LOWERING lists it, the only production module that may build a document
(never from a file or JSON), and every loader stays in test-only files.

The built binaries are not searched: the compiler does not keep Capstan function names in its
output (checked: build/capstanc.bin holds none of the compiler's own), so a symbol search would
prove nothing; the source closure is the check.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
# The production module that lowers to v0.2-M in memory: none yet (step 2.1's lowering is not in a
# production program until step 3).
LOWERING: set[str] = set()
TARGETS = ["bootstrap", "native", "fmt", "lsp"]
COMPILE = re.compile(r"(capstan0\.py|stage1\.py build|capstanc2? build|capstanc(-n\d)? native|capstanc build)")
# Unanchored (review of #1133): an import anywhere on a line counts.
IMPORT = re.compile(r'\bimport\s+(std\s+)?"([^"]+)"')
# `ccam_m` as a name or path part (ccam_m_validate, ccam_m.cap, ccam_m_eval.cap), and CCAMM*;
# not unrelated names that merely start with the letters (ccam_memory_*).
FORBIDDEN = re.compile(r"ccam_m(?![a-z0-9])|CCAMM")


def roots() -> set[str]:
    out = subprocess.run(["make", "-n", "-B", "-C", str(ROOT)] + TARGETS, capture_output=True, text=True, check=True).stdout
    found: set[str] = set()
    for line in out.replace("\\\n", " ").splitlines():
        if "privileged_table.py" in line or not COMPILE.search(line):
            continue
        for word in line.split():
            if word.endswith(".cap"):
                found.add(word)
    return found


def closure(start: set[str]) -> set[str]:
    seen: set[str] = set()
    work = sorted(start)
    while work:
        rel = work.pop()
        if rel in seen:
            continue
        seen.add(rel)
        path = ROOT / rel
        if not path.exists():
            continue
        for std, name in IMPORT.findall(path.read_text(encoding="utf-8")):
            if std:
                dep = Path("lib/std") / (name + ".cap")
            else:
                dep = (Path(rel).parent / name)
            work.append(str(Path(*[p for p in dep.parts])).replace("\\", "/"))
    return seen


class ProductionBoundary(unittest.TestCase):
    def test_production_programs_found(self):
        mods = closure(roots())
        for must in ("compiler/main.cap", "compiler/native.cap", "tools/fmt.cap", "tools/lsp.cap"):
            self.assertIn(must, mods)

    def test_no_production_module_mentions_the_v02m_document(self):
        for rel in sorted(closure(roots()) - LOWERING):
            path = ROOT / rel
            if not path.exists():
                continue
            hit = FORBIDDEN.search(path.read_text(encoding="utf-8"))
            self.assertIsNone(hit, f"{rel} mentions {hit.group(0) if hit else ''}: a production module may not "
                                   "build or load a CCAM v0.2-M document (Q-M1 layer 1)")

    def test_test_pins_are_never_production(self):
        # The test toolchain's pins admit test functions (ccam_test_toolchain); no production
        # program may be built with them.
        self.assertNotIn("build/ccam_pins_test.cap", closure(roots()))

    def test_the_check_sees_an_import(self):
        # A module that imports the validator is caught through its import, whatever it names.
        probe = ROOT / "build" / "ccam_m_boundary_probe.cap"
        probe.parent.mkdir(exist_ok=True)
        probe.write_text('import "../verification/ccam_m.cap";\n', encoding="utf-8")
        try:
            mods = closure({"build/ccam_m_boundary_probe.cap"})
            self.assertIn("verification/ccam_m.cap", {str(Path(m)) for m in (Path(x).as_posix() for x in mods)} |
                          {str((ROOT / m).resolve().relative_to(ROOT)) for m in mods if (ROOT / m).exists()})
        finally:
            probe.unlink()


if __name__ == "__main__":
    unittest.main()
