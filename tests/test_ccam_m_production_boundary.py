#!/usr/bin/env python3
"""Layer 1 of Q-M1 (amendment 1, G2-4c; CCAM-V02-MIGRATION-PLAN.md step 2.1): no production entry
point accepts a CCAM v0.2-M document it did not lower itself.

Until the lowering of step 2.1 exists, no module of the production toolchain (the Makefile's SRC,
LSP_SRC and the other production programs' sources) may name the v0.2-M document or validator at
all. When the lowering lands, LOWERING lists its one module: the only production module that may
build a document (in memory, never from a file or JSON), and every loader stays in test-only
files. A production module that names CCAMM* or ccam_m_* outside that list fails this test.
"""
from __future__ import annotations

import re
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
MAKEFILE = ROOT / "Makefile"
# The production module that lowers to v0.2-M in memory (none yet; step 2.1 adds it).
LOWERING: set[str] = set()
PRODUCTION_VARS = ("SRC", "LSP_SRC", "PRIV_COMPILER")
NAMES = re.compile(r"\b(CCAMM[A-Za-z]*|ccam_m_[a-z0-9_]+|ccam_fragment_pin)\b")


def production_modules() -> set[str]:
    text = MAKEFILE.read_text(encoding="utf-8").replace("\\\n", " ")
    found: set[str] = set()
    for line in text.splitlines():
        m = re.match(r"^([A-Z_]+)\s*:?=\s*(.*)$", line)
        if m and m.group(1) in PRODUCTION_VARS:
            for word in m.group(2).split():
                if word.endswith(".cap") and not word.startswith("build/") and not word.startswith("$("):
                    found.add(word)
    return found


class ProductionBoundary(unittest.TestCase):
    def test_production_modules_found(self):
        mods = production_modules()
        self.assertIn("compiler/main.cap", mods)
        self.assertIn("compiler/native.cap", mods)

    def test_no_production_module_names_the_v02m_document(self):
        for rel in sorted(production_modules() - LOWERING):
            text = (ROOT / rel).read_text(encoding="utf-8")
            hit = NAMES.search(text)
            self.assertIsNone(hit, f"{rel} names {hit.group(0) if hit else ''}: a production module may "
                                   "not build or load a CCAM v0.2-M document (Q-M1 layer 1)")


if __name__ == "__main__":
    unittest.main()
