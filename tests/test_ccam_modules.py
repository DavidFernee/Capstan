#!/usr/bin/env python3
"""tools/ccam_modules.py (CCAM migration plan step 2.1): which module a source text is.

Checks the generated table against the tree: every library file and every pinned compiler module
is named by its own path under the SHA-256 of its text (the digest the lowering computes with the
hash builtin; verification/ccam_lowering_m.cap checks a known vector), a text that two files share
names neither, and a changed text is no module.
"""
import hashlib
import os
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import ccam_modules  # noqa: E402

ROW = re.compile(r'^    if \(digest == "([0-9a-f]{64})"\) \{ return "([^"]+)"; \}$')


def table(paths):
    rows = {}
    for line in ccam_modules.text(paths).splitlines():
        m = ROW.match(line)
        if m:
            rows[m.group(1)] = m.group(2)
    return rows


class Modules(unittest.TestCase):
    def setUp(self):
        self.compiler = ["compiler/checker.cap", "compiler/ast.cap"]
        self.rows = table([os.path.join(ROOT, p) for p in self.compiler])
        self.by_name = {v: k for k, v in self.rows.items()}

    def digest(self, rel):
        with open(os.path.join(ROOT, rel), "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()

    def test_library_and_pinned_modules_are_named_by_their_text(self):
        libs = ccam_modules.library()
        self.assertIn("lib/std/core.cap", libs)
        shared = {}
        for rel in libs + self.compiler:
            shared.setdefault(self.digest(rel), []).append(rel)
        for rel in libs + self.compiler:
            d = self.digest(rel)
            if len(set(shared[d])) == 1:
                self.assertEqual(self.rows.get(d), rel)
            else:
                self.assertNotIn(d, self.rows, rel + " shares its text and must name no module")

    def test_only_the_listed_compiler_modules(self):
        self.assertIn("compiler/checker.cap", self.by_name)
        self.assertNotIn("compiler/codegen.cap", self.by_name)

    def test_a_changed_text_is_no_module(self):
        with open(os.path.join(ROOT, "lib/std/core.cap"), "rb") as f:
            data = f.read()
        self.assertNotIn(hashlib.sha256(data + b"\n").hexdigest(), self.rows)

    def test_a_shared_text_names_neither(self):
        probe = os.path.join(ROOT, "build", "ccam_modules_probe")
        os.makedirs(probe, exist_ok=True)
        copy = os.path.join(probe, "core.cap")
        try:
            with open(os.path.join(ROOT, "lib/std/core.cap"), "rb") as f, open(copy, "wb") as g:
                g.write(f.read())
            out = ccam_modules.text([copy])
            d = self.digest("lib/std/core.cap")
            self.assertNotIn('"%s") { return' % d, out)
            self.assertIn("// %s: build/ccam_modules_probe/core.cap, lib/std/core.cap share this text" % d, out)
        finally:
            os.remove(copy)
            os.rmdir(probe)

    def test_a_name_that_is_no_module_name_is_refused(self):
        probe = os.path.join(ROOT, "build", "ccam modules probe")
        os.makedirs(probe, exist_ok=True)
        bad = os.path.join(probe, "x.cap")
        try:
            open(bad, "w").close()
            with self.assertRaises(SystemExit):
                ccam_modules.text([bad])
        finally:
            os.remove(bad)
            os.rmdir(probe)

    def test_output_is_written_whole(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "m.cap")
            subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "ccam_modules.py"), out,
                            os.path.join(ROOT, "compiler/checker.cap")], check=True)
            text = open(out, encoding="utf-8").read()
            self.assertIn("export string ccam_pinned_module(string digest)", text)
            self.assertTrue(text.rstrip().endswith("}"))


if __name__ == "__main__":
    unittest.main()
