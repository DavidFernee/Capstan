"""Test mutation campaign accounting without compiling the production compiler."""
import contextlib
import importlib.util
import io
import os
from pathlib import Path
import unittest
from unittest.mock import patch

source = Path(__file__).resolve().parents[2] / "tests" / "mutate_compiler.py"
spec = importlib.util.spec_from_file_location("mutation_runner", source)
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)

def candidate(n):
    return ("checker", (n, n + 1, "x", f"site {n}"))

class MutationCampaignTests(unittest.TestCase):
    def run_campaign(self, pool, count, build="compiler", oracle="detected", baseline=None):
        with patch.dict(os.environ, {"JOBS": "1"}), \
             patch.object(runner, "build_mutant", return_value=build), \
             patch.object(runner, "oracles", side_effect=lambda exe, _: baseline if exe == os.path.join(runner.ROOT, "build/capstanc") else oracle), \
             contextlib.redirect_stdout(io.StringIO()), \
             contextlib.redirect_stderr(io.StringIO()):
            return runner.campaign({}, pool, count, 1)

    def test_zero_requested(self):
        self.assertEqual(self.run_campaign([], 0), 2)

    def test_empty_pool(self):
        self.assertEqual(self.run_campaign([], 1), 2)

    def test_duplicate_sites(self):
        self.assertEqual(self.run_campaign([candidate(1), candidate(1)], 2), 2)

    def test_unbuildable_mutants(self):
        self.assertEqual(self.run_campaign([candidate(1)], 1, build=None), 2)

    def test_all_killed(self):
        self.assertEqual(self.run_campaign([candidate(1), candidate(2)], 2), 0)

    def test_broken_baseline(self):
        self.assertEqual(self.run_campaign([candidate(1)], 1, baseline="broken oracle"), 2)

    def test_survivor(self):
        self.assertEqual(self.run_campaign([candidate(1)], 1, oracle=None), 1)

SRC = """int f(int a, int b) {
    if (a == b && a == 0) { return 1; }
    return 0;
}
int g(int a) {
    if (a == 1) { return 2; }
    if (a == 1) { return 2; }
    return 3;
}
"""

def keyed(text, desc):
    for site in runner.sites(text):
        if site[3] == desc:
            return runner.site_key("checker", text, site)
    raise AssertionError("no site " + desc)

class KnownSurvivorKeyTests(unittest.TestCase):
    def test_drift_keeps_key(self):
        moved = "// a comment\n\nint unrelated() { return 0; }\n" + SRC
        self.assertEqual(keyed(SRC, "line 6 col 11: '==' -> '!='"), keyed(moved, "line 9 col 11: '==' -> '!='"))
        self.assertEqual(keyed(SRC, "line 7: deleted 'if (a == 1) { return 2; }'"), keyed(moved, "line 10: deleted 'if (a == 1) { return 2; }'"))

    def test_reindent_keeps_key(self):
        self.assertEqual(keyed(SRC, "line 2 col 11: '==' -> '!='"),
                         keyed(SRC.replace("    if (a == b", "        if (a == b"), "line 2 col 15: '==' -> '!='"))

    def test_edited_line_changes_key(self):
        edited = SRC.replace("a == b && a == 0", "a == b && a == 9")
        self.assertNotEqual(keyed(SRC, "line 2 col 11: '==' -> '!='"), keyed(edited, "line 2 col 11: '==' -> '!='"))

    def test_rank_separates_sites_on_one_line(self):
        self.assertNotEqual(keyed(SRC, "line 2 col 11: '==' -> '!='"), keyed(SRC, "line 2 col 21: '==' -> '!='"))

    def test_context_separates_identical_lines(self):
        a, b = keyed(SRC, "line 6 col 11: '==' -> '!='"), keyed(SRC, "line 7 col 11: '==' -> '!='")
        self.assertEqual(a[:4], b[:4])
        self.assertNotEqual(a, b)

    def test_every_site_has_a_distinct_key(self):
        keys = runner.all_keys({"checker": SRC})
        self.assertEqual(len(keys), len({s[:3] for s in runner.sites(SRC)}))


class KnownSurvivorGateTests(unittest.TestCase):
    def setUp(self):
        self.listed = keyed(SRC, "line 2 col 11: '==' -> '!='")
        self.old = keyed(SRC, "line 2 col 21: '==' -> '!='")
        self.new = ("checker", "'==' -> '!='", 0, "0" * 16, "0" * 16)
        self.known = {self.listed: "believed equivalent"}
        self.baseline = {runner.baseline_key(k) for k in runner.all_keys({"checker": SRC})}

    def decide(self, *results):
        return runner.gate(list(results), self.known, self.baseline)

    def test_listed_survivor_passes(self):
        msgs, failed = self.decide((self.listed, "d", None))
        self.assertFalse(failed)
        self.assertIn("believed equivalent", msgs[0])

    def test_killed_unlisted_passes(self):
        self.assertEqual(self.decide((self.old, "d", "killed by x")), ([], False))

    def test_pre_existing_survivor_fails_and_may_be_listed(self):
        msgs, failed = self.decide((self.old, "d", None))
        self.assertTrue(failed)
        self.assertIn("predates the list", msgs[0])
        self.assertIn("reviewed PR", msgs[0])
        self.assertIn(runner.format_key(self.old, "<why it survives>"), msgs[0])

    def test_new_code_survivor_fails_and_may_not_be_listed(self):
        msgs, failed = self.decide((self.new, "d", None))
        self.assertTrue(failed)
        self.assertIn("new or changed code", msgs[0])
        self.assertIn("may not be added", msgs[0])

    def test_listed_but_killed_fails(self):
        msgs, failed = self.decide((self.listed, "d", "killed by y"))
        self.assertTrue(failed)
        self.assertIn("only shrinks", msgs[0])

    def test_stale_entry(self):
        edited = SRC.replace("a == b && a == 0", "a == b && a == 9")
        problems = runner.list_problems(self.known, self.baseline, runner.all_keys({"checker": edited}))
        self.assertEqual(len(problems), 1)
        self.assertIn("STALE", problems[0])
        self.assertIn("delete this entry", problems[0])

    def test_entry_outside_baseline_refused(self):
        moved = "int extra() { return 1 == 2; }\n" + SRC
        current = runner.all_keys({"checker": moved})
        new_key = keyed(moved, "line 1 col 24: '==' -> '!='")
        problems = runner.list_problems({new_key: "x"}, self.baseline, current)
        self.assertIn("NOT PRE-EXISTING", problems[0])

    def test_parse_known(self):
        line = runner.format_key(self.listed, "why")
        self.assertEqual(runner.parse_known("# header\n" + line + "\n"), {self.listed: "why"})
        with self.assertRaises(ValueError):
            runner.parse_known(line + "\n" + line + "\n")
        with self.assertRaises(ValueError):
            runner.parse_known(runner.format_key(self.listed, " "))

    def test_campaign_applies_the_gate(self):
        site = next(x for x in runner.sites(SRC) if x[3] == "line 2 col 11: '==' -> '!='")
        other = next(x for x in runner.sites(SRC) if x[3] == "line 2 col 21: '==' -> '!='")
        def run(pool, oracle):
            with patch.dict(os.environ, {"JOBS": "1"}), \
                 patch.object(runner, "build_mutant", return_value="compiler"), \
                 patch.object(runner, "oracles", side_effect=lambda exe, _: None if exe == os.path.join(runner.ROOT, "build/capstanc") else oracle), \
                 contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                return runner.campaign({"checker": SRC}, pool, len(pool), 1, (self.known, self.baseline))
        self.assertEqual(run([("checker", site)], None), 0)
        self.assertEqual(run([("checker", other)], None), 1)
        self.assertEqual(run([("checker", site)], "killed"), 1)
        self.assertEqual(run([("checker", other)], "killed"), 0)


class CheckedInListTests(unittest.TestCase):
    def test_list_matches_current_sources(self):
        loaded = runner.load_list()
        self.assertIsNotNone(loaded, "tests/mutation/known-survivors.txt or baseline-sites.txt is missing")
        texts = {n: open(os.path.join(runner.ROOT, f"compiler/{n}.cap")).read() for n in runner.NAMES}
        problems = runner.list_problems(loaded[0], loaded[1], runner.all_keys(texts))
        self.assertEqual(problems, [], "\n".join(problems))

class CompilerSourceListTests(unittest.TestCase):
    """The nightly tools build and check the compiler from their own copy of its source list.
    When Seachest files joined the Makefile's list (2 December 2026) the copies were missed:
    no mutant could be built and the coverage run stopped, for a week of nightly runs."""

    def makefile_sources(self):
        root = Path(runner.ROOT)
        lines = [l for l in (root / "Makefile").read_text().splitlines() if l.startswith("SRC ")]
        self.assertEqual(len(lines), 1, "the Makefile no longer defines SRC on one line")
        return tuple(lines[0].split("=", 1)[1].split())

    def test_mutation_tool_builds_every_compiler_source(self):
        self.assertEqual(runner.SOURCES, self.makefile_sources())
        self.assertEqual(runner.compiler_sources(), [os.path.join(runner.ROOT, f) for f in runner.SOURCES])
        for path in runner.compiler_sources():
            self.assertTrue(os.path.isfile(path), path)

    def test_mutant_build_takes_mutated_modules_from_the_mutant_directory(self):
        got = runner.compiler_sources("/m")
        want = [os.path.join("/m", os.path.basename(f)) if f.startswith("compiler/") and os.path.basename(f)[:-4] in runner.NAMES
                else os.path.join(runner.ROOT, f) for f in runner.SOURCES]
        self.assertEqual(got, want)
        # every module that is read for mutation sites is one that the mutant is built from
        self.assertEqual({os.path.basename(p)[:-4] for p in got if p.startswith("/m/")}, set(runner.NAMES))

    def test_coverage_tool_runs_every_compiler_source_and_existing_checkers(self):
        path = Path(runner.ROOT) / "tests" / "coverage.py"
        cspec = importlib.util.spec_from_file_location("coverage_runner", path)
        cov = importlib.util.module_from_spec(cspec)
        cspec.loader.exec_module(cov)
        self.assertEqual(cov.SOURCES, self.makefile_sources())
        for script in cov.RUNTIME_CHECKERS:
            self.assertTrue(os.path.isfile(os.path.join(runner.ROOT, script)), f"coverage.py runs {script}, which does not exist")


if __name__ == "__main__":
    unittest.main()
