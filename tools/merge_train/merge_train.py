#!/usr/bin/env python3
"""Merge train for DavidFernee/Capstan: batch approved, green pull requests and land them together.

GitHub's merge queue needs an organisation-owned repository, so this tool does the same job with
an ordinary pull request (the "train") that CI tests through `pull_request`. One run takes one
step and exits; the merge worker runs it each hour.

    python3 -I tools/merge_train/merge_train.py --dry-run    # print the plan; change nothing
    python3 -I tools/merge_train/merge_train.py              # act

Each run does the following:
  1. If a train pull request is open, look at its checks.
       pending        wait
       green          land it, provided main has not moved since the train was built, its head
                      is the commit the tool pushed, and every member is still eligible at the
                      same head. Otherwise close it and build again.
       failed         close it. A train of several halves: the first half rides next (bisect).
                      A train of one: the failure is that pull request's. Comment on it, and leave
                      it out until its head changes or the lead session approves it again.
       cancelled only re-run the cancelled jobs (at most twice), then wait.
     macOS jobs (of any workflow that main can run) that GitHub never started for want of a
     runner (cancelled, zero steps, annotated "not acquired by Runner of type hosted") are set
     aside: if everything else passed, the train lands, and its merge commit records the debt in
     a `Macos-Owed:` trailer. They are never a member's failure. While a debt (read from main's
     first-parent history) is open, or main's tip has macOS jobs never started or red, no train is
     built or landed (tend_macos): at most one landing is ever untested on macOS. On main's tip
     every workflow counts, whatever its event, except the measurement workflows in SET_ASIDE
     (seachest-entropy), whose runs are set aside only when positively identified (tip_scope).
     The same scope applies to the "main is red" check before a train is built.
  2. If no train is open (or one has just landed or closed), build the next: up to --batch eligible
     pull requests (default 6, at most 8), oldest approval first, each merged with --no-ff onto
     current main. One that
     conflicts is skipped, with one comment per head commit.

Eligible means everything the merge worker requires (see README.md). The tool talks to GitHub
only through `gh api` (REST), and never pushes to main, force-pushes, changes settings or deletes
any branch other than its own train/* branches.
"""
import argparse
import base64
import datetime
import fcntl
import fnmatch
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

REPO = "DavidFernee/Capstan"
OWNER_LOGIN = "DavidFernee"
COPILOT_LOGINS = ("Copilot", "copilot-swe-agent[bot]")
COORDINATION_ISSUE = 1033
# The approving session. Since 9 December 2026 David has one session doing all work on the
# repository and responsible for every merge (issue #25, continued in #1033), so its approval is the gate. An approval
# is still one comment per pull request naming the exact commit.
LEAD_PREFIX = "**Claude (review session):**"
WORKER_PREFIX = "**Claude (review session, merge train):**"
AGENT_TRAILER = "Agent: Claude (review session)"
BATCH = 6       # default train size
MAX_BATCH = 8
MAX_RERUNS = 2  # run_attempt limit for re-running cancelled jobs

EXCLUDED_FILES = frozenset({
    "lib/hol/kernel.cap", "lib/hol/replay.cap",
    "CLAUDE.md", "AGENTS.md", ".github/copilot-instructions.md",
})
EXCLUDED_PREFIXES = (".github/workflows/",)

AGENT_BODY = re.compile(r"^\s*\*\*(Claude|Codex|Copilot)\b[^*\n]*:\*\*")
# An approval is a line of its own (or the rest of the first line, after the lead's name) that says
# exactly "OK to merge at <full 40-hex sha>", optionally in backticks and with a final full stop.
# Text that merely mentions the phrase ("it will be OK to merge at ...") approves nothing.
APPROVAL = re.compile(r"^OK to merge at `?([0-9a-f]{40})`?\.?$", re.IGNORECASE)
APPROVAL_MENTION = re.compile(r"\bOK to merge at\s+`?[0-9a-f]{40}", re.IGNORECASE)
WITHDRAWAL = re.compile(r"\b(not OK to merge|withdraw\w*|revok\w*|approval (is )?void)\b",
                        re.IGNORECASE)
# Phrases that hold a pull request wherever they appear in its body or title.
HOLD_STRONG = re.compile(r"\b(do not merge|don'?t merge|not to merge|on hold|hold off)\b",
                         re.IGNORECASE)
# Words that hold it only as a marking: a label, a bracketed title prefix, or a status line.
HOLD_MARK = r"(proposed|for review|on hold|hold|wip|do not merge|don'?t merge|not to merge|draft)"
HOLD_LABEL = re.compile(HOLD_MARK, re.IGNORECASE)
HOLD_TITLE = re.compile(r"^\s*[\[(]\s*" + HOLD_MARK + r"\s*[\])]|^\s*" + HOLD_MARK + r"\s*:",
                        re.IGNORECASE)
HOLD_BODY_MARK = re.compile(
    r"(^|\n)\s*(\*\*)?\s*(status|merge)\s*:?\s*(\*\*)?\s*:?\s*[^\n]*\b" + HOLD_MARK + r"\b"
    r"|^\s*\*\*[^*\n]*:\*\*\s*(\*\*)?\s*" + HOLD_MARK + r"\b",
    re.IGNORECASE)
# David's own words (his account, without an agent's bold name at the start).
DAVID_HOLD = re.compile(r"\b(hold|wait|do not merge|don'?t merge|not yet|stop)\b", re.IGNORECASE)
DAVID_RELEASE = re.compile(r"\b(ok to merge|go ahead|merge it|release the hold|unhold)\b",
                           re.IGNORECASE)
TRAIN_MARKER = re.compile(r"<!-- merge-train-state: (\{.*?\}) -->")
FAILED_MARKER = "<!-- merge-train-failed:{sha} -->"
CONFLICT_MARKER = "<!-- merge-train-conflict:{sha}:{base} -->"
OK_CONCLUSIONS = frozenset({"success", "neutral", "skipped"})
REQUIRED_CHECKS = ("supply-chain",)  # proves the `ci` workflow ran on the commit


# ----------------------------------------------------------------------------------------------
# Pure decisions (tested in tests/unit/merge_train_tests.py)

def is_agent_body(body):
    return bool(AGENT_BODY.match(body or ""))


def is_agent_comment(body):
    return is_agent_body(body)


def touches_excluded(paths):
    """The paths of a pull request that only David may approve, sorted."""
    return sorted(p for p in paths if p in EXCLUDED_FILES or p.startswith(EXCLUDED_PREFIXES))


def hold_reason(pr, comments):
    """Why a pull request is held, or None. `comments` are its issue comments, oldest first."""
    if pr.get("draft"):
        return "draft"
    for label in pr.get("labels", []):
        if HOLD_LABEL.search(re.sub(r"[-_]+", " ", label.get("name", ""))):
            return "label '%s'" % label["name"]
    title, body = pr.get("title") or "", pr.get("body") or ""
    if HOLD_TITLE.search(title) or HOLD_STRONG.search(title):
        return "title marks it held"
    if HOLD_STRONG.search(body) or HOLD_BODY_MARK.search(body):
        return "body marks it held"
    held = False
    for c in comments:
        if c["user"]["login"] != OWNER_LOGIN or is_agent_comment(c.get("body")):
            continue
        text = c.get("body") or ""
        if DAVID_RELEASE.search(text):
            held = False
        elif DAVID_HOLD.search(text):
            held = True
    return "David asked to hold it" if held else None


def unfenced_lines(text):
    """The lines of a Markdown text outside fenced code blocks (``` or ~~~), stripped."""
    out, fence = [], None
    for line in (text or "").split("\n"):
        t = line.strip()
        m = re.match(r"(`{3,}|~{3,})", t)
        if fence is None and m:
            fence = m.group(1)
        elif fence is not None and t.startswith(fence[0] * len(fence)) and not t.strip(fence[0]):
            fence = None
        elif fence is None:
            out.append(t)
    return out


def approval_status(comments):
    """(the lead session's latest standing approval as (sha, created_at, comment), or None; why
    there is none, or None).

    Only comments from the owner's account that start with the lead session's name count, oldest
    first, and each replaces what the ones before it said:
    - one that matches WITHDRAWAL anywhere is a withdrawal, whatever else it says (so "Withdrawn:
      my OK to merge at <sha>" withdraws). This stays broad: a narrower pattern could let a real
      withdrawal through, and a false withdrawal only holds a pull request, with its reason shown;
    - one with an anchored approval line (APPROVAL: the rest of its first line after the lead's
      name, or a later line, exactly "OK to merge at <sha>", outside fenced code blocks) approves
      that sha (the last such line);
    - one that names "OK to merge at <sha>" only in another form approves nothing and cancels any
      earlier approval, so an older approval never stands in for a newer one written wrongly.
    Lines in fenced code blocks are ignored."""
    found, why = None, None
    for c in comments:
        if c["user"]["login"] != OWNER_LOGIN:
            continue
        body = (c.get("body") or "").lstrip()
        if not body.startswith(LEAD_PREFIX):
            continue
        cid = c.get("id", "?")
        if WITHDRAWAL.search(body):
            found, why = None, "withdrawn by comment %s" % cid
            continue
        lines = unfenced_lines(body[len(LEAD_PREFIX):])
        shas = [m.group(1) for m in map(APPROVAL.match, lines) if m]
        if shas:
            found, why = (shas[-1].lower(), c["created_at"], c), None
        elif any(APPROVAL_MENTION.search(l) for l in lines):
            found, why = None, "approval not in the anchored form (comment %s)" % cid
    return found, why


def latest_approval(comments):
    """The lead session's latest standing approval: (sha, created_at, comment) or None
    (approval_status says why)."""
    return approval_status(comments)[0]


def failure_marked(comments, head_sha, approved_at):
    """True if this tool recorded a train failure for head_sha after the latest approval."""
    marker = FAILED_MARKER.format(sha=head_sha)
    return any(marker in (c.get("body") or "") and c["created_at"] > approved_at
               and c["user"]["login"] == OWNER_LOGIN for c in comments)


# A train must pass `ci` on every platform: ordinary pull requests may test only one (#740), trains
# test all. A platform's gate job is `test (<os>, <cc>)`; its test jobs are `test (<os>, <cc>, <shard>)`.
# Since 20 December 2026 a train runs exactly what the nightly runs (David: "We're not to make the
# nightly red again"): ci.yml gives trains the nightly's full run, `tests/run.sh --full`. Since 25
# December 2026 that run is sharded too: linux1 to linux5 on each Linux platform and macos1 to
# macos3 on macOS (tests/run.sh, shard_parts; each family is the whole full run). A train lands
# only when every one of those jobs passed on its exact head (full_suite_state); no capacity rule
# waives them.
TRAIN_PLATFORMS = ("ubuntu-latest, gcc", "ubuntu-latest, clang", "macos-latest, clang")
# ci.yml's full-run shards on each platform, which trains and the nightly use (a test compares them
# with ci.yml's matrix and excludes).
LINUX_TRAIN_SHARDS = ("linux1", "linux2", "linux3", "linux4", "linux5")
MACOS_TRAIN_SHARDS = ("macos1", "macos2", "macos3")
TRAIN_SHARDS = {"ubuntu-latest, gcc": LINUX_TRAIN_SHARDS, "ubuntu-latest, clang": LINUX_TRAIN_SHARDS,
                "macos-latest, clang": MACOS_TRAIN_SHARDS}
PUSH_SHARDS = ("hol", "hol2", "native", "rest", "rest2")  # ci.yml's other shard matrix: pushes to main, pull requests
FULL_SUITE_JOBS = tuple("test (%s, %s)" % (p, s) for p in TRAIN_PLATFORMS for s in TRAIN_SHARDS[p])


# How an attempt of a full-suite job may end without the train failing: success, or cancelled (a
# cancelled attempt never finished, so a later attempt may supersede it). Any other conclusion on
# any attempt (failure, timed_out, action_required, neutral, stale, startup_failure...) is final for
# that head: decision 18 forbids landing a commit whose full suite failed once and then passed on a
# re-run.
FULL_SUITE_SUPERSEDABLE = ("cancelled",)


def full_suite_state(attempts):
    """How the nightly's jobs stand on a train's commit. attempts: every check run of the commit,
    every attempt included (GitHub's filter=all, GitHub.check_attempts), not only the latest of
    each name; and not effective_runs, so a macOS job GitHub never started is not waived here.

    'red' if any attempt of any of FULL_SUITE_JOBS completed with a conclusion other than
    success, cancelled or skipped: a later success never supersedes it. Else 'skipped' if any
    attempt was skipped (it did not run the suite; only a cancelled attempt may be superseded, so
    the train is closed, not waited for). Else 'missing' if a job has no attempt at all; else, by
    the latest attempt (highest id) of each job, 'pending' if one has not completed, 'cancelled'
    if one was cancelled, and 'green' only when the latest attempt of every job succeeded."""
    by_name = {}
    for r in attempts:
        if r.get("name") in FULL_SUITE_JOBS:
            by_name.setdefault(r["name"], []).append(r)
    every = [r for rs in by_name.values() for r in rs]
    if any(r.get("status") == "completed"
           and r.get("conclusion") not in ("success", "skipped") + FULL_SUITE_SUPERSEDABLE for r in every):
        return "red"
    if any(r.get("status") == "completed" and r.get("conclusion") == "skipped" for r in every):
        return "skipped"
    if any(name not in by_name for name in FULL_SUITE_JOBS):
        return "missing"
    states = []
    for name in FULL_SUITE_JOBS:
        r = max(by_name[name], key=lambda x: x.get("id") or 0)
        if r.get("status") != "completed":
            states.append("pending")
        elif r.get("conclusion") == "success":
            states.append("green")
        else:
            states.append("cancelled")
    for st in ("pending", "cancelled"):
        if st in states:
            return st
    return "green"


def full_suite_failures(attempts):
    """The full-suite attempts that make full_suite_state 'red', as failing_checks writes them."""
    return sorted(set("%s (%s)" % (r["name"], r.get("conclusion"))
                  for r in attempts
                  if r.get("name") in FULL_SUITE_JOBS and r.get("status") == "completed"
                  and r.get("conclusion") not in ("success", "skipped") + FULL_SUITE_SUPERSEDABLE))


def missing_train_platforms(check_runs):
    """The platforms whose `ci` test jobs are absent from a train's checks: each platform needs
    its full-suite job itself. A gate job (`test (<os>, <cc>)`) no longer stands in for it, since a
    gate passes whenever the jobs it waits for passed, whatever they ran."""
    # A skipped job did not test its platform, so it does not count as present.
    names = {r["name"] for r in check_runs if r.get("conclusion") != "skipped"}
    return [p for p in TRAIN_PLATFORMS
            if not all("test (%s, %s)" % (p, s) in names for s in TRAIN_SHARDS[p])]


def checks_state(check_runs, statuses, required=REQUIRED_CHECKS):
    """'green', 'pending', 'red', 'cancelled' (only cancelled failures) or 'missing'."""
    names = {r["name"] for r in check_runs}
    if not check_runs or any(n not in names for n in required):
        return "missing"
    if any(r["status"] != "completed" for r in check_runs):
        return "pending"
    if any(s["state"] == "pending" for s in statuses):
        return "pending"
    bad = [r for r in check_runs if r["conclusion"] not in OK_CONCLUSIONS]
    bad_status = [s for s in statuses if s["state"] in ("failure", "error")]
    if not bad and not bad_status:
        return "green"
    if not bad_status and all(r["conclusion"] == "cancelled" for r in bad):
        return "cancelled"
    return "red"


# macOS capacity (David, 10 December 2026). GitHub sometimes never starts a macOS job: no hosted
# runner acquires it, it ends `cancelled` with zero steps, and its check run carries the annotation
# below. A train may land when the only jobs that did not pass are such macOS jobs (of any
# workflow) and every Linux job and every other check passed on the train's commit; macOS then runs
# on `main` (ci's push run, and a dispatch of any other such workflow), where the tool re-runs those jobs if capacity cancels them again and reports a
# red macOS result on the coordination issue. Such a cancellation is never a member's failure.
CAPACITY_ANNOTATION = "The job was not acquired by Runner of type hosted even after multiple attempts"
SHARD_JOB = re.compile(r"test \(([^,()]+), ([^,()]+), ([^,()]+)\)")
GATE_JOB = re.compile(r"test \(([^,()]+), ([^,()]+)\)")      # one per platform; fails unless every shard passed
# Any job of any workflow whose matrix puts it on macOS, e.g. `test (macos-latest, clang, hol)` or
# anchor-smoke's `anchor (macos-latest, clang)`. The name only decides which jobs to ask the API
# about; the evidence (is_capacity_cancelled) decides.
MACOS_JOB = re.compile(r"[^()]*\((macos-[^,()]+)(, [^,()]+)*\)")
MAX_DISPATCHES = 2     # workflow_dispatch attempts per workflow per untested landing
# An untested landing (a train landed past macOS jobs GitHub never started) owes a macOS run on
# `main` of each workflow concerned. The debt is recorded in the landing merge commit itself, as a
# trailer written by the same API call that merges (`Macos-Owed: ci.yml, anchor-smoke.yml`), so it
# cannot be lost or edited (main is protected). Open debts are read from main's first-parent
# history; comments on the coordination issue only report. While a debt is open no train is built
# or landed, so at most one landing is ever untested on macOS.
OWED_TRAILER = "Macos-Owed"
OWED_LINE = re.compile(r"^%s:(.*)$" % OWED_TRAILER, re.M)
# `Macos-Owed: ci.yml[test (macos-latest, clang, rest); test (macos-latest, clang, hol)], ...`:
# each workflow with the names of the jobs waived, so a run with a shrunk matrix cannot pay.
OWED_ITEM = re.compile(r"([A-Za-z0-9][A-Za-z0-9._-]*\.ya?ml)\[([^\[\];\n]+(?:; [^\[\];\n]+)*)\]")
JOB_NAME_OK = re.compile(r"[^\[\];\n]+")
TRAIN_TITLE = re.compile(r"Merge train #(\d+): ")
HISTORY_PAGES = 20     # pages of 100 commits read to find the latest train landing on main
PUSH_RUN_GRACE = datetime.timedelta(hours=2)   # then a missing push run is dispatched instead
MACOS_RED_MARKER = "<!-- merge-train-macos-red:{sha}:{what} -->"
MACOS_UNRUN_MARKER = "<!-- merge-train-macos-unrun:{sha}:{what} -->"
MACOS_DISPATCH_FAILED_MARKER = "<!-- merge-train-macos-dispatch-failed:{sha}:{path} -->"
MACOS_RERUN_FAILED_MARKER = "<!-- merge-train-macos-rerun-failed:{sha}:{what} -->"
MACOS_DEBT_UNREADABLE_MARKER = "<!-- merge-train-macos-debt-unreadable:{sha} -->"
# main's tip: the workflow-run listing could not be read ("listing"), or a never-started macOS job
# could not be identified and was not re-run ("unidentified").
MACOS_TIP_UNCLASSIFIED_MARKER = "<!-- merge-train-macos-tip-unclassified:{sha}:{what} -->"
TIP_RUNS_LIMIT = 3000  # workflow runs read for one commit; past it, unlisted runs are kept


def _branch_matches(patterns, branch="main"):
    """Whether a GitHub branch filter list matches branch; None if it uses a form this does not
    handle (negation, '+'), so the caller treats the workflow as unknown."""
    if not isinstance(patterns, list) or not all(isinstance(p, str) for p in patterns):
        return None
    if any(p.startswith("!") or "+" in p for p in patterns):
        return None
    # GitHub's '*' does not match '/', '**' does; 'main' has no '/', so fnmatch's rules agree.
    return any(fnmatch.fnmatchcase(branch, p) for p in patterns)


def workflow_triggers(text):
    """(runs on every push to main, has workflow_dispatch) from a workflow file, or None if it
    cannot be read with certainty (then nothing of it is waived). Parsed as YAML (PyYAML).

    Push-on-main: a `push` trigger with no `paths`/`paths-ignore` filter, not for tags only, and
    either no branch filter, a `branches` list matching `main`, or a `branches-ignore` list that
    does not."""
    try:
        import yaml
    except ImportError:
        return None
    try:
        data = yaml.safe_load(text or "")
    except Exception:   # any parse error: unknown
        return None
    if not isinstance(data, dict):
        return None
    on = data["on"] if "on" in data else data.get(True)   # YAML 1.1 reads a bare `on` as true
    if isinstance(on, str):
        on = {on: None}
    elif isinstance(on, list) and all(isinstance(x, str) for x in on):
        on = {x: None for x in on}
    elif not isinstance(on, dict):
        return None
    dispatch = "workflow_dispatch" in on
    if "push" not in on:
        return False, dispatch
    push = on["push"] if on["push"] is not None else {}
    if not isinstance(push, dict):
        return None
    if "paths" in push or "paths-ignore" in push:
        return False, dispatch
    branches, ignore = push.get("branches"), push.get("branches-ignore")
    if branches is not None and ignore is not None:
        return None
    if branches is None and ignore is None:
        # Tags only (or tags-ignore only): branch pushes do not run it.
        return ("tags" not in push and "tags-ignore" not in push), dispatch
    if branches is not None:
        m = _branch_matches(branches)
        return (None if m is None else (m, dispatch))
    m = _branch_matches(ignore)
    return None if m is None else (not m, dispatch)


# Measurement workflows whose runs on main's tip are not a verdict on main's code: the weekly
# SP 800-90B assessment of candidate noise sources (its statistical tests can fail on a runner's
# hardware whatever the code). Their red or never-started jobs neither hold the macOS hold nor stop
# a train being built, and are never re-run. Every other workflow counts, including one not known
# here (release.yml runs the full suite on macOS at tag time). Adding a workflow here is a
# deliberate change: a test pins this set against .github/workflows/.
SET_ASIDE = frozenset({".github/workflows/seachest-entropy.yml"})
ACTIONS_RUN = re.compile(r"/actions/runs/(\d+)/")


def is_macos_job(job):
    return any(str(l).startswith("macos") for l in (job or {}).get("labels") or [])


def macos_jobs_result(run, jobs):
    """How the macOS jobs of one workflow run stand: ('green' | 'pending' | 'red' | 'cancelled' |
    'absent', the jobs concerned). Green needs every macOS job to have concluded `success`: a
    skipped job did not test macOS, so it counts with the cancelled ones (re-run, re-dispatch)."""
    mac = [j for j in jobs if is_macos_job(j)]
    if not mac:
        return ("pending" if (run or {}).get("status") != "completed" else "absent"), []
    if any(j.get("status") != "completed" for j in mac):
        return "pending", [j for j in mac if j.get("status") != "completed"]
    bad = [j for j in mac if j.get("conclusion") != "success"]
    if not bad:
        return "green", []
    real = [j for j in bad if j.get("conclusion") not in ("cancelled", "skipped")]
    return ("red", real) if real else ("cancelled", bad)


def format_owed(waived_jobs):
    """The `Macos-Owed:` trailer value for {workflow path: [waived job names]}."""
    return ", ".join("%s[%s]" % (os.path.basename(p), "; ".join(sorted(set(n))))
                     for p, n in sorted(waived_jobs.items()))


def parse_owed(message):
    """({workflow path: sorted waived job names}, error) from a commit message's `Macos-Owed:`
    trailers. Anything that is not exactly the form format_owed writes is an error."""
    out = {}
    for m in OWED_LINE.finditer(message or ""):
        value = m.group(1).strip()
        items = OWED_ITEM.findall(value)
        if not items or ", ".join("%s[%s]" % it for it in items) != value:
            return {}, "malformed %s trailer: %r" % (OWED_TRAILER, m.group(0)[:200])
        for f, names in items:
            out.setdefault(".github/workflows/" + f, set()).update(names.split("; "))
    return {p: sorted(n) for p, n in out.items()}, None


def train_merge_message(n, members, owed=None):
    """(title, message) of the merge commit the tool makes when it lands train #n. The tool trusts
    a `Macos-Owed:` trailer only on a commit of exactly this shape (and see Run.trusted_train)."""
    title = "Merge train #%d: %s" % (n, ", ".join("#%d" % m["pr"] for m in members))
    message = "%s\n\nMembers:\n%s" % (AGENT_TRAILER, "\n".join(
        "#%d at %s" % (m["pr"], m["sha"]) for m in members))
    if owed:
        message += "\n\n%s: %s" % (OWED_TRAILER, format_owed(owed))
    return title, message


def looks_like_train_merge(commit):
    """The train number if a commit's message has the shape train_merge_message writes and it has
    two parents; else None. (Run.trusted_train also checks the pull request.)"""
    msg = (commit.get("commit") or {}).get("message") or ""
    title, _, rest = msg.partition("\n\n")
    m = TRAIN_TITLE.match(title)
    if not m or len(commit.get("parents") or []) != 2:
        return None
    lines = rest.split("\n")
    if not lines or lines[0] != AGENT_TRAILER or lines[1:3] != ["", "Members:"]:
        return None
    return int(m.group(1))


def first_parent_line(commits, tip):
    """main's first-parent line from tip, oldest last, as far as the commits given reach."""
    by_sha = {c["sha"]: c for c in commits}
    line, cur = [], tip
    while cur in by_sha and len(line) < len(by_sha):
        line.append(by_sha[cur])
        parents = by_sha[cur].get("parents") or []
        cur = parents[0]["sha"] if parents else None
    return line


def job_id(check_run):
    """The Actions job behind a check run (its id, which the details URL repeats)."""
    m = re.search(r"/job/(\d+)", check_run.get("details_url") or "")
    return int(m.group(1)) if m else check_run.get("id")


def capacity_candidate(check_run):
    """Worth asking the API about: a finished, cancelled macOS job of any workflow. The
    per-platform `ci` gates run on Linux and are never candidates."""
    name = check_run.get("name") or ""
    return (MACOS_JOB.fullmatch(name) is not None and GATE_JOB.fullmatch(name) is None
            and check_run.get("status") == "completed" and check_run.get("conclusion") == "cancelled")


def is_capacity_cancelled(check_run, job, annotations):
    """True only if GitHub never started this macOS job for want of a runner: cancelled, no
    runner, zero steps, macOS labels, and the 'not acquired' annotation. A job cancelled by hand or
    superseded after it started has steps or a runner; one that failed is not cancelled."""
    if not capacity_candidate(check_run) or not isinstance(job, dict):
        return False
    if job.get("status") != "completed" or job.get("conclusion") != "cancelled":
        return False
    if job.get("steps") != [] or job.get("runner_name"):
        return False
    if not any(str(l).startswith("macos") for l in job.get("labels") or []):
        return False
    return any(CAPACITY_ANNOTATION in (a.get("message") or "") for a in annotations or [])


def effective_runs(check_runs, capacity_ids):
    """The check runs as the train judges them: (runs, waived job names).

    Capacity-cancelled macOS jobs (ids in capacity_ids) are left out and named in waived.
    The per-platform gates `test (<os>, <cc>)` fail (or are cancelled with the gate matrix)
    whenever any shard did not pass, so when every shard that did not pass was cancelled, a failed
    or cancelled gate says nothing of its own: it is dropped if every such shard was a capacity
    cancellation, and counts as cancelled otherwise (a job cancelled by hand is re-run, never
    landed and never blamed). A shard that failed keeps every gate as it is."""
    shards = [r for r in check_runs if SHARD_JOB.fullmatch(r.get("name") or "")]
    bad = [r for r in shards if r.get("status") == "completed" and r.get("conclusion") not in OK_CONCLUSIONS]
    cap = [r for r in check_runs if r.get("id") in capacity_ids and capacity_candidate(r)]
    explained = (bad and all(r.get("status") == "completed" for r in shards)
                 and all(r["conclusion"] == "cancelled" for r in bad))
    only_capacity = explained and all(any(r is c for c in cap) for r in bad)
    out = []
    for r in check_runs:
        if any(r is c for c in cap):
            continue
        if (explained and GATE_JOB.fullmatch(r.get("name") or "") and r.get("status") == "completed"
                and r.get("conclusion") in ("failure", "cancelled")):
            if not only_capacity:
                out.append(dict(r, conclusion="cancelled"))
            continue
        out.append(r)
    return out, sorted(r["name"] for r in cap)


def macos_failures(check_runs):
    """macOS jobs (not the per-platform gates, which fail for any shard) that ran and did not pass."""
    return sorted("%s (%s)" % (r["name"], r["conclusion"]) for r in check_runs
                  if "(macos-" in (r.get("name") or "") and not GATE_JOB.fullmatch(r["name"])
                  and r.get("status") == "completed"
                  and r.get("conclusion") not in OK_CONCLUSIONS | {"cancelled"})


def failing_checks(check_runs, statuses):
    out = ["%s (%s)" % (r["name"], r["conclusion"]) for r in check_runs
           if r.get("status") == "completed" and r["conclusion"] not in OK_CONCLUSIONS]
    out += ["%s (%s)" % (s["context"], s["state"]) for s in statuses
            if s["state"] in ("failure", "error")]
    return sorted(set(out))


def order_candidates(cands):
    return sorted(cands, key=lambda c: (c["approved_at"], c["pr"]))


def bisect_half(members):
    """The half of a failed train that rides next."""
    return members[:max(1, len(members) // 2)]


def encode_state(state):
    return "<!-- merge-train-state: %s -->" % json.dumps(state, sort_keys=True, separators=(",", ":"))


def decode_state(body):
    m = TRAIN_MARKER.search(body or "")
    return json.loads(m.group(1)) if m else None


def train_branch(date, existing_refs):
    """train/<date>-<n>, n one more than the highest already used that day."""
    used = [int(m.group(1)) for r in existing_refs
            for m in [re.fullmatch(r"train/%s-(\d+)" % re.escape(date), r)] if m]
    return "train/%s-%d" % (date, max(used, default=0) + 1)


def train_action(state, pr_head, main_sha, checks, members_ok):
    """What to do with an open train pull request.

    Returns 'wait', 'rerun', 'land', 'rebuild' (close it and build afresh) or 'failed'."""
    if state is None or pr_head != state.get("head"):
        return "rebuild"
    if checks in ("pending", "missing"):
        return "wait"
    if checks == "cancelled":
        return "rerun"
    if checks == "red":
        return "failed"
    if main_sha != state["base"] or not members_ok:
        return "rebuild"
    return "land"


def conflict_entry(c):
    """'#N' for a bare number, or '#N (`a`, `b`)' with the files it conflicted in."""
    if isinstance(c, int):
        return "#%d" % c
    files = c.get("conflict_files") or []
    return "#%d" % c["pr"] + (" (%s)" % ", ".join("`%s`" % f for f in files) if files else "")


def conflict_tally(conflicts):
    """[(file, count)], most frequent first: which shared files still cause conflicts."""
    counts = {}
    for c in conflicts:
        for f in (c.get("conflict_files") or []) if isinstance(c, dict) else []:
            counts[f] = counts.get(f, 0) + 1
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))


def train_body(state, members, regen_note, conflicts, skipped_note=""):
    lines = [WORKER_PREFIX + " Merge train `%s`, built on `main` at `%s`. **Do not merge by hand**: "
             "the merge train tool lands it when every check here has passed and `main` has not "
             "moved." % (state["branch"], state["base"]), ""]
    if state.get("bisect_of"):
        lines += ["This is a bisection of train #%d, which failed: it carries the first half of "
                  "that train's pull requests." % state["bisect_of"], ""]
    lines += ["| pull request | approved at | merged here |", "|---|---|---|"]
    for m in members:
        lines.append("| #%d %s | `%s` | `%s` |" % (m["pr"], m["title"].replace("|", "\\|"),
                                                   m["approved"], m["sha"]))
    lines.append("")
    lines.append("Each row is merged with `--no-ff` in this order. Landing this pull request lands "
                 "each of them: GitHub marks a pull request merged once its head commit is on "
                 "`main`.")
    moved = [m for m in members if m.get("changelog_fragment")]
    if moved:
        lines += ["", "Changelog entries added to `CHANGELOG.md` by pull requests written before "
                  "changelog fragments were moved, unchanged, to " + ", ".join(
                      "`%s` (#%d)" % (m["changelog_fragment"], m["pr"]) for m in moved) + "."]
    rep = [m for m in members if m.get("reports_regenerated")]
    if rep:
        lines += ["", "Generated reports that a member conflicted on were left to the regeneration "
                  "commit: " + "; ".join("#%d: %s" % (m["pr"], ", ".join("`%s`" % f for f in m["reports_regenerated"]))
                                          for m in rep) + "."]
    reg = [m for m in members if m.get("register_recorded") is not None]
    if reg:
        lines += ["", "Pull requests written before per-file boundary digests bumped the old shared "
                  "`baseline_commit` of `%s`; their merges take `main`'s register and record the "
                  "digests of the evidence files each changed: " % REGISTER + "; ".join(
                      "#%d: %s" % (m["pr"], ", ".join("`%s`" % p for p in m["register_recorded"]) or "none")
                      for m in reg) + "."]
    unioned = [m["pr"] for m in members if m.get("union")]
    if unioned:
        lines += ["", "`CHANGELOG.md` conflicted for %s; both sides were kept (entries are only ever "
                  "added), as CLAUDE.md asks." % ", ".join("#%d" % p for p in unioned)]
    if regen_note:
        lines += ["", "**Regenerated files** (a separate commit, `%s`): %s" % (
            regen_note["commit"], ", ".join("`%s`" % f for f in regen_note["files"]))]
    if conflicts:
        lines += ["", "Left out because they conflict with `main` or with a pull request ahead of "
                  "them: " + "; ".join(conflict_entry(c) for c in conflicts) + "."]
        tally = conflict_tally(conflicts)
        if tally:
            lines += ["", "Conflicts by file: " + ", ".join("`%s` %d" % kv for kv in tally) + "."]
    if skipped_note:
        lines += ["", skipped_note]
    lines += ["", encode_state(state), "", "---", "_Generated by [Claude Code](https://claude.ai/code)_"]
    return "\n".join(lines)


# ----------------------------------------------------------------------------------------------
# GitHub REST through gh

class GitHub:
    def __init__(self, repo=REPO, dry_run=False, log=print):
        self.repo, self.dry_run, self.log = repo, dry_run, log

    def _call(self, method, path, body=None):
        cmd = ["gh", "api", "-X", method, path, "-H", "Accept: application/vnd.github+json"]
        if body is not None:
            cmd += ["--input", "-"]
        r = subprocess.run(cmd, input=json.dumps(body) if body is not None else None,
                           capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError("gh api %s %s failed: %s" % (method, path, (r.stderr or r.stdout).strip()[:500]))
        return json.loads(r.stdout) if r.stdout.strip() else None

    def get(self, path):
        return self._call("GET", "repos/%s/%s" % (self.repo, path))

    def get_all(self, path, key=None, limit=3000):
        out, page = [], 1
        sep = "&" if "?" in path else "?"
        while len(out) < limit:
            data = self.get("%s%sper_page=100&page=%d" % (path, sep, page))
            items = data[key] if key else data
            out += items
            if len(items) < 100:
                break
            page += 1
        return out

    def write(self, method, path, body=None, what=""):
        if self.dry_run:
            self.log("  [dry run] would %s %s%s" % (method, path, (": " + what) if what else ""))
            return None
        return self._call(method, "repos/%s/%s" % (self.repo, path), body)

    # Convenience
    def comments(self, n):
        return self.get_all("issues/%d/comments" % n)

    def checks(self, sha):
        runs = self.get_all("commits/%s/check-runs" % sha, key="check_runs")
        statuses = self.get("commits/%s/status" % sha).get("statuses", [])
        return runs, statuses

    def check_attempts(self, sha):
        """Every check run of a commit, re-run attempts included: GitHub's default (filter=latest)
        gives only the latest of each name, which would hide a failure that a re-run turned green."""
        return self.get_all("commits/%s/check-runs?filter=all" % sha, key="check_runs")

    def is_ancestor(self, ancestor, descendant):
        if ancestor == descendant:
            return True
        st = self.get("compare/%s...%s" % (ancestor, descendant))["status"]
        return st in ("ahead", "identical")

    def comment(self, n, body):
        return self.write("POST", "issues/%d/comments" % n, {"body": body}, "comment on #%d" % n)


def capacity_cancelled(gh, check_runs):
    """({check run id: Actions job} for the capacity-cancelled macOS jobs, [errors]).

    Asks the API only about cancelled macOS jobs. A lookup that fails is an error, so
    that the caller neither lands nor blames on a guess."""
    found, errors = {}, []
    for r in check_runs:
        if not capacity_candidate(r):
            continue
        try:
            job = gh.get("actions/jobs/%d" % job_id(r))
            notes = gh.get("check-runs/%d/annotations" % r["id"])
        except (RuntimeError, KeyError, TypeError, ValueError) as e:
            errors.append("%s: %s" % (r["name"], e))
            continue
        if is_capacity_cancelled(r, job, notes):
            found[r["id"]] = job
    return found, errors


def merge_is_clean(repo_dir, commit, p1, p2):
    """commit (parents p1, p2) is exactly the merge git would make, apart from keeping both
    sides of a CHANGELOG.md conflict."""
    r = subprocess.run(["git", "-C", repo_dir, "merge-tree", "--write-tree", "--name-only", p1, p2],
                       capture_output=True, text=True)
    lines = r.stdout.splitlines()
    if not lines:
        return False
    tree = lines[0].strip()
    actual = git(repo_dir, "rev-parse", commit + "^{tree}").stdout.strip()
    if r.returncode == 0:
        return tree == actual
    # The conflicted paths come before the first blank line; informational messages follow it.
    names = []
    for line in lines[1:]:
        if not line.strip():
            break
        names.append(line)
    conflicted = [l for l in names if not l.startswith(" ")]
    if r.returncode != 1 or set(conflicted) != {"CHANGELOG.md"}:
        return False
    differ = git(repo_dir, "diff", "--name-only", tree, actual).stdout.split()
    if differ not in ([], ["CHANGELOG.md"]):
        return False
    merged = git(repo_dir, "show", tree + ":CHANGELOG.md").stdout.splitlines()
    kept = [l for l in merged if not re.match(r"^(<{7}|={7}|>{7})( |$)", l)]
    return kept == git(repo_dir, "show", commit + ":CHANGELOG.md").stdout.splitlines()


def ensure_local(repo_dir, pr_number, head):
    """Fetch a pull request's head (with enough history for merge-tree) into the local clone."""
    if git(repo_dir, "cat-file", "-e", head + "^{commit}", check=False).returncode != 0:
        git(repo_dir, "fetch", "--quiet", "origin", "main", "pull/%d/head" % pr_number)
    if git(repo_dir, "rev-parse", "--is-shallow-repository").stdout.strip() == "true":
        git(repo_dir, "fetch", "--quiet", "--unshallow", "origin", "main", "pull/%d/head" % pr_number)


def approval_covers_head(gh, approved, head, main_sha, repo_dir=None):
    """The approval stands at head: head is the approved commit, or every commit after it on the
    branch's own line is a merge of main (second parent on main) that is exactly the merge git
    would make (merge_is_clean). Without a local clone (--no-local), only the approved commit."""
    if head == approved:
        return True, ""
    if repo_dir is None:
        return False, "without a local clone (--no-local) an approval covers only the exact approved head"
    cmp = gh.get("compare/%s...%s" % (approved, head))
    if cmp["status"] != "ahead":
        return False, "the approved commit %s is not an ancestor of the head" % approved[:12]
    # Walk the branch's own line (first parents) from the head back to the approved commit. Each
    # commit on it must merge in a commit already on main, and add nothing of its own.
    known = {c["sha"]: [p["sha"] for p in c["parents"]] for c in cmp.get("commits", [])}
    cur, steps = head, 0
    while cur != approved:
        steps += 1
        if steps > 500:
            return False, "too many commits after the approval to check"
        parents = known.get(cur)
        if parents is None:
            parents = [p["sha"] for p in gh.get("commits/%s" % cur)["parents"]]
        if len(parents) != 2 or not gh.is_ancestor(parents[1], main_sha):
            return False, "commit %s after the approval is not a merge of main" % cur[:12]
        if not merge_is_clean(repo_dir, cur, parents[0], parents[1]):
            return False, "merge %s after the approval is not the plain merge of its parents" % cur[:12]
        cur = parents[0]
    return True, ""


def evaluate(gh, pr, main_sha, comments=None, repo_dir=None):
    """(candidate dict, None) if the pull request is eligible, else (None, reason)."""
    n = pr["number"]
    if pr.get("state") != "open":
        return None, "not open"
    if pr["base"]["ref"] != "main":
        return None, "base is %s, not main" % pr["base"]["ref"]
    if pr["head"]["ref"].startswith("train/"):
        return None, "a train"
    login = pr["user"]["login"]
    if login in COPILOT_LOGINS:
        # CLAUDE.md: Copilot's work counts only if it links an issue opened or assigned by David;
        # the tool cannot check that through REST alone, so these stay with the merge worker.
        return None, "a Copilot pull request (left to the merge worker's own checks)"
    if login != OWNER_LOGIN:
        return None, "author %s is not the agents' account" % login
    if not is_agent_body(pr.get("body")):
        return None, "body does not start with an agent's name"
    comments = gh.comments(n) if comments is None else comments
    held = hold_reason(pr, comments)
    if held:
        return None, "held: " + held
    appr, no_appr = approval_status(comments)
    if not appr:
        return None, "no standing 'OK to merge at <sha>' from the approving session" + (
            ": " + no_appr if no_appr else "")
    approved, approved_at, _ = appr
    head = pr["head"]["sha"]
    if head != approved and repo_dir is not None:
        ensure_local(repo_dir, n, head)
    ok, why = approval_covers_head(gh, approved, head, main_sha, repo_dir)
    if not ok:
        return None, "approval at %s does not cover head %s: %s" % (approved[:12], head[:12], why)
    if failure_marked(comments, head, approved_at):
        return None, "a train with only this pull request failed at this head; waiting for a new head or approval"
    files = [f["filename"] for f in gh.get_all("pulls/%d/files" % n)]
    excl = touches_excluded(files)
    if excl:
        return None, "touches files only David approves: " + ", ".join(excl)
    runs, statuses = gh.checks(head)
    st = checks_state(runs, statuses)
    if st != "green":
        return None, "checks on head are %s" % st
    return {"pr": n, "sha": head, "approved": approved, "approved_at": approved_at,
            "title": pr["title"], "comments": comments}, None


# ----------------------------------------------------------------------------------------------
# Local git

def git(cwd, *args, check=True):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError("git %s failed: %s" % (" ".join(args), (r.stderr or r.stdout).strip()[:500]))
    return r


REGENERATORS = (
    # (files, command): the generator CLAUDE.md names for each generated report. Pull requests leave
    # these files alone (their CI defers the byte-for-byte check to the train), so every train
    # regenerates them, in its own commit, and its CI checks them exactly.
    (("docs/CONFORMANCE.md",), ["python3", "-I", "tests/spec_coverage.py"]),
    (("docs/CWE-ATLAS.md",), ["python3", "-I", "tests/cwe/atlas.py", "--write-doc"]),
    (("docs/CWE-CATALOGUE.md",), ["python3", "-I", "tests/cwe/catalogue.py", "--write-doc"]),
)

CHANGELOG_DIR = "changelog.d"
UNRELEASED = re.compile(r"^## [^\n]*\(unreleased\)[^\n]*\n", re.MULTILINE)


def changelog_entries(text):
    """The entries of a Markdown list: each '- ' line with its indented continuation lines."""
    entries, cur = [], None
    for line in text.split("\n"):
        if line.startswith("- "):
            cur = [line]
            entries.append(cur)
        elif line.startswith("  ") and cur is not None:
            cur.append(line)
        else:
            cur = None
    return ["\n".join(e) + "\n" for e in entries]


def legacy_changelog_fragment(main_log, merged_log, fragment_texts):
    """A member written before changelog fragments adds its entries to an '(unreleased)' section
    of CHANGELOG.md. If that section is the only difference from main's CHANGELOG.md, return the
    entries it adds (those not already in main's CHANGELOG.md or a fragment), as fragment text;
    else None (CI's changelog check will then report the member)."""
    m = UNRELEASED.search(merged_log)
    if not m:
        return None
    n = re.search(r"^## ", merged_log[m.end():], re.MULTILINE)
    end = m.end() + (n.start() if n else len(merged_log) - m.end())
    section, rest = merged_log[m.end():end], merged_log[:m.start()] + merged_log[end:]
    if rest != main_log:
        return None
    known = set(changelog_entries(main_log))
    for t in fragment_texts:
        known.update(changelog_entries(t))
    new = [e for e in changelog_entries(section) if e not in known]
    return "".join(new)


def convert_legacy_changelog(wt, main_sha, member):
    """Move a legacy member's CHANGELOG.md entries to changelog.d/pr-<N>.md in a mechanical commit.
    Returns the fragment path, or None if there was nothing to convert."""
    merged_log = open(os.path.join(wt, "CHANGELOG.md"), encoding="utf-8").read()
    main_log = git(wt, "show", "%s:CHANGELOG.md" % main_sha).stdout
    if merged_log == main_log:
        return None
    d = os.path.join(wt, CHANGELOG_DIR)
    texts = [open(os.path.join(d, f), encoding="utf-8").read() for f in sorted(os.listdir(d))
             if f.endswith(".md") and f != "README.md"] if os.path.isdir(d) else []
    body = legacy_changelog_fragment(main_log, merged_log, texts)
    if body is None:
        return None
    path = "%s/pr-%d.md" % (CHANGELOG_DIR, member["pr"])
    with open(os.path.join(wt, "CHANGELOG.md"), "w", encoding="utf-8") as f:
        f.write(main_log)
    if body:
        with open(os.path.join(wt, path), "a", encoding="utf-8") as f:
            f.write(body)
    git(wt, "add", "-A", "--", "CHANGELOG.md", CHANGELOG_DIR)
    git(wt, "commit", "--quiet", "-m",
        "Changelog: move #%d's entries to %s\n\nThe pull request predates changelog fragments and "
        "added them to CHANGELOG.md; moved unchanged, by the merge train.\n\n%s" % (
            member["pr"], path, AGENT_TRAILER))
    return path


UNION_FILES = ("CHANGELOG.md",)


REGISTER = "docs/assurance/execution-boundaries.json"


def legacy_register_bump(wt, member_sha):
    """The evidence files a member written before per-file digests changed, if its only change to
    the boundary register is the old shared baseline_commit (its record that it reviewed the
    register against the evidence it changed); else None."""
    mb = git(wt, "merge-base", "HEAD", member_sha).stdout.strip()
    old = git(wt, "show", "%s:%s" % (mb, REGISTER), check=False)
    mine = git(wt, "show", "%s:%s" % (member_sha, REGISTER), check=False)
    if old.returncode or mine.returncode:
        return None
    try:
        a, b = json.loads(old.stdout), json.loads(mine.stdout)
    except ValueError:
        return None
    if "baseline_commit" not in b:
        return None
    a.pop("baseline_commit", None)
    b.pop("baseline_commit", None)
    if a != b:
        return None
    return git(wt, "diff", "--name-only", "--no-renames", mb, member_sha).stdout.split()


def record_register_digests(wt, paths):
    """Record the current sha256 of each listed evidence file in the (new-format) register."""
    path = os.path.join(wt, REGISTER)
    with open(path, encoding="utf-8") as f:
        reg = json.load(f)
    entries = list(reg.get("production_path", [])) + list(reg.get("target_path", []))
    for b in reg.get("boundaries", []):
        entries += b.get("artifacts", [])
    if any(not isinstance(e, dict) for e in entries):
        return None  # not the per-file-digest format
    recorded = set()
    for e in entries:
        if e.get("path") in paths:
            with open(os.path.join(wt, e["path"]), "rb") as fh:
                e["sha256"] = hashlib.sha256(fh.read()).hexdigest()
            recorded.add(e["path"])
    with open(path, "w", encoding="utf-8") as f:
        f.write(json.dumps(reg, indent=2, ensure_ascii=False) + "\n")
    return sorted(recorded)


def union_resolve(wt, member_sha=None, member=None):
    """Resolve a member's merge when its only conflicts are mechanical, and stage the result.

    CHANGELOG.md keeps both sides (CLAUDE.md: changelog entries keep both sides). The boundary
    register, for a member written before per-file digests whose only change to it is the old
    baseline_commit: main's register, with the digests of the evidence files the member changed
    recorded, which is what that member's baseline bump attested. True if resolved."""
    unmerged = git(wt, "diff", "--name-only", "--diff-filter=U", check=False).stdout.split()
    reports = {f for files, _ in REGENERATORS for f in files}
    allowed = set(UNION_FILES) | reports | ({REGISTER} if member_sha else set())
    if not unmerged or any(f not in allowed for f in unmerged):
        return False
    if REGISTER in unmerged:
        changed = legacy_register_bump(wt, member_sha)
        if changed is None:
            return False
        git(wt, "checkout", "--ours", "--", REGISTER)
        recorded = record_register_digests(wt, set(changed))
        if recorded is None:
            return False
        git(wt, "add", "--", REGISTER)
        if member is not None:
            member["register_recorded"] = recorded
    for f in sorted(reports & set(unmerged)):
        # A generated report: the train regenerates it after merging, in its own commit, and the
        # train's CI checks it exactly; until then keep main's version.
        if git(wt, "checkout", "--ours", "--", f, check=False).returncode:
            return False
        git(wt, "add", "--", f)
        if member is not None:
            member.setdefault("reports_regenerated", []).append(f)
    for f in unmerged:
        if f == REGISTER or f in reports:
            continue
        stages = {}
        for n in (1, 2, 3):
            r = subprocess.run(["git", "show", ":%d:%s" % (n, f)], cwd=wt, capture_output=True)
            if r.returncode != 0:
                return False  # added or deleted on one side: not a plain text conflict
            fd, path = tempfile.mkstemp(prefix="merge-train-union-")
            os.close(fd)
            with open(path, "wb") as fh:
                fh.write(r.stdout)
            stages[n] = path
        try:
            subprocess.run(["git", "merge-file", "--union", stages[2], stages[1], stages[3]],
                           cwd=wt, capture_output=True)
            shutil.copyfile(stages[2], os.path.join(wt, f))
        finally:
            for p in stages.values():
                os.unlink(p)
        git(wt, "add", "--", f)
        if member is not None:
            member["union"] = True
    return True


def build_train_locally(repo_dir, main_sha, members, log, regen=True):
    """Merge members onto main in a temporary worktree. Returns (worktree, merged, conflicts,
    regen_note). The caller removes the worktree."""
    wt = tempfile.mkdtemp(prefix="merge-train-")
    shutil.rmtree(wt)
    git(repo_dir, "fetch", "--quiet", "origin", "main",
        *["pull/%d/head" % m["pr"] for m in members])
    if git(repo_dir, "rev-parse", "--is-shallow-repository").stdout.strip() == "true":
        git(repo_dir, "fetch", "--quiet", "--unshallow", "origin", "main")
    git(repo_dir, "worktree", "add", "--quiet", "--detach", wt, main_sha)
    git(wt, "config", "user.name", OWNER_LOGIN)
    git(wt, "config", "user.email", git(repo_dir, "config", "user.email", check=False).stdout.strip()
        or "%s@users.noreply.github.com" % OWNER_LOGIN)
    merged, conflicts = [], []
    for m in members:
        if git(wt, "cat-file", "-e", m["sha"] + "^{commit}", check=False).returncode != 0:
            git(repo_dir, "fetch", "--quiet", "origin", "pull/%d/head" % m["pr"])
        msg = "Merge #%d (approved at %s): %s\n\nMerge train: head %s.\n\n%s" % (
            m["pr"], m["approved"][:12], m["title"], m["sha"], AGENT_TRAILER)
        r = git(wt, "merge", "--no-ff", "--no-edit", "-m", msg, m["sha"], check=False)
        if r.returncode != 0 and union_resolve(wt, m["sha"], m):
            git(wt, "commit", "--quiet", "--no-edit")
            if m.get("union"):
                log("  #%d: kept both sides of %s" % (m["pr"], ", ".join(UNION_FILES)))
            if m.get("reports_regenerated"):
                log("  #%d: left %s to the regeneration commit" % (m["pr"], ", ".join(m["reports_regenerated"])))
            if m.get("register_recorded") is not None:
                log("  #%d: recorded the digests of %s in the boundary register" % (
                    m["pr"], ", ".join(m["register_recorded"]) or "no listed file"))
            r = None
        if r is not None and r.returncode != 0:
            m["conflict_files"] = git(wt, "diff", "--name-only", "--diff-filter=U", check=False).stdout.split()
            git(wt, "merge", "--abort", check=False)
            conflicts.append(m)
            log("  #%d conflicts in %s; left out" % (m["pr"], ", ".join(m["conflict_files"]) or "?"))
            continue
        merged.append(m)
        fragment = convert_legacy_changelog(wt, main_sha, m)
        if fragment:
            m["changelog_fragment"] = fragment
            log("  #%d: moved its CHANGELOG.md entries to %s" % (m["pr"], fragment))
    regen_note = None
    if regen and merged:
        ran = []
        mk = subprocess.run(["make", "-s", "bootstrap"], cwd=wt, capture_output=True, text=True)
        if mk.returncode != 0:
            log("  bootstrap failed; generators not run (CI will report drift): " + mk.stderr[-300:])
        for _files, cmd in (REGENERATORS if mk.returncode == 0 else ()):
            r = subprocess.run(cmd, cwd=wt, capture_output=True, text=True,
                               env=dict(os.environ, CAPSTANC=os.path.join(wt, "build", "capstanc")))
            if r.returncode != 0:
                log("  regenerator %s failed (left to CI): %s" % (" ".join(cmd), r.stdout[-300:] + r.stderr[-300:]))
            ran.append(" ".join(cmd))
        # Only the generated files themselves are committed; build/ is ignored by git.
        generated = [f for files, _ in REGENERATORS for f in files]
        diff = git(wt, "status", "--porcelain", "--", *generated).stdout.split("\n")
        files = sorted(line[3:] for line in diff if line.strip())
        if files:
            git(wt, "add", "--", *files)
            git(wt, "commit", "--quiet", "-m",
                "Regenerate generated files after merging the train\n\nRan: %s\n\n%s" % (
                    "; ".join(ran), AGENT_TRAILER))
            regen_note = {"files": files, "commit": git(wt, "rev-parse", "HEAD").stdout.strip()[:12]}
    return wt, merged, conflicts, regen_note


# ----------------------------------------------------------------------------------------------
# The run

class Run:
    def __init__(self, gh, repo_dir, log=print, regen=True, today=None, wait_merged=60, batch=BATCH,
                 now=None):
        if not 1 <= batch <= MAX_BATCH:
            raise ValueError("batch must be between 1 and %d" % MAX_BATCH)
        self.gh, self.repo_dir, self.log, self.regen = gh, repo_dir, log, regen
        self.batch = batch
        self.today = today or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
        self.now = now or datetime.datetime.now(datetime.timezone.utc)
        self.wait_merged = wait_merged
        self._paths, self._triggers, self._texts = {}, {}, {}

    def main_sha(self):
        return self.gh.get("branches/main")["commit"]["sha"]

    def open_trains(self):
        prs = self.gh.get_all("pulls?state=open&base=main", limit=300)
        return [p for p in prs if p["head"]["ref"].startswith("train/")
                and p["user"]["login"] == OWNER_LOGIN
                and (p.get("body") or "").lstrip().startswith(WORKER_PREFIX)]

    def close_train(self, train, why):
        self.gh.comment(train["number"], WORKER_PREFIX + " Closing this train: " + why)
        self.gh.write("PATCH", "pulls/%d" % train["number"], {"state": "closed"}, "close train")
        self.delete_branch(train["head"]["ref"])

    def delete_branch(self, ref):
        assert ref.startswith("train/"), ref  # the tool deletes only its own branches
        try:
            self.gh.write("DELETE", "git/refs/heads/%s" % ref, None, "delete branch " + ref)
        except RuntimeError as e:
            self.log("  could not delete %s: %s" % (ref, e))

    def members_still_ok(self, state, main_sha):
        for m in state["members"]:
            pr = self.gh.get("pulls/%d" % m["pr"])
            if pr["head"]["sha"] != m["sha"]:
                self.log("  #%d has moved to %s" % (m["pr"], pr["head"]["sha"][:12]))
                return False
            cand, why = evaluate(self.gh, pr, main_sha, repo_dir=self.repo_dir)
            if not cand:
                self.log("  #%d is no longer eligible: %s" % (m["pr"], why))
                return False
        return True

    def judge(self, sha, scope=None):
        """The checks of a commit, with macOS capacity cancellations set aside (effective_runs).
        Returns a dict: runs and statuses as GitHub gives them, effective runs, state, waived job
        names, the capacity-cancelled jobs by check run id, and lookup errors. scope (main's tip
        only): a function (sha, runs) -> (runs kept, names set aside, errors, unclassified check
        run ids) applied first (tip_scope)."""
        runs, statuses = self.gh.checks(sha)
        set_aside, errors, unclassified = [], [], set()
        if scope is not None:
            runs, set_aside, errors, unclassified = scope(sha, runs)
        scope_errors = list(errors)
        cap, cap_errors = capacity_cancelled(self.gh, runs)
        errors = errors + cap_errors
        waivable = {}
        for rid, job in cap.items():
            try:
                path = self.workflow_path(job["run_id"])
                trig = self.triggers(path, sha)
            except (RuntimeError, KeyError, TypeError, ValueError) as e:
                errors.append("workflow of job %s: %s" % (job.get("id"), e))
                continue
            push_main, dispatch = trig or (False, False)   # unknown triggers: not waivable
            name = next((r["name"] for r in runs if r.get("id") == rid), "")
            if (push_main or dispatch) and JOB_NAME_OK.fullmatch(name):
                waivable[rid] = dict(job, workflow_path=path, push_main=push_main, check_name=name)
            else:
                # Nothing could test it on main afterwards: not waived; it fails as before.
                self.log("  %s never started, but %s neither runs on a push to main nor has "
                         "workflow_dispatch: not waived" % (job.get("name") or rid, path))
        eff, waived = effective_runs(runs, set(waivable))
        return {"runs": runs, "statuses": statuses, "effective": eff, "waived": waived,
                "capacity": cap, "waivable": waivable, "errors": errors, "set_aside": set_aside,
                "unclassified": unclassified, "scope_errors": scope_errors,
                "state": checks_state(eff, statuses)}

    def workflow_path(self, run_id):
        if run_id not in self._paths:
            self._paths[run_id] = (self.gh.get("actions/runs/%d" % run_id).get("path") or "").split("@")[0]
        return self._paths[run_id]

    def workflow_text(self, path, ref):
        """A workflow file's text as of ref."""
        if (path, ref) not in self._texts:
            if not path.startswith(".github/workflows/"):
                raise ValueError("not a workflow file: %r" % path)
            data = self.gh.get("contents/%s?ref=%s" % (path, ref))
            self._texts[(path, ref)] = base64.b64decode(data.get("content") or "").decode("utf-8", "replace")
        return self._texts[(path, ref)]

    def triggers(self, path, ref):
        """workflow_triggers of a workflow file as of ref."""
        if (path, ref) not in self._triggers:
            self._triggers[(path, ref)] = workflow_triggers(self.workflow_text(path, ref))
        return self._triggers[(path, ref)]

    def tip_scope(self, sha, runs, macos_only=True):
        """The check runs of main's tip that judge main's code: (kept, set aside, errors,
        unclassified check run ids). Used by the macOS hold (tend_macos) and by build's "main is
        red" check.

        A check run is set aside only when it is positively identified as a job of an Actions run
        of a workflow in SET_ASIDE (seachest-entropy) on this very commit: GitHub Actions' check
        run (app `github-actions`) whose details URL names a run that the listing of the commit's
        workflow runs (every page) shows with this head sha, a path in SET_ASIDE and the check
        run's own check suite. Every other run counts, whatever its workflow or event (fail
        closed). A run that matters but could not be identified (no such run listed, a mismatch,
        or a listing that cannot be read) is reported in unclassified: it is kept, and its jobs are
        never re-run on a guess. The listing is read only when a job that matters (a macOS-named
        one with macos_only, any job otherwise) did not pass, so a green tip costs no request."""
        doubtful = [r for r in runs if (not macos_only or "(macos-" in (r.get("name") or ""))
                    and r.get("status") == "completed" and r.get("conclusion") not in OK_CONCLUSIONS]
        if not doubtful:
            return runs, [], [], set()
        try:
            listed = self.gh.get_all("actions/runs?head_sha=%s" % sha, key="workflow_runs",
                                     limit=TIP_RUNS_LIMIT)
            if len(listed) >= TIP_RUNS_LIMIT:
                # Runs past the limit are not listed, so their check runs are kept (fail closed).
                self.log("main's tip %s: the workflow-run listing was truncated at %d runs; runs "
                         "past it are kept" % (sha[:12], len(listed)))
            by_id = {w["id"]: w for w in listed if isinstance(w, dict) and "id" in w}
        except (RuntimeError, KeyError, TypeError, ValueError) as e:
            return runs, [], ["workflow runs of main's tip: %s" % e], {r.get("id") for r in doubtful}
        kept, aside, unclassified = [], [], set()
        doubtful_ids = {r.get("id") for r in doubtful}
        for r in runs:
            m = ACTIONS_RUN.search(r.get("details_url") or "")
            w = by_id.get(int(m.group(1))) if m else None
            suite = (r.get("check_suite") or {}).get("id")
            if (w is None or ((r.get("app") or {}).get("slug")) != "github-actions"
                    or suite is None or w.get("check_suite_id") != suite or w.get("head_sha") != sha):
                kept.append(r)
                if r.get("id") in doubtful_ids:
                    unclassified.add(r.get("id"))
                continue
            path = (w.get("path") or "").split("@")[0]
            if path in SET_ASIDE:
                aside.append("%s [%s, %s run]" % (r.get("name") or r.get("id"), path,
                                                  w.get("event") or "unknown"))
            else:
                kept.append(r)
        return kept, aside, [], unclassified

    def handle_train(self, train, main_sha, holds=()):
        """Returns (done, next_members): done means stop this run; next_members forces the next
        train's membership (bisection). holds: why macOS is not known good on main (tend_macos);
        while there are any, the train is neither landed nor blamed."""
        n, head = train["number"], train["head"]["sha"]
        state = decode_state(train.get("body"))
        j = self.judge(head)
        if j["errors"]:
            # Whether a cancelled macOS job was a capacity cancellation is unknown: neither land
            # nor blame on a guess. The next run asks again.
            self.log("train #%d: could not classify cancelled macOS jobs (%s); waiting" % (
                n, "; ".join(j["errors"])))
            return True, None
        runs, statuses, st, waived = j["effective"], j["statuses"], j["state"], j["waived"]
        if waived:
            self.log("train #%d: macOS jobs GitHub never started (runner capacity): %s" % (
                n, ", ".join(waived)))
        missing = missing_train_platforms(j["runs"])
        if missing and st in ("green", "red", "cancelled"):
            # Every check that started has finished, but not every platform ran: the train was not
            # fully tested. Blame no pull request; close it so the next run builds afresh.
            self.log("train #%d: checks finished without %s" % (n, "; ".join(missing)))
            self.gh.comment(COORDINATION_ISSUE, "%s Train #%d finished its checks without the `ci` "
                            "test jobs for %s, so it was not landed. Is the workflow's train matrix "
                            "intact?" % (WORKER_PREFIX, n, "; ".join(missing)))
            self.close_train(train, "its checks did not include every platform (%s)." % "; ".join(missing))
            return True, None
        # The nightly's own jobs, judged on every attempt on this commit (decision 18): a failure
        # that a re-run turned green still fails the train.
        attempts = self.gh.check_attempts(head)
        full = full_suite_state(attempts)
        full_failed = full_suite_failures(attempts)
        if full == "red" and st in ("green", "cancelled"):
            self.log("train #%d: the full suite failed on %s (%s); not landed" % (
                n, head[:12], ", ".join(full_failed)))
            st = "red"
        elif full in ("skipped", "missing") and st == "green":
            # Every other check finished, but a full-suite job was skipped or never ran: waiting
            # would wait for ever. Blame no pull request; close it so the next run builds afresh.
            self.log("train #%d: the full suite is %s on %s" % (n, full, head[:12]))
            self.gh.comment(COORDINATION_ISSUE, "%s Train #%d finished its checks, but a full-suite "
                            "job (%s) was %s on its head `%s`, so it was not landed. Is the "
                            "workflow's full-run condition intact?" % (
                                WORKER_PREFIX, n, ", ".join(FULL_SUITE_JOBS),
                                "skipped" if full == "skipped" else "never run", head[:12]))
            self.close_train(train, "a full-suite job was %s on its head." % (
                "skipped" if full == "skipped" else "never run"))
            return True, None
        elif st == "green" and full != "green":
            # Everything else passed, but the nightly's own jobs have not all passed yet: not
            # landed (David, 20 December 2026). A macOS full-suite job GitHub never started is
            # re-run like any cancelled job, never waived.
            self.log("train #%d: the full suite (%s) is %s on %s; not landed" % (
                n, ", ".join(FULL_SUITE_JOBS), full, head[:12]))
            st = full
        members_ok = True
        if state and st == "green":
            members_ok = self.members_still_ok(state, main_sha)
        action = train_action(state, head, main_sha, st, members_ok)
        self.log("train #%d (%s): checks %s -> %s" % (n, train["head"]["ref"], st, action))
        if action == "wait":
            return True, None
        if action == "land" and holds:
            self.log("train #%d: green, but not landed while macOS is not known good on main: %s" % (
                n, "; ".join(holds)))
            return True, None
        if action == "rerun":
            run_ids = self.cancelled_runs(head)
            if not run_ids:
                self.close_train(train, "cancelled jobs could not be re-run (%d attempts)." % MAX_RERUNS)
                return False, None
            for rid in run_ids:
                self.gh.write("POST", "actions/runs/%d/rerun-failed-jobs" % rid, None,
                              "re-run cancelled jobs of run %d" % rid)
            return True, None
        if action == "rebuild":
            why = ("its head is not the commit this tool pushed" if not state or head != state.get("head")
                   else "`main` has moved since it was built" if main_sha != state["base"]
                   else "a member pull request changed or is no longer eligible")
            self.close_train(train, why + "; building a new train.")
            return False, None
        if action == "failed":
            failing = failing_checks(runs, statuses)
            failing = sorted(set(failing) | set(full_failed))   # a failed attempt re-run to green included
            members = state["members"]
            if len(members) == 1:
                m = members[0]
                main_j = self.judge(state["base"])
                main_st = ("unknown" if main_j["errors"]
                           else "untested on macOS" if (holds or main_j["capacity"])
                           else main_j["state"])
                if main_st != "green":
                    # Don't blame a pull request for a base that is not itself known good.
                    self.gh.comment(COORDINATION_ISSUE, "%s Train #%d (#%d alone) failed, but `main` "
                                    "`%s`, its base, is %s, so no pull request is blamed: %s." % (
                                        WORKER_PREFIX, n, m["pr"], state["base"][:12], main_st,
                                        ", ".join(failing)))
                    self.close_train(train, "failed on a base whose own checks are %s." % main_st)
                    return True, None
                self.gh.comment(m["pr"], "%s Train #%d, which carried only this pull request "
                                "(head `%s`) on top of `main` `%s`, failed: %s. Left out of trains "
                                "until its head changes or it is approved again. Nothing here was "
                                "changed by the merge worker.\n\n%s" % (
                                    WORKER_PREFIX, n, m["sha"], state["base"], ", ".join(failing),
                                    FAILED_MARKER.format(sha=m["sha"])))
                self.gh.comment(COORDINATION_ISSUE, "%s Train #%d isolated a failure in #%d: %s." % (
                    WORKER_PREFIX, n, m["pr"], ", ".join(failing)))
                self.close_train(train, "failed (%s); the failure is #%d's." % (", ".join(failing), m["pr"]))
                return False, None
            half = bisect_half(members)
            self.close_train(train, "failed (%s). Bisecting: the next train carries %s." % (
                ", ".join(failing), ", ".join("#%d" % m["pr"] for m in half)))
            return False, {"bisect_of": n, "prs": [m["pr"] for m in half]}
        # land
        if full_suite_state(attempts) != "green":   # unreachable after the check above; kept as a guard
            self.log("train #%d: refusing to land without the full suite green on %s" % (n, head[:12]))
            return True, None
        owed = {}
        for x in j["waivable"].values():
            owed.setdefault(x["workflow_path"], []).append(x["check_name"])
        title, message = train_merge_message(n, state["members"], owed)
        r = self.gh.write("PUT", "pulls/%d/merge" % n, {
            "merge_method": "merge", "sha": head, "commit_title": title, "commit_message": message},
            "merge train #%d at %s" % (n, head))
        if self.gh.dry_run:
            return True, None
        self.log("  landed train #%d: %s" % (n, (r or {}).get("sha", "?")))
        missing = self.verify_merged(state["members"])
        for pr in missing:
            self.gh.comment(pr, "%s Train #%d landed with this pull request's head, but GitHub does "
                            "not show it as merged. Please check it by hand." % (WORKER_PREFIX, n))
        capacity_note = ""
        if waived:
            landed = (r or {}).get("sha") or "the landed commit"
            owed = sorted(owed)
            capacity_note = (
                "\n\nLanded under the macOS capacity rule (David, 10 December 2026): GitHub never "
                "started %s on the train's commit `%s` (no hosted runner acquired them: cancelled "
                "with zero steps, annotated \"%s\"). Every Linux job and every other check "
                "passed on that commit. The merge commit `%s` records in its `%s:` trailer that "
                "macOS is owed on `main` for %s; until a run of each passes on macOS there, the "
                "merge train builds and lands no train. It re-runs or dispatches them, and "
                "reports here a red macOS result (to be fixed like any other failure) or macOS "
                "that still cannot run." % (
                    ", ".join("`%s`" % w for w in waived), head, CAPACITY_ANNOTATION, landed,
                    OWED_TRAILER, ", ".join("`%s`" % w for w in owed)))
        self.gh.comment(COORDINATION_ISSUE, "%s Landed train #%d: %s.%s%s" % (
            WORKER_PREFIX, n, ", ".join("#%d" % m["pr"] for m in state["members"]),
            (" Not shown as merged: %s." % ", ".join("#%d" % p for p in missing)) if missing else "",
            capacity_note))
        self.delete_branch(train["head"]["ref"])
        # After an untested landing, stop: the next run sees the obligation and holds.
        return bool(waived), None

    def cancelled_runs(self, sha):
        runs = self.gh.get("actions/runs?head_sha=%s&per_page=100" % sha)["workflow_runs"]
        # Called when every check that did not pass was cancelled (checks_state 'cancelled'). A run
        # whose per-platform gates failed because shards were cancelled ends 'failure'; such a run
        # is re-run only if every job of it that failed is such a gate.
        out = []
        for r in runs:
            if r.get("run_attempt", 1) > MAX_RERUNS:
                continue
            if r.get("conclusion") == "cancelled":
                out.append(r["id"])
            elif r.get("conclusion") == "failure":
                jobs = self.jobs_of(r["id"])
                failed = [x for x in jobs if x.get("conclusion") not in OK_CONCLUSIONS | {"cancelled"}]
                if all(GATE_JOB.fullmatch(x.get("name") or "") for x in failed):
                    out.append(r["id"])
        return out

    def verify_merged(self, members):
        deadline = time.time() + self.wait_merged
        pending = [m["pr"] for m in members]
        while pending:
            pending = [p for p in pending if not self.gh.get("pulls/%d" % p).get("merged")]
            if not pending or time.time() > deadline:
                break
            time.sleep(5)
        return pending

    def candidates(self, main_sha, only=None):
        prs = self.gh.get_all("pulls?state=open&base=main&sort=created&direction=asc", limit=300)
        cands = []
        for pr in prs:
            if only is not None and pr["number"] not in only:
                continue
            cand, why = evaluate(self.gh, pr, main_sha, repo_dir=self.repo_dir)
            self.log("  #%d: %s" % (pr["number"], "eligible" if cand else why))
            if cand:
                cands.append(cand)
        return order_candidates(cands)

    def build(self, main_sha, forced=None):
        # Every workflow but the measurement ones in SET_ASIDE counts (tip_scope, fail closed): a
        # red seachest-entropy run does not stop trains; a red run of ci, scheduled or not, does.
        j = self.judge(main_sha, scope=lambda s, r: self.tip_scope(s, r, macos_only=False))
        if j["set_aside"]:
            self.log("main's tip: not considered (measurement workflows, SET_ASIDE): %s"
                     % ", ".join(sorted(j["set_aside"])))
        if j["state"] == "red":
            self.log("main %s is red (%s); no train until it is fixed" % (
                main_sha[:12], ", ".join(failing_checks(j["effective"], j["statuses"]))))
            return
        only = set(forced["prs"]) if forced else None
        cands = self.candidates(main_sha, only)
        if not cands:
            self.log("no eligible pull requests; no train built")
            return
        batch = cands[:self.batch]
        self.log("train plan on main %s: %s" % (main_sha[:12], ", ".join(
            "#%d@%s" % (c["pr"], c["sha"][:12]) for c in batch)))
        if self.repo_dir is None:
            return
        wt, merged, conflicts, regen_note = build_train_locally(
            self.repo_dir, main_sha, batch, self.log, regen=self.regen)
        try:
            for c in conflicts:
                marker = CONFLICT_MARKER.format(sha=c["sha"], base=main_sha)
                if not any(marker in (x.get("body") or "") for x in c["comments"]):
                    self.gh.comment(c["pr"], "%s This pull request (head `%s`) does not merge cleanly "
                                    "onto `main` `%s` together with the pull requests ahead of it in the "
                                    "train (conflicts in %s), so it was left out. Merging `main` into it "
                                    "would help.\n\n%s" % (
                                        WORKER_PREFIX, c["sha"], main_sha,
                                        ", ".join("`%s`" % f for f in c.get("conflict_files") or []) or "unknown files",
                                        marker))
            if not merged:
                self.log("every candidate conflicted; no train built")
                return
            refs = [p["head"]["ref"] for p in self.gh.get_all(
                "pulls?state=all&sort=created&direction=desc", limit=200)]
            refs += [r["ref"][len("refs/heads/"):] for r in self.gh.get_all(
                "git/matching-refs/heads/train/%s-" % self.today, limit=200)]
            branch = train_branch(self.today, refs)
            head = git(wt, "rev-parse", "HEAD").stdout.strip()
            state = {"branch": branch, "base": main_sha, "head": head,
                     "members": [{"pr": m["pr"], "sha": m["sha"], "approved": m["approved"]} for m in merged]}
            if forced:
                state["bisect_of"] = forced["bisect_of"]
            body = train_body(state, merged, regen_note, conflicts)
            if self.gh.dry_run:
                self.log("  [dry run] would push %s as %s and open the train pull request:\n%s" % (
                    head[:12], branch, body))
                return
            # A new branch: plain push, never forced.
            git(wt, "push", "--quiet", "origin", "%s:refs/heads/%s" % (head, branch))
            pr = self.gh.write("POST", "pulls", {
                "title": "Merge train %s: %s" % (branch[len("train/"):], ", ".join("#%d" % m["pr"] for m in merged)),
                "head": branch, "base": "main", "body": body})
            self.log("  opened train #%d" % pr["number"])
        finally:
            git(self.repo_dir, "worktree", "remove", "--force", wt, check=False)

    # ------------------------------------------------------------------------------------------
    # macOS on main (the second half of the capacity rule)

    def workflow_runs_on_line(self, path, line_shas):
        """Runs of workflow `path` on `main` whose commit is on the given first-parent line,
        newest first."""
        runs = self.gh.get("actions/workflows/%s/runs?branch=main&per_page=100"
                           % os.path.basename(path))["workflow_runs"]
        return sorted((r for r in runs if r.get("head_sha") in line_shas
                       and (r.get("path") or path).split("@")[0] == path),
                      key=lambda r: r["id"], reverse=True)

    def run_macos(self, run):
        """(macos_jobs_result, the names of the run's macOS jobs). The names are the Actions job
        names, which for jobs of the workflow itself equal their check-run names, as the waiver
        recorded them. A job from a reusable workflow is named `caller / callee` in one and may
        differ in the other: then a waived name is never found and the debt is not paid (fails
        closed; tested)."""
        jobs = self.jobs_of(run["id"])
        return macos_jobs_result(run, jobs), {x.get("name") for x in jobs if is_macos_job(x)}

    def jobs_of(self, run_id):
        """Every job of a workflow run's latest attempt (paginated)."""
        jobs, page = [], 1
        while True:
            got = self.gh.get("actions/runs/%d/jobs?per_page=100&page=%d" % (run_id, page)).get("jobs", [])
            jobs += got
            if len(got) < 100 or page >= 10:
                return jobs
            page += 1

    def rerun_jobs(self, jobs):
        """Re-run exactly these jobs (never a whole run's failed jobs, which could include a real
        Linux failure). 'rerun' if at least one re-run was accepted, 'failed' if every request
        failed, 'spent' if their attempts are used up."""
        todo = [x for x in jobs if x.get("run_attempt", 1) <= MAX_RERUNS]
        if not todo:
            return "spent"
        ok = 0
        for x in todo:
            try:
                self.gh.write("POST", "actions/jobs/%d/rerun" % x["id"], None,
                              "re-run macOS job %s" % (x.get("name") or x["id"]))
                ok += 1
            except RuntimeError as e:
                self.log("  could not re-run job %s: %s" % (x.get("name") or x["id"], e))
        return "rerun" if ok else "failed"

    def dispatch(self, debt, path, runs):
        """Dispatch `path` on main for a debt, at most MAX_DISPATCHES times (counted from the
        workflow_dispatch runs on the debt's line, so the count is GitHub's, not a comment's).
        Returns why the debt stays open."""
        done = sum(1 for r in runs if r.get("event") == "workflow_dispatch")
        if not debt["dispatch"].get(path):
            self.report_once(MACOS_UNRUN_MARKER.format(sha=debt["sha"], what=path),
                             "%s macOS is untested on `main` for `%s` (owed by `%s`), and the workflow "
                             "has no workflow_dispatch to run it there. No train is built or landed "
                             "until macOS passes there; please run it by hand." % (
                                 WORKER_PREFIX, path, debt["sha"]))
            return "`%s` cannot be dispatched" % path
        if done >= MAX_DISPATCHES:
            self.report_once(MACOS_UNRUN_MARKER.format(sha=debt["sha"], what=path),
                             "%s macOS is still untested on `main` for `%s` (owed by `%s`): it was "
                             "dispatched %d times without a passing macOS result. No train is built "
                             "or landed until macOS passes there; please run it by hand when macOS "
                             "runners are available." % (WORKER_PREFIX, path, debt["sha"], done))
            return "`%s` dispatched %d times without a passing macOS result" % (path, done)
        try:
            self.gh.write("POST", "actions/workflows/%s/dispatches" % os.path.basename(path),
                          {"ref": "main"}, "run %s on main for macOS" % path)
        except RuntimeError as e:
            self.log("  could not dispatch %s on main: %s" % (path, e))
            self.report_once(MACOS_DISPATCH_FAILED_MARKER.format(sha=debt["sha"], path=path),
                             "%s Could not dispatch `%s` on `main` to test macOS owed by `%s`: %s. "
                             "No train is built or landed until macOS passes there." % (
                                 WORKER_PREFIX, path, debt["sha"], str(e)[:300]))
            return "`%s` could not be dispatched" % path
        return "`%s` dispatched on main (attempt %d of %d)" % (path, done + 1, MAX_DISPATCHES)

    def settle(self, debt):
        """Work towards paying the debt. None once, for every workflow it owes, a run on its commit
        or a later commit on main's first-parent line has every macOS job concluded `success` and
        includes every job that was waived; else why not yet."""
        waiting = []
        for path, waived in sorted(debt["owed"].items()):
            runs = self.workflow_runs_on_line(path, debt["line"])
            results = []
            for run in runs[:5]:
                (res, jobs), names = self.run_macos(run)
                if res == "green" and not set(waived) <= names:
                    res, jobs = "incomplete", []   # a shrunk matrix: it did not run what was waived
                results.append((res, jobs))
                if res == "green":
                    break
            if results and results[-1][0] == "green":
                continue
            res, jobs = results[0] if results else ("absent", [])
            if res == "pending":
                waiting.append("`%s` pending" % path)
            elif res == "red":
                names = ", ".join("%s (%s)" % (x.get("name"), x.get("conclusion")) for x in jobs)
                self.report_once(MACOS_RED_MARKER.format(sha=debt["sha"], what=path),
                                 "%s macOS is red on `main` for `%s` (owed by `%s`, landed past macOS "
                                 "jobs GitHub never started): %s. No train is built or landed until it "
                                 "is fixed." % (WORKER_PREFIX, path, debt["sha"], names))
                waiting.append("`%s` red on macOS" % path)
            elif res == "cancelled":
                rr = self.rerun_jobs(jobs)
                if rr == "rerun":
                    waiting.append("`%s` macOS jobs re-run" % path)
                elif rr == "failed":
                    self.report_once(MACOS_RERUN_FAILED_MARKER.format(sha=debt["sha"], what=path),
                                     "%s Could not re-run the macOS jobs of `%s` on `main` (owed by "
                                     "`%s`). No train is built or landed until macOS passes there." % (
                                         WORKER_PREFIX, path, debt["sha"]))
                    waiting.append("`%s` macOS re-run refused" % path)
                else:
                    waiting.append(self.dispatch(debt, path, runs))
            elif not runs and debt["push"].get(path) and self.now - debt["date"] < PUSH_RUN_GRACE:
                waiting.append("`%s` push run not yet started" % path)
            else:   # no run (dispatch-only, or a push run that never came), none with macOS, or
                    # one whose matrix lacks a waived job
                waiting.append(self.dispatch(debt, path, runs))
        if waiting:
            return "`%s` owes macOS: %s" % (debt["sha"][:12], "; ".join(waiting))
        return None

    def trusted_train(self, commit):
        """True only for a merge commit the tool made when it landed a train: the shape
        train_merge_message writes, two parents, and GitHub's pull request for it is that train,
        merged as this commit, from a train/* branch whose head is the second parent."""
        n = looks_like_train_merge(commit)
        if n is None:
            return False
        pulls = self.gh.get("commits/%s/pulls" % commit["sha"])
        for p in pulls if isinstance(pulls, list) else []:
            if (isinstance(p, dict) and p.get("number") == n and p.get("merge_commit_sha") == commit["sha"]
                    and p["head"]["ref"].startswith("train/")
                    and ((p["head"].get("repo") or {}).get("full_name") or "")
                    == ((p.get("base") or {}).get("repo") or {}).get("full_name") == self.gh.repo
                    and p["head"]["sha"] == commit["parents"][1]["sha"]
                    and p["user"]["login"] == OWNER_LOGIN
                    and (p.get("body") or "").lstrip().startswith(WORKER_PREFIX)):
                return True
        return False

    def latest_train_landing(self, main_sha):
        """(the latest trusted train merge commit on main's first-parent line, the first-parent
        line from main's tip down to it). Raises RuntimeError if none is found within
        HISTORY_PAGES pages: the caller holds (fail closed)."""
        commits, line, cur, seen = [], [], main_sha, 0
        for _ in range(HISTORY_PAGES):
            commits += self.gh.get("commits?sha=%s&per_page=100" % cur)
            line = first_parent_line(commits, main_sha)
            for i in range(seen, len(line)):
                c = line[i]
                msg = (c.get("commit") or {}).get("message") or ""
                shaped = looks_like_train_merge(c) is not None
                if shaped and self.trusted_train(c):
                    return c, line[:i + 1]
                if shaped or OWED_LINE.search(msg):
                    # Looks like a train landing, or carries a debt trailer, but cannot be verified
                    # (GitHub's pull request lookup may lag a landing, or something imitates one).
                    # Never skip it for an older landing: that could forget its debt. Hold.
                    raise RuntimeError(
                        "commit %s on main %s but is not verified as a merge the merge train made "
                        "(its pull request on GitHub is not that train, or not yet associated); "
                        "check it by hand" % (c["sha"], "looks like a train landing" if shaped
                                              else "carries a %s: line" % OWED_TRAILER))
            if len(line) == seen:
                break
            seen = len(line)
            parents = line[-1].get("parents") or []
            if not parents:
                break
            cur = parents[0]["sha"]
        raise RuntimeError("no merge-train landing found in the %d first-parent commits of main read "
                           "(%d pages)" % (len(line), HISTORY_PAGES))

    def debts(self, main_sha):
        """The open macOS debt, if any, as a list of reasons. A train lands only when no debt is
        open (and runs are serialised), so every debt older than the latest train landing was paid
        when that train landed: only that landing's own trailer can be open. Raises RuntimeError
        if the landing cannot be found or its trailer read (the caller holds)."""
        landing, line = self.latest_train_landing(main_sha)
        owed, err = parse_owed(landing["commit"]["message"])
        if err:
            raise RuntimeError("train merge %s: %s" % (landing["sha"][:12], err))
        if not owed:
            return []
        trig = {p: self.triggers(p, landing["sha"]) for p in owed}
        date = ((landing.get("commit") or {}).get("committer") or {}).get("date")
        debt = {"sha": landing["sha"], "owed": owed, "line": {x["sha"] for x in line},
                "push": {p: bool(t and t[0]) for p, t in trig.items()},
                "dispatch": {p: bool(t and t[1]) for p, t in trig.items()},
                "date": datetime.datetime.strptime(date, "%Y-%m-%dT%H:%M:%SZ").replace(
                    tzinfo=datetime.timezone.utc) if date else self.now}
        why = self.settle(debt)
        return [why] if why else []

    def tend_macos(self, main_sha):
        """Each run: work on every open debt, and look at main's tip. Returns the reasons macOS is
        not known good on main; while there are any, no train is built or landed. Fails closed:
        anything that cannot be read is a reason."""
        holds = []
        try:
            holds += self.debts(main_sha)
        except (RuntimeError, KeyError, TypeError, ValueError) as e:
            self.report_once(MACOS_DEBT_UNREADABLE_MARKER.format(sha=main_sha),
                             "%s Could not read the macOS debts of `main` at `%s` (%s), so no train "
                             "is built or landed until they can be read." % (WORKER_PREFIX, main_sha,
                                                                             str(e)[:300]))
            holds.append("macOS debts unreadable: %s" % e)
        j = self.judge(main_sha, scope=self.tip_scope)
        if j["set_aside"]:
            self.log("macOS on main's tip: not considered (measurement workflows, SET_ASIDE): %s"
                     % ", ".join(sorted(j["set_aside"])))
        if j["scope_errors"]:
            self.report_once(MACOS_TIP_UNCLASSIFIED_MARKER.format(sha=main_sha, what="listing"),
                             "%s Could not read the workflow runs of `main` at `%s` (%s), so its "
                             "macOS jobs cannot be told apart from measurement runs. Every job "
                             "counts and nothing is re-run; no train is built or landed until "
                             "they can be read." % (WORKER_PREFIX, main_sha,
                                                    "; ".join(j["scope_errors"])[:300]))
        if j["errors"]:
            holds.append("macOS jobs on main's tip could not be classified (%s)" % "; ".join(j["errors"]))
        red = macos_failures(j["runs"])
        if red:
            self.report_once(MACOS_RED_MARKER.format(sha=main_sha, what="tip"),
                             "%s macOS is red on `main` at `%s`: %s. Please fix it like any other "
                             "failure on `main`." % (WORKER_PREFIX, main_sha, ", ".join(red)))
            holds.append("macOS red on main's tip: %s" % ", ".join(red))
        unknown = {rid: x for rid, x in j["capacity"].items() if rid in j["unclassified"]}
        if unknown:
            # Kept (fail closed), but never re-run on a guess: it could be a measurement job.
            self.report_once(MACOS_TIP_UNCLASSIFIED_MARKER.format(sha=main_sha, what="unidentified"),
                             "%s GitHub never started %s on `main` at `%s`, and the workflow run "
                             "of each could not be identified, so they are not re-run. No train "
                             "is built or landed until they pass; please check and re-run them by "
                             "hand." % (WORKER_PREFIX, ", ".join("`%s`" % n for n in sorted(
                                 x.get("name") or str(x["id"]) for x in unknown.values())), main_sha))
            holds.append("main's tip: GitHub never started %s, and its workflow run could not be "
                         "identified; not re-run: please check it by hand" % ", ".join(
                             sorted(x.get("name") or str(x["id"]) for x in unknown.values())))
        if any(rid not in unknown for rid in j["capacity"]):
            jobs = [x for rid, x in j["capacity"].items() if rid not in unknown]
            names = ", ".join(sorted(x.get("name") or str(x["id"]) for x in jobs))
            rr = self.rerun_jobs(jobs)
            if rr == "rerun":
                holds.append("main's tip: GitHub never started %s (no runner acquired it); "
                             "re-run requested, waiting for it" % names)
            else:
                self.report_once(MACOS_UNRUN_MARKER.format(sha=main_sha, what="tip"),
                                 "%s GitHub has not started %s on `main` at `%s` (runner capacity)%s, "
                                 "so macOS is untested there. No train is built or landed until it "
                                 "runs; please re-run them by hand when macOS runners are available." % (
                                     WORKER_PREFIX, ", ".join("`%s`" % x for x in sorted(
                                         x.get("name") or "" for x in jobs)), main_sha,
                                     " after %d attempts" % MAX_RERUNS if rr == "spent"
                                     else " and its re-run was refused"))
                holds.append("main's tip: GitHub never started %s (%s)" % (
                    names, "attempts spent" if rr == "spent" else "re-run refused"))
        for h in holds:
            self.log("macOS hold: " + h)
        return holds

    def report_once(self, marker, text):
        if any(marker in (c.get("body") or "") for c in self.gh.comments(COORDINATION_ISSUE)):
            return
        self.gh.comment(COORDINATION_ISSUE, text + "\n\n" + marker)

    def run(self):
        main_sha = self.main_sha()
        self.log("main is at %s" % main_sha[:12])
        holds = self.tend_macos(main_sha)
        trains = self.open_trains()
        forced = None
        if len(trains) > 1:
            self.log("more than one train is open (%s); handling the oldest only" % ", ".join(
                "#%d" % t["number"] for t in trains))
        if trains:
            done, forced = self.handle_train(sorted(trains, key=lambda t: t["number"])[0], main_sha, holds)
            if done or len(trains) > 1:
                return
            main_sha = self.main_sha()
        if holds:
            self.log("no new train while macOS is not known good on main")
            return
        self.build(main_sha, forced)

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true", help="print the plan; push, comment and merge nothing")
    ap.add_argument("--repo-dir", default=".", help="a clone of the repository with an 'origin' remote")
    ap.add_argument("--no-local", action="store_true", help="with --dry-run: skip the local trial merge")
    ap.add_argument("--no-regen", action="store_true", help="do not run the generators")
    ap.add_argument("--repo", default=REPO)
    ap.add_argument("--batch", type=int, default=BATCH,
                    help="pull requests per train (default %d, at most %d)" % (BATCH, MAX_BATCH))
    args = ap.parse_args(argv)
    if not 1 <= args.batch <= MAX_BATCH:
        ap.error("--batch must be between 1 and %d" % MAX_BATCH)
    gh = GitHub(args.repo, dry_run=args.dry_run)
    repo_dir = None if (args.dry_run and args.no_local) else os.path.abspath(args.repo_dir)
    lock = None
    if not args.dry_run:
        lock = acquire_lock(repo_dir)
        if lock is None:
            print("merge train: another run holds the lock; not running", file=sys.stderr)
            return 1
    try:
        Run(gh, repo_dir, regen=not args.no_regen, batch=args.batch).run()
    except RuntimeError as e:
        print("merge train: %s" % e, file=sys.stderr)
        return 1
    finally:
        if lock is not None:
            lock.close()
    return 0


def acquire_lock(repo_dir):
    """Serialise acting runs: an exclusive, non-blocking lock on a file in the clone's common git
    directory (shared by its worktrees), held until the run ends. Two runs could otherwise both
    pass tend_macos and land. Returns the open lock file, or None if another run holds it."""
    common = git(repo_dir, "rev-parse", "--git-common-dir").stdout.strip()
    path = os.path.join(repo_dir, common, "merge-train.lock")
    f = open(path, "a+")
    try:
        fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        f.close()
        return None
    return f


if __name__ == "__main__":
    sys.exit(main())
