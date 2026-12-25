#!/usr/bin/env python3
"""The shards of tests/run.sh are exactly the whole suite.

CI runs the suite as parallel jobs, one per shard (CAPSTAN_SHARD): pull requests and pushes as
hol, hol2, native, rest and rest2; a full run (tests/run.sh --full: the nightly, merge trains, a
dispatch with full: true) as linux1 to linux5 on Linux and macos1 to macos3 on macOS. Each shard
block of tests/run.sh belongs to one part, and a shard is a set of parts (shard_parts). This
checks, without running anything, that:
  - every section is inside exactly one shard block (`if in_shard X; then  # shard X` ...
    `fi  # shard X`, at the start of a line, not nested), each part has sections, and every part
    is one that shard_parts names;
  - between the first block and the summary line, nothing outside a block runs (only blank lines
    and comments), so no test runs only when CAPSTAN_SHARD=all;
  - shard_parts lists exactly the shards of the three families (FAMILIES), each as one line of a
    fixed form, and each family divides the parts exactly: every part is in one shard of each
    family, so every section, and every full-only step (each line that reads FULL, all inside
    sections), runs in exactly one shard of each family; in_shard and the choice of parts are
    defined by exact lines, and nothing else in tests/run.sh, or in the scripts it runs, reads
    the shard (SHARD, PARTS, CAPSTAN_SHARD), so no shard can skip what its parts hold;
  - the `ci` workflow's pull-request matrix runs each pull-request shard, for every OS and
    compiler it tests; its full-run matrix, less its excludes, runs exactly the Linux family on
    each Linux platform and exactly the macOS family on macOS, and the excludes name only full-run
    shards, so they remove nothing from a pull request's matrix; and the coverage evidence is
    uploaded by the Linux shard that runs the coverage section;
  - the HOL libraries, which shards hol and hol2 share, are each in exactly one of them: hol_part
    takes alternate lines of one list, shard hol runs and reports part 1 and shard hol2 part 0,
    and nothing else runs or reports a part;
  - in ci.yml, portable-assurance.yml and anchor-smoke.yml, ordinary pull requests may run a subset
    of the platforms, but merge-train pull requests (train/*) and every other event run all three
    (ubuntu-latest/gcc, ubuntu-latest/clang, macos-latest/clang), so no platform is dropped;
  - ci.yml decides a full run (the nightly, merge trains, a dispatch with full: true) by one
    condition everywhere, and refers to how a run was triggered (the github context in any form,
    GitHub's variables other than a few that say nothing about the trigger, the event payload's
    file, the names event_name, head_ref, base_ref and workflow_ref, any part of the word
    schedule), matched case-insensitively on every line, only on an allowlist of exact lines
    (TRIGGER_LINES), each of which appears exactly as often, and under exactly the keys, PLACES
    gives; and every `uses:` is a step's use of another repository's action pinned to a commit
    (no reusable workflows, no local or own-repository actions, which would get the caller's
    context unchecked);
  - no file in bench/, bin/, scripts/, tests/, tools/ or the Makefile (scripts, Capstan, C, JS;
    scanned as bytes) names one of GitHub's variables other than those safe ones, or the event
    payload's file, except on the exact lines EVENT_READS lists with a reason.
    ci.yml may not grant an OIDC token (id-token, or write-all), whose claims carry the ref and
    the event; YAML anchors, aliases and merge keys, which could move a line without moving its
    text, are refused.
    These are textual checks, and some run-time signals are beyond them: a name assembled at run
    time; a variable read by a program they do not scan (a third-party action, for one); the
    checkout's git state (a branch on the nightly, a detached merge commit on a pull request); the
    payload file reached by a run-time glob; GitHub's public API queried with curl; and an OIDC
    token obtained some way this check does not see. These are left to review.
With --self-test it also checks that these rules reject a section outside a block, a nested block,
mismatched ends, code between blocks, a shard missing from the workflow, and a HOL part that is
run twice, not run, not reported or reported in the wrong shard.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SHARDS = ("hol", "hol2", "native", "rest", "rest2")
# The three families of shards: each divides the parts of tests/run.sh exactly (shard_parts there).
LINUX_SHARDS = ("linux1", "linux2", "linux3", "linux4", "linux5")
MACOS_SHARDS = ("macos1", "macos2", "macos3")
FAMILIES = (("pull-request", SHARDS), ("full-run Linux", LINUX_SHARDS), ("full-run macOS", MACOS_SHARDS))
OPEN = re.compile(r"^if in_shard ([a-z0-9]+); then  # shard \1$")
CLOSE = re.compile(r"^fi  # shard ([a-z0-9]+)$")
SECTION = re.compile(r"^\s*section [\"$]")
SUMMARY = re.compile(r'^echo "\$pass passed')
# A full run (tests/run.sh --full, unsharded): the nightly, every merge train and a dispatch with
# full: true. ci.yml writes this one condition wherever it chooses between a full run and the
# shards, so that a train runs exactly what the nightly runs (David, 20 December 2026).
FULL_RUN = ("(github.event_name == 'schedule' || (github.event_name == 'pull_request' && "
            "startsWith(github.head_ref, 'train/')) || (github.event_name == 'workflow_dispatch' && inputs.full))")
MATRIX = re.compile(r"""fromJSON\(""" + re.escape(FULL_RUN) + r""" && '(\[[^']*\])' \|\| '(\[[^']*\])'\)""")
json_list = lambda names: "[" + ",".join('"%s"' % n for n in names) + "]"
# The Linux shard that uploads build/coverage-evidence.json: the one whose parts hold the coverage
# section (check_coverage_evidence).
COVERAGE_SHARD = "linux5"
# Each place ci.yml decides between a full run and the shards, written with FULL_RUN (or env.FULL /
# ${FULL}, which is set from it): the shard matrix, the pinned Linux image, FULL itself, the xkb
# header rule, the --full switch and the coverage evidence (the benchmark gate needs no valgrind
# since decision 12, so the workflow no longer installs it).
FULL_USES = (
    "        shard: ${{ fromJSON(" + FULL_RUN + " && '" + json_list(LINUX_SHARDS + MACOS_SHARDS) + "' || '"
    + json_list(SHARDS) + "') }}",
    "    runs-on: ${{ (" + FULL_RUN + " && matrix.target.os == 'ubuntu-latest') && 'ubuntu-24.04' || matrix.target.os }}",
    "      FULL: ${{ " + FULL_RUN + " }}",
    "      XKB_REQUIRE_PINNED_HEADERS: ${{ " + FULL_RUN + " && '1' || '0' }}",
    '          if [ "${FULL}" = true ]; then bash tests/run.sh --full; else bash tests/run.sh; fi',
    "        if: success() && env.FULL == 'true' && runner.os == 'Linux' && matrix.shard == '" + COVERAGE_SHARD + "'",
)


def check_run_sh(text, parts=SHARDS):
    """parts: the parts the blocks may name (shard_parts' parts; the pull-request shards in the
    self-test's small examples). Returns (errors, sections per part, part of each line in a block)."""
    errors, counts, sections, where = [], {s: 0 for s in parts}, {s: 0 for s in parts}, {}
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
            if m_open.group(1) not in parts:
                errors.append("line %d: unknown part %s (not in shard_parts)" % (i, m_open.group(1)))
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
        if cur is not None:
            where[i] = cur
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
    for s in parts:
        if not sections.get(s):
            errors.append("shard %s has no sections" % s)
    return errors, sections, where


# shard_parts in tests/run.sh: one line per shard, `    NAME) echo "PART PART..." ;;`, then
# `    *) return 1 ;;`, inside `case "$1" in` ... `esac`.
TABLE_START = "shard_parts() {   # shard_parts NAME: the parts of shard NAME (one line per shard, in this exact form)"
TABLE_ROW = re.compile(r'^    ([a-z0-9]+)\) echo "([a-z0-9]+(?: [a-z0-9]+)*)" ;;$')
TABLE_BODY = ('  case "$1" in', None, '    *) return 1 ;;', "  esac", "}")
# The only lines of tests/run.sh that read the shard: how CAPSTAN_SHARD becomes SHARD and PARTS,
# in_shard itself, the HOL lines (HOL_LINES) and the summary. A line elsewhere that read SHARD or
# PARTS could make a shard skip part of what its parts hold.
SHARD_LINES = (
    'SHARD="${CAPSTAN_SHARD:-all}"',
    'if [[ "$SHARD" == all ]]; then PARTS=""',
    'elif ! PARTS="$(shard_parts "$SHARD")"; then',
    '  echo "CAPSTAN_SHARD must be all or a shard that shard_parts lists (hol, hol2, native, rest, rest2, '
    'linux1 to linux5, macos1 to macos3), not $SHARD" >&2; exit 2',
    'in_shard() { [[ "$SHARD" == all || " $PARTS " == *" $1 "* ]]; }',
    'echo "$pass passed, $fail failed$([[ "$SHARD" != all ]] && echo " (shard $SHARD)")"',
)
SHARD_REFS = re.compile(r"\bSHARD\b|\bPARTS\b|CAPSTAN_SHARD")


def shard_table(text):
    """(errors, {shard: [parts]}) from shard_parts in tests/run.sh."""
    lines = text.split("\n")
    if lines.count(TABLE_START) != 1:
        return ["tests/run.sh: shard_parts must be defined once, as: %s" % TABLE_START], {}
    i = lines.index(TABLE_START) + 1
    errors, table = [], {}
    if lines[i] != TABLE_BODY[0]:
        return ["tests/run.sh line %d: expected %s" % (i + 1, TABLE_BODY[0])], {}
    i += 1
    while i < len(lines) and TABLE_ROW.match(lines[i]):
        m = TABLE_ROW.match(lines[i])
        if m.group(1) in table:
            errors.append("tests/run.sh line %d: shard %s listed twice" % (i + 1, m.group(1)))
        table[m.group(1)] = m.group(2).split()
        i += 1
    if lines[i:i + 3] != list(TABLE_BODY[2:]):
        errors.append("tests/run.sh line %d: shard_parts must be rows of the form '    NAME) echo \"PARTS\" ;;' "
                      "and then end with %s" % (i + 1, " / ".join(TABLE_BODY[2:])))
    return errors, table


def check_table(table, block_parts):
    """Each family is exactly its shards in shard_parts, and divides the parts exactly: every
    part (every name a block uses) is in one shard of the family, once."""
    errors = []
    every = [s for _, shards in FAMILIES for s in shards]
    for s in table:
        if s not in every:
            errors.append("tests/run.sh: shard_parts lists %s, which is in no family (%s)" % (s, ", ".join(every)))
    for family, shards in FAMILIES:
        got = {}
        for s in shards:
            if s not in table:
                errors.append("tests/run.sh: the %s shard %s is missing from shard_parts" % (family, s))
                continue
            for part in table[s]:
                got.setdefault(part, []).append(s)
        for part, where in sorted(got.items()):
            if len(where) != 1:
                errors.append("tests/run.sh: part %s is in %d %s shards (%s); it must be in exactly one"
                              % (part, len(where), family, ", ".join(where)))
            if part not in block_parts:
                errors.append("tests/run.sh: the %s shard %s names part %s, which no block uses"
                              % (family, where[0], part))
        for part in block_parts:
            if part not in got:
                errors.append("tests/run.sh: part %s is in no %s shard, so the %s jobs would not run it"
                              % (part, family, family))
    return errors


def check_shard_reads(text):
    """Only SHARD_LINES (each exactly once) and HOL_LINES read the shard in tests/run.sh."""
    errors = []
    lines = text.split("\n")
    hol = [l for pair in HOL_LINES.values() for l in pair]
    for i, line in enumerate(lines, 1):
        if line.lstrip().startswith("#") or not SHARD_REFS.search(line):
            continue
        if line not in SHARD_LINES and line not in hol:
            errors.append("tests/run.sh line %d: reads the shard outside in_shard (SHARD_LINES): %s"
                          % (i, line.strip()[:100]))
    for want in SHARD_LINES:
        if lines.count(want) != 1:
            errors.append("tests/run.sh: expected exactly once: %s" % want.strip())
    return errors


def check_script_shard_reads(files):
    """files: (path relative to ROOT, bytes). No script but tests/run.sh (and this file) names
    CAPSTAN_SHARD, so no test can tell which shard runs it."""
    name = ("CAPSTAN" + "_SHARD").encode()
    return ["%s: names %s; only tests/run.sh may read the shard" % (path, name.decode())
            for path, data in files if name in data and path not in ("tests/run.sh", "tests/unit/run_shards.py")]


FULL_REF = re.compile(r"\bFULL\b")


def full_steps(text, where):
    """The lines of tests/run.sh after the first shard block that read FULL (the full-only steps),
    each with its part; errors for one outside a block."""
    errors, steps = [], []
    lines = text.split("\n")
    first = min(where) if where else len(lines) + 1
    for i, line in enumerate(lines, 1):
        if i < first or line.lstrip().startswith("#") or not FULL_REF.search(line):
            continue
        if i not in where:
            errors.append("tests/run.sh line %d: a full-only step outside every shard block: %s" % (i, line.strip()[:80]))
        else:
            steps.append((i, where[i]))
    return errors, steps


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


# ci.yml's references to how a run was triggered, matched case-insensitively (expression contexts
# are case-insensitive: github.EVENT_NAME is github.event_name) on every line, comment lines and
# the lines of folded (>-) and literal (|) blocks included:
#   - the github context in any form: any property (github.event, github.ref, github.workflow_ref,
#     github.actor...), github[...], github alone (toJSON(github), ${{ github }}, format('{0}',
#     github)); `github` inside a URL, a path or a longer name (https://github.com, .github/) is not
#     the context;
#   - any of GitHub's GITHUB_-prefixed variables but those in SAFE_GH_VARS (the event name,
#     the refs, the workflow ref, the actor..., read in run: steps);
#   - the event payload by its path (event[.]json, _github[_]workflow) and these names however reached:
#     event_name, head_ref, base_ref, workflow_ref, and any part of the word schedule ('sched', as
#     format('{0}{1}','sched','ule') or contains() would use it).
# GitHub's variables that say nothing about the trigger: files a step writes to, the checkout and
# whether this is Actions at all.
SAFE_GH_VARS = ("ENV", "OUTPUT", "PATH", "STEP_SUMMARY", "WORKSPACE", "ACTIONS")
TRIGGER_REFS = re.compile(
    r"(?<![\w/.-])github(?![\w-])|github_(?!(%s)\b)\w+|event_name|head_ref|base_ref|workflow_ref|"
    r"_github[_]workflow|event\.json|sched" % "|".join(SAFE_GH_VARS),
    re.IGNORECASE)
# The pull-request platform matrix (check_platforms checks it), written the same in every job.
TARGET_LINE = ("        target: ${{ fromJSON((github.event_name != 'pull_request' || startsWith(github.head_ref, "
          "'train/')) && '[{\"os\":\"ubuntu-latest\",\"cc\":\"gcc\"},{\"os\":\"ubuntu-latest\",\"cc\":\"clang\"},"
          "{\"os\":\"macos-latest\",\"cc\":\"clang\"}]' || '[{\"os\":\"ubuntu-latest\",\"cc\":\"gcc\"}]') }}")
GROUP_LINE = "  group: ci-${{ github.ref }}"
CANCEL_LINE = "  cancel-in-progress: ${{ github.event_name == 'pull_request' }}"
# The only lines of ci.yml that may refer to the trigger (an allowlist, exact lines): FULL_USES, and
# these, none of which changes what a test job runs. Each must appear exactly as often as given, and
# only where given: PLACES lists, for each occurrence, the keys that enclose it, innermost first.
TRIGGER_LINES = FULL_USES + (
    "  schedule:",                     # the nightly trigger itself
    GROUP_LINE,                        # concurrency: one run per ref
    CANCEL_LINE,                       # a newer pull-request commit cancels the older run
    TARGET_LINE,                       # platforms (check_platforms)
    "      " + GENERATED,              # report freshness (check_generated)
)
PLACES = {
    "  schedule:": [("on:",)],
    GROUP_LINE: [("concurrency:",)],
    CANCEL_LINE: [("concurrency:",)],
    TARGET_LINE: [("      matrix:", "    strategy:", "  test:", "jobs:"),
                  ("      matrix:", "    strategy:", "  test-gate:", "jobs:")],
    "      " + GENERATED: [("    env:", "  test:", "jobs:")],
}
# A step may use an action only from another repository, pinned to a commit; a job may not call a
# workflow (`uses:` on a job), and nothing may use this repository's own workflows or actions
# (./ or DavidFernee/Capstan), which would run with the caller's github context, unchecked here.
STEP_USES = re.compile(r"^(      - |        )uses: (?!davidfernee/capstan[/@])[\w.-]+/[\w.-]+@[0-9a-f]{40}( #.*)?$",
                       re.IGNORECASE)


# A permission that grants an OIDC token, at workflow or job level: id-token itself, or write-all.
OIDC = re.compile(r"id[-_]token|write-all", re.IGNORECASE)
# YAML anchors (&a), aliases (*a) and merge keys (<<:), as a value or a list item.
ANCHOR = re.compile(r"<<\s*:|:\s+[&*][\w-]|^\s*-\s+[&*][\w-]|^\s*[&*][\w-]")


def enclosing(lines, i):
    """The keys that enclose line i (0-based), innermost first: each earlier line, not blank and
    not a comment, indented less than the one before it."""
    out, indent = [], len(lines[i]) - len(lines[i].lstrip(" "))
    for j in range(i - 1, -1, -1):
        line = lines[j]
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        k = len(line) - len(line.lstrip(" "))
        if k < indent:
            out.append(line.rstrip())
            indent = k
            if k == 0:
                break
    return tuple(out)


def previous_code(lines, i):
    for j in range(i - 1, -1, -1):
        if lines[j].strip() and not lines[j].lstrip().startswith("#"):
            return lines[j]
    return None


def check_full_run(text):
    """ci.yml decides a full run by FULL_RUN, the same at every place, and refers to how it was
    triggered nowhere else: every line that matches TRIGGER_REFS must be one of TRIGGER_LINES,
    exactly. FULL_USES appear once each; every other allowed line appears exactly as often as
    PLACES says, each time under the keys PLACES gives (group and cancel-in-progress directly under
    the top-level concurrency:, one after the other). Every `uses:` is a step's, of another
    repository's action pinned to a commit (STEP_USES)."""
    errors = []
    lines = text.splitlines()
    for want in FULL_USES:
        if lines.count(want) != 1:
            errors.append("ci.yml: expected exactly once: %s" % want.strip())
    for want, places in PLACES.items():
        found = sorted(enclosing(lines, i) for i, l in enumerate(lines) if l == want)
        if found != sorted(places):
            errors.append("ci.yml: expected %d time(s), under %s: %s; found under %s"
                          % (len(places), " and ".join(" < ".join(p) for p in places), want.strip(),
                             " and ".join(" < ".join(p) for p in found) or "nothing"))
    for i, l in enumerate(lines):
        if l == GROUP_LINE and previous_code(lines, i) != "concurrency:":
            errors.append("ci.yml line %d: the concurrency group must come first under concurrency:" % (i + 1))
        if l == CANCEL_LINE and previous_code(lines, i) != GROUP_LINE:
            errors.append("ci.yml line %d: cancel-in-progress must follow the concurrency group" % (i + 1))
    for i, line in enumerate(lines, 1):
        if TRIGGER_REFS.search(line) and line not in TRIGGER_LINES:
            errors.append("ci.yml line %d: refers to the event, the refs or the github context outside "
                          "the lines allowed to (TRIGGER_LINES); decide a full-run difference by FULL: %s"
                          % (i, line.strip()[:100]))
        if OIDC.search(line) and not line.lstrip().startswith("#"):
            errors.append("ci.yml line %d: grants an OIDC token (id-token, or write-all), whose claims carry "
                          "the ref and the event: %s" % (i, line.strip()[:100]))
        if ANCHOR.search(line) and not line.lstrip().startswith("#"):
            errors.append("ci.yml line %d: a YAML anchor, alias or merge key, which could carry an allowed "
                          "line somewhere PLACES does not check: %s" % (i, line.strip()[:100]))
        if re.search(r"\buses\s*:", line, re.IGNORECASE) and not line.lstrip().startswith("#") \
                and not STEP_USES.match(line):
            errors.append("ci.yml line %d: a reusable workflow, a local action or an unpinned action; "
                          "only another repository's action pinned to a commit may be used: %s"
                          % (i, line.strip()[:100]))
    return errors


# The scripts in the repository must not tell the nightly from a train either: GitHub sets its
# variables in every step, whatever ci.yml passes, and writes the event payload to a file. In
# SCRIPT_DIRS, recursively, and SCRIPT_FILES, every line that names one of GitHub's GITHUB_-prefixed
# variables other than SAFE_GH_VARS (the event name and path, the refs, the workflow ref, the
# actor...), or the payload's file (event[.]json, _github[_]workflow), matched case-insensitively, must
# be listed in EVENT_READS, as an exact line with why it is not a full-run switch. A file is scanned
# as bytes, so one that is not UTF-8 is scanned too, never skipped. Not caught: a name assembled at
# run time ("GIT" "HUB_REF", os.environ iterated), or read by a program outside these files (a
# third-party action ci.yml uses, for one); review catches those.
SCRIPT_DIRS = ("bench", "bin", "scripts", "tests", "tools")
SCRIPT_FILES = ("Makefile",)
SCRIPT_SUFFIXES = (".py", ".sh", ".bash", ".mk", ".cap", ".c", ".h", ".js", "")
EVENT_VARS = re.compile(rb"github_(?!(%s)\b)\w+|_github[_]workflow|event\.json"
                        % "|".join(SAFE_GH_VARS).encode(), re.IGNORECASE)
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
                errors.append("%s line %d: reads the event, the refs or the event payload, which can tell the "
                              "nightly from a train; key a full-run difference on ci.yml's FULL (or a variable "
                              "set from it) instead: %s" % (path, i, raw.decode("utf-8", "replace").strip()[:100]))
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


EXCLUDE = re.compile(r"^          - \{target: (\{[^{}]*\}), shard: ([a-z0-9]+)\}$")


def check_workflow(text):
    """The shard matrix: the pull-request shards, or in a full run the Linux and macOS families;
    and the full run's excludes, which leave exactly the Linux family on each Linux platform and
    exactly the macOS family on macOS, and name only full-run shards (so a pull request's matrix
    loses nothing)."""
    import json
    m = MATRIX.search(text)
    if not m:
        return ["ci.yml: no shard matrix of the form fromJSON(<full run> && '[...]' || '[...]'), "
                "with the full-run condition FULL_RUN"]
    full, got = (re.findall(r'"([a-z0-9]+)"', g) for g in m.groups())
    errors = []
    if sorted(got) != sorted(SHARDS) or len(set(got)) != len(got):
        errors.append("ci.yml: pull-request shards are %s, not %s" % (got, list(SHARDS)))
    if sorted(full) != sorted(LINUX_SHARDS + MACOS_SHARDS) or len(set(full)) != len(full):
        errors.append("ci.yml: full-run shards are %s, not %s" % (full, list(LINUX_SHARDS + MACOS_SHARDS)))
    lines = text.splitlines()
    starts = [i for i, l in enumerate(lines) if l == "        exclude:"]
    excludes = []
    if len(starts) != 1 or enclosing(lines, starts[0])[:3] != ("      matrix:", "    strategy:", "  test:"):
        errors.append("ci.yml: the test job's matrix must have one exclude: list")
    else:
        i = starts[0] + 1
        while i < len(lines) and (EXCLUDE.match(lines[i]) or lines[i].lstrip().startswith("#")):
            if EXCLUDE.match(lines[i]):
                t, sh = EXCLUDE.match(lines[i]).groups()
                try:
                    t = json.loads(re.sub(r"([a-z]+): ([a-z0-9.-]+)", r'"\1": "\2"', t))
                except ValueError:
                    errors.append("ci.yml line %d: an exclude's target is not {os: X, cc: Y}" % (i + 1))
                    t = None
                excludes.append((t, sh))
            i += 1
        if i < len(lines) and lines[i].startswith("          ") and lines[i].strip():
            errors.append("ci.yml line %d: every exclude must be '- {target: {os: X, cc: Y}, shard: S}': %s"
                          % (i + 1, lines[i].strip()[:80]))
    for t, sh in excludes:
        if sh not in LINUX_SHARDS + MACOS_SHARDS:
            errors.append("ci.yml: an exclude names %s, which is not a full-run shard, so it would remove a "
                          "job from a pull request's matrix" % sh)
        if t not in PLATFORMS:
            errors.append("ci.yml: an exclude names target %s, which is not one of %s" % (t, PLATFORMS))
    for t in PLATFORMS:
        want = MACOS_SHARDS if t["os"].startswith("macos") else LINUX_SHARDS
        runs = [sh for sh in full if (t, sh) not in excludes]
        if sorted(runs) != sorted(want):
            errors.append("ci.yml: a full run on %s/%s runs shards %s, not exactly %s"
                          % (t["os"], t["cc"], runs, list(want)))
    return errors


def check_coverage_evidence(table, sections_of):
    """The Linux shard that uploads the coverage evidence (COVERAGE_SHARD, in FULL_USES) is the
    one that runs the coverage section. sections_of: part -> section titles."""
    holders = [s for s in LINUX_SHARDS if any("coverage" in sections_of.get(p, ()) for p in table.get(s, ()))]
    if holders != [COVERAGE_SHARD]:
        return ["ci.yml uploads the coverage evidence from %s, but the coverage section is in %s"
                % (COVERAGE_SHARD, holders or "no Linux shard")]
    return []


def section_titles(text, where):
    """part -> the titles of its sections (`section "title"`)."""
    out = {}
    for i, line in enumerate(text.split("\n"), 1):
        m = re.match(r'^\s*section "([^"]*)"', line)
        if m and i in where:
            out.setdefault(where[i], []).append(m.group(1))
    return out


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
    pin = "@" + "0" * 40
    allowed = "\n".join((
        "on:", "  schedule:", "    - cron: \"17 15 * * *\"", "concurrency:", GROUP_LINE, CANCEL_LINE,
        "jobs:", "  test:", "    strategy:", "      matrix:", "        # platforms", TARGET_LINE, FULL_USES[0],
        FULL_USES[1], "    env:", "      CC: gcc", "      " + GENERATED, FULL_USES[2], FULL_USES[3],
        "    steps:", "      - uses: actions/checkout" + pin + " # v7", "      - name: Test suite",
        "        run: |", FULL_USES[4], "      - name: evidence", FULL_USES[5],
        "        uses: actions/upload-artifact" + pin,
        "  test-gate:", "    strategy:", "      matrix:", TARGET_LINE, "    steps:", "      - run: true"))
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
    forms += (
        # The workflow ref, the event payload by its path, and other properties of the context.
        "        if: endsWith(github.workflow_ref, 'refs/heads/main')",
        G('          case "$@G_WORKFLOW_REF" in *refs/heads/main) full=1 ;; esac'),
        '          jq -r .schedule "$RUNNER_TEMP/_github' + '_workflow/event' + '.json"',
        "          test -s event" + ".json && full=1",
        "        if: github.actor == 'DavidFernee'",
        G('          [ "$@G_ACTOR" = DavidFernee ] || full=1'),
        # Each pattern on its own: github.event alone, and github[...] alone.
        "        if: github.event.pull_request == null",
        "      E: ${{ github['workflow_ref'] }}",
        "      E: ${{ GitHub [ 'actor' ] }}",
        # Reusable workflows and this repository's actions run with the caller's github context.
        "    uses: ./.github/workflows/x.yml",
        "      - uses: ./.github/actions/x",
        "        uses: ./tools/action",
        "      - uses: DavidFernee/Capstan/.github/workflows/x.yml" + pin,
        "      - uses: davidfernee/capstan" + pin,
        "      - uses: actions/checkout@v4",
        "    uses: other/repo/.github/workflows/x.yml" + pin,
        # The payload's directory alone, without the file's name.
        '          ls "$RUNNER_TEMP"/_github' + '_workflow/',
        # An OIDC token, at workflow or job level, in either YAML form.
        "  id-token: write",
        "      id-token: write",
        "    permissions: { contents: read, id-token: write }",
        "permissions: write-all",
        "    permissions: write-all",
        # Anchors, aliases and merge keys.
        "env: *conc",
        "  <<: *conc",
        "concurrency: &conc",
        "      - *step",
    )
    for form in forms:
        assert check_full_run(allowed + "\n" + form), "not caught: " + form
    # The allowed lines, each only as often and only where PLACES says.
    def swap(old, new):
        assert old in allowed, old
        return allowed.replace(old, new, 1)
    moved = {
        "a second schedule trigger": allowed + "\n  schedule:",
        "schedule under env": swap("concurrency:\n", "env:\n  schedule:\nconcurrency:\n"),
        "group and cancel-in-progress also under a top-level env": swap(
            "jobs:\n", "env:\n%s\n%s\njobs:\n" % (GROUP_LINE, CANCEL_LINE)),
        "group and cancel-in-progress under env instead": swap("concurrency:\n", "env:\n"),
        "cancel-in-progress also under env": swap("jobs:\n", "env:\n%s\njobs:\n" % CANCEL_LINE),
        "cancel-in-progress before group": swap("%s\n%s" % (GROUP_LINE, CANCEL_LINE),
                                                "%s\n%s" % (CANCEL_LINE, GROUP_LINE)),
        "a key between concurrency and group": swap("concurrency:\n", "concurrency:\n  x: 1\n"),
        "group under a job's concurrency": swap("    steps:\n      - run: true",
                                                "    concurrency:\n  " + GROUP_LINE + "\n    steps:\n      - run: true"),
        "a third target": swap("    steps:\n      - run: true",
                               "    steps:\n      - run: true\n  x:\n    strategy:\n      matrix:\n" + TARGET_LINE),
        "the target twice in one job": swap(TARGET_LINE + "\n" + FULL_USES[0],
                                            TARGET_LINE + "\n" + TARGET_LINE + "\n" + FULL_USES[0]),
        "a target moved to env": swap("    env:\n      CC: gcc", "    env:\n" + TARGET_LINE + "\n      CC: gcc"),
        "the generated rule twice": swap("      " + GENERATED, "      " + GENERATED + "\n      " + GENERATED),
        "the generated rule in the gate": swap("    steps:\n      - run: true",
                                               "    env:\n      " + GENERATED + "\n    steps:\n      - run: true"),
        "the generated rule moved": swap("      CC: gcc\n      " + GENERATED, "      CC: gcc").replace(
            "    steps:\n      - run: true", "    env:\n      " + GENERATED + "\n    steps:\n      - run: true"),
        "the group missing": swap(GROUP_LINE + "\n", ""),
    }
    for what, text in moved.items():
        assert check_full_run(text), "not caught: " + what
    # cancel-in-progress before group, both still under concurrency: caught by the order rule alone.
    errs = check_full_run(moved["cancel-in-progress before group"])
    assert errs and all("concurrency group must come first" in e or "must follow the concurrency group" in e
                        for e in errs), errs
    errs = check_full_run(swap("permissions:\n" if "permissions:\n" in allowed else "concurrency:\n",
                               "permissions:\n  contents: read\n  id-token: write\nconcurrency:\n"))
    assert errs and all("OIDC" in e for e in errs), errs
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
                       ("tests/x.py", G("ref = os.environ['@G_WORKFLOW_REF']")),
                       ("tests/x.sh", G('[ "$@G_ACTOR" = DavidFernee ] || full=1')),
                       ("tests/x.sh", 'jq -r .schedule "$RUNNER_TEMP/_github' + '_workflow/event' + '.json"'),
                       ("tests/x.py", "payload = json.load(open('event" + ".json'))"),
                       ("tests/x.sh", 'ls "$RUNNER_TEMP"/_github' + '_workflow/'),
                       ("bench/other.py", limits),
                       ("bench/limits.py", limits + "  # changed")):
        assert check_event_reads([(path, (line + "\n").encode())]), "not caught: %s: %s" % (path, line)
    # A file that is not UTF-8 is scanned, not skipped.
    assert check_event_reads([("tests/x.bin", b"\xff\xfe" + G("@G_EVENT_NAME").encode() + b"\xff\n")])
    assert check_event_reads([("bench/limits.py", b"\xff" + limits.encode() + b"\n")])
    # The shard matrix and its excludes, as ci.yml writes them.
    exc = lambda os_, cc, sh: "          - {target: {os: %s, cc: %s}, shard: %s}" % (os_, cc, sh)
    excludes = [exc("macos-latest", "clang", sh) for sh in LINUX_SHARDS] + \
               [exc("ubuntu-latest", cc, sh) for cc in ("gcc", "clang") for sh in MACOS_SHARDS]
    wf = "\n".join(["jobs:", "  test:", "    strategy:", "      matrix:", wf, "        # comment", "        exclude:"]
                   + excludes + ["    runs-on: x"])
    assert check_workflow(wf) == [], check_workflow(wf)
    assert check_workflow(wf.replace(" || (github.event_name == 'pull_request' && startsWith(github.head_ref, 'train/'))", "")), \
        "a matrix whose trains are not full"
    assert check_workflow(wf.replace(',"rest"', ""))
    assert check_workflow(wf.replace(',"hol2"', "")), "the second HOL shard missing from the workflow"
    for what, text in (
            ("a Linux full-run shard missing from the matrix", wf.replace('"linux3",', "")),
            ("a macOS full-run shard missing from the matrix", wf.replace(',"macos3"', "")),
            ("a full-run shard twice", wf.replace('"linux3",', '"linux3","linux3",')),
            ("the old unsharded full run", wf.replace(json_list(LINUX_SHARDS + MACOS_SHARDS), '["all"]')),
            ("a Linux shard excluded on Linux", wf.replace("    runs-on: x", exc("ubuntu-latest", "gcc", "linux2") + "\n    runs-on: x")),
            ("a macOS shard not excluded on Linux", wf.replace(exc("ubuntu-latest", "clang", "macos2") + "\n", "")),
            ("a Linux shard run on macOS", wf.replace(exc("macos-latest", "clang", "linux5") + "\n", "")),
            ("a pull-request shard excluded", wf.replace("    runs-on: x", exc("ubuntu-latest", "gcc", "rest") + "\n    runs-on: x")),
            ("an exclude for an unknown platform", wf.replace("    runs-on: x", exc("windows-latest", "msvc", "linux1") + "\n    runs-on: x")),
            ("an exclude in another form", wf.replace(excludes[0], "          - target: {os: macos-latest, cc: clang}\n            shard: linux1")),
            ("no excludes", wf.replace("        exclude:\n", "")),
            ("excludes outside the test job's matrix", wf.replace("  test:\n", "  other:\n"))):
        assert check_workflow(text), "not caught: " + what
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
    # shard_parts: every family divides the parts exactly.
    rows = {"hol": "hol", "hol2": "hol2", "native": "native native2", "rest": "rest", "rest2": "rest2 rest5",
            "linux1": "native2", "linux2": "hol hol2 native", "linux3": "rest", "linux4": "rest2", "linux5": "rest5",
            "macos1": "rest2", "macos2": "rest rest5", "macos3": "hol hol2 native native2"}
    def table_text(rows, extra=""):
        return "\n".join(["x", TABLE_START, TABLE_BODY[0]] + ['    %s) echo "%s" ;;' % kv for kv in rows.items()]
                         + [extra] * bool(extra) + list(TABLE_BODY[2:]) + ["y"])
    tparts = ["hol", "hol2", "native", "native2", "rest", "rest2", "rest5"]
    errs, table = shard_table(table_text(rows))
    assert errs == [] and check_table(table, tparts) == [], (errs, check_table(table, tparts))
    for what, change in (
            ("a part in two Linux shards", dict(rows, linux3="rest rest2")),
            ("a part in no macOS shard", dict(rows, macos2="rest")),
            ("a part in no pull-request shard", dict(rows, rest2="rest2")),
            ("a part twice in one shard", dict(rows, linux5="rest5 rest5")),
            ("a part no block uses", dict(rows, linux5="rest5 rest9")),
            ("a Linux shard missing", {k: v for k, v in rows.items() if k != "linux4"}),
            ("a shard in no family", dict(rows, linux6="rest5"))):
        errs, table = shard_table(table_text(change))
        assert errs or check_table(table, tparts), "not caught: " + what
    assert check_table(shard_table(table_text(rows))[1], tparts + ["rest6"]), "a block's part in no shard"
    for what, text in (("a row in another form", table_text(rows, "    linux6) echo rest5 ;;")),
                       ("a row that computes its parts", table_text(rows, '    linux6) echo "$X" ;;')),
                       ("the table twice", table_text(rows) + "\n" + table_text(rows)),
                       ("no fallback", table_text(rows).replace(TABLE_BODY[2] + "\n", "")),
                       ("a shard listed twice", table_text(rows, '    hol) echo "hol" ;;'))):
        assert shard_table(text)[0], "not caught: " + what
    # Only in_shard (and the HOL lines and the summary) reads the shard.
    reads = "\n".join(SHARD_LINES + HOL_LINES["hol"] + HOL_LINES["hol2"] + ("# SHARD in a comment",))
    assert check_shard_reads(reads) == [], check_shard_reads(reads)
    for what, line in (("a section skipped in one shard", '[[ "$SHARD" == linux3 ]] || fuzz'),
                       ("a test that reads the parts", 'case " $PARTS " in *rest4*) ;; esac'),
                       ("a step keyed on the environment", '[[ -n "${CAPSTAN_SHARD:-}" ]] && skip=1'),
                       ("in_shard changed", 'in_shard() { true; }'.replace("true", '[[ "$SHARD" != linux1 ]]'))):
        assert check_shard_reads(reads + "\n" + line), "not caught: " + what
    assert check_shard_reads(reads.replace(SHARD_LINES[4] + "\n", "")), "in_shard missing"
    assert check_script_shard_reads([("tests/run.sh", b"CAPSTAN_" + b"SHARD")]) == []
    assert check_script_shard_reads([("tests/fuzz/gen.py", b"os.environ.get('CAPSTAN_" + b"SHARD')")]), \
        "a test that reads the shard"
    # Full-only steps: each inside a block; and the evidence comes from the shard with coverage.
    steps_text = "FULL=1\nif in_shard rest; then  # shard rest\nN=1; (( FULL )) && N=9\nfi  # shard rest\n# FULL\n"
    _, _, swhere = check_run_sh(steps_text + 'echo "$pass passed"\n', ("rest",))
    assert full_steps(steps_text, swhere) == ([], [(3, "rest")]), full_steps(steps_text, swhere)
    assert full_steps(steps_text + "(( FULL )) && x\n", swhere)[0], "a full-only step outside the blocks"
    ctable = {"linux1": ["a"], COVERAGE_SHARD: ["b"]}
    assert check_coverage_evidence(ctable, {"b": ["coverage"]}) == []
    assert check_coverage_evidence(ctable, {"a": ["coverage"]}), "evidence from a shard without coverage"
    assert check_coverage_evidence(ctable, {}), "no coverage section"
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
    errors, table = shard_table(run_sh)
    parts = sorted({p for ps in table.values() for p in ps} | {m.group(1) for m in map(OPEN.match, run_sh.split("\n")) if m})
    more, sections, where = check_run_sh(run_sh, parts)
    errors += more + check_table(table, parts) + check_hol_parts(run_sh) + check_shard_reads(run_sh)
    more, steps = full_steps(run_sh, where)
    errors += more
    with open(os.path.join(ROOT, ".github", "workflows", "ci.yml"), encoding="utf-8") as f:
        text = f.read()
        errors += check_workflow(text) + check_generated(text) + check_full_run(text)
    errors += check_coverage_evidence(table, section_titles(run_sh, where))
    files = script_files()
    errors += check_event_reads(files) + check_script_shard_reads(files)
    for name in PLATFORM_WORKFLOWS:
        with open(os.path.join(ROOT, ".github", "workflows", name), encoding="utf-8") as f:
            errors += check_platforms(name, f.read())
    if errors:
        print("\n".join(errors))
        return 1
    def per_shard(shards):
        return ", ".join("%s %d/%d" % (s, sum(sections[p] for p in table[s]), sum(w in table[s] for _, w in steps))
                         for s in shards)
    print("tests/run.sh shards cover the suite: %d sections in %d parts, each section in one part; "
          "each family runs every part once (sections/full-only steps per shard): pull requests %s; "
          "full run on Linux %s; full run on macOS %s; the HOL libraries are split exactly between hol and hol2; "
          "ci.yml runs each family where it should; trains and main run every platform in %s%s"
          % (sum(sections.values()), len(parts), per_shard(SHARDS), per_shard(LINUX_SHARDS), per_shard(MACOS_SHARDS),
             ", ".join(PLATFORM_WORKFLOWS), "; negative controls rejected" if "--self-test" in argv else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
