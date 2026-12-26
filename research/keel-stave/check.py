#!/usr/bin/env python3
"""Everything that is checked about Keel stave. Needs `make native`. Run from anywhere: python3 research/keel-stave/check.py"""
import math, re, subprocess, sys, xml.dom.minidom
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; OUT = ROOT / "build" / "keel-stave"; OUT.mkdir(parents=True, exist_ok=True)
LIB = [str((HERE / "lib" / f"{n}.cap").relative_to(ROOT)) for n in ("whole", "score", "body", "perform", "write", "draw", "back")]
def run(*c, ok=True, given=None):
    r = subprocess.run([str(x) for x in c], cwd=ROOT, input=given, capture_output=True, text=True)
    if ok and r.returncode: sys.exit(f"FAIL: {' '.join(map(str, c))}\n{r.stdout[-3000:]}{r.stderr[-3000:]}")
    return r
def native(out, src, ok=True): return run("build/capstanc-native", "native", "--strict", "--release", "--root", ".", "--rt", "lib/native/rt.cap", "-o", OUT / out, *LIB, src, ok=ok)
def stave(what, given, name="stave", ok=True): return run(OUT / name, what, given=given, ok=ok)
prog = str((HERE / "programs/stave.cap").relative_to(ROOT)); native("stave", prog); (OUT / "stave").chmod(0o700)
run("build/capstanc", "test", "--root", ".", "-o", OUT / "tests.c", *LIB, (HERE / "tests/library.cap").relative_to(ROOT)); run("cc", "-O1", "-w", "-std=gnu11", "-Iruntime", OUT / "tests.c", "-o", OUT / "tests")
t = run(OUT / "tests", ok=False); print(t.stdout, end=""); assert t.returncode == 0 and ", 0 failed" in t.stdout, t.stderr
for p in sorted((HERE / "refused").glob("*.cap")): r = native("no", p.relative_to(ROOT), ok=False); assert r.returncode and ("opaque" in r.stdout or "CAP-PRIVATE" in r.stdout), (p, r)
print("PASS: a score or a dance made by hand does not compile")
for p in sorted((HERE / "refused").glob("*.txt")):
    want = p.read_text().split("\n")[0].removeprefix("// refused: "); r = stave("check", p.read_text(), ok=False); assert r.returncode == 1 and want in r.stdout, (p.name, want, r.stdout)
print(f"PASS: {len(list((HERE / 'refused').glob('*.txt')))} scores that cannot be danced are refused, each for its own reason")
run("build/capstanc", "build", "--strict", "--release", "--root", ".", "-o", OUT / "stave.c", *LIB, prog); run("cc", "-O1", "-w", "-std=gnu11", "-Iruntime", OUT / "stave.c", "-o", OUT / "stave-c")
LIMIT = 20
def rows(text): return [list(map(int, l.split())) for l in text.split("\n")[1:] if l]
def one(p):
    s = p.read_text(); m = stave("move", s).stdout; assert m == stave("move", s, "stave-c").stdout, p; R = rows(m); before = None; went = None
    for r in R:
        assert len(r) == 81
        for a in range(18): assert abs(math.hypot(*r[13 + 3 * a:16 + 3 * a]) - 1000) < 6, (p.name, r[0], a)
        if before:
            # Nothing goes faster than the 1300 degrees a second that the library allows, and nothing jolts: from one fiftieth of a second to the
            # next no bone but a palm turns 10 degrees more or less than it just did. The hips go no faster than a good leap.
            go = [2 * math.degrees(math.asin(min(1, math.dist(r[13 + 3 * a:16 + 3 * a], before[13 + 3 * a:16 + 3 * a]) / 2000))) for a in range(18) if a not in (3, 12)]
            assert max(go) < 26.5, (p.name, r[0], go); assert went is None or max(abs(x - y) for x, y in zip(go, went)) < 10, (p.name, r[0]); went = go
            assert math.dist(r[1:4], before[1:4]) < 80, (p.name, r[0])
        before = r
    for what in ("draw", "figures"): xml.dom.minidom.parseString(stave(what, s).stdout)
    return R
scores = sorted((HERE / "scores").rglob("*.txt"))
with ThreadPoolExecutor(4) as pool: danced = dict(zip([p.stem for p in scores], pool.map(one, scores)))
print(f"PASS: {len(scores)} scores are danced without a jolt, the same from the native and the C build, and drawn")
# Danced, written down from the movement, and danced again, at one count to a second. On each count that the score writes a position
# for, every limb is where it was. Counts that only pass through a movement are not held to that: a sign does not say which foot is sliding.
def counts(text):
    beats = int(re.search(r"^beats (\d+)", text, re.M)[1]); bar = 0
    for l in text.split("\n"):
        if m := re.match(r"bar (\d+)", l): bar = int(m[1])
        elif m := re.match(r"(\d+)   ", l): yield ((bar - 1) * beats + int(m[1]) - 1) * 1000
for n in ("first-position", "to-an-arabesque"):
    text = re.sub(r"^tempo .*", "tempo 60", (HERE / f"scores/{n}.txt").read_text(), flags=re.M); first = stave("move", text).stdout
    was = {r[0]: r for r in rows(first)}; again = {r[0]: r for r in rows(stave("move", stave("back", first).stdout).stdout)}; worst = 0; held = list(counts(text)); assert len(held) > 5
    for t in held:
        for a in (0, 1, 4, 5, 9, 10, 13, 14): worst = max(worst, 2 * math.degrees(math.asin(min(1, math.dist(was[t][13 + 3 * a:16 + 3 * a], again[t][13 + 3 * a:16 + 3 * a]) / 2000))))
    assert worst < LIMIT, (n, worst); print(f"PASS: {n}, written down from its own movement and danced again, is within {worst:.0f} degrees at every joint in all {len(held)} positions")
print("ALL PASS")
