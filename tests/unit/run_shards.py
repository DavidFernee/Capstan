#!/usr/bin/env python3
"""The shards of tests/run.sh are exactly the whole suite.

CI runs the pull-request suite as five parallel jobs (CAPSTAN_SHARD=hol, hol2, native, rest,
rest2). This checks, without running anything, that:
  - every section is inside exactly one shard block (`if in_shard X; then  # shard X` ...
    `fi  # shard X`, at the start of a line, not nested);
  - between the first block and the summary line, nothing outside a block runs (only blank lines
    and comments), so no test runs only when CAPSTAN_SHARD=all;
  - the shards are hol, hol2, native, rest and rest2, and the `ci` workflow's pull-request matrix
    runs each of them, for every OS and compiler it tests;
  - the HOL libraries, which shards hol and hol2 share, are each in exactly one of them: hol_part
    takes alternate lines of one list, shard hol runs and reports part 1 and shard hol2 part 0,
    and nothing else runs or reports a part;
  - in ci.yml, portable-assurance.yml and anchor-smoke.yml, ordinary pull requests may run a subset
    of the platforms, but merge-train pull requests (train/*) and every other event run all three
    (ubuntu-latest/gcc, ubuntu-latest/clang, macos-latest/clang), so no platform is dropped;
  - ci.yml decides a full run (the nightly, merge trains, a dispatch with full: true) by one
    condition everywhere, and refers to how a run was triggered (the event, its payload, the refs,
    the whole github context, the variables GitHub sets from them, any part of the word schedule)
    only on an allowlist of exact lines (TRIGGER_LINES), matched case-insensitively on every line;
  - no file in bench/, bin/, scripts/, tests/, tools/ or the Makefile (scripts, Capstan, C, JS;
    scanned as bytes) names one of GitHub's event or ref variables, the GITHUB_-prefixed EVENT_*,
    HEAD_REF, BASE_REF and REF*, except on the exact lines EVENT_READS lists with a reason.
    These are textual checks: a name assembled at run time, or a variable read by a program they
    do not scan, is not caught, and is left to review.
With --self-test it also checks that these rules reject a section outside a block, a nested block,
mismatched ends, code between blocks, a shard missing from the workflow, and a HOL part that is
run twice, not run, not reported or reported in the wrong shard.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SHARDS = ("hol", "hol2", "native", "rest", "rest2")
OPEN = re.compile(r"^if in_shard ([a-z0-9]+); then  # shard \1$")
CLOSE = re.compile(r"^fi  # shard ([a-z0-9]+)$")
SECTION = re.compile(r"^\s*section [\"$]")
SUMMARY = re.compile(r'^echo "\$pass passed')
# A full run (tests/run.sh --full, unsharded): the nightly, every merge train and a dispatch with
# full: true. ci.yml writes this one condition wherever it chooses between a full run and the
# shards, so that a train runs exactly what the nightly runs (David, 20 December 2026).
FULL_RUN = ("(github.event_name == 'schedule' || (github.event_name == 'pull_request' && "
            "startsWith(github.head_ref, 'train/')) || (github.event_name == 'workflow_dispatch' && inputs.full))")
MATRIX = re.compile(r"""fromJSON\(""" + re.escape(FULL_RUN) + r""" && '\["all"\]' \|\| '(\[[^']*\])'\)""")
# Each place ci.yml decides between a full run and the shards, written with FULL_RUN (or env.FULL /
# ${FULL}, which is set from it): the shard matrix, the pinned Linux image, FULL itself, the xkb
# header rule, the valgrind install, the --full switch and the coverage evidence.
FULL_USES = (
    "        shard: ${{ fromJSON(" + FULL_RUN + " && '[\"all\"]' || '[\"hol\",\"hol2\",\"native\",\"rest\",\"rest2\"]') }}",
    "    runs-on: ${{ (" + FULL_RUN + " && matrix.target.os == 'ubuntu-latest') && 'ubuntu-24.04' || matrix.target.os }}",
    "      FULL: ${{ " + FULL_RUN + " }}",
    "      XKB_REQUIRE_PINNED_HEADERS: ${{ " + FULL_RUN + " && '1' || '0' }}",
    "        if: env.FULL == 'true' && runner.os == 'Linux'",
    '          if [ "${FULL}" = true ]; then bash tests/run.sh --full; else bash tests/run.sh; fi',
    "        if: success() && env.FULL == 'true' && runner.os == 'Linux'",
)


def check_run_sh(text):
    errors, counts, sections = [], {s: 0 for s in SHARDS}, {s: 0 for s in SHARDS}
    cur, seen_block, done = None, False, False
    for i, line in enumerate(text.split("\n"), 1):
        m_open, m_close = OPEN.match(line), CLOSE.match(line)
        if SUMMARY.match(line):
            if cur:
                errors.append("line %d: summary inside shard %s" % (i, cur))
            done = True
        if m_open:
            if cur:
                errors.append("line %d: shard %s opened inside shard %s" % (i, m_open.group(1), cur))
            if m_open.group(1) not in SHARDS:
                errors.append("line %d: unknown shard %s" % (i, m_open.group(1)))
            if done:
                errors.append("line %d: shard block after the summary" % i)
            cur, seen_block = m_open.group(1), True
            counts.setdefault(cur, 0)
            counts[cur] += 1
            continue
        if m_close:
            if cur != m_close.group(1):
                errors.append("line %d: 'fi  # shard %s' closes %s" % (i, m_close.group(1), cur))
            cur = None
            continue
        if SECTION.match(line):
            if cur is None:
                errors.append("line %d: section outside every shard: %s" % (i, line.strip()[:80]))
            else:
                sections[cur] = sections.get(cur, 0) + 1
        elif cur is None and seen_block and not done and line.strip() and not line.lstrip().startswith("#"):
            errors.append("line %d: code between shard blocks runs only with CAPSTAN_SHARD=all: %s"
                          % (i, line.strip()[:80]))
    if cur:
        errors.append("shard %s is never closed" % cur)
    if not done:
        errors.append("no summary line")
    for s in SHARDS:
        if not sections.get(s):
            errors.append("shard %s has no sections" % s)
    return errors, sections


HOL_PART = """hol_part() { hol_order | awk -v part="$1" 'NR % 2 == part'; }"""
HOL_LINES = {   # shard: the lines that run and report its part, each exactly once, in that shard only
    "hol": ('if [[ "$SHARD" == all ]]; then hol_order | hol_run; else hol_part 1 | hol_run; fi', "hol_report 1"),
    "hol2": ('[[ "$SHARD" == all ]] || hol_part 0 | hol_run', "hol_report 0"),
}


def check_hol_parts(text):
    """Shards hol and hol2 split the HOL libraries exactly: alternate lines of one list."""
    errors, cur, seen = [], None, {}
    lines = text.split("\n")
    if sum(l.startswith(HOL_PART) for l in lines) != 1 or sum(l.startswith("hol_part()") for l in lines) != 1:
        errors.append("tests/run.sh: hol_part must be defined once, as %s" % HOL_PART)
    for i, line in enumerate(lines, 1):
        m_open, m_close = OPEN.match(line), CLOSE.match(line)
        if m_open:
            cur = m_open.group(1)
        elif m_close:
            cur = None
        elif re.search(r"\bhol_(run|report)\b", line) and not re.match(r"hol_(run|report)\(\) \{", line) \
                and not line.lstrip().startswith("#"):
            if cur not in HOL_LINES or line not in HOL_LINES[cur]:
                errors.append("line %d: HOL libraries run or reported outside their shard's two lines: %s"
                              % (i, line.strip()[:80]))
            else:
                seen[(cur, line)] = seen.get((cur, line), 0) + 1
    for shard, want in HOL_LINES.items():
        for line in want:
            if seen.get((shard, line), 0) != 1:
                errors.append("shard %s must have exactly one line '%s' (found %d)"
                              % (shard, line, seen.get((shard, line), 0)))
    return errors


PLATFORMS = [{"os": "ubuntu-latest", "cc": "gcc"}, {"os": "ubuntu-latest", "cc": "clang"},
             {"os": "macos-latest", "cc": "clang"}]
PLATFORM_WORKFLOWS = ("ci.yml", "portable-assurance.yml", "anchor-smoke.yml")
TARGET = re.compile(r"""^\s*target: \$\{\{ fromJSON\(\(github\.event_name != 'pull_request' \|\| """
                    r"""startsWith\(github\.head_ref, 'train/'\)\) && '(\[[^']*\])' \|\| '(\[[^']*\])'\) \}\}\s*$""",
                    re.MULTILINE)


def check_platforms(name, text):
    import json
    m = TARGET.findall(text)
    targets = len(re.findall(r"^\s*target:", text, re.MULTILINE))
    if not m or len(m) != targets or len(set(m)) != 1:
        return ["%s: every platform matrix must be 'target: ${{ fromJSON((github.event_name != "
                "'pull_request' || startsWith(github.head_ref, 'train/')) && '<all>' || '<subset>') }}', "
                "the same in each job" % name]
    full, light = (json.loads(x) for x in m[0])
    errors = []
    if sorted(map(json.dumps, full)) != sorted(map(json.dumps, PLATFORMS)):
        errors.append("%s: trains and main must run all platforms %s, not %s" % (name, PLATFORMS, full))
    if not light or any(t not in full for t in light):
        errors.append("%s: the pull-request platforms %s must be a non-empty subset of %s" % (name, light, full))
    if re.search(r"matrix\.(os|cc)\b", text):
        errors.append("%s: uses matrix.os/matrix.cc; use matrix.target.os/matrix.target.cc" % name)
    return errors


GENERATED = ("CAPSTAN_GENERATED: ${{ (github.event_name == 'pull_request' && "
             "!startsWith(github.head_ref, 'train/')) && 'defer' || 'check' }}")


def check_generated(text):
    """ci.yml defers generated-report freshness only on ordinary pull requests."""
    found = re.findall(r"^\s*CAPSTAN_GENERATED:.*$", text, re.MULTILINE)
    if [l.strip() for l in found] != [GENERATED]:
        return ["ci.yml: the test job must set exactly %s" % GENERATED]
    return []


# ci.yml's references to how a run was triggered: the event and its payload, the refs, the whole
# github context, and the variables GitHub sets from them in every step. Matched case-insensitively
# (expression contexts are case-insensitive: github.EVENT_NAME is github.event_name), on every line,
# comment lines and the lines of folded (>-) and literal (|) blocks included, and so is any part of
# the word schedule ('sched', as format('{0}{1}','sched','ule') or contains() would use it).
TRIGGER_REFS = re.compile(
    r"event_name|github\s*\.\s*event|head_ref|base_ref|github\s*\.\s*ref|github\s*\[|"
    r"tojson\s*\(\s*github|\$\{\{\s*github\s*\}\}|[(,]\s*github\s*[),]|"
    r"github_(event|head_ref|base_ref|ref)|sched",
    re.IGNORECASE)
# The pull-request platform matrix (check_platforms checks it), written the same in every job.
TARGET_LINE = ("        target: ${{ fromJSON((github.event_name != 'pull_request' || startsWith(github.head_ref, "
          "'train/')) && '[{\"os\":\"ubuntu-latest\",\"cc\":\"gcc\"},{\"os\":\"ubuntu-latest\",\"cc\":\"clang\"},"
          "{\"os\":\"macos-latest\",\"cc\":\"clang\"}]' || '[{\"os\":\"ubuntu-latest\",\"cc\":\"gcc\"}]') }}")
# The only lines of ci.yml that may refer to the trigger (an allowlist, exact lines): FULL_USES, and
# these, none of which changes what a test job runs.
TRIGGER_LINES = FULL_USES + (
    "  schedule:",                                                   # the nightly trigger itself
    "  group: ci-${{ github.ref }}",                                 # concurrency: one run per ref
    "  cancel-in-progress: ${{ github.event_name == 'pull_request' }}",  # a newer PR commit cancels
    TARGET_LINE,                                                     # platforms (check_platforms)
    "      " + GENERATED,                                            # report freshness (check_generated)
)


def check_full_run(text):
    """ci.yml decides a full run by FULL_RUN, the same at every place, and refers to how it was
    triggered nowhere else: every line that matches TRIGGER_REFS must be one of TRIGGER_LINES,
    exactly, so a train must run what the nightly runs. The schedule trigger appears once."""
    errors = []
    lines = text.splitlines()
    for want in FULL_USES:
        if lines.count(want) != 1:
            errors.append("ci.yml: expected exactly once: %s" % want.strip())
    if lines.count("  schedule:") > 1:
        errors.append("ci.yml: more than one schedule trigger")
    for i, line in enumerate(lines, 1):
        if TRIGGER_REFS.search(line) and line not in TRIGGER_LINES:
            errors.append("ci.yml line %d: refers to the event, the refs or the github context outside "
                          "the lines allowed to (TRIGGER_LINES); decide a full-run difference by FULL: %s"
                          % (i, line.strip()[:100]))
    return errors


# The scripts in the repository must not tell the nightly from a train either: GitHub sets these
# variables in every step, whatever ci.yml passes. Every read of them (case-insensitively) in
# SCRIPT_DIRS, recursively, and SCRIPT_FILES must be listed in EVENT_READS, as an exact line with
# why it is not a full-run switch. A file is scanned as bytes, so one that is not UTF-8 is scanned
# too, never skipped. Not caught: a name assembled at run time ("GITHUB_" + "REF", os.environ
# iterated) or read by a program this scan does not cover; review catches those.
SCRIPT_DIRS = ("bench", "bin", "scripts", "tests", "tools")
SCRIPT_FILES = ("Makefile",)
SCRIPT_SUFFIXES = (".py", ".sh", ".bash", ".mk", ".cap", ".c", ".h", ".js", "")
EVENT_VARS = re.compile(rb"GITHUB_(EVENT|HEAD_REF|BASE_REF|REF)", re.IGNORECASE)
EVENT_READS = {
    # Both choose the revision whose ledger this one must extend (a pull request: its base; main and
    # tags: the file itself; else main's tip), not what runs. A train is a pull request and is
    # compared with main, at least as strict as the nightly comparing main with itself.
    # (The prefix is joined here so that this file matches no EVENT_VARS line itself.)
    ("bench/limits.py", 'ref = os.environ.get("' + "GIT" + 'HUB_REF", "")'),
    ("bench/limits.py", 'if os.environ.get("' + "GIT" + 'HUB_EVENT_NAME") == "pull_request":'),
}


def check_event_reads(files):
    """files: (path relative to ROOT, bytes). Every line that matches EVENT_VARS must be listed
    in EVENT_READS. This file is not exempt: its own patterns and tests are written so that they
    do not match."""
    errors = []
    for path, data in files:
        for i, raw in enumerate(data.split(b"\n"), 1):
            if not EVENT_VARS.search(raw):
                continue
            try:
                line = raw.decode("utf-8").strip()
            except UnicodeDecodeError:
                line = None   # not UTF-8: never one of EVENT_READS
            if (path, line) not in EVENT_READS:
                errors.append("%s line %d: reads the event or the refs, which can tell the nightly from a "
                              "train; key a full-run difference on ci.yml's FULL (or a variable set from it) "
                              "instead: %s" % (path, i, raw.decode("utf-8", "replace").strip()[:100]))
    return errors


def script_files():
    out = []
    paths = [os.path.join(ROOT, f) for f in SCRIPT_FILES]
    for d in SCRIPT_DIRS:
        for dirpath, dirnames, filenames in os.walk(os.path.join(ROOT, d)):
            dirnames[:] = sorted(n for n in dirnames if not n.startswith("."))
            paths += [os.path.join(dirpath, n) for n in sorted(filenames)
                      if os.path.splitext(n)[1] in SCRIPT_SUFFIXES]
    for path in paths:
        with open(path, "rb") as f:   # an unreadable file fails the check, it is not skipped
            out.append((os.path.relpath(path, ROOT).replace(os.sep, "/"), f.read()))
    return out


def check_workflow(text):
    m = MATRIX.search(text)
    if not m:
        return ["ci.yml: no shard matrix of the form fromJSON(<full run> && '[\"all\"]' || '[...]'), "
                "with the full-run condition FULL_RUN"]
    got = re.findall(r'"([a-z0-9]+)"', m.group(1))
    if sorted(got) != sorted(SHARDS):
        return ["ci.yml: pull-request shards are %s, not %s" % (got, list(SHARDS))]
    return []


def self_test():
    good = ('section() { :; }\nif in_shard rest; then  # shard rest\nsection "a"\nfi  # shard rest\n'
            '# comment\nif in_shard hol; then  # shard hol\nsection "b"\nfi  # shard hol\n'
            'if in_shard hol2; then  # shard hol2\nsection "b2"\nfi  # shard hol2\n'
            'if in_shard native; then  # shard native\nsection "c"\nfi  # shard native\n'
            'if in_shard rest2; then  # shard rest2\nsection "a2"\nfi  # shard rest2\n'
            'echo "$pass passed"\n')
    assert check_run_sh(good)[0] == [], check_run_sh(good)
    bad = {
        "section outside": good.replace("# comment\n", 'section "x"\n'),
        "code between": good.replace("# comment\n", "ok thing\n"),
        "nested": good.replace('section "a"\n', 'if in_shard hol; then  # shard hol\n'),
        "mismatch": good.replace("fi  # shard rest", "fi  # shard hol"),
        "missing shard": good.replace('section "c"\n', ""),
        "unknown": good.replace("in_shard native; then  # shard native", "in_shard x; then  # shard x"),
    }
    for what, text in bad.items():
        assert check_run_sh(text)[0], "self-test: %s was not rejected" % what
    wf = FULL_USES[0]
    # Negative controls: every way the reviewers found to tell a run's trigger outside the allowlist.
    # (Environment names are written with @G for the prefix, so that this file itself matches no
    # EVENT_VARS line and needs no exemption from the script scan.)
    G = lambda t: t.replace("@G", "GIT" + "HUB")
    allowed = "\n".join(TRIGGER_LINES)
    assert check_full_run(allowed) == [], check_full_run(allowed)
    forms = (
        '          if [ "${EVENT}" = "schedule" ]; then bash tests/run.sh --full; fi',
        '        if: github.event_name == "schedule"',
        "        if: ${{ github.event.schedule != '' }}",
        "        if: github.event.schedule",
        "      NIGHTLY: ${{ github.event_name == 'schedule' }}",
        "      EVENT: ${{ github.event_name }}",
        "      EVENT: ${{github.event_name}}",
        "        if: github.event_name != 'pull_request'",
        "        if: contains(github.event_name,'sched')",
        "        if: startsWith(github.event_name, 'sch')",
        "        if: ${{ format('{0}{1}','sched','ule') == github.event_name }}",
        "        if: >-\n          github.event_name\n          == 'sched'",
        "        if: >-\n          format('{0}', github.event_name)\n          == 'schedule'",
        "      E: ${{ github.EVENT_NAME }}",
        "      E: ${{ github['event_name'] }}",
        "      E: ${{ github [ 'event_name' ] }}",
        "      E: ${{ format('{0}', github.event_name) }}",
        "      E: ${{ github.event_name || 'x' }}",
        "      E: ${{ toJSON(github) }}",
        "      E: ${{ ToJson( github ) }}",
        "      E: ${{ github }}",
        "      E: ${{ format('{0}', github) }}",
        "        if: github.head_ref == ''",
        "        if: github.base_ref != ''",
        "        if: github.ref == 'refs/heads/main'",
        "      R: ${{ github.ref_name }}",
        G('          case "$@G_EVENT_NAME" in schedule) full=1 ;; esac'),
        G('          if [ "$@G_EVENT_NAME" != pull_request ]; then bash tests/run.sh --full; fi'),
        G('          if [ -z "$@G_HEAD_REF" ]; then bash tests/run.sh --full; fi'),
        G('          if [ "${@G_REF}" = refs/heads/main ]; then bash tests/run.sh --full; fi'),
        G('          [ -n "${@G_BASE_REF:-}" ] || full=1'),
        G('          jq -r .schedule "$@G_EVENT_PATH"'),
        "    schedule:",
        "  # a schedule comment",
        "  group: ci-${{ github.ref }}-x",
    )
    for form in forms:
        assert check_full_run(allowed + "\n" + form), "not caught: " + form
    assert check_full_run(allowed + "\n  schedule:"), "a second schedule trigger"
    assert check_full_run("\n".join(FULL_USES[1:])), "the shard matrix without the full-run condition"
    assert check_full_run("\n".join(FULL_USES).replace("'train/'", "'trains/'")), "trains not full"
    limits = G('if os.environ.get("@G_EVENT_NAME") == "pull_request":')
    ref = G('ref = os.environ.get("@G_REF", "")')
    assert check_event_reads([("bench/limits.py", ("        " + limits + "\n        " + ref + "\n").encode())]) == []
    for path, line in (("tests/shroud/check_xkb.py",
                        G('if os.environ.get("@G_EVENT_NAME") == "schedule" or os.environ.get("X") == "1":')),
                       ("tests/x.sh", G('if [ "$@G_EVENT_NAME" = schedule ]; then full=1; fi')),
                       ("tests/x.sh", G('case "$@G_EVENT_NAME" in schedule) full=1 ;; esac')),
                       ("tests/x.sh", G('[ -z "$@G_HEAD_REF" ] && full=1')),
                       ("tests/x.sh", G('[ -n "$@G_BASE_REF" ] || full=1')),
                       ("tests/x.py", G("nightly = os.environ['@G_EVENT_NAME'] == 'schedule'")),
                       ("tests/x.py", G("payload = json.load(open(os.environ['@G_EVENT_PATH']))")),
                       ("tests/x.py", G("main = os.environ.get('@G_REF_NAME') == 'main'")),
                       ("tests/x.py", G("nightly = os.environ.get('@G_event_name'.upper())")),
                       ("tests/x.cap", G('string e = env_get("@G_EVENT_NAME");')),
                       ("tests/x.c", G('const char *e = getenv("@G_HEAD_REF");')),
                       ("tests/x.js", G("const e = process.env.@G_EVENT_NAME;")),
                       ("bench/other.py", limits),
                       ("bench/limits.py", limits + "  # changed")):
        assert check_event_reads([(path, (line + "\n").encode())]), "not caught: %s: %s" % (path, line)
    # A file that is not UTF-8 is scanned, not skipped.
    assert check_event_reads([("tests/x.bin", b"\xff\xfe" + G("@G_EVENT_NAME").encode() + b"\xff\n")])
    assert check_event_reads([("bench/limits.py", b"\xff" + limits.encode() + b"\n")])
    assert check_workflow(wf.replace(" || (github.event_name == 'pull_request' && startsWith(github.head_ref, 'train/'))", "")), \
        "a matrix whose trains are not full"
    assert check_workflow(wf) == []
    assert check_workflow(wf.replace(',"rest"', ""))
    assert check_workflow(wf.replace(',"hol2"', "")), "the second HOL shard missing from the workflow"
    hol = (HOL_PART + "   # comment\nhol_run() {\n  xargs\n}\nhol_report() {\n}\n"
           "if in_shard hol; then  # shard hol\n%s\n%s\nfi  # shard hol\n"
           "if in_shard hol2; then  # shard hol2\n%s\n%s\nfi  # shard hol2\n" % (HOL_LINES["hol"] + HOL_LINES["hol2"]))
    assert check_hol_parts(hol) == [], check_hol_parts(hol)
    assert check_hol_parts(hol.replace("NR % 2 == part", "NR % 3 == part")), "parts that do not cover the list"
    assert check_hol_parts(hol.replace("hol_report 0\n", "")), "a part not reported"
    assert check_hol_parts(hol.replace("hol_report 0\n", "hol_report 1\n")), "a part reported in the wrong shard"
    assert check_hol_parts(hol.replace("hol_report 1\n", "hol_report 1\nhol_report 1\n")), "a part reported twice"
    assert check_hol_parts(hol.replace(HOL_LINES["hol2"][0] + "\n", "")), "a part not run"
    assert check_hol_parts(hol.replace("hol_part 0 | hol_run", "hol_part 1 | hol_run")), "the same part run in both shards"
    assert check_hol_parts(hol + "hol_report 0\n"), "a report outside the shards"
    assert check_workflow("shard: [hol]")
    assert check_generated("      " + GENERATED + "\n") == []
    assert check_generated("      CAPSTAN_GENERATED: defer\n"), "always deferred"
    assert check_generated(""), "not set"
    assert check_generated(("      " + GENERATED + "\n") * 2), "set twice"
    full = '[{"os":"ubuntu-latest","cc":"gcc"},{"os":"ubuntu-latest","cc":"clang"},{"os":"macos-latest","cc":"clang"}]'
    tgt = ("        target: ${{ fromJSON((github.event_name != 'pull_request' || startsWith(github.head_ref, "
           "'train/')) && '%s' || '%s') }}\n")
    light = '[{"os":"ubuntu-latest","cc":"gcc"}]'
    assert check_platforms("w", tgt % (full, light)) == []
    assert check_platforms("w", tgt % (light, light)), "a platform dropped from trains"
    assert check_platforms("w", tgt % (full, '[{"os":"windows-latest","cc":"msvc"}]')), "PR platform not in full"
    assert check_platforms("w", tgt % (full, "[]")), "empty PR set"
    assert check_platforms("w", (tgt % (full, light)).replace("train/", "release/")), "wrong condition"
    assert check_platforms("w", tgt % (full, light) + "runs-on: ${{ matrix.os }}\n"), "stale matrix.os"
    assert check_platforms("w", tgt % (full, light) * 2) == [], "two jobs, same rule"
    assert check_platforms("w", tgt % (full, light) + tgt % (light, light)), "two jobs, one drops a platform"
    assert check_platforms("w", tgt % (full, light) + "        target:\n          - {os: x}\n"), "a job with a plain list"


def main(argv):
    if "--self-test" in argv:
        self_test()
    with open(os.path.join(ROOT, "tests", "run.sh"), encoding="utf-8") as f:
        run_sh = f.read()
        errors, sections = check_run_sh(run_sh)
        errors += check_hol_parts(run_sh)
    with open(os.path.join(ROOT, ".github", "workflows", "ci.yml"), encoding="utf-8") as f:
        text = f.read()
        errors += check_workflow(text) + check_generated(text) + check_full_run(text)
    errors += check_event_reads(script_files())
    for name in PLATFORM_WORKFLOWS:
        with open(os.path.join(ROOT, ".github", "workflows", name), encoding="utf-8") as f:
            errors += check_platforms(name, f.read())
    if errors:
        print("\n".join(errors))
        return 1
    print("tests/run.sh shards cover the suite: %s sections, each in one shard; the HOL libraries are split exactly between hol and hol2; ci.yml runs all five; trains and main run every platform in %s%s"
          % (", ".join("%s %d" % (s, sections[s]) for s in SHARDS), ", ".join(PLATFORM_WORKFLOWS),
             "; negative controls rejected" if "--self-test" in argv else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
