#!/usr/bin/env python3
"""Unit tests for the merge train (tools/merge_train/merge_train.py), against a fake GitHub and,
for the build step, real git repositories in a temporary directory. No network."""
import base64
import datetime
import json
import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SPEC = importlib.util.spec_from_file_location(
    "merge_train", os.path.join(ROOT, "tools", "merge_train", "merge_train.py"))
mt = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mt)



def setUpModule():
    # One clear failure instead of many confusing ones: the tool reads workflow triggers with
    # PyYAML, and without it (by design) waives nothing.
    try:
        import yaml  # noqa: F401
    except ImportError:
        raise AssertionError("PyYAML is required: install tools/merge_train/requirements.txt "
                             "(python3 -m venv .venv-mt && .venv-mt/bin/pip install --require-hashes "
                             "--only-binary :all: -r tools/merge_train/requirements.txt), and run "
                             "the tests with .venv-mt/bin/python")


LEAD = mt.LEAD_PREFIX
MAIN = "m" * 40


def sha(c):
    return (c * 40)[:40]


def comment(body, at="2026-12-01T01:00:00Z", login="DavidFernee"):
    return {"body": body, "created_at": at, "user": {"login": login}}


def pr(n, head, body="**Claude (test session):** change", base="main", login="DavidFernee",
       title="A change", labels=(), draft=False, ref=None):
    return {"number": n, "state": "open", "draft": draft, "title": title, "body": body,
            "labels": [{"name": l} for l in labels], "user": {"login": login},
            "base": {"ref": base}, "head": {"sha": head, "ref": ref or "claude/pr-%d" % n}}


FULL = tuple("test (%s, %s)" % (p, sh) for p in ("ubuntu-latest, gcc", "ubuntu-latest, clang",
                                                  "macos-latest, clang") for sh in mt.TRAIN_SHARDS)


def green(names=("test (ubuntu-latest, gcc)", "supply-chain")):
    return [{"name": n, "status": "completed", "conclusion": "success", "app": {"slug": "github-actions"}}
            for n in names]


WORKFLOW_FILES = {
    ".github/workflows/ci.yml": "name: ci\non:\n  push:\n    branches: [main]\n  pull_request:\n  workflow_dispatch:\njobs:\n",
    ".github/workflows/anchor-smoke.yml": "name: anchor-smoke\non:\n  pull_request:\n    paths:\n      - \"compiler/**\"\n  workflow_dispatch:\njobs:\n",
    ".github/workflows/nodispatch.yml": "name: nd\non:\n  pull_request:\njobs:\n",
}


def train_merge(gh, c, n=100, owed=None, date=None):
    """A merge commit c exactly as the tool makes it when it lands train #n, with the pull request
    GitHub associates with it. owed: {workflow path: waived job names}."""
    title, msg = mt.train_merge_message(n, [{"pr": 1, "sha": sha("1")}], owed)
    head = "head-" + c
    gh.commit_pulls[c] = [{"number": n, "merge_commit_sha": c, "user": {"login": "DavidFernee"},
                           "head": {"ref": "train/2026-12-01-%d" % n, "sha": head,
                                    "repo": {"full_name": mt.REPO}},
                           "base": {"ref": "main", "repo": {"full_name": mt.REPO}},
                           "body": mt.WORKER_PREFIX + " Merge train"}]
    return {"sha": c, "message": title + "\n\n" + msg, "second": head, "date": date}


HOL = "test (macos-latest, clang, hol)"
CI = {".github/workflows/ci.yml": [HOL]}
ANCHOR = {".github/workflows/anchor-smoke.yml": ["anchor (macos-latest, clang)"]}


class FakeGitHub:
    """Answers the REST paths the tool uses from dictionaries; records every write."""

    def __init__(self, prs=(), comments=None, files=None, checks=None, compares=None,
                 main=MAIN, dry_run=False):
        self.prs = {p["number"]: p for p in prs}
        self.comments_ = comments or {}
        self.files = files or {}
        self.checks_ = checks or {}
        self.compares = compares or {}
        self.main = main
        self.dry_run = dry_run
        self.writes = []
        self.merged = set()
        self.runs = {}
        self.jobs = {}          # Actions job id -> job
        self.annotations = {}   # check run id -> annotations
        self.workflow_runs = {77: {"id": 77, "path": ".github/workflows/ci.yml"},
                              55: {"id": 55, "path": ".github/workflows/ci.yml"},
                              88: {"id": 88, "path": ".github/workflows/anchor-smoke.yml"},
                              99: {"id": 99, "path": ".github/workflows/nodispatch.yml"}}
        self.run_jobs = {}      # workflow run id -> its Actions jobs
        self.fail_writes = ()   # path prefixes whose writes fail
        self.repo = mt.REPO
        self.history = None     # main's commits, newest first (default: main, a train landing)
        self.commit_pulls = {}  # commit sha -> the pull requests GitHub associates with it
        self.workflow_files = dict(WORKFLOW_FILES)

    # reads
    def get(self, path):
        if path == "branches/main":
            return {"commit": {"sha": self.main}}
        if path.startswith("pulls/") and path.count("/") == 1:
            p = dict(self.prs[int(path.split("/")[1])])
            p["merged"] = p["number"] in self.merged
            return p
        if path.startswith("compare/"):
            a, b = path[len("compare/"):].split("...")
            return self.compares.get((a, b), {"status": "diverged", "commits": []})
        if path.startswith("commits/") and path.endswith("/pulls"):
            return self.commit_pulls.get(path.split("/")[1], [])
        if path.startswith("commits/"):
            return {"parents": []}
        if path.startswith("actions/jobs/"):
            return self.jobs[int(path.split("/")[2])]
        if path.startswith("check-runs/") and path.endswith("/annotations"):
            return self.annotations[int(path.split("/")[1])]
        if path.startswith("commits?sha="):
            if self.history is None:
                e = train_merge(self, self.main, n=50)
                return [{"sha": self.main, "commit": {"message": e["message"]},
                         "parents": [{"sha": "p" * 40}, {"sha": e["second"]}]}]
            return self.history
        if path.startswith("actions/workflows/") and "/runs?" in path:
            name = path.split("/")[2]
            return {"workflow_runs": [dict(r, head_sha=h) for h, rs in self.runs.items() for r in rs
                                      if (r.get("path") or "").endswith("/" + name)]}
        if path.startswith("actions/runs/") and "/jobs" in path:
            page = int(mt.re.search(r"page=(\d+)", path.replace("per_page", "")).group(1)) \
                if "&page=" in path else 1
            return {"jobs": self.run_jobs.get(int(path.split("/")[2].split("?")[0]), [])[100 * (page - 1):100 * page]}
        if path.startswith("contents/"):
            f = path[len("contents/"):].split("?")[0]
            return {"encoding": "base64", "content": base64.b64encode(self.workflow_files[f].encode()).decode()}
        if path.startswith("actions/runs/") and path.count("/") == 2:
            return self.workflow_runs[int(path.split("/")[2])]
        if path.startswith("actions/runs?"):
            return {"workflow_runs": self.runs.get(path.split("head_sha=")[1].split("&")[0], [])}
        raise KeyError(path)

    def get_all(self, path, key=None, limit=3000):
        if path.startswith("pulls?"):
            return [p for p in self.prs.values() if p["state"] == "open" or "state=all" in path]
        if path.startswith("pulls/") and path.endswith("/files"):
            return [{"filename": f} for f in self.files.get(int(path.split("/")[1]), ["README.md"])]
        if path.startswith("git/matching-refs/"):
            return []
        if path.startswith("actions/runs?head_sha="):
            return list(self.runs.get(path.split("head_sha=")[1].split("&")[0], []))
        raise KeyError(path)

    def write(self, method, path, body=None, what=""):
        self.writes.append((method, path, body))
        if self.dry_run or (self.fail_writes and any(path.startswith(f) for f in self.fail_writes)):
            if not self.dry_run:
                raise RuntimeError("gh api %s %s failed: HTTP 422" % (method, path))
            return None
        if method == "PUT" and path.endswith("/merge"):
            n = int(path.split("/")[1])
            self.merged.add(n)
            for m in (mt.decode_state(self.prs[n]["body"]) or {}).get("members", []):
                self.merged.add(m["pr"])
            return {"sha": "landed"}
        if method == "PATCH":
            self.prs[int(path.split("/")[1])]["state"] = body["state"]
        if method == "POST" and path == "pulls":
            return {"number": 999}
        if method == "POST" and path.endswith("/comments"):
            # Comments persist, as on GitHub, so later runs see their markers.
            self.comments_.setdefault(int(path.split("/")[1]), []).append(
                comment(body["body"], at="2026-12-31T00:00:00Z"))
        if self.fail_writes and any(path.startswith(f) for f in self.fail_writes):
            raise RuntimeError("gh api %s %s failed: HTTP 422" % (method, path))
        return {}

    # conveniences, as in mt.GitHub
    def comments(self, n):
        return self.comments_.get(n, [])

    def checks(self, s):
        return self.checks_.get(s, ([], []))

    def is_ancestor(self, a, d):
        return self.compares.get((a, d), {"status": "behind"})["status"] in ("ahead", "identical")

    def comment(self, n, body):
        return self.write("POST", "issues/%d/comments" % n, {"body": body})


def approved_pr(n, head, at="2026-12-01T01:00:00Z", **kw):
    """A fake with one eligible pull request approved at its head."""
    return pr(n, head, **kw), [comment(LEAD + " Review.\n\nOK to merge at " + head, at)]


class PureDecisions(unittest.TestCase):
    def test_agent_body(self):
        self.assertTrue(mt.is_agent_body("**Claude (Shroud session):** text"))
        self.assertTrue(mt.is_agent_body("  **Codex:** text"))
        self.assertFalse(mt.is_agent_body("Fixes a bug"))
        self.assertFalse(mt.is_agent_body("**Note:** Claude did it"))
        self.assertFalse(mt.is_agent_body(None))

    def test_excluded_paths(self):
        self.assertEqual(mt.touches_excluded(["lib/hol/kernel.cap", "lib/hol/bool.cap"]),
                         ["lib/hol/kernel.cap"])
        self.assertEqual(mt.touches_excluded([".github/workflows/ci.yml"]), [".github/workflows/ci.yml"])
        for f in ("CLAUDE.md", "AGENTS.md", ".github/copilot-instructions.md", "lib/hol/replay.cap"):
            self.assertEqual(mt.touches_excluded([f]), [f])
        self.assertEqual(mt.touches_excluded(["docs/CLAUDE.md.txt", ".github/dependabot.yml"]), [])
        # The merge train's own code runs with the token: David merges changes to it.
        for f in ("tools/merge_train/merge_train.py", "tools/merge_train/requirements.txt",
                  "tools/merge_train/README.md"):
            self.assertEqual(mt.touches_excluded([f]), [f])

    def test_holds(self):
        self.assertEqual(mt.hold_reason(pr(1, "a", draft=True), []), "draft")
        self.assertIn("label", mt.hold_reason(pr(1, "a", labels=["on hold"]), []))
        self.assertIn("label", mt.hold_reason(pr(1, "a", labels=["do-not-merge"]), []))
        self.assertIsNotNone(mt.hold_reason(pr(1, "a", title="[WIP] thing"), []))
        self.assertIsNotNone(mt.hold_reason(pr(1, "a", title="Proposed: thing"), []))
        self.assertIsNotNone(mt.hold_reason(
            pr(1, "a", body="**Claude (Worker 6, docs):** **Proposed, not to merge until David approves"), []))
        self.assertIsNotNone(mt.hold_reason(pr(1, "a", body="**Codex:** x\n\nStatus: for review"), []))
        self.assertIsNotNone(mt.hold_reason(pr(1, "a", body="**Codex:** x. Please do not merge yet."), []))
        self.assertIsNone(mt.hold_reason(pr(1, "a", body="**Codex:** reviewed the proposed RFC text"), []))
        # David's own words hold it; an agent's do not; David can release it.
        self.assertIsNotNone(mt.hold_reason(pr(1, "a"), [comment("Please hold this one")]))
        self.assertIsNone(mt.hold_reason(pr(1, "a"), [comment("**Claude (x):** hold on, checking")]))
        self.assertIsNone(mt.hold_reason(pr(1, "a"), [comment("Please hold this one", "1"),
                                                      comment("Go ahead now", "2")]))
        self.assertIsNone(mt.hold_reason(pr(1, "a"), [comment("Please hold", login="someone")]))

    def test_approvals(self):
        h = sha("a")
        self.assertEqual(mt.latest_approval([comment(LEAD + " fine.\nOK to merge at " + h)])[0], h)
        self.assertEqual(mt.latest_approval([comment(LEAD + " OK to merge at `%s`." % h)])[0], h)
        # Wrong author, wrong agent name, withdrawn, negated.
        self.assertIsNone(mt.latest_approval([comment(LEAD + " OK to merge at " + h, login="mallory")]))
        self.assertIsNone(mt.latest_approval([comment("**Claude (other):** OK to merge at " + h)]))
        self.assertIsNone(mt.latest_approval([comment("OK to merge at " + h)]))
        self.assertIsNone(mt.latest_approval([comment(LEAD + " OK to merge at " + h, "1"),
                                              comment(LEAD + " I withdraw my approval.", "2")]))
        self.assertIsNone(mt.latest_approval([comment(LEAD + " not OK to merge at " + h)]))
        # Only full 40-character SHAs.
        self.assertIsNone(mt.latest_approval([comment(LEAD + " OK to merge at " + h[:12])]))
        self.assertIsNone(mt.latest_approval([comment(LEAD + " OK to merge at " + h + "0")]))
        # A withdrawal that names the sha withdraws; text that only mentions the phrase approves
        # nothing; the approval must be a line of its own (or the first line after the name).
        self.assertIsNone(mt.latest_approval([comment(LEAD + " OK to merge at " + h, "1"),
                                              comment(LEAD + " Withdrawn: my OK to merge at " + h, "2")]))
        self.assertIsNone(mt.latest_approval([comment(LEAD + " Withdrawn: my\nOK to merge at " + h)]))
        self.assertIsNone(mt.latest_approval([comment(LEAD + " Revoked.\n\nOK to merge at " + h)]))
        self.assertIsNone(mt.latest_approval([comment(LEAD + " it will be OK to merge at " + h)]))
        self.assertIsNone(mt.latest_approval([comment(LEAD + " Reviewed. It will be\nOK to merge at " + h + " once CI passes")]))
        self.assertIsNone(mt.latest_approval([comment(LEAD + " Reviewed; OK to merge at " + h)]))
        self.assertIsNone(mt.latest_approval([comment(LEAD + " Reviewed.\n> OK to merge at " + h)]))
        self.assertIsNone(mt.latest_approval([comment(LEAD + "\nIs it OK to merge at " + h + "?")]))
        self.assertEqual(mt.latest_approval([comment(LEAD + " Reviewed.\n\nOK to merge at " + h + ".")])[0], h)
        self.assertEqual(mt.latest_approval([comment(LEAD + " Reviewed.\n\n  OK to merge at " + h + "  \n")])[0], h)
        self.assertEqual(mt.latest_approval([comment(LEAD + " OK to merge at " + h.upper())])[0], h)
        # A later withdrawal that names no sha also cancels; a fresh approval after it stands.
        self.assertEqual(mt.latest_approval([comment(LEAD + " OK to merge at " + h, "1"),
                                             comment(LEAD + " Approval is void.", "2"),
                                             comment(LEAD + " OK to merge at " + h, "3")])[0], h)
        # A1: a later lead comment naming "OK to merge at <sha>" only in another form cancels an
        # earlier approval (it never falls back to the older one), and says why.
        late = dict(comment(LEAD + " Re-reviewed after the fix; OK to merge at " + sha("b"), "2"), id=77)
        found, why = mt.approval_status([comment(LEAD + " OK to merge at " + h, "1"), late])
        self.assertIsNone(found)
        self.assertEqual(why, "approval not in the anchored form (comment 77)")
        # ...and a later anchored approval stands again.
        self.assertEqual(mt.latest_approval([comment(LEAD + " OK to merge at " + h, "1"), late,
                                             comment(LEAD + " OK to merge at " + h, "3")])[0], h)
        # A2: a withdrawal word anywhere voids (fail safe), and the reason names the comment.
        wd = dict(comment(LEAD + " Note: revoke the old token after rotation.", "2"), id=78)
        found, why = mt.approval_status([comment(LEAD + " OK to merge at " + h, "1"), wd])
        self.assertEqual((found, why), (None, "withdrawn by comment 78"))
        # A3: approval lines in fenced code blocks are ignored, both ways.
        self.assertIsNone(mt.latest_approval([comment(LEAD + " The form is:\n```\nOK to merge at " + h + "\n```")]))
        self.assertIsNone(mt.latest_approval([comment(LEAD + " Form:\n~~~~\nOK to merge at " + h + "\n~~~~")]))
        self.assertEqual(mt.latest_approval([comment(LEAD + " OK to merge at " + h, "1"),
                                             comment(LEAD + " Example:\n```text\nsee OK to merge at " + h
                                                     + "\n```\nNothing else.", "2")])[0], h)
        self.assertEqual(mt.latest_approval([comment(LEAD + " Log:\n```\nx\n```\n\nOK to merge at " + h)])[0], h)
        self.assertEqual(mt.unfenced_lines("a\n````py\nb\n```\nc\n````\nd"), ["a", "d"])   # a shorter fence does not close
        # The latest approval wins.
        h2 = sha("b")
        self.assertEqual(mt.latest_approval([comment(LEAD + " OK to merge at " + h, "1"),
                                             comment(LEAD + " OK to merge at " + h2, "2")])[0], h2)

    def test_checks_state(self):
        self.assertEqual(mt.checks_state(green(), []), "green")
        self.assertEqual(mt.checks_state([], []), "missing")
        self.assertEqual(mt.checks_state(green(("CodeQL",)), []), "missing")
        pend = green() + [{"name": "x", "status": "in_progress", "conclusion": None}]
        self.assertEqual(mt.checks_state(pend, []), "pending")
        self.assertEqual(mt.checks_state(green(), [{"state": "pending", "context": "c"}]), "pending")
        red = green() + [{"name": "x", "status": "completed", "conclusion": "failure"}]
        self.assertEqual(mt.checks_state(red, []), "red")
        self.assertEqual(mt.failing_checks(red, []), ["x (failure)"])
        canc = green() + [{"name": "x", "status": "completed", "conclusion": "cancelled"}]
        self.assertEqual(mt.checks_state(canc, []), "cancelled")
        self.assertEqual(mt.checks_state(canc + red[-1:], []), "red")
        self.assertEqual(mt.checks_state(green(), [{"state": "error", "context": "c"}]), "red")
        tout = green() + [{"name": "x", "status": "completed", "conclusion": "timed_out"}]
        self.assertEqual(mt.checks_state(tout, []), "red")
        # supply-chain counts only from GitHub Actions: any app can post a check run of any name.
        for app in (None, {}, {"slug": "mallory-ci"}):
            forged = [dict(r, app=app) if r["name"] == "supply-chain" else r for r in green()]
            self.assertEqual(mt.checks_state(forged, []), "missing", app)

    def test_batch_option(self):
        self.assertEqual((mt.BATCH, mt.MAX_BATCH), (6, 8))
        import contextlib, io
        for bad in ("0", "9"):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                mt.main(["--dry-run", "--no-local", "--batch", bad])

    def test_order_bisect_branch_state(self):
        c = [{"pr": 3, "approved_at": "2"}, {"pr": 2, "approved_at": "1"}, {"pr": 1, "approved_at": "2"}]
        self.assertEqual([x["pr"] for x in mt.order_candidates(c)], [2, 1, 3])
        self.assertEqual(mt.bisect_half([1, 2, 3, 4]), [1, 2])
        self.assertEqual(mt.bisect_half([1, 2, 3]), [1])
        self.assertEqual(mt.bisect_half([1, 2]), [1])
        self.assertEqual(mt.train_branch("2026-12-01", []), "train/2026-12-01-1")
        self.assertEqual(mt.train_branch("2026-12-01", ["train/2026-12-01-1", "train/2026-12-01-3",
                                                        "train/2026-11-30-9", "main"]), "train/2026-12-01-4")
        st = {"branch": "train/x-1", "base": MAIN, "head": sha("h"), "members": [{"pr": 1, "sha": sha("a")}]}
        self.assertEqual(mt.decode_state("text\n" + mt.encode_state(st) + "\nmore"), st)
        self.assertIsNone(mt.decode_state("no marker"))

    def test_train_action(self):
        st = {"base": MAIN, "head": sha("h")}
        self.assertEqual(mt.train_action(st, sha("h"), MAIN, "green", True), "land")
        self.assertEqual(mt.train_action(st, sha("h"), sha("n"), "green", True), "rebuild")
        self.assertEqual(mt.train_action(st, sha("h"), MAIN, "green", False), "rebuild")
        self.assertEqual(mt.train_action(st, sha("x"), MAIN, "green", True), "rebuild")
        self.assertEqual(mt.train_action(None, sha("h"), MAIN, "green", True), "rebuild")
        self.assertEqual(mt.train_action(st, sha("h"), MAIN, "pending", True), "wait")
        self.assertEqual(mt.train_action(st, sha("h"), MAIN, "missing", True), "wait")
        self.assertEqual(mt.train_action(st, sha("h"), MAIN, "red", True), "failed")
        self.assertEqual(mt.train_action(st, sha("h"), sha("n"), "red", True), "failed")
        self.assertEqual(mt.train_action(st, sha("h"), MAIN, "cancelled", True), "rerun")


class Eligibility(unittest.TestCase):
    def fake(self, p, comments, **kw):
        kw.setdefault("checks", {p["head"]["sha"]: (green(), [])})
        return mt.Run(FakeGitHub([p], {p["number"]: comments}, **kw), None, log=lambda *a: None)

    def test_eligible_at_head(self):
        p, cs = approved_pr(7, sha("a"))
        cand, why = mt.evaluate(self.fake(p, cs).gh, p, MAIN)
        self.assertIsNone(why)
        self.assertEqual((cand["pr"], cand["sha"], cand["approved"]), (7, sha("a"), sha("a")))

    def test_rejections(self):
        h = sha("a")
        cases = [
            (pr(7, h, base="other"), "base is other"),
            (pr(7, h, login="Copilot"), "Copilot"),
            (pr(7, h, login="mallory"), "not the agents' account"),
            (pr(7, h, body="no agent name"), "agent's name"),
            (pr(7, h, draft=True), "held: draft"),
            (pr(7, h, ref="train/2026-12-01-1"), "a train"),
        ]
        for p, expect in cases:
            _, cs = approved_pr(7, h)
            _, why = mt.evaluate(self.fake(p, cs).gh, p, MAIN)
            self.assertIn(expect, why or "", p)

    def test_no_approval_says_why(self):
        p = pr(7, sha("a"))
        cs = [comment(LEAD + " OK to merge at " + sha("a"), "1"),
              dict(comment(LEAD + " Withdrawn pending a rebase.", "2"), id=91)]
        _, why = mt.evaluate(self.fake(p, cs).gh, p, MAIN)
        self.assertTrue(why.endswith(": withdrawn by comment 91"), why)
        cs[1] = dict(comment(LEAD + " Looks fine, OK to merge at " + sha("a"), "2"), id=92)
        _, why = mt.evaluate(self.fake(p, cs).gh, p, MAIN)
        self.assertTrue(why.endswith(": approval not in the anchored form (comment 92)"), why)

    def test_no_approval_or_stale(self):
        p = pr(7, sha("a"))
        _, why = mt.evaluate(self.fake(p, []).gh, p, MAIN)
        self.assertIn("no standing", why)

    def covers(self, gh, approved, head, clean=True):
        real = mt.merge_is_clean
        mt.merge_is_clean = lambda *a: clean
        try:
            return mt.approval_covers_head(gh, approved, head, MAIN, repo_dir="(stubbed)")
        finally:
            mt.merge_is_clean = real

    def test_main_merges_after_approval_are_allowed(self):
        a, h, m = sha("a"), sha("h"), sha("c")  # approved a; h merges main (m) into the branch
        p = pr(7, h)
        cs = [comment(LEAD + " OK to merge at " + a)]
        compares = {(a, h): {"status": "ahead", "total_commits": 1,
                             "commits": [{"sha": h, "parents": [{"sha": a}, {"sha": m}]}]},
                    (m, MAIN): {"status": "ahead"}}
        ok, why = self.covers(self.fake(p, cs, compares=compares).gh, a, h)
        self.assertTrue(ok, why)
        # Without a local clone, only the exact approved head is covered.
        _, why = mt.evaluate(self.fake(p, cs, compares=compares).gh, p, MAIN)
        self.assertIn("only the exact approved head", why)
        # A merge of main that is not the plain merge of its parents is not covered.
        ok, why = self.covers(self.fake(p, cs, compares=compares).gh, a, h, clean=False)
        self.assertFalse(ok)
        self.assertIn("not the plain merge", why)

    def test_main_side_commits_brought_in_by_a_merge_are_fine(self):
        # The shape of a real branch: main gained a PR merge (with its own non-merge commits)
        # after the approval, and main was then merged into the branch.
        a, h, base, f1, f2, m = sha("a"), sha("h"), sha("0"), sha("1"), sha("2"), sha("3")
        p = pr(7, h)
        cs = [comment(LEAD + " OK to merge at " + a)]
        compares = {(a, h): {"status": "ahead", "total_commits": 4, "commits": [
            {"sha": f1, "parents": [{"sha": base}]},
            {"sha": f2, "parents": [{"sha": f1}]},
            {"sha": m, "parents": [{"sha": base}, {"sha": f2}]},
            {"sha": h, "parents": [{"sha": a}, {"sha": m}]}]},
            (m, MAIN): {"status": "identical"}}
        ok, why = self.covers(self.fake(p, cs, compares=compares).gh, a, h)
        self.assertTrue(ok, why)
        # Two main merges in a row, the older one's commit fetched on its own.
        h2 = sha("9")
        compares[(a, h2)] = {"status": "ahead", "total_commits": 1,
                             "commits": [{"sha": h2, "parents": [{"sha": h}, {"sha": m}]}]}
        p2 = pr(7, h2)
        gh = self.fake(p2, cs, compares=compares, checks={h2: (green(), [])}).gh
        gh.get_commit = {h: [a, m]}
        real = gh.get
        gh.get = lambda path: ({"parents": [{"sha": x} for x in gh.get_commit[path[8:]]]}
                               if path.startswith("commits/") else real(path))
        ok, why = self.covers(gh, a, h2)
        self.assertTrue(ok, why)

    def test_other_commits_after_approval_are_not(self):
        a, h, x = sha("a"), sha("h"), sha("x")
        p = pr(7, h)
        cs = [comment(LEAD + " OK to merge at " + a)]
        plain = {(a, h): {"status": "ahead", "total_commits": 1,
                          "commits": [{"sha": h, "parents": [{"sha": a}]}]}}
        _, why = self.covers(self.fake(p, cs, compares=plain).gh, a, h)
        self.assertIn("not a merge of main", why)
        # A merge of something that is not on main.
        side = {(a, h): {"status": "ahead", "total_commits": 1,
                         "commits": [{"sha": h, "parents": [{"sha": a}, {"sha": x}]}]},
                (x, MAIN): {"status": "diverged"}}
        _, why = self.covers(self.fake(p, cs, compares=side).gh, a, h)
        self.assertIn("not a merge of main", why)
        # Approved commit not an ancestor (force-pushed branch).
        gone = {(a, h): {"status": "diverged", "commits": []}}
        _, why = self.covers(self.fake(p, cs, compares=gone).gh, a, h)
        self.assertIn("not an ancestor", why)

    def test_excluded_files_and_checks(self):
        p, cs = approved_pr(7, sha("a"))
        _, why = mt.evaluate(self.fake(p, cs, files={7: ["lib/hol/kernel.cap"]}).gh, p, MAIN)
        self.assertIn("only David approves", why)
        _, why = mt.evaluate(self.fake(p, cs, checks={}).gh, p, MAIN)
        self.assertIn("checks on head are missing", why)
        red = green() + [{"name": "t", "status": "completed", "conclusion": "failure"}]
        _, why = mt.evaluate(self.fake(p, cs, checks={sha("a"): (red, [])}).gh, p, MAIN)
        self.assertIn("red", why)

    def test_failure_marker_excludes_until_reapproved(self):
        p, cs = approved_pr(7, sha("a"), at="2026-12-01T01:00:00Z")
        fail = comment(mt.WORKER_PREFIX + " failed " + mt.FAILED_MARKER.format(sha=sha("a")),
                       "2026-12-01T02:00:00Z")
        _, why = mt.evaluate(self.fake(p, cs + [fail]).gh, p, MAIN)
        self.assertIn("failed at this head", why)
        again = comment(LEAD + " re-run was a flake.\n\nOK to merge at " + sha("a"), "2026-12-01T03:00:00Z")
        cand, why = mt.evaluate(self.fake(p, cs + [fail, again]).gh, p, MAIN)
        self.assertIsNone(why)


def train_pr(n, members, head=sha("h"), base=MAIN, bisect_of=None):
    st = {"branch": "train/2026-12-01-1", "base": base, "head": head,
          "members": [{"pr": m, "sha": sha(str(m)), "approved": sha(str(m))} for m in members]}
    if bisect_of:
        st["bisect_of"] = bisect_of
    body = mt.train_body(st, [dict(x, title="t") for x in st["members"]], None, [])
    return pr(n, head, body=body, ref=st["branch"])


class TrainHandling(unittest.TestCase):
    def setup(self, members, train_checks, main=MAIN, head=sha("h"), full=True):
        if full:  # the train ran every platform's ci jobs
            train_checks = (green(FULL) + train_checks[0], train_checks[1])
        prs = [train_pr(100, members, head=sha("h"))]
        comments = {}
        checks = {head: train_checks, main: (green(), [])}
        for m in members:
            p, cs = approved_pr(m, sha(str(m)))
            prs.append(p)
            comments[m] = cs
            checks[sha(str(m))] = (green(), [])
        gh = FakeGitHub(prs, comments, checks=checks, main=main)
        prs[0]["head"]["sha"] = head
        run = mt.Run(gh, None, log=lambda *a: None, wait_merged=0)
        return gh, run

    def writes(self, gh, method=None):
        return [w for w in gh.writes if method is None or w[0] == method]

    def test_pending_waits(self):
        gh, run = self.setup([1, 2], (green() + [{"name": "x", "status": "queued", "conclusion": None}], []))
        run.run()
        self.assertEqual(gh.writes, [])

    def test_green_lands_and_verifies(self):
        gh, run = self.setup([1, 2], (green(), []))
        run.run()
        merge = [w for w in gh.writes if w[0] == "PUT"]
        self.assertEqual(merge[0][1], "pulls/100/merge")
        self.assertEqual(merge[0][2]["sha"], sha("h"))
        self.assertEqual(merge[0][2]["merge_method"], "merge")
        self.assertTrue(any(w[1] == "issues/1033/comments" and "Landed train #100" in w[2]["body"]
                            for w in gh.writes))
        self.assertIn(("DELETE", "git/refs/heads/train/2026-12-01-1", None), gh.writes)
        self.assertFalse(any("not show it as merged" in (w[2] or {}).get("body", "") for w in gh.writes))

    def test_unmarked_member_is_reported(self):
        gh, run = self.setup([1, 2], (green(), []))
        real = gh.write

        def write(method, path, body=None, what=""):
            r = real(method, path, body, what)
            if method == "PUT":
                gh.merged.discard(2)
            return r
        gh.write = write
        run.run()
        self.assertTrue(any(w[1] == "issues/2/comments" and "not show it as merged" in w[2]["body"]
                            for w in gh.writes))

    def test_main_moved_rebuilds(self):
        gh, run = self.setup([1, 2], (green(), []), main=sha("n"))
        run.run()
        self.assertFalse(any(w[0] == "PUT" for w in gh.writes))
        self.assertIn(("PATCH", "pulls/100", {"state": "closed"}), gh.writes)
        self.assertTrue(any("`main` has moved" in (w[2] or {}).get("body", "") for w in gh.writes))

    def test_member_changed_rebuilds(self):
        gh, run = self.setup([1, 2], (green(), []))
        gh.prs[2]["head"]["sha"] = sha("z")
        run.run()
        self.assertFalse(any(w[0] == "PUT" for w in gh.writes))
        self.assertIn(("PATCH", "pulls/100", {"state": "closed"}), gh.writes)

    def test_foreign_push_to_train_rebuilds(self):
        gh, run = self.setup([1, 2], (green(), []), head=sha("q"))
        run.run()
        self.assertFalse(any(w[0] == "PUT" for w in gh.writes))
        self.assertTrue(any("not the commit this tool pushed" in (w[2] or {}).get("body", "")
                            for w in gh.writes))

    def test_failed_train_bisects(self):
        red = green() + [{"name": "test (macos-latest, clang)", "status": "completed", "conclusion": "failure"}]
        gh, run = self.setup([1, 2, 3, 4], (red, []))
        seen = {}
        run.build = lambda main_sha, forced=None: seen.update(forced=forced)
        run.run()
        self.assertEqual(seen["forced"], {"bisect_of": 100, "prs": [1, 2]})
        self.assertIn(("PATCH", "pulls/100", {"state": "closed"}), gh.writes)
        self.assertFalse(any(w[1].startswith("issues/1/") for w in gh.writes))

    def test_failed_single_isolates(self):
        red = green() + [{"name": "test (ubuntu-latest, gcc)", "status": "completed", "conclusion": "failure"}]
        gh, run = self.setup([3], (red[1:], []))
        run.run()
        c = [w for w in gh.writes if w[1] == "issues/3/comments"]
        self.assertEqual(len(c), 1)
        self.assertIn(mt.FAILED_MARKER.format(sha=sha("3")), c[0][2]["body"])
        self.assertIn("test (ubuntu-latest, gcc) (failure)", c[0][2]["body"])
        self.assertTrue(any(w[1] == "issues/1033/comments" for w in gh.writes))
        # Next run: #3 is no longer a candidate at this head.
        gh.comments_[3].append(dict(c[0][2], created_at="2026-12-01T09:00:00Z", user={"login": "DavidFernee"}))
        self.assertEqual(run.candidates(MAIN), [])

    def test_failed_single_on_unproven_base_blames_nobody(self):
        red = green() + [{"name": "t", "status": "completed", "conclusion": "failure"}]
        gh, run = self.setup([3], (red, []))
        gh.checks_[MAIN] = (green() + [{"name": "t", "status": "in_progress", "conclusion": None}], [])
        run.run()
        self.assertFalse(any(w[1] == "issues/3/comments" for w in gh.writes))
        self.assertIn(("PATCH", "pulls/100", {"state": "closed"}), gh.writes)

    def test_red_main_builds_nothing(self):
        red = green() + [{"name": "t", "status": "completed", "conclusion": "failure"}]
        p, cs = approved_pr(1, sha("1"))
        gh = FakeGitHub([p], {1: cs}, checks={sha("1"): (green(), []), MAIN: (red, [])})
        logs = []
        mt.Run(gh, None, log=logs.append).run()
        self.assertTrue(any("is red" in l for l in logs))
        self.assertEqual(gh.writes, [])

    def test_train_without_every_platform_is_not_landed(self):
        gh, run = self.setup([1, 2], (green(), []), full=False)
        run.run()
        self.assertFalse(any(w[0] == "PUT" for w in gh.writes))
        self.assertIn(("PATCH", "pulls/100", {"state": "closed"}), gh.writes)
        self.assertTrue(any(w[1] == "issues/1033/comments" and "macos-latest, clang" in w[2]["body"]
                            for w in gh.writes))
        self.assertFalse(any(w[1] in ("issues/1/comments", "issues/2/comments") for w in gh.writes))

    def test_train_platforms_pending_waits(self):
        pend = [{"name": "test (macos-latest, clang, hol)", "status": "queued", "conclusion": None}]
        gh, run = self.setup([1], (green() + pend, []), full=False)
        run.run()
        self.assertEqual(gh.writes, [])

    def test_train_platforms_either_naming(self):
        old = green(("test (ubuntu-latest, gcc)", "test (ubuntu-latest, clang)", "test (macos-latest, clang)"))
        self.assertEqual(mt.missing_train_platforms(old), [])
        self.assertEqual(mt.missing_train_platforms(green(FULL)), [])
        self.assertEqual(mt.missing_train_platforms(green(FULL[:-1])), ["macos-latest, clang"])
        self.assertEqual(len(mt.missing_train_platforms(green(FULL[:len(mt.TRAIN_SHARDS)]))), 2)
        skipped = [{"name": "test (macos-latest, clang)", "status": "completed", "conclusion": "skipped"}]
        self.assertEqual(mt.missing_train_platforms(green(FULL[:-3]) + skipped), ["macos-latest, clang"])

    def test_cancelled_reruns(self):
        canc = green() + [{"name": "test (macos-latest, clang)", "status": "completed", "conclusion": "cancelled"}]
        gh, run = self.setup([1], (canc, []))
        gh.runs[sha("h")] = [{"id": 42, "conclusion": "cancelled", "run_attempt": 1}]
        run.run()
        self.assertEqual([w[1] for w in gh.writes], ["actions/runs/42/rerun-failed-jobs"])

    def test_dry_run_writes_nothing_real(self):
        gh, run = self.setup([1, 2], (green(), []))
        gh.dry_run = True
        run.run()
        self.assertEqual(gh.merged, set())  # recorded as intended writes only


# ----------------------------------------------------------------------------------------------
# macOS capacity rule (David, 10 December 2026)

NOT_ACQUIRED = {"annotation_level": "failure", "message": mt.CAPACITY_ANNOTATION, "title": ""}
QUEUE_NOTICE = {"annotation_level": "notice", "title": "", "message":
                "Due to capacity constraints, jobs targeting macOS arm64 runners may experience "
                "longer queue times."}
LINUX = ("ubuntu-latest, gcc", "ubuntu-latest, clang")
_ids = iter(range(1000, 100000))


def run_(name, conclusion="success", status="completed", rid=None, run_id=77):
    rid = rid or next(_ids)
    return {"id": rid, "name": name, "status": status, "conclusion": conclusion,
            "app": {"slug": "github-actions"}, "check_suite": {"id": suite_of(run_id)},
            "details_url": "https://github.com/x/y/actions/runs/%d/job/%d" % (run_id, rid)}


def suite_of(run_id):
    """The check suite GitHub gives a workflow run (fixtures: derived from its id)."""
    return 500000 + run_id


def job_(rid, steps=(), runner="", labels=("macos-latest",), conclusion="cancelled", attempt=1,
         run_id=77):
    return {"id": rid, "run_id": run_id, "run_attempt": attempt, "status": "completed",
            "conclusion": conclusion, "runner_name": runner, "labels": list(labels),
            "steps": [{"name": s, "status": "completed", "conclusion": "success"} for s in steps]}


class CapacityChecks:
    """A commit's check runs, as `ci` (run run_id) and optionally anchor-smoke (run 88, or 99 for a
    workflow with neither a push trigger nor workflow_dispatch) report them, with the Actions jobs
    and annotations the API would give. mac: shard -> 'success', 'capacity' (never started),
    'superseded' (cancelled after it started), 'failure' (ran and failed), 'pending'."""

    def __init__(self, mac, linux_fail=(), run_id=77, attempt=1, anchor=None, anchor_run=88,
                 event="push"):
        self.runs, self.jobs, self.notes = [], {}, {}
        self.event = event
        self.paths = {run_id: ".github/workflows/ci.yml",
                      anchor_run: ".github/workflows/%s" % ("nodispatch.yml" if anchor_run == 99
                                                             else "anchor-smoke.yml")}
        self.actions = {}   # workflow run id -> Actions jobs
        self.attempt = attempt
        if anchor is not None:
            for p in LINUX:
                self.runs.append(run_("anchor (%s)" % p, run_id=anchor_run))
            self.mac_job("anchor (macos-latest, clang)", anchor, anchor_run)
        for p in LINUX:
            for sh in mt.TRAIN_SHARDS:
                bad = (p, sh) in linux_fail
                self.runs.append(run_(("test (%s, %s)" % (p, sh)), "failure" if bad else "success",
                                      run_id=run_id))
        any_bad = bool(linux_fail)
        for sh in mt.TRAIN_SHARDS:
            kind = mac.get(sh, "success")
            self.mac_job("test (macos-latest, clang, %s)" % sh, kind, run_id)
            any_bad = any_bad or kind not in ("success", "pending")
        # The gate matrix is not fail-fast: false, so the first failed gate cancels the others,
        # as on train #1045 (macOS gate failure, Linux gates cancelled).
        for p in LINUX:
            self.runs.append(run_("test (%s)" % p, "cancelled" if any_bad else "success", run_id=run_id))
        self.runs.append(run_("test (macos-latest, clang)", "failure" if any_bad else "success",
                              run_id=run_id))
        self.runs.append(run_("supply-chain", run_id=run_id))

    def mac_job(self, name, kind, run_id):
        concl = {"success": "success", "failure": "failure", "pending": None}.get(kind, "cancelled")
        r = run_(name, concl, status="in_progress" if kind == "pending" else "completed", run_id=run_id)
        self.runs.append(r)
        steps, runner = {"capacity": ((), ""), "superseded": (("Set up job",), "GitHub Actions 7"),
                         "failure": (("Set up job", "Test suite"), "GitHub Actions 8")}.get(
                             kind, (("Set up job", "Test suite"), "GitHub Actions 9"))
        j = dict(job_(r["id"], steps=steps, runner=runner, conclusion=concl, attempt=self.attempt,
                      run_id=run_id), name=name)
        if kind == "pending":
            j["status"] = "in_progress"
        self.jobs[r["id"]] = j
        self.actions.setdefault(run_id, []).append(j)
        self.notes[r["id"]] = ([NOT_ACQUIRED, QUEUE_NOTICE] if kind == "capacity" else
                               [QUEUE_NOTICE] if kind == "superseded" else [])

    def install(self, gh, sha):
        gh.checks_[sha] = (self.runs, [])
        gh.jobs.update(self.jobs)
        gh.annotations.update(self.notes)
        gh.run_jobs.update(self.actions)
        for rid in self.actions:
            gh.workflow_runs[rid] = {"id": rid, "path": self.paths[rid]}
        gh.runs[sha] = [{"id": rid, "path": self.paths[rid], "status": "completed", "event": self.event,
                         "head_sha": sha, "check_suite_id": suite_of(rid),
                         "run_attempt": self.attempt,
                         "conclusion": "success" if all(j["conclusion"] == "success" for j in jobs) else "failure"}
                        for rid, jobs in self.actions.items()]
        return self


class MacosCapacity(unittest.TestCase):
    def test_strict_detection(self):
        r = run_("test (macos-latest, clang, hol)", "cancelled")
        ok = job_(r["id"])
        self.assertTrue(mt.is_capacity_cancelled(r, ok, [NOT_ACQUIRED, QUEUE_NOTICE]))
        # The queue-time notice alone is not proof: a job cancelled by hand while queued has it too.
        self.assertFalse(mt.is_capacity_cancelled(r, ok, [QUEUE_NOTICE]))
        self.assertFalse(mt.is_capacity_cancelled(r, ok, []))
        self.assertFalse(mt.is_capacity_cancelled(r, job_(r["id"], steps=("Set up job",)), [NOT_ACQUIRED]))
        self.assertFalse(mt.is_capacity_cancelled(r, job_(r["id"], runner="GitHub Actions 3"), [NOT_ACQUIRED]))
        self.assertFalse(mt.is_capacity_cancelled(r, dict(ok, steps=None), [NOT_ACQUIRED]))
        self.assertFalse(mt.is_capacity_cancelled(r, job_(r["id"], labels=("ubuntu-latest",)), [NOT_ACQUIRED]))
        self.assertFalse(mt.is_capacity_cancelled(r, job_(r["id"], conclusion="failure"), [NOT_ACQUIRED]))
        self.assertFalse(mt.is_capacity_cancelled(r, None, [NOT_ACQUIRED]))
        failed = run_("test (macos-latest, clang, hol)", "failure")
        self.assertFalse(mt.is_capacity_cancelled(failed, job_(failed["id"]), [NOT_ACQUIRED]))
        linux = run_("test (ubuntu-latest, gcc, hol)", "cancelled")
        self.assertFalse(mt.is_capacity_cancelled(linux, job_(linux["id"]), [NOT_ACQUIRED]))
        anchor = run_("anchor (macos-latest, clang)", "cancelled")
        self.assertTrue(mt.is_capacity_cancelled(anchor, job_(anchor["id"]), [NOT_ACQUIRED]))
        self.assertFalse(mt.is_capacity_cancelled(anchor, job_(anchor["id"], steps=("Set up job",)),
                                                  [NOT_ACQUIRED]))
        lanchor = run_("anchor (ubuntu-latest, clang)", "cancelled")
        self.assertFalse(mt.is_capacity_cancelled(lanchor, job_(lanchor["id"]), [NOT_ACQUIRED]))
        gate = run_("test (macos-latest, clang)", "cancelled")
        self.assertFalse(mt.is_capacity_cancelled(gate, job_(gate["id"]), [NOT_ACQUIRED]))
        self.assertEqual(mt.job_id({"id": 5, "details_url": "https://x/actions/runs/1/job/9"}), 9)
        self.assertEqual(mt.job_id({"id": 5}), 5)

    def state(self, c):
        gh = FakeGitHub()
        c.install(gh, "s")
        cap, errors = mt.capacity_cancelled(gh, c.runs)
        self.assertEqual(errors, [])
        eff, waived = mt.effective_runs(c.runs, set(cap))
        return mt.checks_state(eff, []), waived, eff

    def test_effective_state(self):
        st, waived, _ = self.state(CapacityChecks({"hol": "capacity", "rest": "capacity"}))
        self.assertEqual((st, waived), ("green", ["test (macos-latest, clang, hol)",
                                                  "test (macos-latest, clang, rest)"]))
        self.assertEqual(self.state(CapacityChecks({}))[:2], ("green", []))
        # A macOS shard that ran and failed: red, and every gate stays failed or cancelled.
        st, waived, eff = self.state(CapacityChecks({"native": "failure"}))
        self.assertEqual((st, waived), ("red", []))
        self.assertIn("test (macos-latest, clang) (failure)", mt.failing_checks(eff, []))
        self.assertIn("test (macos-latest, clang, native) (failure)", mt.failing_checks(eff, []))
        # Cancelled after it started (superseded or by hand): never waived, re-run instead.
        st, waived, _ = self.state(CapacityChecks({"hol": "superseded"}))
        self.assertEqual((st, waived), ("cancelled", []))
        # Mixed: capacity plus a real Linux failure is red; capacity plus a superseded job is
        # cancelled; capacity plus a real macOS failure is red.
        self.assertEqual(self.state(CapacityChecks({"hol": "capacity"}, linux_fail=[LINUX[0:1] + ("rest",)]))[0], "red")
        self.assertEqual(self.state(CapacityChecks({"hol": "capacity", "rest": "superseded"}))[:2],
                         ("cancelled", ["test (macos-latest, clang, hol)"]))
        self.assertEqual(self.state(CapacityChecks({"hol": "capacity", "rest": "failure"}))[0], "red")
        # A shard still running keeps the train pending, whatever else happened.
        c = CapacityChecks({"hol": "capacity"})
        c.runs[0] = dict(c.runs[0], status="in_progress", conclusion=None)
        self.assertEqual(self.state(c)[0], "pending")

    def setup(self, members, mac, main=MAIN, **kw):
        gh, run = TrainHandling.setup(self, members, ([], []), main=main, full=False)
        CapacityChecks(mac, **kw).install(gh, sha("h"))
        return gh, run

    def coord(self, gh):
        return [w[2]["body"] for w in gh.writes if w[1] == "issues/%d/comments" % mt.COORDINATION_ISSUE]

    def member_comments(self, gh, members):
        return [w for w in gh.writes if w[1] in ["issues/%d/comments" % m for m in members]]

    def history(self, gh, *commits):
        """main's first-parent history, newest first: train_merge entries or (sha, message[,
        second parent]) tuples, each the first parent of the one before."""
        es = [c if isinstance(c, dict) else {"sha": c[0], "message": c[1],
                                             "second": c[2] if len(c) > 2 else None} for c in commits]
        gh.history = [{"sha": e["sha"],
                       "commit": dict({"message": e["message"]},
                                      **({"committer": {"date": e["date"]}} if e.get("date") else {})),
                       "parents": ([{"sha": es[i + 1]["sha"]}] if i + 1 < len(es) else [{"sha": "0" * 40}])
                       + ([{"sha": e["second"]}] if e.get("second") else [])}
                      for i, e in enumerate(es)]
        gh.main = es[0]["sha"]

    def tm(self, gh, c, owed=None, n=100, date=None):
        return train_merge(gh, c, n=n, owed=owed, date=date)

    def debts(self, gh):
        return mt.Run(gh, None, log=lambda *a: None).debts(gh.main)

    def test_parse_owed(self):
        owed = {".github/workflows/ci.yml": [HOL, "test (macos-latest, clang, rest)"],
                ".github/workflows/anchor-smoke.yml": ["anchor (macos-latest, clang)"]}
        text = mt.format_owed(owed)
        self.assertEqual(text, "anchor-smoke.yml[anchor (macos-latest, clang)], "
                               "ci.yml[test (macos-latest, clang, hol); test (macos-latest, clang, rest)]")
        self.assertEqual(mt.parse_owed("x\n\nMacos-Owed: " + text), (owed, None))
        self.assertEqual(mt.parse_owed("no trailer"), ({}, None))
        for bad in ("Macos-Owed:", "Macos-Owed: ../etc/passwd[x]", "Macos-Owed: ci.yml",
                    "Macos-Owed: ci.yml[a] anchor.yml[b]", "Macos-Owed: ci.yml[a],",
                    "Macos-Owed: ci.yml[]", "Macos-Owed: ci.yml[a;b]", "Macos-Owed: ci[a]"):
            self.assertEqual(mt.parse_owed(bad)[0], {})
            self.assertIsNotNone(mt.parse_owed(bad)[1], bad)
        title, msg = mt.train_merge_message(7, [{"pr": 1, "sha": "a"}], CI)
        commit = {"commit": {"message": title + "\n\n" + msg}, "parents": [{"sha": "p"}, {"sha": "h"}]}
        self.assertEqual(mt.looks_like_train_merge(commit), 7)
        self.assertIsNone(mt.looks_like_train_merge(dict(commit, parents=[{"sha": "p"}])))  # squash
        self.assertIsNone(mt.looks_like_train_merge(
            dict(commit, commit={"message": "Macos-Owed: ci.yml[x] (#5)\n\n" + msg})))

    def test_capacity_only_lands_with_the_debt_in_the_merge_commit_and_stops(self):
        gh, run = self.setup([1, 2], {"hol": "capacity", "native": "capacity", "rest": "capacity"})
        built = []
        run.build = lambda main_sha, forced=None: built.append(main_sha)
        run.run()
        put = [w for w in gh.writes if w[0] == "PUT"]
        self.assertEqual([w[1] for w in put], ["pulls/100/merge"])
        # The debt is written by the call that merges, as a trailer of the merge commit naming
        # each waived job.
        self.assertTrue(put[0][2]["commit_message"].endswith(
            "\n\nMacos-Owed: ci.yml[test (macos-latest, clang, hol); test (macos-latest, clang, native); "
            "test (macos-latest, clang, rest)]"))
        self.assertEqual(put[0][2]["commit_title"], "Merge train #100: #1, #2")
        self.assertEqual(built, [])  # no next train in the same run
        notes = self.coord(gh)
        self.assertEqual(len(notes), 1)
        self.assertIn("Landed train #100", notes[0])
        self.assertIn("macOS capacity rule", notes[0])
        for sh in ("hol", "native", "rest"):
            self.assertIn("`test (macos-latest, clang, %s)`" % sh, notes[0])
        self.assertNotIn("<!--", notes[0])  # comments only report
        self.assertEqual(self.member_comments(gh, [1, 2]), [])
        self.assertFalse(any("rerun" in w[1] or "dispatches" in w[1] for w in gh.writes))

    def test_outage_spanning_two_trains_holds_the_second(self):
        # Train #100 landed at L past macOS; main's push run is pending on macOS; train #101 is
        # green except for macOS jobs GitHub never started: it must wait, and nothing is built.
        L = sha("L")
        gh, run = self.setup([1, 2], {"hol": "capacity"}, main=L)
        gh.prs[101] = gh.prs.pop(100)
        gh.prs[101]["number"] = 101
        gh.prs[101]["body"] = gh.prs[101]["body"].replace(MAIN, L)
        self.history(gh, self.tm(gh, L, CI), self.tm(gh, MAIN, n=50))
        gh.checks_[L] = ([], [])
        CapacityChecks({"hol": "pending"}).install(gh, L)
        built = []
        run.build = lambda main_sha, forced=None: built.append(main_sha)
        run.run()
        self.assertFalse(any(w[0] == "PUT" for w in gh.writes))
        self.assertEqual(built, [])
        # Capacity on main again, re-runs spent: ci is dispatched, still held.
        CapacityChecks({"hol": "capacity"}, attempt=mt.MAX_RERUNS + 1).install(gh, L)
        run.run()
        self.assertIn(("POST", "actions/workflows/ci.yml/dispatches", {"ref": "main"}), gh.writes)
        self.assertFalse(any(w[0] == "PUT" for w in gh.writes))
        # Two dispatched runs, both never started: dispatches spent, reported once, held.
        gh.runs[L] = gh.runs[L] + [dict(gh.runs[L][0], id=78, event="workflow_dispatch"),
                                   dict(gh.runs[L][0], id=79, event="workflow_dispatch")]
        gh.run_jobs[78] = gh.run_jobs[79] = gh.run_jobs[77]
        gh.writes.clear()
        run.run()
        run.run()
        self.assertFalse(any(w[1].endswith("/dispatches") for w in gh.writes))
        self.assertEqual(len([b for b in self.coord(gh) if "still untested" in b]), 1)
        self.assertFalse(any(w[0] == "PUT" for w in gh.writes))
        self.assertEqual(built, [])

    def test_capacity_returns_and_trains_resume(self):
        L = sha("L")
        p, cs = approved_pr(1, sha("1"))
        gh = FakeGitHub([p], {1: cs}, checks={sha("1"): (green(), [])})
        self.history(gh, self.tm(gh, L, CI), self.tm(gh, MAIN, n=50))
        CapacityChecks({}).install(gh, L)  # macOS passed on main
        logs = []
        mt.Run(gh, None, log=logs.append).run()
        self.assertEqual(self.debts(gh), [])
        self.assertTrue(any("train plan" in l for l in logs))

    def test_skipped_macos_does_not_pay_a_debt(self):
        L = sha("L")
        gh = FakeGitHub(checks={})
        self.history(gh, self.tm(gh, L, CI), self.tm(gh, MAIN, n=50))
        c = CapacityChecks({}).install(gh, L)
        for j in gh.run_jobs[77]:
            j["conclusion"] = "skipped"
        self.assertEqual(len(self.debts(gh)), 1)

    def test_a_later_commit_pays_and_the_walk_stops(self):
        L, T, O = sha("L"), sha("T"), sha("O")
        gh = FakeGitHub(checks={})
        # O is an older debt with no runs at all: the walk stops at L, which is paid, so O is
        # (by construction) never looked at.
        self.history(gh, (T, "later"), self.tm(gh, L, CI), self.tm(gh, O, ANCHOR, n=90))
        CapacityChecks({"hol": "capacity"}, attempt=mt.MAX_RERUNS + 1).install(gh, L)
        CapacityChecks({}, run_id=80).install(gh, T)
        self.assertEqual(self.debts(gh), [])
        gh.runs.pop(T)
        # L unpaid. O is older than the latest train landing (L), which could land only with O
        # paid, so only L's debt can be open.
        self.assertEqual(len(self.debts(gh)), 1)

    def test_debt_survives_comments(self):
        # Nothing on the coordination issue: the debt is read from the merge commit alone.
        L = sha("L")
        p, cs = approved_pr(1, sha("1"))
        gh = FakeGitHub([p], {1: cs}, checks={sha("1"): (green(), [])})
        self.history(gh, self.tm(gh, L, ANCHOR), self.tm(gh, MAIN, n=50))
        CapacityChecks({}).install(gh, L)
        logs = []
        mt.Run(gh, None, log=logs.append).run()
        self.assertIn(("POST", "actions/workflows/anchor-smoke.yml/dispatches", {"ref": "main"}), gh.writes)
        self.assertFalse(any("train plan" in l for l in logs))

    def test_malformed_trailer_or_unreadable_history_holds(self):
        p, cs = approved_pr(1, sha("1"))
        gh = FakeGitHub([p], {1: cs}, checks={sha("1"): (green(), [])})
        bad = self.tm(gh, sha("L"))
        bad["message"] += "\n\nMacos-Owed: ci"
        self.history(gh, bad, self.tm(gh, MAIN, n=50))
        logs = []
        mt.Run(gh, None, log=logs.append).run()
        self.assertFalse(any("train plan" in l for l in logs))
        self.assertEqual(len([b for b in self.coord(gh) if "Could not read the macOS debts" in b]), 1)
        gh = FakeGitHub([p], {1: cs}, checks={sha("1"): (green(), [])})
        gh.history = []   # history unreadable
        logs = []
        mt.Run(gh, None, log=logs.append).run()
        self.assertFalse(any("train plan" in l for l in logs))

    def test_red_macos_after_untested_landing_holds_and_reports(self):
        L = sha("L")
        p, cs = approved_pr(1, sha("1"))
        gh = FakeGitHub([p], {1: cs}, checks={sha("1"): (green(), [])})
        self.history(gh, self.tm(gh, L, CI), self.tm(gh, MAIN, n=50))
        CapacityChecks({"native": "failure"}).install(gh, L)
        logs = []
        run = mt.Run(gh, None, log=logs.append)
        run.run()
        red = [b for b in self.coord(gh) if "macOS is red on `main`" in b]
        self.assertEqual(len(red), 2)  # once for the debt, once for main's tip
        self.assertIn("test (macos-latest, clang, native) (failure)", red[0])
        self.assertFalse(any("train plan" in l for l in logs))
        gh.writes.clear()
        run.run()
        self.assertEqual(gh.writes, [])  # reported once; still held

    def test_anchor_capacity_lands_then_dispatches_anchor_on_main(self):
        # Train #1047: everything passed but anchor-smoke's macOS job, which GitHub never started.
        gh, run = self.setup([1, 2], {}, anchor="capacity")
        run.run()
        put = [w for w in gh.writes if w[0] == "PUT"]
        self.assertEqual(mt.parse_owed(put[0][2]["commit_message"]), (ANCHOR, None))
        self.assertIn("`anchor (macos-latest, clang)`", self.coord(gh)[0])
        self.assertEqual(self.member_comments(gh, [1, 2]), [])
        # Next run: main is the merge commit; anchor-smoke has no run there: dispatch it.
        landed = self.tm(gh, "landed", ANCHOR)
        self.assertEqual(mt.looks_like_train_merge(
            {"commit": {"message": put[0][2]["commit_title"] + "\n\n" + put[0][2]["commit_message"]},
             "parents": [{"sha": MAIN}, {"sha": sha("h")}]}), 100)
        self.history(gh, landed, self.tm(gh, MAIN, n=50))
        CapacityChecks({}).install(gh, "landed")
        run.run()
        self.assertIn(("POST", "actions/workflows/anchor-smoke.yml/dispatches", {"ref": "main"}), gh.writes)
        # The dispatched run passes on macOS: paid.
        CapacityChecks({}, anchor="success", event="workflow_dispatch").install(gh, "landed")
        self.assertEqual(self.debts(gh), [])

    def held(self, gh):
        logs = []
        mt.Run(gh, None, log=logs.append).run()
        return not any("train plan" in l for l in logs)

    def eligible(self, **kw):
        p, cs = approved_pr(1, sha("1"))
        return FakeGitHub([p], {1: cs}, checks={sha("1"): (green(), [])}, **kw)

    def test_window_exhaustion_holds(self):
        # No train landing within the pages read: hold and report, never forget a debt.
        gh = self.eligible()
        chain = [("%040x" % i, "direct merge %d" % i) for i in range(1, 2200)]
        self.history(gh, *chain)
        self.assertTrue(self.held(gh))
        self.assertEqual(len([b for b in self.coord(gh) if "no merge-train landing found" in b]), 1)

    def test_debt_survives_direct_merges(self):
        L = sha("L")
        gh = self.eligible()
        chain = [("%040x" % i, "direct merge %d" % i) for i in range(1, 120)]
        self.history(gh, *(chain + [self.tm(gh, L, ANCHOR), self.tm(gh, MAIN, n=50)]))
        self.assertTrue(self.held(gh))
        self.assertIn(("POST", "actions/workflows/anchor-smoke.yml/dispatches", {"ref": "main"}), gh.writes)

    def test_forged_train_title_does_not_hide_a_real_debt(self):
        # Above the real landing L (owing anchor-smoke): a merge whose message copies a train's,
        # trailer included, but whose pull request is not a train; ci.yml passes on it.
        L, F = sha("L"), sha("F")
        gh = self.eligible()
        forged = train_merge(gh, F, n=200, owed=CI)
        gh.commit_pulls[F][0]["head"]["ref"] = "claude/innocent"
        self.history(gh, forged, self.tm(gh, L, ANCHOR), self.tm(gh, MAIN, n=50))
        CapacityChecks({}).install(gh, F)
        # It cannot be verified, so it holds (reported once) rather than being skipped.
        self.assertTrue(self.held(gh))
        self.assertEqual(len([b for b in self.coord(gh) if "not verified as a merge the merge train made" in b]), 1)
        # The other ways a pull request can be passed off as a train: none is trusted.
        for change in (lambda p: p.update(number=201), lambda p: p.update(merge_commit_sha=L),
                       lambda p: p["head"].update(sha="other"), lambda p: p.update(body="**Codex:** x"),
                       lambda p: p["user"].update(login="someone"),
                       lambda p: p["head"].update(repo={"full_name": "fork/Capstan"})):
            forged = train_merge(gh, F, n=200, owed=CI)
            change(gh.commit_pulls[F][0])
            self.assertFalse(mt.Run(gh, None, log=lambda *a: None).trusted_train(
                {"sha": F, "commit": {"message": forged["message"]},
                 "parents": [{"sha": L}, {"sha": forged["second"]}]}))

    def test_squash_message_trailer_holds(self):
        # A squash merge (one parent) whose message carries a trailer is never a debt, and never
        # skipped either: it holds and is reported once, to be checked by hand.
        S = sha("S")
        gh = self.eligible()
        self.history(gh, (S, "Fix things (#5)\n\nMacos-Owed: ci.yml[%s]" % HOL), self.tm(gh, MAIN, n=50))
        self.assertTrue(self.held(gh))
        self.assertTrue(self.held(gh))
        self.assertEqual(len([b for b in self.coord(gh) if "carries a Macos-Owed: line" in b]), 1)

    def test_trailer_on_a_non_train_merge_holds(self):
        M = sha("M")
        gh = self.eligible()
        self.history(gh, (M, "Merge pull request #5 from x/y\n\nMacos-Owed: ci.yml[%s]" % HOL, "h" * 40),
                     self.tm(gh, MAIN, n=50))
        self.assertTrue(self.held(gh))

    def test_unverified_latest_landing_holds(self):
        # Right after a landing GitHub may not yet associate the merge with its pull request: the
        # landing L (owing anchor-smoke) must not be skipped for the older train O.
        L, O = sha("L"), sha("O")
        gh = self.eligible()
        self.history(gh, self.tm(gh, L, ANCHOR, n=101), self.tm(gh, O, n=100))
        gh.commit_pulls[L] = []
        self.assertTrue(self.held(gh))
        self.assertFalse(any(w[1].endswith("/dispatches") for w in gh.writes))
        # A plain merge with no trailer and no train shape is walked past as before.
        gh = self.eligible()
        self.history(gh, (L, "Merge pull request #5 from x/y", "h" * 40), self.tm(gh, O, n=100))
        self.assertFalse(self.held(gh))

    def test_jobs_are_paginated(self):
        L = sha("L")
        gh = FakeGitHub(checks={})
        self.history(gh, self.tm(gh, L, CI), self.tm(gh, MAIN, n=50))
        CapacityChecks({}).install(gh, L)
        linux = [{"id": 5000 + i, "name": "lint %d" % i, "status": "completed", "conclusion": "success",
                  "labels": ["ubuntu-latest"]} for i in range(150)]
        gh.run_jobs[77] = linux + gh.run_jobs[77]   # the macOS jobs are on page 2
        self.assertEqual(self.debts(gh), [])

    def test_reusable_workflow_names_fail_closed(self):
        # A waived check-run name that the Actions job names do not repeat (a reusable workflow's
        # `caller / callee`) is never found, so the debt stays open.
        L = sha("L")
        gh = FakeGitHub(checks={})
        owed = {".github/workflows/ci.yml": ["build / test (macos-latest, clang, hol)"]}
        self.history(gh, self.tm(gh, L, owed), self.tm(gh, MAIN, n=50))
        CapacityChecks({}).install(gh, L)
        self.assertEqual(len(self.debts(gh)), 1)

    def test_shrunk_matrix_does_not_pay(self):
        L = sha("L")
        gh = FakeGitHub(checks={})
        owed = {".github/workflows/ci.yml": [HOL, "test (macos-latest, clang, gone)"]}
        self.history(gh, self.tm(gh, L, owed), self.tm(gh, MAIN, n=50))
        CapacityChecks({}).install(gh, L)   # every macOS job passed, but not the waived `gone`
        self.assertEqual(len(self.debts(gh)), 1)
        self.assertIn(("POST", "actions/workflows/ci.yml/dispatches", {"ref": "main"}), gh.writes)

    def test_missing_push_run_waits_then_dispatches(self):
        L = sha("L")
        now = mt.datetime.datetime(2026, 12, 10, 12, 0, tzinfo=mt.datetime.timezone.utc)
        for landed_at, dispatched in (("2026-12-10T11:00:00Z", False), ("2026-12-10T09:00:00Z", True)):
            gh = FakeGitHub(checks={})
            self.history(gh, self.tm(gh, L, CI, date=landed_at), self.tm(gh, MAIN, n=50))
            gh.checks_[L] = ([], [])
            why = mt.Run(gh, None, log=lambda *a: None, now=now).debts(L)
            self.assertEqual(len(why), 1)
            self.assertEqual(("POST", "actions/workflows/ci.yml/dispatches", {"ref": "main"}) in gh.writes,
                             dispatched, landed_at)
        # No workflow_dispatch either: reported once and held.
        gh = FakeGitHub(checks={})
        gh.workflow_files[".github/workflows/ci.yml"] = "on:\n  push:\n    branches: [main]\n"
        self.history(gh, self.tm(gh, L, CI, date="2026-12-10T09:00:00Z"), self.tm(gh, MAIN, n=50))
        self.assertEqual(len(mt.Run(gh, None, log=lambda *a: None, now=now).debts(L)), 1)
        self.assertEqual(len([b for b in self.coord(gh) if "has no workflow_dispatch" in b]), 1)

    def test_failed_dispatch_is_reported_and_holds(self):
        L = sha("L")
        gh = FakeGitHub(checks={})
        self.history(gh, self.tm(gh, L, ANCHOR), self.tm(gh, MAIN, n=50))
        CapacityChecks({}).install(gh, L)
        gh.fail_writes = ("actions/workflows/",)
        logs = []
        run = mt.Run(gh, None, log=logs.append)
        run.run()
        failed = [b for b in self.coord(gh) if "Could not dispatch" in b]
        self.assertEqual(len(failed), 1)
        self.assertIn("`.github/workflows/anchor-smoke.yml`", failed[0])
        self.assertTrue(any("no new train" in l for l in logs))
        run.run()
        self.assertEqual(len([b for b in self.coord(gh) if "Could not dispatch" in b]), 1)

    def test_lock_serialises_runs(self):
        d = tempfile.mkdtemp()
        try:
            subprocess.run(["git", "init", "-q", d], check=True)
            first = mt.acquire_lock(d)
            self.assertIsNotNone(first)
            self.assertIsNone(mt.acquire_lock(d))
            first.close()
            second = mt.acquire_lock(d)
            self.assertIsNotNone(second)
            second.close()
        finally:
            subprocess.run(["rm", "-rf", d])

    def test_job_of_a_workflow_main_cannot_run_is_not_waived(self):
        gh, run = self.setup([3], {}, anchor="capacity", anchor_run=99)
        run.run()
        # Not waived: a cancelled job, re-run as before, never landed.
        self.assertFalse(any(w[0] == "PUT" for w in gh.writes))
        self.assertEqual([w[1] for w in gh.writes], ["actions/runs/99/rerun-failed-jobs"])

    def test_ci_capacity_dispatches_nothing(self):
        gh, run = self.setup([1], {"hol": "capacity"}, anchor="success")
        run.run()
        self.assertTrue(any(w[0] == "PUT" for w in gh.writes))
        self.assertFalse(any("dispatches" in w[1] for w in gh.writes))

    def test_capacity_only_single_member_is_not_blamed(self):
        gh, run = self.setup([3], {"rest": "capacity"})
        gh.main = sha("n")  # cannot land (main moved): rebuilt, still nobody blamed
        run.build = lambda main_sha, forced=None: None
        run.run()
        self.assertFalse(any(w[0] == "PUT" for w in gh.writes))
        self.assertIn(("PATCH", "pulls/100", {"state": "closed"}), gh.writes)
        self.assertEqual(self.member_comments(gh, [3]), [])

    def test_real_macos_failure_is_blamed(self):
        gh, run = self.setup([3], {"native": "failure", "hol": "capacity"})
        run.run()
        self.assertFalse(any(w[0] == "PUT" for w in gh.writes))
        c = self.member_comments(gh, [3])
        self.assertEqual(len(c), 1)
        self.assertIn("test (macos-latest, clang, native) (failure)", c[0][2]["body"])

    def test_single_member_macos_failure_while_base_untested_is_not_blamed(self):
        gh, run = self.setup([3], {"native": "failure"})
        CapacityChecks({"hol": "capacity"}).install(gh, MAIN)  # the base's macOS never ran
        run.run()
        self.assertEqual(self.member_comments(gh, [3]), [])
        self.assertTrue(any("untested on macOS" in b for b in self.coord(gh)))
        self.assertIn(("PATCH", "pulls/100", {"state": "closed"}), gh.writes)

    def test_superseded_cancellation_is_rerun_not_landed(self):
        gh, run = self.setup([1, 2], {"hol": "superseded"})
        run.run()
        self.assertEqual([w[1] for w in gh.writes], ["actions/runs/77/rerun-failed-jobs"])

    def test_mixed_capacity_and_linux_failure_bisects(self):
        gh, run = self.setup([1, 2, 3, 4], {"hol": "capacity"}, linux_fail=[("ubuntu-latest, clang", "native")])
        seen = {}
        run.build = lambda main_sha, forced=None: seen.update(forced=forced)
        run.run()
        self.assertEqual(seen["forced"], {"bisect_of": 100, "prs": [1, 2]})
        self.assertFalse(any(w[0] == "PUT" for w in gh.writes))

    def test_mixed_capacity_and_superseded_reruns(self):
        gh, run = self.setup([1], {"hol": "capacity", "rest": "superseded"})
        run.run()
        self.assertEqual([w[1] for w in gh.writes], ["actions/runs/77/rerun-failed-jobs"])

    def test_run_with_a_real_failed_job_is_never_rerun(self):
        gh, run = self.setup([1], {"hol": "superseded"})
        gh.run_jobs[77].append({"id": 5, "name": "test (ubuntu-latest, gcc, hol)", "status": "completed",
                                "conclusion": "failure", "labels": ["ubuntu-latest"]})
        self.assertEqual(run.cancelled_runs(sha("h")), [])
        gh.run_jobs[77].pop()
        gh.run_jobs[77].append({"id": 6, "name": "test (macos-latest, clang)", "status": "completed",
                                "conclusion": "failure", "labels": ["ubuntu-latest"]})
        self.assertEqual(run.cancelled_runs(sha("h")), [77])  # only a gate failed: re-run

    def test_lookup_error_neither_lands_nor_blames(self):
        gh, run = self.setup([3], {"hol": "capacity"})
        gh.annotations.clear()
        logs = []
        run.log = logs.append
        run.run()
        self.assertEqual(gh.writes, [])
        self.assertTrue(any("could not classify" in l for l in logs))

    def test_main_capacity_reruns_only_those_jobs_then_reports_once(self):
        gh = FakeGitHub(checks={})
        c = CapacityChecks({"hol": "capacity"}, run_id=55, linux_fail=[("ubuntu-latest, gcc", "rest")]).install(gh, MAIN)
        hol = [r for r in c.runs if r["name"] == "test (macos-latest, clang, hol)"][0]
        logs = []
        mt.Run(gh, None, log=logs.append).run()
        # Only the never-started job: never the whole run (which has a real Linux failure).
        self.assertEqual([w[1] for w in gh.writes], ["actions/jobs/%d/rerun" % hol["id"]])
        self.assertTrue(any("no new train" in l for l in logs))
        # Every re-run refused: reported once and held, not counted as re-run.
        gh.writes.clear()
        gh.fail_writes = ("actions/jobs/",)
        logs = []
        mt.Run(gh, None, log=logs.append).run()
        self.assertEqual(gh.writes[0][1], "actions/jobs/%d/rerun" % hol["id"])
        self.assertEqual(len([b for b in self.coord(gh) if "its re-run was refused" in b]), 1)
        self.assertTrue(any("re-run refused" in l for l in logs))
        # Capacity again after the last attempt: told once on #1033, held.
        gh = FakeGitHub(checks={})
        CapacityChecks({"hol": "capacity"}, run_id=55, attempt=mt.MAX_RERUNS + 1).install(gh, MAIN)
        logs = []
        mt.Run(gh, None, log=logs.append).run()
        notes = self.coord(gh)
        self.assertEqual(len(notes), 1)
        self.assertIn("`test (macos-latest, clang, hol)`", notes[0])
        self.assertFalse(any("rerun" in w[1] for w in gh.writes))
        self.assertTrue(any("no new train" in l for l in logs))
        gh.writes.clear()
        mt.Run(gh, None, log=lambda *a: None).run()
        self.assertEqual(gh.writes, [])

    def test_anchor_capacity_on_main_is_rerun(self):
        gh = FakeGitHub(checks={})
        c = CapacityChecks({}, anchor="capacity").install(gh, MAIN)
        a = [r for r in c.runs if r["name"] == "anchor (macos-latest, clang)"][0]
        mt.Run(gh, None, log=lambda *a: None).run()
        self.assertEqual([w[1] for w in gh.writes], ["actions/jobs/%d/rerun" % a["id"]])

    def test_red_macos_on_main_is_reported_once(self):
        gh = FakeGitHub(checks={})
        CapacityChecks({"native": "failure"}).install(gh, MAIN)
        logs = []
        mt.Run(gh, None, log=logs.append).run()
        notes = self.coord(gh)
        self.assertEqual(len(notes), 1)
        self.assertIn("macOS is red on `main`", notes[0])
        self.assertIn("test (macos-latest, clang, native) (failure)", notes[0])
        self.assertNotIn("test (macos-latest, clang) (", notes[0])  # the gate is not named
        self.assertTrue(any("no new train" in l for l in logs))
        gh.writes.clear()
        mt.Run(gh, None, log=lambda *a: None).run()
        self.assertEqual(gh.writes, [])

    def test_train_shards_match_ci(self):
        text = open(os.path.join(ROOT, ".github", "workflows", "ci.yml"), encoding="utf-8").read()
        m = mt.re.search(r"shard: \$\{\{ fromJSON\([^\n]*'(\[\"hol\"[^']*\])'", text)
        self.assertIsNotNone(m)
        self.assertEqual(tuple(mt.json.loads(m.group(1))), mt.TRAIN_SHARDS)

    def test_workflow_triggers(self):
        wf = lambda f: mt.workflow_triggers(open(os.path.join(ROOT, ".github", "workflows", f),
                                                 encoding="utf-8").read())
        self.assertEqual(wf("ci.yml"), (True, True))
        self.assertEqual(wf("anchor-smoke.yml"), (False, True))
        self.assertEqual(wf("portable-assurance.yml"), (False, True))
        self.assertEqual(wf("release.yml"), (False, False))      # tags only
        self.assertEqual(wf("pages.yml"), (False, True))         # path-filtered push
        self.assertEqual(mt.workflow_triggers("on: [push, pull_request]\njobs:\n"), (True, False))
        self.assertEqual(mt.workflow_triggers("on:\n  push:\n    branches:\n      - dev\njobs:\n"), (False, False))
        t = mt.workflow_triggers
        self.assertEqual(t("on:\n  push:\n    branches: [main]\n  workflow_dispatch:\n"), (True, True))
        self.assertEqual(t("on:\n  push:\n    branches: ['ma*']\n"), (True, False))   # a glob that matches
        self.assertEqual(t("on:\n  push:\n    branches-ignore: [main]\n"), (False, False))
        self.assertEqual(t("on:\n  push:\n    branches-ignore: [dev]\n"), (True, False))
        self.assertEqual(t("on:\n  push:\n    branches: [release-main]\n"), (False, False))
        self.assertEqual(t("on:\n  push:\n    branches: ['main-*']\n"), (False, False))
        self.assertEqual(t("on:\n  push:\n    branches: [main]\n    paths: ['src/**']\n"), (False, False))
        self.assertEqual(t("on:\n  push:\n    branches: [main]\n    paths-ignore: ['docs/**']\n"), (False, False))
        self.assertEqual(t("on:\n  push:\n    tags: ['v*']\n"), (False, False))
        # Comments: a commented-out branch, trigger or workflow_dispatch does not count.
        self.assertEqual(t("on:\n  push:\n    branches:\n      # - main\n      - dev\n"), (False, False))
        self.assertEqual(t("on:\n  pull_request:\n  # push:\n  #   branches: [main]\n"), (False, False))
        self.assertEqual(t("on:\n  pull_request:\n  # workflow_dispatch:\n"), (False, False))
        self.assertEqual(t("on:\n  pull_request:\n    paths: ['push/**', 'workflow_dispatch']\n"), (False, False))
        # Forms not handled with certainty: unknown, so never waived.
        self.assertIsNone(t("on:\n  push:\n    branches: ['!main', '*']\n"))
        self.assertIsNone(t("on:\n  push:\n    branches: [main]\n    branches-ignore: [dev]\n"))
        self.assertIsNone(t("on: [push\n"))
        self.assertIsNone(t("- not a mapping\n"))

def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


ENTROPY = ".github/workflows/seachest-entropy.yml"
SELF = ".github/workflows/merge-train.yml"
ENTROPY_YML = ("name: seachest-entropy\non:\n  workflow_dispatch:\n  schedule:\n"
               "    - cron: \"41 17 * * 0\"\njobs:\n")


class MacosHoldScope(unittest.TestCase):
    """The macOS hold on main's tip, and build's "main is red" check, set aside the runs of the
    measurement workflows in SET_ASIDE (seachest-entropy) and count every other workflow, whatever
    its event. Seen 14 December 2026: a red seachest-entropy `assess (macos-latest, ...)` job on
    main's tip held a fully green train."""

    coord = MacosCapacity.coord

    def holds(self, gh, logs=None):
        """What tend_macos holds trains for (a green train lands only when this is empty)."""
        return mt.Run(gh, None, log=(logs.append if logs is not None else lambda *a: None)).tend_macos(MAIN)

    def eligible(self):
        gh = MacosCapacity.eligible(self)
        gh.workflow_files[ENTROPY] = ENTROPY_YML
        return gh

    def entropy(self, gh, event="schedule", run_id=66, listed=True):
        """seachest-entropy's run on main's tip: one macOS capture GitHub never started and the
        assess job that then failed (it runs on Linux but is named after the macOS capture)."""
        cap = run_("capture (macos-latest, 2097152 words, 4096 steps, run 2)", "cancelled", run_id=run_id)
        bad = run_("assess (macos-latest, 2097152 words, 4096 steps, run 2)", "failure", run_id=run_id)
        ok = run_("assess (ubuntu-latest, 8192 words, 64 steps, run 1)", run_id=run_id)
        runs, statuses = gh.checks_.get(MAIN, ([], []))
        gh.checks_[MAIN] = (runs + [cap, bad, ok], statuses)
        gh.jobs[cap["id"]] = dict(job_(cap["id"], run_id=run_id), name=cap["name"])
        gh.annotations[cap["id"]] = [NOT_ACQUIRED]
        gh.workflow_runs[run_id] = {"id": run_id, "path": ENTROPY}
        if listed:
            gh.runs.setdefault(MAIN, []).append({"id": run_id, "path": ENTROPY, "event": event,
                                                 "head_sha": MAIN, "check_suite_id": suite_of(run_id),
                                                 "status": "completed", "conclusion": "failure"})
        return bad["name"]

    def fail_listing(self, gh):
        get_all = gh.get_all

        def failing(path, **kw):   # the workflow-run listing fails
            if path.startswith("actions/runs?"):
                raise RuntimeError("gh api: HTTP 502")
            return get_all(path, **kw)
        gh.get_all = failing

    def no_reruns(self, gh):
        self.assertFalse(any(w[1].endswith("/rerun") for w in gh.writes))

    def test_set_aside_is_exactly_seachest_entropy(self):
        # Every workflow in the repository, run on main's tip with a red macOS job: only
        # seachest-entropy is set aside, and the merge train's own workflow (SELF_WORKFLOW, which
        # is no verdict on main's code). Adding to either needs a deliberate change here.
        self.assertEqual(mt.SET_ASIDE, frozenset({ENTROPY}))
        self.assertEqual(mt.SELF_WORKFLOW, SELF)
        wf = os.path.join(ROOT, ".github", "workflows")
        names = sorted(n for n in os.listdir(wf) if n.endswith((".yml", ".yaml")))
        self.assertIn("ci.yml", names)
        self.assertIn("release.yml", names)
        self.assertIn(os.path.basename(SELF), names)
        gh = self.eligible()
        runs, listing, by_path = [], [], {}
        for i, n in enumerate(names):
            path = ".github/workflows/" + n
            rid = 3000 + i
            r = run_("job%d (macos-latest, clang)" % i, "failure", run_id=rid)
            runs.append(r)
            by_path[r["name"]] = path
            listing.append({"id": rid, "path": path, "event": "schedule" if i % 2 else "push",
                            "head_sha": MAIN, "check_suite_id": suite_of(rid)})
        gh.runs[MAIN] = listing
        kept, aside, errors, unclassified = mt.Run(gh, None, log=lambda *a: None).tip_scope(MAIN, runs)
        self.assertEqual((errors, unclassified), ([], set()))
        self.assertEqual({by_path[x.split(" [")[0]] for x in aside}, {ENTROPY, SELF})
        self.assertEqual(len(kept), len(names) - 2)

    def test_identification_is_strict(self):
        # A seachest-entropy job is set aside only if GitHub Actions' check run, its check suite
        # and the listed run's head sha all agree; otherwise it is kept and never re-run.
        for spoil in (lambda r, w: r.update(app={"slug": "someone-else"}),
                      lambda r, w: r.pop("app"),
                      lambda r, w: r.update(check_suite={"id": 1}),
                      lambda r, w: r.pop("check_suite"),
                      lambda r, w: w.update(head_sha=sha("x")),
                      lambda r, w: w.update(check_suite_id=None),
                      lambda r, w: r.update(details_url="https://example.com/x")):
            gh = self.eligible()
            CapacityChecks({}).install(gh, MAIN)
            self.entropy(gh)
            w = next(x for x in gh.runs[MAIN] if x["path"] == ENTROPY)
            for r in gh.checks_[MAIN][0]:
                if r["name"].startswith(("assess", "capture")):
                    spoil(r, w)
            logs = []
            holds = self.holds(gh, logs)
            self.assertTrue(any("assess (macos-latest" in h for h in holds), holds)
            self.assertTrue(any("could not be identified" in h and "check it by hand" in h
                                for h in holds), holds)
            self.no_reruns(gh)

    def test_runs_listing_is_read_in_full(self):
        # More than one page of workflow runs on the tip: the entropy run on page two is found.
        gh = self.eligible()
        CapacityChecks({}).install(gh, MAIN)
        self.entropy(gh)
        filler = [{"id": 9000 + i, "path": ".github/workflows/ci.yml", "event": "push",
                   "head_sha": MAIN, "check_suite_id": 1} for i in range(150)]
        gh.runs[MAIN] = filler + gh.runs[MAIN]
        calls = []
        real = mt.GitHub.get_all

        def paged(path, key=None, limit=3000):
            calls.append(path)
            pages = []

            class P:
                def get(_, p):
                    page = int(p.rsplit("page=", 1)[1])
                    pages.append(page)
                    return {"workflow_runs": gh.runs[MAIN][100 * (page - 1):100 * page]}
            return real(P(), path, key=key, limit=limit)
        gh.get_all = paged
        self.assertEqual(self.holds(gh), [])
        self.assertEqual(calls, ["actions/runs?head_sha=%s" % MAIN])

    def test_red_scheduled_entropy_run_does_not_hold(self):
        gh = self.eligible()
        CapacityChecks({}).install(gh, MAIN)
        name = self.entropy(gh)
        logs = []
        self.assertEqual(self.holds(gh, logs), [])
        self.assertTrue(any("not considered" in l and name in l and "schedule run" in l
                            and "seachest-entropy" in l for l in logs), logs)
        self.assertEqual(self.coord(gh), [])
        self.no_reruns(gh)   # its never-started capture job is not re-run either

    def test_entropy_dispatched_by_hand_does_not_hold(self):
        gh = self.eligible()
        CapacityChecks({}).install(gh, MAIN)
        self.entropy(gh, event="workflow_dispatch")
        self.assertEqual(self.holds(gh), [])
        self.no_reruns(gh)

    def test_red_nightly_ci_run_holds_like_its_push_run(self):
        # The nightly full ci run tests main's code: its macOS failures hold, whatever the event.
        for event in ("schedule", "push", "workflow_dispatch"):
            gh = self.eligible()
            CapacityChecks({"hol": "failure"}, event=event).install(gh, MAIN)
            self.entropy(gh)
            holds = self.holds(gh)
            self.assertEqual(len(holds), 1, event)
            self.assertIn("test (macos-latest, clang, hol) (failure)", holds[0])
            self.assertNotIn("assess", holds[0])

    def built(self, gh):
        logs = []
        run = mt.Run(gh, None, log=logs.append)
        run.build(MAIN)
        return any("train plan" in l for l in logs), logs

    def test_build_ignores_a_red_measurement_run(self):
        gh = self.eligible()
        CapacityChecks({}).install(gh, MAIN)
        name = self.entropy(gh)
        built, logs = self.built(gh)
        self.assertTrue(built, logs)
        self.assertFalse(any("is red" in l for l in logs), logs)
        self.assertTrue(any("not considered" in l and name in l for l in logs), logs)

    def test_build_stops_for_a_red_run_that_tests_main(self):
        # A red Linux leg (scheduled or pushed) of ci on main's tip stops building, measurement
        # run or not beside it.
        for event in ("schedule", "push"):
            gh = self.eligible()
            CapacityChecks({}, linux_fail=[LINUX[0:1] + ("rest",)], event=event).install(gh, MAIN)
            self.entropy(gh)
            built, logs = self.built(gh)
            self.assertFalse(built, (event, logs))
            red = [l for l in logs if "is red" in l]
            self.assertEqual(len(red), 1, logs)
            self.assertIn("test (ubuntu-latest, gcc, rest) (failure)", red[0])
            self.assertNotIn("assess", red[0])

    def test_build_scope_covers_every_job(self):
        # The only red seachest-entropy job is Linux-named: build must still set it aside (a
        # macOS-only scope would keep it and refuse to build).
        gh = self.eligible()
        CapacityChecks({}).install(gh, MAIN)
        bad = run_("assess (ubuntu-latest, 2097152 words, 4096 steps, run 1)", "failure", run_id=66)
        gh.checks_[MAIN] = (gh.checks_[MAIN][0] + [bad], [])
        gh.runs[MAIN].append({"id": 66, "path": ENTROPY, "event": "schedule", "head_sha": MAIN,
                              "check_suite_id": suite_of(66)})
        built, logs = self.built(gh)
        self.assertTrue(built, logs)
        self.assertTrue(any("not considered" in l and bad["name"] in l for l in logs), logs)
        # The same job from ci (a workflow that counts) stops building.
        gh.runs[MAIN][-1]["path"] = ".github/workflows/ci.yml"
        self.assertFalse(self.built(gh)[0])

    def test_unclassified_holds_are_reported_once(self):
        gh = self.eligible()
        CapacityChecks({}).install(gh, MAIN)
        self.entropy(gh, listed=False)
        self.holds(gh)
        self.holds(gh)
        notes = [b for b in self.coord(gh) if "could not be identified" in b]
        self.assertEqual(len(notes), 1, self.coord(gh))
        self.assertIn("capture (macos-latest", notes[0])
        self.assertIn(mt.MACOS_TIP_UNCLASSIFIED_MARKER.format(sha=MAIN, what="unidentified"), notes[0])
        gh = self.eligible()
        CapacityChecks({}).install(gh, MAIN)
        self.entropy(gh)
        self.fail_listing(gh)
        self.holds(gh)
        self.holds(gh)
        notes = [b for b in self.coord(gh) if "Could not read the workflow runs" in b]
        self.assertEqual(len(notes), 1, self.coord(gh))
        self.assertIn("HTTP 502", notes[0])

    def test_truncated_listing_is_logged(self):
        gh = self.eligible()
        CapacityChecks({}).install(gh, MAIN)
        self.entropy(gh)
        filler = [{"id": 9000 + i, "path": ".github/workflows/ci.yml", "event": "push",
                   "head_sha": MAIN, "check_suite_id": 1} for i in range(mt.TIP_RUNS_LIMIT)]
        gh.runs[MAIN] = filler + gh.runs[MAIN]
        get_all = gh.get_all
        gh.get_all = lambda path, key=None, limit=3000: get_all(path, key=key, limit=limit)[:limit]
        logs = []
        holds = self.holds(gh, logs)
        self.assertTrue(any("truncated" in l for l in logs), logs)
        self.assertTrue(any("assess (macos-latest" in h for h in holds), holds)  # kept

    def test_build_fails_closed_on_unidentified_runs(self):
        # (Not a regression test: the tool before this scope stopped here too, for every run.)
        gh = self.eligible()
        CapacityChecks({}).install(gh, MAIN)
        self.entropy(gh, listed=False)
        self.assertFalse(self.built(gh)[0])
        gh = self.eligible()
        CapacityChecks({}).install(gh, MAIN)
        self.entropy(gh)
        self.fail_listing(gh)
        self.assertFalse(self.built(gh)[0])

    def test_red_macos_ci_leg_on_main_holds(self):
        gh = self.eligible()
        CapacityChecks({"native": "failure"}).install(gh, MAIN)
        self.entropy(gh)
        logs = []
        self.assertEqual(len(self.holds(gh, logs)), 1)
        hold = [l for l in logs if l.startswith("macOS hold: macOS red on main's tip")]
        self.assertEqual(len(hold), 1, logs)
        self.assertIn("test (macos-latest, clang, native) (failure)", hold[0])
        self.assertNotIn("assess", hold[0])
        red = [b for b in self.coord(gh) if "macOS is red on `main`" in b]
        self.assertEqual(len(red), 1)
        self.assertNotIn("assess", red[0])

    def test_macos_ci_leg_never_started_holds_and_asks_for_a_rerun(self):
        gh = self.eligible()
        c = CapacityChecks({"hol": "capacity"}).install(gh, MAIN)
        self.entropy(gh)
        logs = []
        self.assertEqual(len(self.holds(gh, logs)), 1)
        hold = [l for l in logs if l.startswith("macOS hold: main's tip: GitHub never started")]
        self.assertEqual(len(hold), 1, logs)
        self.assertIn(HOL, hold[0])
        self.assertIn("re-run requested", hold[0])
        self.assertNotIn("capture", hold[0])
        hol = next(r for r in c.runs if r["name"] == HOL)
        reruns = [w[1] for w in gh.writes if w[1].endswith("/rerun")]
        self.assertEqual(reruns, ["actions/jobs/%d/rerun" % hol["id"]])

    def test_unidentified_runs_are_kept_and_not_rerun(self):
        # Fail closed: a run the listing does not show keeps the red job in the hold, and its
        # never-started capture is not re-run on a guess: a hold asking for a human instead.
        gh = self.eligible()
        CapacityChecks({}).install(gh, MAIN)
        self.entropy(gh, listed=False)
        holds = self.holds(gh)
        self.assertEqual(len(holds), 2, holds)
        self.assertTrue(any("assess (macos-latest" in h for h in holds), holds)
        self.assertTrue(any("capture (macos-latest" in h and "check it by hand" in h for h in holds), holds)
        self.no_reruns(gh)
        # The listing cannot be read: every run is kept, nothing is re-run, not even ci's.
        gh = self.eligible()
        CapacityChecks({"hol": "capacity"}).install(gh, MAIN)
        self.entropy(gh)
        self.fail_listing(gh)
        holds = self.holds(gh)
        self.assertTrue(any("could not be classified" in h for h in holds), holds)
        self.assertTrue(any("assess (macos-latest" in h for h in holds), holds)
        self.assertTrue(any(HOL in h and "check it by hand" in h for h in holds), holds)
        self.no_reruns(gh)

    def test_red_release_run_holds(self):
        # release.yml runs main's full suite on macOS at tag time: its red runs count.
        gh = self.eligible()
        CapacityChecks({}).install(gh, MAIN)
        r = run_("build (macos-latest, clang)", "failure", run_id=44)
        gh.checks_[MAIN] = (gh.checks_[MAIN][0] + [r], [])
        gh.runs[MAIN].append({"id": 44, "path": ".github/workflows/release.yml", "event": "push",
                              "head_sha": MAIN, "check_suite_id": suite_of(44)})
        holds = self.holds(gh)
        self.assertEqual(len(holds), 1, holds)
        self.assertIn("build (macos-latest, clang) (failure)", holds[0])
        self.assertFalse(self.built(gh)[0])


class GitCompare:
    """The REST calls approval_covers_head makes, answered from a real repository."""

    def __init__(self, repo, main):
        self.repo, self.main = repo, main

    def get(self, path):
        a, b = path[len("compare/"):].split("...")
        if subprocess.run(["git", "merge-base", "--is-ancestor", a, b], cwd=self.repo).returncode:
            return {"status": "diverged", "commits": []}
        rows = git(self.repo, "rev-list", "--parents", "%s..%s" % (a, b)).splitlines()
        commits = [{"sha": r.split()[0], "parents": [{"sha": x} for x in r.split()[1:]]} for r in rows]
        return {"status": "ahead", "total_commits": len(commits), "commits": commits}

    def is_ancestor(self, a, d):
        return subprocess.run(["git", "merge-base", "--is-ancestor", a, d], cwd=self.repo).returncode == 0


class MergeIsClean(unittest.TestCase):
    """A merge of main after the approval must be exactly the merge git would make (the lead
    session's review of #732), apart from keeping both sides of a CHANGELOG.md conflict."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.r = r = self.tmp.name
        git(r, "init", "-q", "-b", "main")
        for k, v in (("user.name", "t"), ("user.email", "t@example.invalid")):
            git(r, "config", k, v)
        self.write("CHANGELOG.md", "# Changelog\n\n## 0.4.0 (unreleased)\n- old entry\n")
        self.write("a.txt", "a\n")
        self.base = self.commit("base")
        git(r, "checkout", "-q", "-b", "pr")
        self.write("b.txt", "reviewed\n")
        self.approved = self.commit("the reviewed change")

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, text):
        with open(os.path.join(self.r, name), "w") as f:
            f.write(text)

    def commit(self, msg):
        git(self.r, "add", "-A")
        git(self.r, "commit", "-q", "-m", msg)
        return git(self.r, "rev-parse", "HEAD")

    def advance_main(self, name, text):
        git(self.r, "checkout", "-q", "main")
        self.write(name, text)
        main = self.commit("main moves")
        git(self.r, "checkout", "-q", "pr")
        return main

    def merge_main(self):
        r = subprocess.run(["git", "merge", "--no-ff", "--no-edit", "main"], cwd=self.r, capture_output=True)
        return r.returncode

    def covered(self, main):
        head = git(self.r, "rev-parse", "HEAD")
        return mt.approval_covers_head(GitCompare(self.r, main), self.approved, head, main, self.r)

    def test_plain_merge_of_main_is_covered(self):
        main = self.advance_main("c.txt", "main\n")
        self.assertEqual(self.merge_main(), 0)
        head = git(self.r, "rev-parse", "HEAD")
        self.assertTrue(mt.merge_is_clean(self.r, head, self.approved, main))
        self.assertEqual(self.covered(main), (True, ""))

    def test_merge_that_sneaks_in_one_extra_line_is_rejected(self):
        main = self.advance_main("c.txt", "main\n")
        self.assertEqual(self.merge_main(), 0)
        self.write("b.txt", "reviewed\nunreviewed\n")
        git(self.r, "commit", "-q", "-a", "--amend", "--no-edit")
        head = git(self.r, "rev-parse", "HEAD")
        self.assertEqual(len(git(self.r, "rev-parse", "HEAD^@").split()), 2)  # still a merge of main
        self.assertFalse(mt.merge_is_clean(self.r, head, self.approved, main))
        ok, why = self.covered(main)
        self.assertFalse(ok)
        self.assertIn("not the plain merge", why)

    def changelog_conflict(self):
        log = "# Changelog\n\n## 0.4.0 (unreleased)\n- %s\n- old entry\n"
        main = self.advance_main("CHANGELOG.md", log % "main's entry")
        self.write("CHANGELOG.md", log % "this PR's entry")
        self.approved = self.commit("changelog entry")
        self.assertEqual(self.merge_main(), 1)  # conflicts
        return main

    def test_changelog_only_conflict_kept_on_both_sides_is_covered(self):
        main = self.changelog_conflict()
        self.write("CHANGELOG.md", "# Changelog\n\n## 0.4.0 (unreleased)\n- this PR's entry\n"
                   "- main's entry\n- old entry\n")
        git(self.r, "add", "CHANGELOG.md")
        git(self.r, "commit", "-q", "--no-edit")
        self.assertEqual(self.covered(main), (True, ""))

    def test_changelog_conflict_resolved_otherwise_is_rejected(self):
        main = self.changelog_conflict()
        # One side dropped.
        self.write("CHANGELOG.md", "# Changelog\n\n## 0.4.0 (unreleased)\n- this PR's entry\n- old entry\n")
        git(self.r, "add", "CHANGELOG.md")
        git(self.r, "commit", "-q", "--no-edit")
        self.assertFalse(self.covered(main)[0])
        # Both sides kept, but another file changed in the merge.
        git(self.r, "reset", "-q", "--hard", self.approved)
        self.assertEqual(self.merge_main(), 1)
        self.write("CHANGELOG.md", "# Changelog\n\n## 0.4.0 (unreleased)\n- this PR's entry\n"
                   "- main's entry\n- old entry\n")
        self.write("b.txt", "edited in the merge\n")
        git(self.r, "add", "-A")
        git(self.r, "commit", "-q", "--no-edit")
        self.assertFalse(self.covered(main)[0])

    def test_other_conflicts_are_rejected(self):
        main = self.advance_main("b.txt", "main's version\n")
        self.assertEqual(self.merge_main(), 1)
        self.write("b.txt", "reviewed\nmain's version\n")
        git(self.r, "add", "b.txt")
        git(self.r, "commit", "-q", "--no-edit")
        self.assertFalse(self.covered(main)[0])

    def test_evaluate_fetches_and_checks_locally(self):
        main = self.advance_main("c.txt", "main\n")
        self.assertEqual(self.merge_main(), 0)
        head = git(self.r, "rev-parse", "HEAD")
        origin = os.path.join(self.r, "..", os.path.basename(self.r) + "-origin.git")
        git(self.r, "clone", "-q", "--bare", self.r, origin)
        git(self.r, "push", "-q", origin, "%s:refs/pull/7/head" % head)
        clone = origin[:-len(".git")] + "-clone"
        git(self.r, "clone", "-q", "--depth=1", "file://" + os.path.abspath(origin), clone)
        try:
            p = pr(7, head)
            gh = FakeGitHub([p], {7: [comment(LEAD + " OK to merge at " + self.approved)]},
                            checks={head: (green(), [])}, main=main)
            real = GitCompare(self.r, main)
            gh.get = lambda path: real.get(path) if path.startswith("compare/") else FakeGitHub.get(gh, path)
            gh.is_ancestor = real.is_ancestor
            cand, why = mt.evaluate(gh, p, main, repo_dir=clone)
            self.assertIsNone(why)
            self.assertEqual(cand["approved"], self.approved)
        finally:
            subprocess.run(["rm", "-rf", origin, clone])


class LegacyChangelog(unittest.TestCase):
    """Pull requests written before changelog fragments: the train moves their entries, unchanged."""
    OLD = "# Changelog\n\nIntro.\n\n## 0.4.0 (unreleased)\n- migrated one\n  continued\n- migrated two\n\n## 0.3.0\n- old\n"
    NEW = "# Changelog\n\nIntro.\n\n## 0.3.0\n- old\n"
    FRAGMENT = "- migrated one\n  continued\n- migrated two\n"

    def test_entries(self):
        self.assertEqual(mt.changelog_entries("- a\n  b\n- c\nprose\n  not a continuation\n"),
                         ["- a\n  b\n", "- c\n"])

    def test_fragment_from_legacy_section(self):
        merged = self.OLD.replace("## 0.4.0 (unreleased)\n", "## 0.4.0 (unreleased)\n- mine\n  too\n")
        self.assertEqual(mt.legacy_changelog_fragment(self.NEW, merged, [self.FRAGMENT]), "- mine\n  too\n")
        # Nothing new: an empty fragment body (the section is still removed).
        self.assertEqual(mt.legacy_changelog_fragment(self.NEW, self.OLD, [self.FRAGMENT]), "")
        # Anything else changed in CHANGELOG.md: not converted; CI reports it.
        other = merged.replace("- old", "- old, edited")
        self.assertIsNone(mt.legacy_changelog_fragment(self.NEW, other, [self.FRAGMENT]))
        self.assertIsNone(mt.legacy_changelog_fragment(self.NEW, self.NEW, []))

    def test_train_moves_a_legacy_entry(self):
        with tempfile.TemporaryDirectory() as t:
            origin, seed = os.path.join(t, "origin.git"), os.path.join(t, "seed")
            git(t, "init", "-q", "--bare", "-b", "main", origin)
            git(t, "init", "-q", "-b", "main", seed)
            for k, v in (("user.name", "t"), ("user.email", "t@example.invalid")):
                git(seed, "config", k, v)

            def commit(files, msg):
                for name, text in files.items():
                    os.makedirs(os.path.dirname(os.path.join(seed, name)) or seed, exist_ok=True)
                    with open(os.path.join(seed, name), "w") as f:
                        f.write(text)
                git(seed, "add", "-A")
                git(seed, "commit", "-q", "-m", msg)
                return git(seed, "rev-parse", "HEAD")
            base = commit({"CHANGELOG.md": self.OLD}, "base")
            git(seed, "checkout", "-q", "-b", "pr")
            head = commit({"CHANGELOG.md": self.OLD.replace("## 0.4.0 (unreleased)\n",
                                                            "## 0.4.0 (unreleased)\n- mine\n"),
                           "x.txt": "x\n"}, "legacy PR")
            git(seed, "checkout", "-q", "main")
            os.remove(os.path.join(seed, "CHANGELOG.md"))
            main = commit({"CHANGELOG.md": self.NEW,
                           "changelog.d/0.4.0-before-fragments.md": self.FRAGMENT}, "fragments")
            git(seed, "push", "-q", origin, "%s:refs/heads/main" % main, "%s:refs/pull/9/head" % head)
            clone = os.path.join(t, "clone")
            git(t, "clone", "-q", origin, clone)
            m = {"pr": 9, "sha": head, "approved": head, "title": "legacy", "approved_at": "1", "comments": []}
            wt, merged, conflicts, _ = mt.build_train_locally(clone, main, [m], log=lambda *a: None, regen=False)
            try:
                self.assertEqual(([x["pr"] for x in merged], conflicts), ([9], []))
                self.assertEqual(merged[0]["changelog_fragment"], "changelog.d/pr-9.md")
                with open(os.path.join(wt, "CHANGELOG.md")) as f:
                    self.assertEqual(f.read(), self.NEW)
                with open(os.path.join(wt, "changelog.d/pr-9.md")) as f:
                    self.assertEqual(f.read(), "- mine\n")
                with open(os.path.join(wt, "x.txt")) as f:
                    self.assertEqual(f.read(), "x\n")
                self.assertEqual(git(wt, "status", "--porcelain"), "")
                self.assertIn("Changelog: move #9", git(wt, "log", "-1", "--format=%s"))
                # The member's own merge commit is the plain merge; the move is a separate commit.
                self.assertEqual(git(wt, "rev-parse", "HEAD^^2"), head)
            finally:
                git(clone, "worktree", "remove", "--force", wt)
            del base


class LegacyRegister(unittest.TestCase):
    """A member written before per-file digests bumped the shared baseline_commit; the train takes
    main's register and records the digests of the evidence files the member changed."""

    def run_train(self, member_register):
        import hashlib
        import json
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        t = tmp.name
        origin, seed = os.path.join(t, "origin.git"), os.path.join(t, "seed")
        git(t, "init", "-q", "--bare", "-b", "main", origin)
        git(t, "init", "-q", "-b", "main", seed)
        for k, v in (("user.name", "t"), ("user.email", "t@example.invalid")):
            git(seed, "config", k, v)

        def commit(files, msg):
            for name, text in files.items():
                os.makedirs(os.path.dirname(os.path.join(seed, name)), exist_ok=True)
                with open(os.path.join(seed, name), "w") as f:
                    f.write(text)
            git(seed, "add", "-A")
            git(seed, "commit", "-q", "-m", msg)
            return git(seed, "rev-parse", "HEAD")
        reg = "docs/assurance/execution-boundaries.json"
        old = {"schema_version": "1.0.0", "baseline_commit": "a" * 40, "production_path": ["src/a.c"],
               "target_path": ["src/b.c"], "boundaries": [{"id": "X", "artifacts": ["src/a.c", "src/b.c"]}]}
        dump = lambda d: json.dumps(d, indent=2) + "\n"
        commit({reg: dump(old), "src/a.c": "a\n", "src/b.c": "b\n", "CHANGELOG.md": "# Changelog\n"}, "base")
        git(seed, "checkout", "-q", "-b", "pr")
        head = commit({reg: dump(member_register(old)), "src/a.c": "a\nchanged by the PR\n"}, "PR")
        git(seed, "checkout", "-q", "main")
        sha = lambda text: hashlib.sha256(text.encode()).hexdigest()
        ev = lambda p, text: {"path": p, "sha256": sha(text)}
        new = {"schema_version": "2.0.0", "production_path": [ev("src/a.c", "a\n")],
               "target_path": [ev("src/b.c", "b\nchanged on main\n")],
               "boundaries": [{"id": "X", "artifacts": [ev("src/a.c", "a\n"), ev("src/b.c", "b\nchanged on main\n")]}]}
        main = commit({reg: dump(new), "src/b.c": "b\nchanged on main\n"}, "per-file digests")
        git(seed, "push", "-q", origin, "%s:refs/heads/main" % main, "%s:refs/pull/5/head" % head)
        clone = os.path.join(t, "clone")
        git(t, "clone", "-q", origin, clone)
        m = {"pr": 5, "sha": head, "approved": head, "title": "legacy", "approved_at": "1", "comments": []}
        wt, merged, conflicts, _ = mt.build_train_locally(clone, main, [m], log=lambda *a: None, regen=False)
        self.addCleanup(git, clone, "worktree", "remove", "--force", wt)
        return wt, merged, conflicts, sha

    def test_baseline_bump_becomes_recorded_digests(self):
        import json
        def bump(old):
            return dict(old, baseline_commit="b" * 40)
        wt, merged, conflicts, sha = self.run_train(bump)
        self.assertEqual(([x["pr"] for x in merged], conflicts), ([5], []))
        self.assertEqual(merged[0]["register_recorded"], ["src/a.c"])
        with open(os.path.join(wt, "docs/assurance/execution-boundaries.json")) as f:
            reg = json.load(f)
        self.assertNotIn("baseline_commit", reg)
        want = {"src/a.c": sha("a\nchanged by the PR\n"), "src/b.c": sha("b\nchanged on main\n")}
        entries = reg["production_path"] + reg["target_path"] + reg["boundaries"][0]["artifacts"]
        self.assertEqual({e["path"]: e["sha256"] for e in entries}, want)
        self.assertTrue(all(e["sha256"] == want[e["path"]] for e in entries))
        self.assertEqual(git(wt, "status", "--porcelain"), "")

    def test_other_register_changes_are_left_out(self):
        def restructure(old):
            return dict(old, baseline_commit="b" * 40, target_path=["src/b.c", "src/a.c"])
        _, merged, conflicts, _ = self.run_train(restructure)
        self.assertEqual(([x["pr"] for x in merged], [c["pr"] for c in conflicts]), ([], [5]))


class LocalBuild(unittest.TestCase):
    """build_train_locally and Run.build against a real bare 'origin' with refs/pull/N/head."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = self.tmp.name
        self.origin = os.path.join(t, "origin.git")
        seed = os.path.join(t, "seed")
        git(t, "init", "-q", "--bare", "-b", "main", self.origin)
        git(t, "init", "-q", "-b", "main", seed)
        for k, v in (("user.name", "t"), ("user.email", "t@example.invalid")):
            git(seed, "config", k, v)
        def commit(name, text, msg):
            with open(os.path.join(seed, name), "w") as f:
                f.write(text)
            git(seed, "add", name)
            git(seed, "commit", "-q", "-m", msg)
            return git(seed, "rev-parse", "HEAD")
        commit("CHANGELOG.md", "# Changelog\n\n## 0.4.0 (unreleased)\n- old entry\n", "log")
        self.main = commit("a.txt", "base\n", "base")
        heads = {}
        log = "# Changelog\n\n## 0.4.0 (unreleased)\n- %s\n- old entry\n"
        for n, (name, text) in {1: ("b.txt", "one\n"), 2: ("c.txt", "two\n"), 3: ("b.txt", "clash\n"),
                                4: ("CHANGELOG.md", log % "entry four"),
                                5: ("CHANGELOG.md", log % "entry five")}.items():
            git(seed, "checkout", "-q", "-b", "pr%d" % n, self.main)
            heads[n] = commit(name, text, "pr %d" % n)
            git(seed, "push", "-q", self.origin, "HEAD:refs/pull/%d/head" % n)
        git(seed, "push", "-q", self.origin, "%s:refs/heads/main" % self.main)
        self.heads = heads
        self.clone = os.path.join(t, "clone")
        git(t, "clone", "-q", self.origin, self.clone)

    def tearDown(self):
        self.tmp.cleanup()

    def members(self, ns):
        return [{"pr": n, "sha": self.heads[n], "approved": self.heads[n], "title": "pr %d" % n,
                 "approved_at": str(n), "comments": []} for n in ns]

    def test_merges_in_order_and_skips_conflicts(self):
        wt, merged, conflicts, regen = mt.build_train_locally(
            self.clone, self.main, self.members([1, 2, 3]), log=lambda *a: None, regen=False)
        try:
            self.assertEqual([m["pr"] for m in merged], [1, 2])
            self.assertEqual([m["pr"] for m in conflicts], [3])
            self.assertEqual(conflicts[0]["conflict_files"], ["b.txt"])
            self.assertEqual(mt.conflict_tally(conflicts), [("b.txt", 1)])
            self.assertIn("#3 (`b.txt`)", mt.train_body({"branch": "train/x-1", "base": MAIN, "head": MAIN,
                                                          "members": []}, [], None, conflicts))
            self.assertIn("Conflicts by file: `b.txt` 1.", mt.train_body(
                {"branch": "train/x-1", "base": MAIN, "head": MAIN, "members": []}, [], None, conflicts))
            self.assertIsNone(regen)
            log = git(wt, "log", "--first-parent", "--format=%P|%s", "%s..HEAD" % self.main).splitlines()
            self.assertEqual(len(log), 2)  # two --no-ff merge commits on the first-parent line
            for line, n in zip(reversed(log), (1, 2)):
                parents, subject = line.split("|")
                self.assertEqual(parents.split()[1], self.heads[n])
                self.assertTrue(subject.startswith("Merge #%d " % n))
            body = git(wt, "log", "-1", "--format=%B")
            self.assertIn(mt.AGENT_TRAILER, body)
            self.assertEqual(git(wt, "status", "--porcelain"), "")
        finally:
            git(self.clone, "worktree", "remove", "--force", wt)

    def test_changelog_conflicts_keep_both_sides(self):
        wt, merged, conflicts, _ = mt.build_train_locally(
            self.clone, self.main, self.members([4, 5]), log=lambda *a: None, regen=False)
        try:
            self.assertEqual(([m["pr"] for m in merged], conflicts), ([4, 5], []))
            self.assertTrue(merged[1].get("union"))
            with open(os.path.join(wt, "CHANGELOG.md")) as f:
                text = f.read()
            for line in ("- entry four", "- entry five", "- old entry"):
                self.assertEqual(text.count(line + "\n"), 1, text)
            self.assertNotIn("<<<<", text)
            self.assertEqual(git(wt, "status", "--porcelain"), "")
            self.assertEqual(git(wt, "log", "-1", "--format=%P").split()[1], self.heads[5])
        finally:
            git(self.clone, "worktree", "remove", "--force", wt)

    def test_generated_report_conflicts_are_left_to_regeneration(self):
        t = self.tmp.name
        seed = os.path.join(t, "seed2")
        git(t, "clone", "-q", self.origin, seed)
        for k, v in (("user.name", "t"), ("user.email", "t@example.invalid")):
            git(seed, "config", k, v)
        heads = {}
        for n, text in ((6, "report from six\n"), (7, "report from seven\n")):
            git(seed, "checkout", "-q", "-B", "r%d" % n, self.main)
            os.makedirs(os.path.join(seed, "docs"), exist_ok=True)
            with open(os.path.join(seed, "docs/CONFORMANCE.md"), "w") as f:
                f.write(text)
            git(seed, "add", "-A")
            git(seed, "commit", "-q", "-m", "report %d" % n)
            heads[n] = git(seed, "rev-parse", "HEAD")
            git(seed, "push", "-q", self.origin, "HEAD:refs/pull/%d/head" % n)
        self.heads.update(heads)
        wt, merged, conflicts, _ = mt.build_train_locally(
            self.clone, self.main, self.members([6, 7]), log=lambda *a: None, regen=False)
        try:
            self.assertEqual(([m["pr"] for m in merged], conflicts), ([6, 7], []))
            self.assertEqual(merged[1]["reports_regenerated"], ["docs/CONFORMANCE.md"])
            with open(os.path.join(wt, "docs/CONFORMANCE.md")) as f:
                self.assertEqual(f.read(), "report from six\n")  # until the regeneration commit
            self.assertEqual(git(wt, "status", "--porcelain"), "")
        finally:
            git(self.clone, "worktree", "remove", "--force", wt)

    def test_other_conflicts_with_changelog_are_left_out(self):
        # #3 conflicts in b.txt with #1; union applies only when CHANGELOG.md is the only conflict.
        wt, merged, conflicts, _ = mt.build_train_locally(
            self.clone, self.main, self.members([1, 3]), log=lambda *a: None, regen=False)
        try:
            self.assertEqual([m["pr"] for m in conflicts], [3])
        finally:
            git(self.clone, "worktree", "remove", "--force", wt)

    def test_batch_limits_train_size(self):
        gh = FakeGitHub(main=self.main, dry_run=True)
        for batch, want in ((1, [1]), (2, [1, 2])):
            logs = []
            run = mt.Run(gh, self.clone, log=logs.append, regen=False, batch=batch)
            run.candidates = lambda main_sha, only=None: self.members([1, 2, 4])
            run.build(self.main)
            plan = [l for l in logs if l.startswith("train plan")][0]
            self.assertEqual(plan.count("#"), len(want), plan)
        for bad in (0, 9):
            with self.assertRaises(ValueError):
                mt.Run(gh, None, batch=bad)

    def test_dry_run_build_plans_without_pushing(self):
        gh = FakeGitHub(main=self.main, dry_run=True)
        logs = []
        run = mt.Run(gh, self.clone, log=logs.append, regen=False, today="2026-12-01")
        run.candidates = lambda main_sha, only=None: self.members([1, 3, 2])
        run.build(self.main)
        out = "\n".join(logs)
        self.assertIn("would push", out)
        self.assertIn("train/2026-12-01-1", out)
        self.assertIn("#3", out)  # reported as conflicting
        self.assertNotIn("train/", git(self.origin, "for-each-ref", "--format=%(refname)"))
        self.assertTrue(all(w[0] == "POST" and w[1] == "issues/3/comments" for w in gh.writes))
        self.assertEqual(git(self.clone, "worktree", "list").count("\n"), 0)  # worktree removed


# ----------------------------------------------------------------------------------------------
# Run as a GitHub Action (.github/workflows/merge-train.yml)

class ActionMode(unittest.TestCase):
    """The Action writes under its own name through the owner's account. It must continue a train
    either identity opened (never open a second), never take its own words, or anyone else's, for
    an approval or for David's, not hold itself up with its own runs on main, and report a run that
    keeps failing once."""

    def setUp(self):
        mt.use_identity(True)

    def tearDown(self):
        mt.use_identity(False)

    def test_identity(self):
        self.assertEqual(mt.WORKER_PREFIX, "**Merge train (GitHub Action):**")
        self.assertEqual(mt.AGENT_TRAILER, "Agent: Merge train (GitHub Action)")
        st = {"branch": "train/x-1", "base": MAIN, "head": sha("h"), "members": []}
        body = mt.train_body(st, [], None, [])
        self.assertTrue(body.startswith(mt.WORKER_PREFIX))
        self.assertNotIn("Claude Code", body)
        self.assertEqual(mt.decode_state(body), st)
        mt.use_identity(False)
        self.assertIn("Claude Code", mt.train_body(st, [], None, []))
        # Either identity's train landings have the shape the tool trusts.
        for action in (False, True):
            mt.use_identity(action)
            title, msg = mt.train_merge_message(7, [{"pr": 1, "sha": sha("1")}])
            c = {"commit": {"message": title + "\n\n" + msg}, "parents": [{}, {}]}
            self.assertEqual(mt.looks_like_train_merge(c), 7)
        c = {"commit": {"message": "Merge train #7: #1\n\nAgent: Codex\n\nMembers:\n#1 at x"},
             "parents": [{}, {}]}
        self.assertIsNone(mt.looks_like_train_merge(c))
        # The Action's own comments are an agent's, never David's words (no hold, no release).
        self.assertTrue(mt.is_agent_comment(mt.ACTION_IDENTITY[0] + " Please wait, then stop."))
        self.assertIsNone(mt.hold_reason(pr(1, "a"), [comment(mt.ACTION_IDENTITY[0] + " hold: wait")]))

    def test_continues_a_train_either_identity_opened(self):
        for opener in (False, True):
            mt.use_identity(opener)
            gh, run = TrainHandling.setup(self, [1, 2], (green() + [
                {"name": "x", "status": "queued", "conclusion": None}], []))
            mt.use_identity(True)
            self.assertEqual([t["number"] for t in run.open_trains()], [100])
            run.run()
            self.assertEqual(gh.writes, [], opener)   # waits: no second train
            self.assertEqual(run.events[-1][0], "train")

    def test_lands_and_reports_under_its_name(self):
        gh, run = TrainHandling.setup(self, [1, 2], (green(), []))
        run.run()
        put = [w for w in gh.writes if w[0] == "PUT"][0]
        self.assertTrue(put[2]["commit_message"].startswith("Agent: Merge train (GitHub Action)"))
        landed = [w for w in gh.writes if w[1] == "issues/1033/comments"]
        self.assertTrue(landed[0][2]["body"].startswith("**Merge train (GitHub Action):** Landed train #100"))
        md = run.summary_markdown()
        self.assertIn("### Landed", md)
        self.assertIn("train #100: #1, #2", md)
        self.assertIn("Full log", md)

    def test_summary_lists_eligible_and_held(self):
        p1, cs1 = approved_pr(1, sha("1"))
        p2 = pr(2, sha("2"), draft=True)
        gh = FakeGitHub([p1, p2], {1: cs1, 2: []}, checks={sha("1"): (green(), []), MAIN: (green(), [])})
        run = mt.Run(gh, None, log=lambda *a: None)
        run.run()
        md = run.summary_markdown(dry_run=True)
        self.assertIn("## Merge train (dry run)", md)
        self.assertIn("`main` at `%s`" % MAIN, md)
        self.assertIn("### Eligible\n\n- #1 at %s" % sha("1")[:12], md)
        self.assertIn("- #2: held: draft", md)

    def test_approvals_cannot_be_forged(self):
        h = sha("a")
        ok = LEAD + " Reviewed.\n\nOK to merge at " + h
        self.assertEqual(mt.latest_approval([comment(ok)])[0], h)
        forged = [
            comment(ok, login="mallory"),                      # another account
            comment(ok, login="github-actions[bot]"),          # GITHUB_TOKEN
            comment(ok, login="Copilot"),
            comment(ok, login="davidfernee"),                  # logins compare exactly
            comment(mt.ACTION_IDENTITY[0] + " " + ok),         # the Action quoting an approval
            comment(mt.SESSION_IDENTITY[0] + " " + ok),        # the session's merge worker
            comment(mt.ACTION_IDENTITY[0] + "\n" + ok),
            comment("> " + ok),                                # a quotation
            comment("Note: " + ok),                            # not at the start
            comment("**Claude (review session, other):** OK to merge at " + h),
        ]
        for c in forged:
            self.assertIsNone(mt.latest_approval([c]), c)
        # No name the tool writes under can ever read as the approver's.
        for prefix in mt.WORKER_PREFIXES:
            self.assertFalse(prefix.startswith(LEAD) or LEAD.startswith(prefix))

    def test_approval_must_name_the_head(self):
        # Without the local clone (which checks main-merges after an approval), the approval must
        # be of the pull request's exact head commit.
        for approved, eligible in ((sha("a"), True), (sha("b"), False), (sha("a")[:39] + "b", False)):
            p = pr(7, sha("a"))
            gh = FakeGitHub([p], {7: [comment(LEAD + " OK to merge at " + approved)]},
                            checks={sha("a"): (green(), [])})
            cand, why = mt.evaluate(gh, p, MAIN)
            self.assertEqual(cand is not None, eligible, why)
        # The Action's own comment carrying the head's sha approves nothing.
        p = pr(7, sha("a"))
        gh = FakeGitHub([p], {7: [comment(mt.WORKER_PREFIX + " OK to merge at " + sha("a"))]},
                        checks={sha("a"): (green(), [])})
        self.assertIn("no standing", mt.evaluate(gh, p, MAIN)[1])

    def test_report_once_counts_only_the_owner(self):
        gh = FakeGitHub()
        run = mt.Run(gh, None, log=lambda *a: None)
        marker = "<!-- merge-train-test:x -->"
        gh.comments_[1033] = [comment("planted " + marker, login="mallory")]
        run.report_once(marker, mt.WORKER_PREFIX + " something")
        run.report_once(marker, mt.WORKER_PREFIX + " something")
        posted = [w for w in gh.writes if w[1] == "issues/1033/comments"]
        self.assertEqual(len(posted), 1)
        self.assertTrue(posted[0][2]["body"].startswith("**Merge train (GitHub Action):**"))

    def own_run_on_main(self, gh, status, conclusion, path=SELF, run_id=4242):
        r = run_("merge-train", conclusion, status=status, run_id=run_id)
        runs, statuses = gh.checks_[MAIN]
        gh.checks_[MAIN] = (runs + [r], statuses)
        gh.runs.setdefault(MAIN, []).append({"id": run_id, "path": path, "event": "schedule",
                                             "head_sha": MAIN, "check_suite_id": suite_of(run_id)})

    def test_own_pending_run_does_not_shield_a_failure(self):
        # A train of one fails while this very run of the workflow is pending on its base: the
        # failure is still the member's. A job of another workflow with the same name is not set
        # aside, so then nobody is blamed (the base is not known good).
        red = green() + [{"name": "test (ubuntu-latest, gcc)", "status": "completed", "conclusion": "failure"}]
        for path, blamed in ((SELF, True), (".github/workflows/ci.yml", False)):
            gh, run = TrainHandling.setup(self, [3], (red[1:], []))
            self.own_run_on_main(gh, "in_progress", None, path=path)
            run.run()
            self.assertEqual(any(w[1] == "issues/3/comments" for w in gh.writes), blamed, path)
            self.assertIn(("PATCH", "pulls/100", {"state": "closed"}), gh.writes)

    def test_own_failed_run_does_not_make_main_red(self):
        for path, built in ((SELF, True), (".github/workflows/ci.yml", False)):
            p, cs = approved_pr(1, sha("1"))
            gh = FakeGitHub([p], {1: cs}, checks={sha("1"): (green(), []), MAIN: (green(), [])})
            self.own_run_on_main(gh, "completed", "failure", path=path)
            logs = []
            mt.Run(gh, None, log=logs.append).run()
            self.assertEqual(any("is red" in l for l in logs), not built, logs)
            self.assertEqual(any("train plan" in l for l in logs), built, logs)

    def test_failing_streak(self):
        f = lambda i, c, st="completed": {"id": i, "status": st, "conclusion": c}
        self.assertEqual(mt.failing_streak([]), 0)
        self.assertEqual(mt.failing_streak([f(3, "failure"), f(2, "failure"), f(1, "success")]), 2)
        self.assertEqual(mt.failing_streak([f(1, "failure"), f(3, "success"), f(2, "failure")]), 0)
        self.assertEqual(mt.failing_streak([f(4, None, "in_progress"), f(3, "failure")], 4), 1)
        self.assertEqual(mt.failing_streak([f(3, "cancelled"), f(2, "failure")]), 0)

    def test_failure_reported_once_after_a_streak(self):
        gh = FakeGitHub()
        run = mt.Run(gh, None, log=lambda *a: None)
        run.main_seen = MAIN
        prior = lambda n: [{"id": i, "path": SELF, "status": "completed", "conclusion": "failure"}
                           for i in range(1, n + 1)]
        gh.runs["x"] = prior(1)          # this would be the second failure in a row: not yet
        mt.report_action_failure(run, RuntimeError("gh api GET pulls failed: HTTP 502"))
        self.assertEqual(gh.writes, [])
        gh.runs["x"] = prior(2)          # the third: reported, once
        for _ in range(3):
            mt.report_action_failure(run, RuntimeError("gh api GET pulls failed: HTTP 502"))
        posted = [w for w in gh.writes if w[1] == "issues/1033/comments"]
        self.assertEqual(len(posted), 1)
        body = posted[0][2]["body"]
        self.assertTrue(body.startswith("**Merge train (GitHub Action):** The merge train workflow has failed 3 runs"))
        self.assertIn(mt.ACTION_FAILING_MARKER.format(sha=MAIN), body)


class OneWorkerAndPrivilege(unittest.TestCase):
    """S3: only the Action acts. B1: where the token can be reached, the tool regenerates nothing
    and runs no repository code; a prepared build is taken only after checks in pure git."""

    def main_exits(self, argv, env=None):
        import contextlib, io
        old = dict(os.environ)
        try:
            os.environ.pop("GITHUB_ACTIONS", None)
            os.environ.update(env or {})
            with contextlib.redirect_stderr(io.StringIO()) as err, self.assertRaises(SystemExit):
                mt.main(argv)
            return err.getvalue()
        finally:
            os.environ.clear()
            os.environ.update(old)

    def test_acting_needs_the_action(self):
        self.assertIn("only the GitHub Action acts", self.main_exits([]))
        self.assertIn("only the GitHub Action acts", self.main_exits(["--as-action", "--prebuilt", "x"]))
        self.assertIn("only the GitHub Action acts",
                      self.main_exits(["--prebuilt", "x"], {"GITHUB_ACTIONS": "true"}))
        self.assertIn("only with --prebuilt", self.main_exits(["--as-action"], {"GITHUB_ACTIONS": "true"}))
        self.assertIn("only with --prebuilt", self.main_exits(["--as-action", "--emergency-manual-run"],
                                                             {"GITHUB_ACTIONS": "true"}))
        self.assertIn("--prepare-dir only with --dry-run",
                      self.main_exits(["--prepare-dir", "x", "--emergency-manual-run"]))

    def captured_main(self, argv, env):
        seen = {}

        class FakeRun:
            def __init__(self, gh, repo_dir, **kw):
                seen.update(kw, gh=gh)
                self.events, self.main_seen = [], None

            def check_token_expiry(self):
                seen["checked_expiry"] = True

            def run(self):
                pass

            def summary_markdown(self, dry_run=False):
                return ""
        old_env, old_run, old_lock = dict(os.environ), mt.Run, mt.acquire_lock
        try:
            os.environ.update(env)
            mt.Run, mt.acquire_lock = FakeRun, (lambda d: None if False else open(os.devnull))
            self.assertEqual(mt.main(argv), 0)
        finally:
            mt.Run, mt.acquire_lock = old_run, old_lock
            os.environ.clear()
            os.environ.update(old_env)
            mt.use_identity(False)
        return seen

    def test_the_action_never_regenerates(self):
        seen = self.captured_main(["--as-action", "--prebuilt", "/nonexistent"], {"GITHUB_ACTIONS": "true"})
        self.assertEqual((seen["regen"], seen["prebuilt"]), (False, "/nonexistent"))
        self.assertTrue(seen["checked_expiry"])
        self.assertFalse(mt.Run(FakeGitHub(), None, regen=True, prebuilt="d").regen)
        # The emergency hand run behaves as before (it runs on the session's own machine).
        seen = self.captured_main(["--emergency-manual-run"], {})
        self.assertTrue(seen["regen"])

    def test_regenerators_get_no_token(self):
        recorded = []
        real = subprocess.run

        def spy(cmd, *a, **kw):
            recorded.append((cmd, kw.get("env")))
            if cmd[0] == "git":
                return real(cmd, *a, **kw)
            return subprocess.CompletedProcess(cmd, 0, "", "")
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        t = tmp.name
        git(t, "init", "-q", "-b", "main", t)
        git(t, "-c", "user.name=t", "-c", "user.email=t@e", "commit", "-q", "--allow-empty", "-m", "x")
        try:
            mt.subprocess.run = spy
            os.environ["GH_TOKEN"] = "secret-value"
            mt.regenerate(t, log=lambda *a: None)
        finally:
            mt.subprocess.run = real
            os.environ.pop("GH_TOKEN", None)
        children = [(c, e) for c, e in recorded if c[0] != "git"]
        self.assertTrue(children)
        for cmd, env in children:
            self.assertIsNotNone(env, cmd)
            self.assertFalse(set(env) & mt.TOKEN_ENV, cmd)

    def test_privileged_source_runs_no_repository_code(self):
        # merge_train.py's subprocesses are git and gh, except the regen step (make and the
        # generators). That step is reached only through regenerate(), which the privileged path
        # never calls (test_prepared_build_runs_only_git checks it end to end).
        import ast
        src = open(os.path.join(ROOT, "tools", "merge_train", "merge_train.py"), encoding="utf-8").read()
        tree = ast.parse(src)
        for fn in [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]:
            for call in [c for c in ast.walk(fn) if isinstance(c, ast.Call)]:
                f = call.func
                if isinstance(f, ast.Attribute) and f.attr in ("run", "Popen", "call", "check_output",
                                                               "check_call", "system") \
                        and isinstance(f.value, ast.Name) and f.value.id in ("subprocess", "os"):
                    arg = call.args[0] if call.args else None
                    first = arg.elts[0] if isinstance(arg, ast.List) and arg.elts else None
                    prog = first.value if isinstance(first, ast.Constant) else None
                    if fn.name == "regenerate":
                        continue
                    if fn.name == "_call":   # gh api: cmd = ["gh", "api", ...]
                        self.assertIn('["gh", "api"', ast.get_source_segment(src, fn))
                        continue
                    self.assertIn(prog, ("git", "gh"), "%s runs %s" % (fn.name, ast.dump(arg)[:80]))


class PreparedBuild(unittest.TestCase):
    """The Action's two jobs: the prepare job's hand-on, taken by the privileged job only if its
    merges, redone in pure git, have the same tree, and the regen commit changes only reports."""

    setUp, tearDown, members = LocalBuild.setUp, LocalBuild.tearDown, LocalBuild.members

    def prepare(self, ns=(1, 2), regen_files=(("docs/CONFORMANCE.md", "generated\n"),), tamper=None):
        d = os.path.join(self.tmp.name, "prepared")
        batch = self.members(list(ns))
        wt, merged, conflicts, _ = mt.build_train_locally(self.clone, self.main, batch,
                                                          log=lambda *a: None, regen=False)
        try:
            for k, v in (("user.name", "t"), ("user.email", "t@example.invalid")):
                git(wt, "config", k, v)
            if tamper:
                tamper(wt)
            note = None
            if regen_files:
                for name, text in regen_files:
                    os.makedirs(os.path.dirname(os.path.join(wt, name)) or wt, exist_ok=True)
                    with open(os.path.join(wt, name), "w") as f:
                        f.write(text)
                    git(wt, "add", name)
                git(wt, "commit", "-q", "-m", "regen")
                note = {"files": [n for n, _ in regen_files], "commit": "x"}
            plan = mt.write_prepared(d, wt, self.main, batch, merged, note)
        finally:
            git(self.clone, "worktree", "remove", "--force", wt)
        return d, plan

    def privileged(self, d, ns=(1, 2)):
        clone2 = os.path.join(self.tmp.name, "clone2")
        if not os.path.isdir(clone2):
            git(self.tmp.name, "clone", "-q", self.origin, clone2)
        gh = FakeGitHub(main=self.main)
        run = mt.Run(gh, clone2, log=lambda *a: None, regen=True, today="2026-12-01", prebuilt=d)
        run.candidates = lambda main_sha, only=None: self.members(list(ns))
        recorded, real = [], subprocess.run

        def spy(cmd, *a, **kw):
            recorded.append(list(cmd))
            return real(cmd, *a, **kw)
        mt.subprocess.run = spy
        try:
            run.build(self.main)
        finally:
            mt.subprocess.run = real
        return gh, run, recorded

    def branch(self):
        return git(self.origin, "for-each-ref", "--format=%(refname)", "refs/heads/train/")

    def test_prepared_build_runs_only_git(self):
        d, plan = self.prepare()
        self.assertIsNotNone(plan["regen"])
        gh, run, recorded = self.privileged(d)
        self.assertTrue(recorded)
        self.assertEqual({c[0] for c in recorded}, {"git"}, [c for c in recorded if c[0] != "git"])
        self.assertEqual(self.branch(), "refs/heads/train/2026-12-01-1")
        head = git(self.origin, "rev-parse", "train/2026-12-01-1")
        # Its own merges (not the prepare job's commits), then a regen commit with the report.
        self.assertNotEqual(head, plan["regen"])
        self.assertEqual(git(self.origin, "rev-parse", head + "^^{tree}"), git(self.clone, "rev-parse", plan["merged"] + "^{tree}"))
        self.assertEqual(git(self.origin, "show", head + ":docs/CONFORMANCE.md"), "generated")
        self.assertEqual(git(self.origin, "diff", "--name-only", head + "^", head), "docs/CONFORMANCE.md")
        self.assertIn(("POST", "pulls"), [(w[0], w[1]) for w in gh.writes])

    def test_without_a_regen_commit(self):
        d, plan = self.prepare(regen_files=())
        self.assertIsNone(plan["regen"])
        gh, run, _ = self.privileged(d)
        head = git(self.origin, "rev-parse", "train/2026-12-01-1")
        self.assertEqual(git(self.origin, "rev-parse", head + "^{tree}"), git(self.clone, "rev-parse", plan["merged"] + "^{tree}"))

    def rejected(self, d, ns=(1, 2), why=None):
        gh, run, _ = self.privileged(d, ns)
        self.assertEqual(self.branch(), "")
        self.assertNotIn(("POST", "pulls"), [(w[0], w[1]) for w in gh.writes])
        if why:
            reports = [w for w in gh.writes if w[1] == "issues/1033/comments"]
            self.assertEqual(len(reports), 1)
            self.assertIn(why, reports[0][2]["body"])
        return run

    def test_regen_touching_other_files_is_rejected(self):
        for files in ((("docs/CONFORMANCE.md", "g\n"), ("Makefile", "evil\n")),
                      (("a.txt", "changed\n"),)):
            d, _ = self.prepare(regen_files=files)
            self.rejected(d, why="not a generated report")

    def test_regen_as_symlink_is_rejected(self):
        d = os.path.join(self.tmp.name, "prepared")
        batch = self.members([1, 2])
        wt, merged, _, _ = mt.build_train_locally(self.clone, self.main, batch, log=lambda *a: None, regen=False)
        try:
            for k, v in (("user.name", "t"), ("user.email", "t@example.invalid")):
                git(wt, "config", k, v)
            os.makedirs(os.path.join(wt, "docs"))
            os.symlink("/etc/passwd", os.path.join(wt, "docs", "CONFORMANCE.md"))
            git(wt, "add", "docs/CONFORMANCE.md")
            git(wt, "commit", "-q", "-m", "regen")
            mt.write_prepared(d, wt, self.main, batch, merged, {"files": ["docs/CONFORMANCE.md"], "commit": "x"})
        finally:
            git(self.clone, "worktree", "remove", "--force", wt)
        self.rejected(d, why="mode `120000`")

    def test_tampered_merge_is_rejected(self):
        def tamper(wt):
            with open(os.path.join(wt, "b.txt"), "w") as f:
                f.write("tampered\n")
            git(wt, "commit", "-q", "-am", "sneak")
        d, _ = self.prepare(tamper=tamper)
        self.rejected(d, why="does not have this merge's tree")

    def test_plan_for_other_members_builds_nothing(self):
        d, _ = self.prepare(ns=(1,))
        run = self.rejected(d, ns=(1, 2))
        self.assertTrue(any(k == "idle" and "no prepared build" in t for k, t in run.events))

    def test_no_hand_on_builds_nothing(self):
        run = self.rejected(os.path.join(self.tmp.name, "missing"))
        self.assertTrue(any(k == "idle" for k, _ in run.events))

    def test_bundle_must_be_a_plain_bundle(self):
        d, _ = self.prepare()
        b = os.path.join(d, mt.BUNDLE_FILE)
        real = os.path.join(self.tmp.name, "real.bundle")
        os.rename(b, real)
        os.symlink(real, b)                                   # a symbolic link
        self.rejected(d, why="not a regular file")
        os.unlink(b)
        with open(b, "wb") as f:
            f.write(b"PACK not a bundle\n")                    # no bundle header
        self.rejected(d, why="no v2 or v3 git bundle header")
        old = mt.BUNDLE_MAX
        os.unlink(b)
        os.rename(real, b)
        try:
            mt.BUNDLE_MAX = 10                                # over the size cap
            self.rejected(d, why="larger than 10 bytes")
        finally:
            mt.BUNDLE_MAX = old
        # A plan that is a symbolic link, or too large, is no plan.
        plan = os.path.join(d, mt.PLAN_FILE)
        os.rename(plan, plan + ".real")
        os.symlink(plan + ".real", plan)
        self.assertIsNone(mt.load_prepared(d))

    def test_report_names_members_not_the_hand_on(self):
        d, _ = self.prepare(regen_files=(("docs/CONFORMANCE.md", "g\n"), ("x`<!-- y -->`\nz", "evil\n")))
        gh, run, _ = self.privileged(d)
        body = [w for w in gh.writes if w[1] == "issues/1033/comments"][0][2]["body"]
        self.assertIn(mt.PREPARED_REJECTED_MARKER.format(sha=self.main, members="1@%s,2@%s" % (
            self.heads[1][:12], self.heads[2][:12])), body)
        self.assertNotIn("<!-- y", body)
        self.assertEqual(body.count("<!--"), 1)
        self.assertIn("`x???--?y?--???z`", body)

    def test_malformed_plan_is_ignored(self):
        d, plan = self.prepare()
        for bad in ({}, dict(plan, main="x"), dict(plan, regen=5), dict(plan, batch=[[1, "zz"]]), []):
            with open(os.path.join(d, mt.PLAN_FILE), "w") as f:
                json.dump(bad, f)
            self.assertIsNone(mt.load_prepared(d), bad)


class PlainPaths(unittest.TestCase):
    """C2: the files the tool reads and writes in a merged worktree must not lead out of it."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.wt = os.path.join(self.tmp.name, "wt")
        self.out = os.path.join(self.tmp.name, "outside")
        os.makedirs(os.path.join(self.wt, "docs", "assurance"))
        os.makedirs(self.out)
        with open(os.path.join(self.wt, "CHANGELOG.md"), "w") as f:
            f.write("x\n")

    def test_plain_path(self):
        P = mt.plain_path
        self.assertTrue(P(self.wt, "CHANGELOG.md"))
        self.assertTrue(P(self.wt, "docs/assurance/new.json"))     # need not exist
        self.assertTrue(P(self.wt, "docs", "dir"))
        for bad in ("/etc/passwd", "../x", "docs/../CHANGELOG.md", "./CHANGELOG.md", ".git/config",
                    "docs//x", "", None, "a\\b"):
            self.assertFalse(P(self.wt, bad), bad)
        self.assertFalse(P(self.wt, "docs"))                       # a directory, not a file
        self.assertFalse(P(self.wt, "CHANGELOG.md", "dir"))
        self.assertFalse(P(self.wt, "CHANGELOG.md/x"))              # through a file
        os.symlink(self.out, os.path.join(self.wt, "changelog.d"))
        self.assertFalse(P(self.wt, "changelog.d", "dir"))
        self.assertFalse(P(self.wt, "changelog.d/pr-1.md"))
        os.symlink(os.path.join(self.out, "f"), os.path.join(self.wt, "docs", "assurance", "e.json"))
        self.assertFalse(P(self.wt, "docs/assurance/e.json"))

    def test_register_through_a_link_is_refused(self):
        reg = os.path.join(self.wt, mt.REGISTER)
        with open(os.path.join(self.out, "reg.json"), "w") as f:
            json.dump({"production_path": [{"path": "CHANGELOG.md"}]}, f)
        os.symlink(os.path.join(self.out, "reg.json"), reg)
        self.assertIsNone(mt.record_register_digests(self.wt, {"CHANGELOG.md"}))
        os.unlink(reg)
        with open(reg, "w") as f:
            json.dump({"production_path": [{"path": "secret"}, {"path": "/etc/hostname"}]}, f)
        os.symlink("/etc/hostname", os.path.join(self.wt, "secret"))
        self.assertIsNone(mt.record_register_digests(self.wt, {"secret"}))
        self.assertIsNone(mt.record_register_digests(self.wt, {"/etc/hostname"}))
        with open(reg) as f:
            self.assertNotIn("sha256", f.read())                    # nothing written

    def test_changelog_through_a_link_is_refused(self):
        os.symlink(self.out, os.path.join(self.wt, "changelog.d"))
        self.assertIsNone(mt.convert_legacy_changelog(self.wt, "HEAD", {"pr": 1}))
        self.assertEqual(os.listdir(self.out), [])


class TokenAndOrphans(unittest.TestCase):
    def test_parse_token_expiry(self):
        resp = "HTTP/2.0 200 OK\r\nGithub-Authentication-Token-Expiration: 2027-03-15 12:00:00 UTC\r\n\r\n{}"
        self.assertEqual(mt.parse_token_expiry(resp).isoformat(), "2027-03-15T12:00:00+00:00")
        self.assertEqual(mt.parse_token_expiry(
            "HTTP/2.0 200 OK\ngithub-authentication-token-expiration: 2027-03-15 12:00:00 +1100\n\n{}"
        ).isoformat(), "2027-03-15T12:00:00+11:00")
        self.assertIsNone(mt.parse_token_expiry("HTTP/2.0 200 OK\nx: y\n\n{\"github-authentication-token-expiration: 2027-01-01 00:00:00 UTC\"}"))
        with self.assertRaises(ValueError):
            mt.parse_token_expiry("HTTP/2.0 200 OK\ngithub-authentication-token-expiration: soon\n\n")

    def test_expiry_warning_once(self):
        import contextlib, io
        now = datetime.datetime(2027, 3, 5, tzinfo=datetime.timezone.utc)
        for expiry, warned in ((now + datetime.timedelta(days=10), True),
                               (now + datetime.timedelta(days=40), False), (None, False)):
            gh = FakeGitHub()
            gh.token_expiry = lambda e=expiry: e
            run = mt.Run(gh, None, log=lambda *a: None, now=now)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                run.check_token_expiry()
                run.check_token_expiry()
            self.assertEqual("::warning::" in out.getvalue(), warned)
            posted = [w for w in gh.writes if w[1] == "issues/1033/comments"]
            self.assertEqual(len(posted), 1 if warned else 0)

    def test_orphaned_train_branches_are_deleted(self):
        # Only branches the Action made (its trailer on the head commit), of the tool's own form,
        # and the head of no open pull request. Older and hand-run trains' branches stay (C1).
        action, session = sha("a"), sha("s")
        refs = [("train/2026-12-01-1", action),       # the open train
                ("train/2026-11-30-2", action),       # the Action's, orphaned: deleted
                ("train/2026-11-30-3", session),      # a hand-run train's: kept
                ("train/reports-at-6fffd736", action), ("train/2026-11-30-3x", action)]
        messages = {action: "Merge #1\n\nAgent: Merge train (GitHub Action)\n",
                    session: "Merge #1\n\nAgent: Claude (review session)\n"}
        for dry, want in ((False, "deleted"), (True, "would be deleted")):
            gh, run = TrainHandling.setup(self, [1], (green() + [
                {"name": "x", "status": "queued", "conclusion": None}], []))
            gh.dry_run = dry
            get_all, get = gh.get_all, gh.get

            def listing(path, **kw):
                if path == "git/matching-refs/heads/train":
                    return [{"ref": "refs/heads/" + r, "object": {"sha": h}} for r, h in refs]
                return get_all(path, **kw)

            def commit(path):
                if path.startswith("commits/") and path.count("/") == 1:
                    return {"commit": {"message": messages[path.split("/")[1]]}}
                return get(path)
            gh.get_all, gh.get = listing, commit
            run.run()
            deleted = [w[1] for w in gh.writes if w[0] == "DELETE"]
            self.assertEqual(deleted, ["git/refs/heads/train/2026-11-30-2"])
            notes = [t for k, t in run.events if k == "closed"]
            self.assertEqual(len(notes), 1)
            self.assertTrue(notes[0].endswith(want), notes)


class WorkflowPinned(unittest.TestCase):
    """S5: .github/workflows/merge-train.yml keeps the properties the security review relies on."""

    def setUp(self):
        import yaml
        self.path = os.path.join(ROOT, ".github", "workflows", "merge-train.yml")
        with open(self.path, encoding="utf-8") as f:
            self.text = f.read()
        self.wf = yaml.safe_load(self.text)
        self.jobs = self.wf["jobs"]

    def test_triggers(self):
        on = self.wf.get("on", self.wf.get(True))
        self.assertEqual(set(on), {"schedule", "workflow_dispatch"})
        code = "\n".join(l.split("#")[0] for l in self.text.splitlines())
        for bad in ("pull_request", "workflow_run", "push:", "issue_comment", "repository_dispatch"):
            self.assertNotIn(bad, code)
        self.assertEqual(self.wf["permissions"], {"contents": "read"})
        self.assertEqual(self.wf["concurrency"], {"group": "merge-train", "cancel-in-progress": False})

    def test_jobs(self):
        self.assertEqual(set(self.jobs), {"prepare", "train"})
        prep, train = self.jobs["prepare"], self.jobs["train"]
        for job in (prep, train):
            self.assertIn("github.ref == 'refs/heads/main'", job["if"])
            self.assertIn("github.repository == 'DavidFernee/Capstan'", job["if"])
            for step in job["steps"]:
                if str(step.get("uses", "")).startswith("actions/checkout@"):
                    self.assertIs(step["with"]["persist-credentials"], False)
                    self.assertNotIn("ref", step["with"])   # main's own commit
        self.assertNotIn("environment", prep)
        self.assertTrue(all(v == "read" for v in prep["permissions"].values()))
        self.assertEqual(train["environment"], "merge-train")
        self.assertEqual(train["needs"], "prepare")
        self.assertNotIn("permissions", train)   # the top level's contents: read
        self.assertEqual(train["env"], {"GIT_CONFIG_NOSYSTEM": "1", "GIT_LFS_SKIP_SMUDGE": "1"})
        run = [st["run"] for st in train["steps"] if "merge_train.py" in st.get("run", "")][0]
        self.assertLess(run.index("git config --global transfer.fsckObjects true"),
                        run.index("merge_train.py"))
        # No Actions cache anywhere (tests/supply/workflows.py checks every workflow).
        self.assertNotIn("actions/cache", self.text)

    def test_secrets_only_in_one_step(self):
        steps = [(name, s) for name in self.jobs for s in self.jobs[name]["steps"]]
        with_secret = [(n, s) for n, s in steps if "secrets." in repr(s)]
        self.assertEqual(len(with_secret), 1)
        name, step = with_secret[0]
        self.assertEqual(name, "train")
        self.assertEqual(step["env"]["GH_TOKEN"], "${{ secrets.MERGE_TRAIN_TOKEN }}")
        self.assertEqual(self.text.count("secrets."), 1)

    def test_privileged_job_runs_only_the_tool(self):
        # Nothing from the merged tree runs where the token is: no make, no repository script but
        # main's merge_train.py, and that with --as-action --prebuilt (never regenerating).
        runs = [s["run"] for s in self.jobs["train"]["steps"] if "run" in s]
        code = "\n".join(l for r in runs for l in r.splitlines() if not l.strip().startswith("#"))
        self.assertNotRegex(code, r"\bmake\b|\bbash\b|\./|scripts/|tests/|bin/capstan")
        self.assertEqual(code.count("tools/merge_train/merge_train.py"), 1)
        self.assertIn("--as-action --prebuilt", code)
        self.assertNotIn("--emergency-manual-run", self.text)
        # The prepare job, which runs the members' code, has no secret and acts only in a dry run.
        prep = "\n".join(s.get("run", "") for s in self.jobs["prepare"]["steps"])
        self.assertIn("--dry-run --as-action", prep)
        self.assertIn("--prepare-dir", prep)


if __name__ == "__main__":
    unittest.main(verbosity=1)
