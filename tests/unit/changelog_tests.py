#!/usr/bin/env python3
"""Unit tests for changelog fragments (scripts/changelog.py)."""
import importlib.util
import os
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SPEC = importlib.util.spec_from_file_location("changelog", os.path.join(ROOT, "scripts", "changelog.py"))
cl = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(cl)

LOG = "# Changelog\n\nIntro.\n\n## 0.3.0\n- old\n"


class Fragments(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        os.makedirs(os.path.join(self.root, "changelog.d"))
        self.write("CHANGELOG.md", LOG)
        self.write("changelog.d/README.md", "# not a fragment\n\nprose\n")

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, text):
        with open(os.path.join(self.root, name), "w", encoding="utf-8") as f:
            f.write(text)

    def read(self, name):
        with open(os.path.join(self.root, name), encoding="utf-8") as f:
            return f.read()

    def test_names(self):
        self.assertEqual(cl.fragment_name("lane/ci/conflict-free"), "changelog.d/lane-ci-conflict-free.md")
        self.assertEqual(cl.fragment_name("claude/Native_Host IO"), "changelog.d/claude-native_host-io.md")

    def test_well_formed(self):
        self.assertEqual(cl.fragment_errors("a.md", "- one\n  continued\n- two\n"), [])
        for bad in ("", "- x", "prose\n", "- x\n\n- y\n", "## 0.4.0\n- x\n", "- x \n", "- x\n   \n"):
            self.assertTrue(cl.fragment_errors("a.md", bad), repr(bad))
        self.assertTrue(cl.fragment_errors("A b.md", "- x\n"))
        self.assertTrue(cl.fragment_errors("a.txt", "- x\n"))

    def test_check(self):
        self.write("changelog.d/a.md", "- one\n")
        self.assertEqual(cl.check(self.root), [])
        self.write("changelog.d/b.md", "oops\n")
        self.assertTrue(any("b.md" in e for e in cl.check(self.root)))
        os.remove(os.path.join(self.root, "changelog.d/b.md"))
        self.write("CHANGELOG.md", LOG.replace("## 0.3.0", "## 0.4.0 (unreleased)\n- new\n\n## 0.3.0"))
        self.assertTrue(any("unreleased" in e for e in cl.check(self.root)))

    def test_assemble(self):
        self.write("changelog.d/b-second.md", "- two\n")
        self.write("changelog.d/a-first.md", "- one\n  more\n")
        self.assertEqual(cl.assemble("0.4.0", self.root), ["a-first.md", "b-second.md"])
        self.assertEqual(self.read("CHANGELOG.md"),
                         "# Changelog\n\nIntro.\n\n## 0.4.0\n- one\n  more\n- two\n\n## 0.3.0\n- old\n")
        self.assertEqual(cl.fragments(self.root), [])
        self.assertTrue(os.path.exists(os.path.join(self.root, "changelog.d/README.md")))
        with self.assertRaises(ValueError):  # nothing left to assemble
            cl.assemble("0.4.1", self.root)
        self.write("changelog.d/c.md", "- three\n")
        with self.assertRaises(ValueError):  # the version already has a section
            cl.assemble("0.4.0", self.root)

    def test_assemble_refuses_malformed(self):
        self.write("changelog.d/a.md", "not an entry\n")
        with self.assertRaises(ValueError):
            cl.assemble("0.4.0", self.root)
        self.assertEqual(self.read("CHANGELOG.md"), LOG)

    def test_repository_fragments_are_well_formed(self):
        self.assertEqual(cl.check(), [])


if __name__ == "__main__":
    unittest.main(verbosity=1)
