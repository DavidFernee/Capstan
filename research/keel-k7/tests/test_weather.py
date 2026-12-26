#!/usr/bin/env python3
"""Enterprize in weather: what she can carry follows from what leans her and what rights her, she never carries more, and she comes in to the berth with nothing up."""
import subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; K = "research/keel-k7/"; sys.path.insert(0, str(ROOT / K)); from sources import WEATHER
B = K + "build/"; run = lambda *c: subprocess.run(c, cwd=ROOT, capture_output=True, text=True)
r = run("build/capstanc-native", "native", "--strict", "--release", "--root", ".", "--rt", "lib/native/rt.cap", "-o", B + "weather-native", *(K + n for n in WEATHER)); assert r.returncode == 0, r.stdout + r.stderr
(ROOT / B / "weather-native").chmod(0o700); r = run(B + "weather-native"); assert r.returncode == 0, r.stderr; print(r.stdout, end=""); L = [l.split() for l in r.stdout.splitlines()]
assert [l[1:] for l in L if l[0] == "written"] == [["0"]*6], "how she floats is no longer what her hull says"
plan = [[int(x) for x in l[2:]] for l in L if l[0] == "plan"]; DEGREE = 4096/360
for a, b in zip(plan, plan[1:]): assert a[0] > b[0] and a[1] > b[1] and a[2] < b[2], "less sail stands more wind"
for area, lift, stands, lean, calm in plan:
    # The same sum done here: a flat plate, 1.22 kg/m3 and 1.2, against 80.3 tonnes with a metacentre 583 mm up, and 1.38 m from there to the middle of what she displaces.
    from math import cos, radians, sin, tan
    t = radians(15); right = 80328*9.81*sin(t)*(.583 + 1.379/2*tan(t)**2); v = (right/(.5*1.22*1.2*lift/100*cos(t)**1.3))**.5
    assert abs(v*100 - stands) < .02*stands, (v, stands); assert 14.5*DEGREE < lean <= 15.1*DEGREE and calm < .62*lean, "a gust is 1.4 times the wind, and twice the press"
print("PASS: five ways of being set, and what each stands")
_, a, b, c, jump, turn = L[[l[0] for l in L].index("between")]; assert int(a) == 500 and int(c) == 560 and 500 < int(b) < 560 and int(jump) <= 2 and int(turn) <= 9, (a, b, c, jump, turn); print("PASS: it goes evenly from one reading to the next")
days = [l for l in L if l[0] == "day"]; assert len(days) == 4
for d in days:
    more, tops, reef, main, hand, rig = map(int, d[2:8]); leans, when, left, over, least, heels = int(d[9]), d[11], int(d[13]), int(d[15]), int(d[17]), int(d[19])
    assert more + 2170 < tops < main < hand < rig - 800 and (reef > rig or tops < reef < main), d; assert leans <= 15.3*DEGREE, ("more sail than she stands", d); assert left == 0 and over == 0 and least > 0 and heels < 15300, d
front = days[0]; assert int(front[6]) < 26737, "the wind, and not the berth, takes the last of her sails off her"
print("PASS: in each of four days she shortens before the wind is too much, and has nothing up when she comes to berth"); print("ALL PASS")
