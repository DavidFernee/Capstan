#!/usr/bin/env python3
"""The sea's answer to what falls into it, against the solution of 1815 summed here by itself: water neither made nor lost, energy kept, long waves first; and the native build against the C one. --quick leaves out the native build."""
import math, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; H = Path(__file__).resolve().parents[1]; K = "research/keel-k7/"; sys.path.insert(0, str(H)); from sources import SWELL_TRACE
SRC = [K + n for n in SWELL_TRACE]
def run(*c): return subprocess.run(c, cwd=ROOT, check=True, capture_output=True, text=True).stdout
def ok(cond, what): assert cond, "FAIL: " + what; print("PASS: " + what)
(H / "build").mkdir(exist_ok=True); run("build/capstanc", "build", "--strict", "--release", "--root", ".", "-o", K + "build/swell_trace.c", *SRC); run("cc", "-O2", "-std=gnu11", "-w", "-Iruntime", K + "build/swell_trace.c", "-o", K + "build/swell-c"); out = run(K + "build/swell-c")
if "--quick" not in sys.argv:
    run("build/capstanc-native", "native", "--strict", "--release", "--root", ".", "--rt", "lib/native/rt.cap", "-o", K + "build/swell-native", *SRC); (H / "build/swell-native").chmod(0o700); ok(run(K + "build/swell-native") == out, f"identical in the native and C builds, {len(out.splitlines())} lines")
N = lambda k: [[int(x) for x in l.split()[1:]] for l in out.splitlines() if l.split()[0] == k]; E = {(t, r): h / 16384 for t, r, h in N("h")}
# J0 by its own integral, and the waves by theirs, finely: a = 1 m.
J = lambda x: sum(math.cos(x * math.sin((i + .5) * math.pi / n)) for i in range(n)) / n if (n := int(x / 2) + 16) else 0
KS = [(i + .5) * .02 for i in range(320)]; W = [k ** 3 / 8 * math.exp(-k * k / 4) * .02 for k in KS]; g = 9.81; RS = range(0, 30001, 1250); JJ = {r: [J(k * r / 1000) for k in KS] for r in RS}
worst = max(abs(E[t, r] + sum(w * j * math.cos(math.sqrt(g * k) * t / 1000) for k, w, j in zip(KS, W, JJ[r]))) for t in range(0, 7001, 1000) for r in RS); ok(worst < .015, f"the sea is as the solution has it, to {worst * 100:.1f} parts in a hundred of the hollow's depth, out to 30 m and 7 s, after which it is let fade")
def ring(t, f, out=30000): return sum(f(E[t, r]) * 2 * math.pi * r / 1000 * .25 for r in range(0, out + 1, 250))   # beyond the rings there is only rounding, half a thousandth of the depth, which so wide a circle would add up
ok(all(abs(ring(t, lambda h: h, o)) < .03 * ring(t, abs, o) for t, o in ((0, 10000), (1000, 10000), (3000, 20000))), "as much water above the level as below it"); e0 = ring(0, lambda h: h * h); ok(abs(e0 / (math.pi / 4) - 1) < .04, f"and it holds the energy it is reckoned to, less {100 - e0 / math.pi * 400:.0f} parts in a hundred")
front = [max(r for r in range(0, 30001, 250) if abs(E[t, r]) > .02) for t in (1000, 2000, 4000)]; ok(front[0] < front[1] < front[2], f"the rings go out: {front[0] / 1000:.1f} m after 1 s, {front[1] / 1000:.1f} after 2, {front[2] / 1000:.1f} after 4")
ok(E[0, 0] < -.99 and max(E[t, 0] for t in range(500, 4001, 500)) > .3, "the hollow fills, and heaps up")
D = N("dent"); kg = N("digs")[0]; ok(all(abs(d[4]) <= d[3] / 2 + 1 for d in D), "nothing digs deeper than half its breadth"); want = 1000 * math.sqrt(8 * .25 * .5 * 1000 * 100 / (1000 * 9.81 * math.pi)) / 2; ok(abs(kg[0] / want - 1) < .03, f"a tonne at 10 m/s, two metres across the root, digs {kg[0]} mm; {want:.0f} by the energy")
F = N("fell"); ok(len(F) >= 16, "both masts that the magazine throws up are felt along their whole length when they come down"); print("ALL PASS")
