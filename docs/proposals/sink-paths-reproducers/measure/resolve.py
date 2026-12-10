#!/usr/bin/env python3
"""For each program file, find a set of companion files with which `capstanc check` reports no
error (greedy: add the file that defines each unknown name). Writes sets.json."""
import subprocess, re, os, sys, json, glob
ROOT = os.environ.get("TREE", "."); C = os.environ.get("CAPSTANC", "build/capstanc")
os.chdir(ROOT)
allcap = [p for p in glob.glob("**/*.cap", recursive=True)]
src = {}
for p in allcap:
    try: src[p] = open(p, encoding="utf-8", errors="replace").read()
    except Exception: pass
def check(files):
    r = subprocess.run([C, "check", "--stdlib", "lib/std/", "--seachest-tests", "--net-ipv4"] + files, capture_output=True, text=True, errors="replace", timeout=120)
    return r.stdout + r.stderr
def defs(name):
    pat = re.compile(r"(?m)^(?:export\s+|public\s+|opaque\s+|linear\s+)*(?:struct|enum|policy)\s+" + re.escape(name) + r"\b|^(?:export\s+)?(?:const\s+)?[A-Za-z_][A-Za-z0-9_<>?, ]*\s+" + re.escape(name) + r"\s*(?:\(|=)")
    return [p for p, s in src.items() if pat.search(s)]
def score(cand, f):
    d = os.path.dirname(f); s = 0
    if os.path.dirname(cand) == d: s += 100
    if cand.startswith("lib/"): s += 50
    if cand.startswith("compiler/"): s += 40
    if cand.startswith("verification/"): s += 30
    if cand.startswith("tests/"): s -= 20
    s += len(os.path.commonprefix([cand, f]))
    return s
def errs(out): return len(re.findall(r"(?m)^\S+:\d+(?::\d+)?: error", out))
res = {}
for f in [l.strip() for l in open(sys.argv[1]) if l.strip()]:
    f = f[2:] if f.startswith("./") else f
    files = [f]
    for _ in range(40):
        out = check(files)
        if errs(out) == 0: break
        names = re.findall(r"unknown (?:function|type|struct|variable|enum|constant|name) '([A-Za-z_0-9]+)'", out) + re.findall(r"struct ([A-Za-z_0-9]+) has no field", out)
        added = False
        for n in dict.fromkeys(names):
            c = [p for p in defs(n) if p not in files]
            if not c: continue
            c.sort(key=lambda p: -score(p, f))
            files.insert(0, c[0]); added = True; break
        if not added: break
    out = check(files)
    res[f] = {"files": files, "errors": errs(out)}
    print(errs(out), f, len(files), file=sys.stderr)
json.dump(res, open(sys.argv[2], "w"), indent=1)
