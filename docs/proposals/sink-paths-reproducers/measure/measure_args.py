#!/usr/bin/env python3
"""Measure what breaks if args() returned List<Tainted>, without building a compiler: in a copy
of the tree, each call args(...) becomes targs__(...), a function declared in the same file that
wraps every argument in taint(), and a declaration `List<string> x = args(...)` becomes
`List<Tainted> x`. The checker then reports exactly the uses that need a validator."""
import subprocess, re, os, sys, json, collections
ROOT = os.environ.get("TREE", "."); C = os.environ.get("CAPSTANC", "build/capstanc")
os.chdir(ROOT)
sets = json.load(open(os.environ.get("SETS", "args_sets.json")))
HELP = "\nList<Tainted> targs__(int a__, int b__, int c__) {\n    List<Tainted> o__ = new List<Tainted>();\n    List<string> s__ = args(a__, b__, c__);\n    for (int i__ = 0; i__ < s__.len(); i__ += 1) { o__.push(taint(s__[i__])); }\n    return o__;\n}\n"
def check(files):
    r = subprocess.run([C, "check", "--stdlib", "lib/std/", "--seachest-tests", "--net-ipv4"] + files, capture_output=True, text=True, errors="replace", timeout=120)
    return r.stdout + r.stderr
def errlines(out): return re.findall(r"(?m)^(\S+):(\d+)(?::\d+)?: (error(?:\[[A-Z0-9-]+\])?: .*)$", out)
tot = collections.Counter(); kinds = collections.Counter(); rows = []
for f, v in sorted(sets.items()):
    if v["errors"]: 
        rows.append((f, "baseline does not check alone (%d): skipped" % v["errors"])); continue
    orig = open(f).read()
    new = re.sub(r"List<string>(\s+[A-Za-z_0-9]+\s*=\s*)args\(", r"List<Tainted>\1targs__(", orig)
    new = re.sub(r"(?<![A-Za-z0-9_.\"])args\(", "targs__(", new)
    new = new.replace("List<string> s__ = targs__(", "List<string> s__ = args(")
    open(f, "w").write(new + HELP.replace("targs__(a__, b__, c__)", "args(a__, b__, c__)").replace("List<Tainted> args(", "List<Tainted> targs__("))
    try:
        out = check(v["files"])
    finally:
        open(f, "w").write(orig)
    e = errlines(out)
    for (_, _, m) in e:
        kinds[re.sub(r"'[^']*'", "'…'", m)[:110]] += 1
    where = collections.Counter(p for (p, _, _) in e)
    rows.append((f, "%d error(s) in %s" % (len(e), dict(where))))
    tot["programs"] += 1; tot["errors"] += len(e); tot["programs_broken"] += 1 if e else 0
for r in rows: print(r[0], "|", r[1])
print(dict(tot))
for k, n in kinds.most_common(40): print(n, k)
