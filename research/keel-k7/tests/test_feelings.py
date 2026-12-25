#!/usr/bin/env python3
"""Hold lib/people/feeling to what it promises: spirits follow the surroundings, faces follow the spirits, and nothing is left to chance."""
import subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; K = "research/keel-k7/"; sys.path.insert(0, str(ROOT / K)); from sources import FEELING, GAME
run = lambda *c: subprocess.run(c, cwd=ROOT, check=True, capture_output=True, text=True).stdout
SRC = [K + n for n in FEELING]; B = K + "build/"
run("build/capstanc-native", "native", "--strict", "--release", "--root", ".", "--rt", "lib/native/rt.cap", "-o", B + "feelings-native", *SRC); (ROOT / B / "feelings-native").chmod(0o700)
run("build/capstanc", "build", "--strict", "--release", "--root", ".", "-o", B + "feelings.c", *SRC); run("cc", "-O2", "-std=gnu11", "-w", "-Iruntime", B + "feelings.c", "-o", B + "feelings-c")
a = run(B + "feelings-native"); assert a == run(B + "feelings-c") == run(B + "feelings-native"), "builds or runs differ"; print("PASS: the same lives give the same faces, in the native and C builds")
L = [l.split() for l in a.splitlines()]; day = [[[int(x) for x in l[2:]] for l in L if l[0] == "day" and l[1] == str(d)] for d in range(3)]; mean = lambda d, i: sum(r[i] for r in day[d]) / 40
# Columns: who, spirits at 0, 1 and 10 minutes, energy at 20 s and 10 minutes, seconds with the mouth up, down, the brow grieved, the greatest pull, the greatest change in a tenth of a second.
rest, fine, foul = mean(0, 3), mean(1, 3), mean(2, 3); assert fine > rest + 300 and foul < rest - 300 and all(f[3] > o[3] > b[3] for o, f, b in zip(*day)); print(f"PASS: spirits come to {rest:.0f} on an ordinary day, {fine:.0f} on a fine one and {foul:.0f} on a foul one, and in that order for everybody")
for d, name in ((1, "up"), (2, "down")):
    part = (mean(d, 2) - mean(d, 1)) / (mean(d, 3) - mean(d, 1)); assert .5 < part < .8, part; print(f"PASS: they go {name} by {100*part:.0f} percent of the way in the first minute")
assert mean(2, 4) - mean(2, 5) < .45 * (700 - mean(2, 5)) and mean(2, 5) < 400; print("PASS: hard work tires people, most of the way within twenty seconds")
smile, frown = [mean(d, 6) / 6 for d in range(3)], [mean(d, 7) / 6 for d in range(3)]; assert smile[1] > 2 * smile[0] > 4 * smile[2] and frown[2] > 10 * max(frown[0], .5) and frown[1] < 1
print("PASS: smiling {:.0f}, {:.0f} and {:.0f} percent of the time on an ordinary, a fine and a foul day; frowning {:.0f}, {:.0f} and {:.0f}".format(*smile, *frown))
assert len({r[3] for r in day[0]}) > 25 and max(r[3] for r in day[0]) - min(r[3] for r in day[0]) > 250 and max(r[9] for d in day for r in d) <= 1024; print("PASS: on the same day people differ in their spirits, and no muscle is pulled past its end")
S = {int(l[1]): [[int(x) for x in w.split(":")] for w in l[2:]] for l in L if l[0] == "start"}   # brows, both corners of the mouth, lids, knitting, every twentieth of a second
for s in S.values(): assert s[4][0] - s[0][0] > 500 and s[0][2] == 0
assert max(w[1] for w in S[1][20:80]) > 700 and min(w[1] for w in S[2][20:80]) < -300 and max(w[3] for w in S[2][20:80]) > 300; print("PASS: a start lifts the brows within a fifth of a second, then turns to a smile at something beautiful and to fear at a danger")
met = [[int(x) for x in l[2:]] for l in L if l[0] == "met"]; assert all(g > b + 150 for g, b in met); print("PASS: the same good news brings a broader smile in good spirits than in bad, from everybody")
s = next([int(x) for x in l[1:]] for l in L if l[0] == "steps"); assert abs(s[0] - s[1]) < 60 and s[2] == s[3]; print("PASS: small steps and long ones come to the same spirits")
crew = [[int(x) for x in l[1:]] for l in L if l[0] == "crew"]; v = next([int(x) for x in l[1:]] for l in L if l[0] == "voyage"); at = lambda t: sum(crew[t // 100 - 1][1:15:2]) / 7
assert at(v[1] + 3000) > at(v[0]) + 100, "sailing"; low = min(at(t) for t in range(20000, 27000, 100)); assert low < at(v[1] + 6000) - 150 and at(v[2]) > low + 150
print(f"PASS: the crew's spirits, {at(v[0]):.0f} as they set out, are {at(v[1] + 3000):.0f} under sail, {low:.0f} at their lowest with the container ship alongside, and {at(v[2]):.0f} once she is past")
G = [K + n for n in GAME]; run("build/capstanc", "build", "--strict", "--release", "--root", ".", "-o", B + "windward.c", *G)
run("cc", "-O2", "-std=gnu11", "-w", "-I" + K + "web/shim", "-I" + B[:-1], K + "tests/clean_ticks.c", "-o", B + "clean-ticks"); w = [int(x) for x in run(B + "clean-ticks").split()]; assert w[0] == w[1] and w[2] < w[3] * .8, w
print(f"PASS: with its memory cleared and scribbled over after every call, as in a page, the voyage is the same; {w[2] // 1024} KB used at most of {w[3] // 1024}")
print("ALL PASS")
