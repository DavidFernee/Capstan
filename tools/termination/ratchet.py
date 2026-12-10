#!/usr/bin/env python3
"""Termination ratchet (docs/proposals/TERMINATION-V0.1.md, T8 stage 2).

Runs `capstanc check --termination` over the repository's programs and counts the loops and
recursive call cycles the report leaves unproved. The counts may only fall: the test fails if
either is above the committed baseline (tools/termination/baseline.txt). When they fall, lower
the baseline with --update in the same pull request, so that the gain is kept.

Programs: every tracked .cap file that no other file imports (an import root), plus the
compiler and the language server, which the Makefile builds by concatenating files. Each
program is checked once with --stdlib lib/std and --seachest-tests; a program that does not
check (a deliberately broken test, or a file that is only ever concatenated with others) is
skipped, and is ratcheted too: the baseline lists every skipped program, and the test fails if
one that is not listed is skipped (making a program stop checking would otherwise lower the
counts). Directories of deliberately malformed or refused programs are left out.
A loop or cycle that several programs contain is counted once, by its location, and is
unproved if any program leaves it unproved (instances of generic code can differ).

Usage: ratchet.py CAPSTANC [--baseline FILE] [--update] [--list]
"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SKIP_DIRS = ("tests/diagnostics/", "tests/recovery/", "tests/reject/", "spec/examples/reject/",
             "spec/examples/deviations/", "tests/termination/")
IMPORT = re.compile(rb'^\s*import\s+(std\s+)?"([^"\n]+)"\s*;', re.M)
LINE = re.compile(r"^(.*?):(\d+):(\d+): termination: (.+?): (proved|unproved): (.*)$")


def tracked():
    try:
        out = subprocess.run(["git", "-C", ROOT, "ls-files", "-z", "*.cap"], check=True,
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout
        files = [p for p in out.decode().split("\0") if p]
    except (OSError, subprocess.CalledProcessError):
        files = []
        for d, subs, names in os.walk(ROOT):
            subs[:] = [s for s in subs if s not in (".git", "build")]
            files += [os.path.relpath(os.path.join(d, n), ROOT) for n in names if n.endswith(".cap")]
    return sorted(f for f in files if not f.startswith(SKIP_DIRS))


def makefile_units():
    text = open(os.path.join(ROOT, "Makefile"), encoding="utf-8").read()
    units = []
    for name in ("SRC", "LSP_SRC"):
        m = re.search(r"^%s\s*=\s*(.*)$" % name, text, re.M)
        if m:
            units.append(m.group(1).split())
    return units


def programs(files):
    present = set(files)
    imported = set()
    for f in files:
        try:
            src = open(os.path.join(ROOT, f), "rb").read()
        except OSError:
            continue
        for m in IMPORT.finditer(src):
            spec = m.group(2).decode("utf-8", "replace")
            if m.group(1):
                target = os.path.normpath(os.path.join("lib/std", spec + ".cap"))
            else:
                target = os.path.normpath(os.path.join(os.path.dirname(f), spec))
            imported.add(target)
    units = makefile_units()
    in_units = {p for u in units for p in u}
    roots = [[f] for f in files if f not in imported and f not in in_units and f in present]
    return units + roots


def flags_of(path):
    try:
        head = open(os.path.join(ROOT, path), encoding="latin-1").read(4096)
    except OSError:
        return []
    m = re.search(r"^// flags: (.*)$", head, re.M)
    return [f for f in (m.group(1).split() if m else []) if f == "--net-ipv4"]


def run(capstanc):
    files = tracked()
    verdicts = {}
    unchecked = []
    for prog in programs(files):
        cmd = [capstanc, "check", "--termination", "--stdlib", "lib/std/", "--seachest-tests"]
        cmd += flags_of(prog[-1]) + prog
        try:
            p = subprocess.run(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=600)
        except subprocess.TimeoutExpired:
            unchecked.append(prog[-1])
            continue
        if p.returncode != 0:
            unchecked.append(prog[-1])
            continue
        for line in p.stdout.decode("utf-8", "replace").splitlines():
            m = LINE.match(line)
            if not m:
                continue
            path = os.path.normpath(m.group(1))
            if os.path.isabs(path):
                path = os.path.relpath(path, ROOT)
            if path.startswith(".."):
                continue
            key = (path, int(m.group(2)), int(m.group(3)), m.group(4).split(" ")[0])
            old = verdicts.get(key)
            if old is None or (old[0] == "proved" and m.group(5) == "unproved"):
                verdicts[key] = (m.group(5), m.group(4), m.group(6))
    return verdicts, unchecked


def counts(verdicts):
    c = {"loops": 0, "unproved-loops": 0, "recursion": 0, "unproved-recursion": 0}
    for (path, line, col, kind), (verdict, what, detail) in verdicts.items():
        k = "recursion" if kind == "recursion" else "loops"
        c[k] += 1
        if verdict == "unproved":
            c["unproved-" + k] += 1
    return c


def read_baseline(path):
    base, skipped = {}, set()
    for line in open(path, encoding="utf-8"):
        line = line.split("#", 1)[0].strip()
        if line:
            name, value = line.split(None, 1)
            if name == "skipped":
                skipped.add(value)
            else:
                base[name] = int(value)
    return base, skipped


def write_baseline(path, c, unchecked):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("# Termination ratchet (tools/termination/ratchet.py): the most loops and recursive\n"
                 "# call cycles that `capstanc check --termination` may leave unproved across the\n"
                 "# repository. The test fails if either count rises; lower them when they fall.\n")
        fh.write("unproved-loops %d\n" % c["unproved-loops"])
        fh.write("unproved-recursion %d\n" % c["unproved-recursion"])
        fh.write("# Programs that do not check on their own and are not counted; none may be added.\n")
        fh.write("unchecked %d\n" % len(unchecked))
        for u in sorted(set(unchecked)):
            fh.write("skipped %s\n" % u)


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 2
    capstanc = os.path.abspath(args[0])
    baseline = os.path.join(ROOT, "tools/termination/baseline.txt")
    if "--baseline" in args:
        baseline = os.path.abspath(args[args.index("--baseline") + 1])
    verdicts, unchecked = run(capstanc)
    c = counts(verdicts)
    if "--list" in args:
        for key in sorted(verdicts):
            verdict, what, detail = verdicts[key]
            print("%s:%d:%d: %s: %s: %s" % (key[0], key[1], key[2], what, verdict, detail))
    summary = ("%d loops, %d unproved; %d recursive components, %d unproved; %d programs did not check"
               % (c["loops"], c["unproved-loops"], c["recursion"], c["unproved-recursion"], len(unchecked)))
    if "--update" in args:
        write_baseline(baseline, c, unchecked)
        print("termination ratchet: baseline written: " + summary)
        return 0
    base, skipped = read_baseline(baseline)
    c["unchecked"] = len(unchecked)
    names = ("unproved-loops", "unproved-recursion", "unchecked")
    worse = [k for k in names if c[k] > base.get(k, 0)]
    better = [k for k in names if c[k] < base.get(k, 0)]
    new_skips = sorted(set(unchecked) - skipped)
    if new_skips:
        print("termination ratchet: %d program(s) no longer check on their own, so their loops would go "
              "uncounted: %s" % (len(new_skips), ", ".join(new_skips[:10])))
        return 1
    if worse:
        print("termination ratchet: more unproved than the baseline allows (%s): %s"
              % (", ".join("%s %d > %d" % (k, c[k], base[k]) for k in worse), summary))
        print("  run tools/termination/ratchet.py CAPSTANC --list to see each loop and cycle; add a "
              "measure (`decreases`), use a range for, or restructure the code")
        return 1
    note = ""
    if better:
        note = " (below the baseline: lower it with --update)"
    print("termination ratchet: " + summary + note)
    return 0


if __name__ == "__main__":
    sys.exit(main())
