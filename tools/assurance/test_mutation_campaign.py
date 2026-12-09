"""Test mutation campaign accounting without compiling the production compiler."""
import contextlib
import datetime
import importlib.util
import io
import os
from pathlib import Path
import re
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

PINNED_ORDER = ["line 2: deleted 'if (a == b && a == 0) { return 1; }'", "line 2 col 21: '==' -> '!='",
                "line 6 col 11: '==' -> '!='", "line 7: deleted 'if (a == 1) { return 2; }'"]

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

class LaterInventoryTests(unittest.TestCase):
    """Modules that join the gate after the list was created have a frozen inventory of their
    own, so that an equivalent mutant of the code they had that day can be listed, and one of
    anything written since cannot."""

    def test_each_later_inventory_holds_only_its_modules(self):
        first = runner.parse_baseline(open(runner.BASELINE).read())
        for path, names, _ in runner.LATER_BASELINES:
            self.assertTrue(os.path.isfile(path), path)
            rows = runner.parse_baseline(open(path).read())
            self.assertTrue(rows)
            self.assertEqual({r[0] for r in rows}, set(names))
            self.assertFalse(rows & first)
            self.assertFalse(set(names) & set(runner.INVENTORY_FILES))
            for name in names:
                self.assertIn(name, runner.NAMES)

    def test_gate_reads_the_later_inventories(self):
        _, baseline = runner.load_list()
        for path, _, _ in runner.LATER_BASELINES:
            self.assertLessEqual(runner.parse_baseline(open(path).read()), baseline)

    def test_inventories_are_written_once(self):
        err = io.StringIO()
        with patch.object(runner.sys, "argv", ["mutate_compiler.py", "--write-baseline"]), contextlib.redirect_stderr(err):
            self.assertEqual(runner.main(), 2)
        self.assertIn("frozen", err.getvalue())


class WeeklySeedTests(unittest.TestCase):
    """The nightly gate builds the same mutants all week (decided 9 December 2026): its seed is
    the ISO year and week, and the sample depends on nothing but the seed and the sources."""

    def test_week_seed_is_iso_year_and_week(self):
        day = datetime.date
        self.assertEqual(runner.week_seed(day(2026, 12, 9)), 202650)
        self.assertEqual(runner.week_seed(day(2026, 12, 7)), runner.week_seed(day(2026, 12, 13)))    # Monday to Sunday
        self.assertEqual(runner.week_seed(day(2026, 12, 14)), 202651)
        self.assertEqual(runner.week_seed(day(2027, 1, 1)), 202653)      # ISO week 53 of 2026
        self.assertEqual(runner.week_seed(day(2024, 12, 30)), 202501)    # ISO week 1 of 2025

    def test_seed_argument(self):
        day = datetime.date(2026, 12, 9)
        self.assertEqual(runner.resolve_seed("4242", {}, day)[0], 4242)
        self.assertEqual(runner.resolve_seed("4242", {"MUTATION_SEED": "7"}, day)[0], 4242)
        seed, origin = runner.resolve_seed("week", {}, day)
        self.assertEqual(seed, 202650)
        self.assertIn("2026-W50", origin)
        self.assertIn("MUTATION_SEED=202650", origin)
        self.assertEqual(runner.resolve_seed("week", {"MUTATION_SEED": "202649"}, day), (202649, "from MUTATION_SEED"))
        self.assertEqual(runner.resolve_seed("week", {"MUTATION_SEED": ""}, day)[0], 202650)
        for arg, env in (("random", {}), ("-1", {}), ("", {}), ("week", {"MUTATION_SEED": "last week"})):
            with self.assertRaises(ValueError):
                runner.resolve_seed(arg, env, day)

    def pool(self, text):
        return [("checker", site) for site in runner.sites(text)]

    def order(self, text, seed):
        return [runner.site_key(n, text, site) for n, site in runner.order_pool(self.pool(text), {"checker": text}, seed)]

    def test_order_is_pinned(self):
        # Pinned so that a change of Python version or of the ordering itself is noticed: a
        # seed in an old report must go on naming the same mutants.
        got = [site[3] for _, site in runner.order_pool(self.pool(SRC), {"checker": SRC}, 202650)]
        self.assertEqual(sorted(got), sorted(site[3] for site in runner.sites(SRC)))
        self.assertEqual(got[:4], PINNED_ORDER)

    def test_order_depends_on_seed_only(self):
        self.assertEqual(self.order(SRC, 202650), self.order(SRC, 202650))
        self.assertNotEqual(self.order(SRC, 202650), self.order(SRC, 202651))
        shuffled = list(reversed(self.pool(SRC)))
        self.assertEqual(runner.order_pool(shuffled, {"checker": SRC}, 5), runner.order_pool(self.pool(SRC), {"checker": SRC}, 5))

    def test_order_survives_unrelated_edits(self):
        moved = "// a comment\n\nint unrelated() { return 0; }\n" + SRC
        old, new = self.order(SRC, 202650), self.order(moved, 202650)
        kept = set(old) & set(new)      # all but the sites within two lines of the edit
        self.assertGreaterEqual(len(kept), len(old) - 5)
        self.assertEqual([k for k in new if k in kept], [k for k in old if k in kept])

    def test_campaign_reports_its_seed(self):
        out = io.StringIO()
        with patch.dict(os.environ, {"JOBS": "1"}), patch.object(runner, "build_mutant", return_value="compiler"), \
             patch.object(runner, "oracles", side_effect=lambda exe, _: None if exe == os.path.join(runner.ROOT, "build/capstanc") else "detected"), \
             contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(runner.campaign({}, [candidate(1)], 1, 202650), 0)
        self.assertIn("seed 202650", out.getvalue())

    def test_bad_seed_stops_before_anything_is_built(self):
        err = io.StringIO()
        with patch.object(runner.sys, "argv", ["mutate_compiler.py", "24", "tonight"]), \
             patch.object(runner, "campaign", side_effect=AssertionError("campaign started")), \
             contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            self.assertEqual(runner.main(), 2)
        self.assertIn("SEED", err.getvalue())


class NightlyGateDriftTests(unittest.TestCase):
    """What the nightly gate mutates must go on existing. A target module that is renamed, or a
    pattern whose function is renamed or whose calls change shape, would otherwise drop out of
    the campaign without a word: by December 2026 three of the five functions named by the
    range-fact deletion pattern matched no line at all."""

    def gate(self):
        lines = [l for l in (Path(runner.ROOT) / "tests" / "run.sh").read_text().splitlines() if "tests/mutate_compiler.py" in l]
        self.assertEqual(len(lines), 1, "tests/run.sh no longer runs tests/mutate_compiler.py exactly once")
        return lines[0]

    def targets(self):
        got = re.findall(r"compiler/(\w+)\.cap", self.gate())
        self.assertGreaterEqual(len(got), 7)
        return got

    def test_gate_uses_the_weekly_seed(self):
        self.assertRegex(self.gate(), r'mutate_compiler\.py" "\$\{MUTANTS:-24\}" week compiler/')
        self.assertNotIn("RANDOM", self.gate())

    def test_gate_targets_exist_and_can_be_mutated(self):
        for name in self.targets():
            self.assertIn(name, runner.NAMES, f"tests/run.sh mutates compiler/{name}.cap, which no mutant is built from")
            path = Path(runner.ROOT) / "compiler" / (name + ".cap")
            self.assertTrue(path.is_file(), str(path))
            self.assertTrue(runner.sites(path.read_text()), f"compiler/{name}.cap has no mutation sites")

    def test_gate_mutates_the_seachest_copy_and_its_pin_check(self):
        self.assertIn("seachest_embed", self.targets())
        self.assertIn("seachest_pin", self.targets())

    def test_unknown_or_empty_target_fails(self):
        for target, message in (("compiler/renamed.cap", "not a compiler module"), ("compiler/ranges.cap:999999", "no mutation sites")):
            err = io.StringIO()
            with patch.object(runner.sys, "argv", ["mutate_compiler.py", "1", "1", "compiler/ranges.cap", target]), \
                 patch.object(runner, "campaign", side_effect=AssertionError("campaign started")), \
                 contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
                self.assertEqual(runner.main(), 2, target)
            self.assertIn(message, err.getvalue())

    def gate_code(self):
        return [l.split("//")[0] for name in self.targets()
                for l in (Path(runner.ROOT) / "compiler" / (name + ".cap")).read_text().split("\n")]

    def test_every_operator_matches_somewhere(self):
        found = {runner._op(site) for name in self.targets()
                 for site in runner.sites((Path(runner.ROOT) / "compiler" / (name + ".cap")).read_text())}
        for pattern, replacement in runner.OPERATORS:
            hits = [op for op in found if op.endswith(f"-> '{replacement}'")]
            self.assertTrue(hits, f"operator {pattern!r} -> {replacement!r} matches nothing in the gate's modules")

    def alternatives(self, pattern):
        """A deletion pattern once per alternative of its (a|b|c) group of function names."""
        m = re.search(r"\((\w+(?:\|\w+)+)\)", pattern)
        if not m:
            return [pattern]
        return [pattern[:m.start()] + "(" + alt + ")" + pattern[m.end():] for alt in m.group(1).split("|")]

    def deleted(self, pattern, code):
        # as sites() decides a deletion
        return [c for c in code if re.search(pattern, c) and c.rstrip().endswith((";", "}")) and c.count("{") == c.count("}")]

    def test_every_deletion_alternative_matches_somewhere(self):
        code = self.gate_code()
        seen = 0
        for pattern in runner.LINE_DELETIONS:
            for one in self.alternatives(pattern):
                seen += 1
                self.assertTrue(self.deleted(one, code), f"deletion pattern {one!r} matches no line of the gate's modules: "
                                f"the function was renamed or removed, or its calls changed shape; update LINE_DELETIONS")
        self.assertGreaterEqual(seen, 9)

    def test_drift_check_notices_a_dead_alternative(self):
        code = self.gate_code()
        dead = self.alternatives(r"^\s*(learn|no_such_function_anywhere)\(")
        self.assertEqual(len(dead), 2)
        self.assertTrue(self.deleted(dead[0], code))
        self.assertFalse(self.deleted(dead[1], code))

    def test_every_range_fact_recording_can_be_deleted(self):
        # rg_declare() and bound() record what the range analysis knows; every statement that
        # calls one, other than inside their own definitions' module-level helpers, is a site.
        for name, fn, least in (("ranges", "bound", 2), ("ranges", "rg_declare", 1), ("codegen", "rg_declare", 2)):
            text = (Path(runner.ROOT) / "compiler" / (name + ".cap")).read_text()
            hits = [s for s in runner.sites(text) if ": deleted '" in s[3] and fn + "(" in s[3]]
            self.assertGreaterEqual(len(hits), least, f"no deletion site for {fn}() in {name}.cap")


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
