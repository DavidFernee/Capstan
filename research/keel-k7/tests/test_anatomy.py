#!/usr/bin/env python3
"""Measure three hundred made-up people as a survey would, and hold them against a real one.
Figures: ANSUR II, the public file of the US Army's 2012 survey (4,082 men and 1,986 women), worked out from its rows; the neck
lies half way between that survey (397.6 and 329.8) and NIOSH's of people who wear respirators at work (406.7 and 339.5), who are civilians. Soldiers are held to a weight and a waist, so the public is a little
heavier and more various; these people are meant to lie between the two, and the limits below allow for that on the heavy side."""
import statistics, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; K = "research/keel-k7/"; sys.path.insert(0, str(ROOT / K)); from sources import ANATOMY
SURVEY = """stature 1756.2 68.6 1628.5 64.2; hip joint height 900.9 49.2 845.4 44.7; knee height 488.4 28.1 449.0 26.0; shoulder height 1440.7 63.3 1335.1 58.1
upper arm length 335.2 17.5 311.2 17.2; forearm length 267.9 15.4 241.3 15.2; hand length 193.3 9.9 181.1 10.1; hand breadth 88.3 4.4 78.2 3.8; foot length 271.2 13.1 246.3 12.4
breadth across the shoulders 510.4 32.5 450.3 28.7; hip breadth 345.7 24.2 353.8 26.7; waist 940.6 111.7 860.9 99.9; waist breadth 326.4 34.7 299.9 33.0; chest breadth 289.4 18.3 269.3 18.6
chest depth 253.8 26.2 247.4 27.3; seat 1019.5 76.7 1021.2 75.9; thigh 625.1 58.5 616.1 55.8; calf 392.3 29.7 373.3 28.5; lower thigh 409.3 31.9 400.7 35.2
biceps, flexed 358.1 34.6 305.6 30.8; forearm, flexed 310.1 22.0 264.1 18.5; wrist 175.9 9.0 154.8 7.8
head breadth 154.3 5.5 147.8 5.2; head length 199.5 7.0 189.8 7.4; head girth 574.4 16.0 561.1 19.4; neck 402.2 29.2 334.7 25.0"""
WANT = [(" ".join(w[:-4]), *map(float, w[-4:])) for w in (e.split() for l in SURVEY.splitlines() for e in l.split(";"))]
run = lambda *c: subprocess.run(c, cwd=ROOT, check=True, capture_output=True, text=True).stdout; SRC = [K + n for n in ANATOMY]; B = K + "build/"
run("build/capstanc-native", "native", "--strict", "--release", "--root", ".", "--rt", "lib/native/rt.cap", "-o", B + "anatomy-native", *SRC); (ROOT / B / "anatomy-native").chmod(0o700)
run("build/capstanc", "build", "--strict", "--release", "--root", ".", "-o", B + "anatomy.c", *SRC); run("tools/capstan-cc", "-O2", "-std=gnu11", "-w", "-Iruntime", B + "anatomy.c", "-o", B + "anatomy-c")
out = run(B + "anatomy-c", "0", "300"); assert out.startswith(run(B + "anatomy-native", "0", "30")), "native and C builds differ"; print("PASS: thirty bodies measure the same in the native and C builds")
P = {w: [[int(x) / 10 for x in l.split()[1:]] for l in out.splitlines() if l[0] == w and l[1] == " "] for w in "mw"}; bad = []; M = {}
print(f"{len(P['m'])} men and {len(P['w'])} women: mean and spread in mm, beside the survey's\n{'':30}{'men':>7}{'survey':>8}{'':8}{'spread':>7}{'survey':>7}   {'women':>7}{'survey':>8}{'':8}{'spread':>7}{'survey':>7}")
for i, (name, *want) in enumerate(WANT):
    row = f"{name:30}"
    for w, (m, s) in (("m", want[:2]), ("w", want[2:])):
        x = [p[i] for p in P[w]]; a, d = statistics.mean(x), statistics.stdev(x); M[name, w] = a; row += f"{a:7.0f}{m:8.0f}{100*(a/m-1):+7.1f}%{d:7.0f}{s:7.0f}   "
        if not -.045 <= a / m - 1 <= .055: bad.append(f"{name} ({w}): {a:.0f}, not {m:.0f}")
        if not .45 <= d / s <= 1.4: bad.append(f"{name} ({w}): spread {d:.0f}, not {s:.0f}")
    print(row)
assert not bad, bad; print("PASS: every mean is within about 4 percent of the survey's, or 5 above it, and every spread is of its order")
tall = M["stature", "w"] / M["stature", "m"]
for name, want in (("hip breadth", 1.10), ("breadth across the shoulders", .95), ("neck", .90), ("biceps, flexed", .92)):
    got = M[name, "w"] / M[name, "m"] / tall; assert abs(got - want) < .045, (name, got); print(f"PASS: for their height, women's {name} is {100*got:.0f} percent of men's; the surveys say {100*want:.0f}")
necks = [p[-1] for w in "mw" for p in P[w]]; assert len(set(necks)) > 25 and max(necks) > 1.35 * min(necks); print(f"PASS: necks go from {min(necks):.0f} to {max(necks):.0f} mm round")
seam = [[int(x) for x in l.split()[1:]] for l in out.splitlines() if l.startswith("seam")]; assert len(seam) == 8 and max(s[0] for s in seam) <= 5 and max(s[1] for s in seam) <= 50, seam; print("PASS: lib/people/bare's arms meet at the elbow and its legs at the knee, and a man's left side matches his right within 5 mm")
print("ALL PASS")
