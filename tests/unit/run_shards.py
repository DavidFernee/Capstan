#!/usr/bin/env python3
"""The shards of tests/run.sh are exactly the whole suite.

CI runs the pull-request suite as three parallel jobs (CAPSTAN_SHARD=hol, native, rest). This
checks, without running anything, that:
  - every section is inside exactly one shard block (`if in_shard X; then  # shard X` ...
    `fi  # shard X`, at the start of a line, not nested);
  - between the first block and the summary line, nothing outside a block runs (only blank lines
    and comments), so no test runs only when CAPSTAN_SHARD=all;
  - the shards are hol, native and rest, and the `ci` workflow's pull-request matrix runs each of
    them, for every OS and compiler it tests;
  - in ci.yml, portable-assurance.yml and anchor-smoke.yml, ordinary pull requests may run a subset
    of the platforms, but merge-train pull requests (train/*) and every other event run all three
    (ubuntu-latest/gcc, ubuntu-latest/clang, macos-latest/clang), so no platform is dropped.
With --self-test it also checks that these rules reject a section outside a block, a nested block,
mismatched ends, code between blocks and a shard missing from the workflow.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SHARDS = ("hol", "native", "rest")
OPEN = re.compile(r"^if in_shard ([a-z]+); then  # shard \1$")
CLOSE = re.compile(r"^fi  # shard ([a-z]+)$")
SECTION = re.compile(r"^\s*section [\"$]")
SUMMARY = re.compile(r'^echo "\$pass passed')
MATRIX = re.compile(r"""fromJSON\(github\.event_name == 'schedule' && '\["all"\]' \|\| '(\[[^']*\])'\)""")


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


def check_workflow(text):
    m = MATRIX.search(text)
    if not m:
        return ["ci.yml: no shard matrix of the form fromJSON(github.event_name == 'schedule' && "
                "'[\"all\"]' || '[...]')"]
    got = re.findall(r'"([a-z]+)"', m.group(1))
    if sorted(got) != sorted(SHARDS):
        return ["ci.yml: pull-request shards are %s, not %s" % (got, list(SHARDS))]
    return []


def self_test():
    good = ('section() { :; }\nif in_shard rest; then  # shard rest\nsection "a"\nfi  # shard rest\n'
            '# comment\nif in_shard hol; then  # shard hol\nsection "b"\nfi  # shard hol\n'
            'if in_shard native; then  # shard native\nsection "c"\nfi  # shard native\n'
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
    wf = """shard: ${{ fromJSON(github.event_name == 'schedule' && '["all"]' || '["hol","native","rest"]') }}"""
    assert check_workflow(wf) == []
    assert check_workflow(wf.replace(',"rest"', ""))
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
        errors, sections = check_run_sh(f.read())
    with open(os.path.join(ROOT, ".github", "workflows", "ci.yml"), encoding="utf-8") as f:
        text = f.read()
        errors += check_workflow(text) + check_generated(text)
    for name in PLATFORM_WORKFLOWS:
        with open(os.path.join(ROOT, ".github", "workflows", name), encoding="utf-8") as f:
            errors += check_platforms(name, f.read())
    if errors:
        print("\n".join(errors))
        return 1
    print("tests/run.sh shards cover the suite: %s sections, each in one shard; ci.yml runs all three; trains and main run every platform in %s%s"
          % (", ".join("%s %d" % (s, sections[s]) for s in SHARDS), ", ".join(PLATFORM_WORKFLOWS),
             "; negative controls rejected" if "--self-test" in argv else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
