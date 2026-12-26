#!/usr/bin/env python3
"""Oars and the boat they drive, oak broken by shot, planks sprung, and a magazine; and the native build against the C one. --quick leaves out the native build."""
import math, re, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; H = Path(__file__).resolve().parents[1]; K = "research/keel-k7/"; sys.path.insert(0, str(H)); from sources import SHATTERED
SRC = [K + n for n in SHATTERED]
def run(*c): return subprocess.run(c, cwd=ROOT, check=True, capture_output=True, text=True).stdout
def ok(cond, what): assert cond, "FAIL: " + what; print("PASS: " + what)
(H / "build").mkdir(exist_ok=True)
run("build/capstanc", "build", "--strict", "--release", "--root", ".", "-o", K + "build/shattered.c", *SRC); run("cc", "-O2", "-std=gnu11", "-w", "-Iruntime", K + "build/shattered.c", "-o", K + "build/shattered-c")
out = run(K + "build/shattered-c")
if "--quick" not in sys.argv:
    run("build/capstanc-native", "native", "--strict", "--release", "--root", ".", "--rt", "lib/native/rt.cap", "-o", K + "build/shattered-native", *SRC); (H / "build/shattered-native").chmod(0o700)
    ok(run(K + "build/shattered-native") == out, f"identical in the native and C builds, {len(out.splitlines())} lines")
L = [l.split() for l in out.splitlines()]; N = lambda k: [[int(x) for x in l[1:]] for l in L if l[0] == k]
# --- the oars ---
length, least, most, watts = N("pull")[0]; oar = N("oar"); n = len(oar)
ok(1200 < length * 24 / n < 2400 and least < most, f"ten oars drive her at {length * 24 / n / 514.4:.1f} knots, surging between {least / 1000:.2f} and {most / 1000:.2f} m/s in a stroke")
ok(40 < watts < 130, f"at {watts} watts a man, which can be kept up"); wet = [o for o in oar if o[2] > 60]; ok(all(o[3] > 1000 for o in wet), "the blade is square whenever it is in the water")
ok(all(a[1] >= b[1] for a, b in zip(wet, wet[1:])), "and while it is there it only goes aft"); ok(all(o[3] < 60 for o in oar if o[2] < -170 and 28 < o[0] < 48), "it is carried forward flat")
ok(max(abs(a[1] - b[1]) for a, b in zip(oar, oar[1:] + oar[:1])) < 6500, "no frame jumps, the last to the first included")
half = [o[0] for o in oar if o[4] > 900][0]; ok([o[0] for o in oar if o[5] > 300][0] > [o[0] for o in oar if o[4] > 300][0], "the back begins before the arms do")
# --- broken oak ---
for bore, speed, torn, grams, joules, count, longest, kick in N("hole"):
    lost = {157: 14.515, 143: 10.886, 113: 5.443, 201: 30.844}[bore] * speed ** 2 / 2; assert grams <= torn * .82 * 1.02, "more wood thrown than was missing"; assert joules < lost * .02, "the splinters carry more than a fiftieth of the ball's energy"
H_ = N("hole"); ok(True, f"in {len(H_)} holes looked at, no more wood is thrown than is missing, nor with more than {max(h[4] / ({157: 14.515, 143: 10.886, 113: 5.443, 201: 30.844}[h[0]] * h[1] ** 2 / 2) for h in H_) * 100:.1f}% of the ball's energy")
ok(max(h[6] for h in H_) > 500, f"the longest splinter thrown outward is {max(h[6] for h in H_)} mm; three feet is on record, inboard")
P = N("piece"); ok(all(abs(p[8]) < 60 and abs(p[9] - 16384) < 200 for p in P), "every piece is as stiff at the end of its flight as when it began")
ok(all(p[6] > 0 and -60 < p[5] < 60 for p in P), "and all are afloat nine seconds later"); ok(all(abs(p[7]) < 2200 for p in P if p[0] > 150), "lying along the water")
heavy = max(P, key=lambda p: p[1]); fall = heavy[2] + heavy[3] * .3 - .5 * 9810 * .09; ok(abs(heavy[4] - fall) < 90, f"the heaviest is within {abs(heavy[4] - fall):.0f} mm of free fall after a third of a second")
c = N("holes")[0]; ok(c[2] + 1 == c[3], f"{c[0]} shots strike her side, {c[1]} of them in at the ports; a model for each of {c[3]} stages of damage")
# --- planks ---
for loose, mhz in N("beam"): hz = mhz / 1000; want = 1.875 ** 2 / (2 * math.pi) * .110 / math.sqrt(12) * math.sqrt(12e9 / 820) / (loose / 1000) ** 2; ok(abs(hz - want) / want < .03, f"a plank loose for {loose} mm quivers at {hz:.0f} Hz; {want:.0f} for such a beam")
S = N("spring"); ok(abs(S[-1][1] - S[-1][2]) < 14 and all(s[4] == 0 for s in S), "sprung, it comes to rest at its set, and does not move past where it is still held"); ok(max(abs(s[1] - s[2]) for s in S[:12]) > 15, "having swung well past it")
# --- the powder ---
kg, tnt, ball, lasts = N("powder")[0]; ok(tnt == 8600 and abs(ball / 1000 - 3.86 * kg ** .32) < 1 and abs(lasts / 1000 - .299 * kg ** .32) < .1, f"{kg:,} kg: {tnt:,} kg of TNT, a fireball {ball / 1000:.0f} m across for {lasts / 1000:.1f} s")
def kinney(z): return 101325 * 808 * (1 + (z / 4.5) ** 2) / math.sqrt(1 + (z / .048) ** 2) / math.sqrt(1 + (z / .32) ** 2) / math.sqrt(1 + (z / 1.35) ** 2)
worst = max(abs(p / kinney(d / tnt ** (1 / 3)) - 1) for d, p, _, _ in N("push")); ok(worst < .06, f"the push of air is within {worst * 100:.1f}% of Kinney and Graham's fit from 150 m to 1,300")
at = {d: (p, t) for d, p, t, _ in N("push")}; p, t = at[480]; w = p * t / 2000 * 1500 * 13 / (3556e3 * 36); ok(abs(N("heel")[0][0] / 1000 - math.degrees(w * 9.5 / 2 / math.pi)) < .2, f"it heels Victory {N('heel')[0][0] / 1000:.1f} degrees at 480 m")
F = N("half"); ok(F[-1][1] < -30000 and F[-1][3] < -30000 and min(f[2] for f in F) < -20000, "both halves go down, the fore half with its bow in the air"); ok(all(a[4] < b[4] for a, b in zip(F, F[1:])), "and the smoke only climbs")
print("ALL PASS")
