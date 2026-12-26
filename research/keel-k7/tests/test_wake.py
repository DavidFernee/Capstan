#!/usr/bin/env python3
"""The sound of the water Victory breaks: one bubble, how many of each size, and how it grows with her speed; and the native build against the C one. --quick leaves out the native build."""
import math, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; H = Path(__file__).resolve().parents[1]; K = "research/keel-k7/"; sys.path.insert(0, str(H)); from sources import WAKE_TRACE
SRC = [K + n for n in WAKE_TRACE]
def run(*c): return subprocess.run(c, cwd=ROOT, check=True, capture_output=True, text=True).stdout
def ok(cond, what): assert cond, "FAIL: " + what; print("PASS: " + what)
(H / "build").mkdir(exist_ok=True)
run("build/capstanc", "build", "--strict", "--release", "--root", ".", "-o", K + "build/wake_trace.c", *SRC); run("cc", "-O2", "-std=gnu11", "-w", "-Iruntime", K + "build/wake_trace.c", "-o", K + "build/wake-c")
out = run(K + "build/wake-c")
if "--quick" not in sys.argv:
    run("build/capstanc-native", "native", "--strict", "--release", "--root", ".", "--rt", "lib/native/rt.cap", "-o", K + "build/wake-native", *SRC); (H / "build/wake-native").chmod(0o700)
    ok(run(K + "build/wake-native") == out, f"identical in the native and C builds, {len(out.splitlines())} lines")
N = lambda k: [[int(x) for x in l.split()[1:]] for l in out.splitlines() if l.split()[0] == k]
S = N("size"); ok(all(abs(hz / (3.26e6 / um) - 1) < .01 for um, hz, _ in S), "a bubble rings at 3.26 m/s over its radius: a millimetre at 3,260 Hz")
for um, hz, turns, top, later in N("one"):
    r = um / 1e6; want = math.exp(-.01 * (.13 / r + .0072 / r ** 1.5)); assert abs(turns - hz / 100) <= 1.5, (um, turns); assert abs(later / top - want) < .02, (um, later / top, want)
ok(True, "struck once, it swings that often and dies as fast as its heat and its sound leave it")
def upto(a, lo=300.):
    f = lambda x: (x ** -.5 - lo ** -.5) / -.5 if x <= 1000 else f(1000) + 1000 ** (11 / 6) * (x ** (-7 / 3) - 1000 ** (-7 / 3)) / (-7 / 3); return f(a)
ok(all(abs((1 - n / 2 ** 30) - (1 - upto(um * 1.011) / upto(43000))) < .012 for um, _, n in S), "there are as many of each size as the -3/2 and -10/3 laws say"); big = [1 - n / 2 ** 30 for um, _, n in S if um > 9000]; ok(big[0] > big[1] > big[2] > 0, "down to the few that are largest")
V = N("speed"); ok(V[0][3] == V[1][3] == 0, "at a metre a second and below she makes no sound"); ok(all(a[3] < b[3] for a, b in zip(V[1:], V[2:])), "and above it she is louder the faster she goes: " + ", ".join(f"{v / 1000:.1f} m/s {20 * math.log10(p / 1e6 / 2e-5):.0f} dB" for v, _, _, p in V[2:]) + ", ten metres off")
print("ALL PASS")
