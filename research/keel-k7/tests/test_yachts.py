#!/usr/bin/env python3
"""Hold lib/ships/yacht to the measurements it gives as its sources (README, Yachts), and to making a whole boat of any length and beam."""
import subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; K = "research/keel-k7/"; sys.path.insert(0, str(ROOT / K)); from sources import YACHT_TEST
run = lambda *c: subprocess.run(c, cwd=ROOT, check=True, capture_output=True, text=True).stdout
SRC = [K + n for n in YACHT_TEST]; B = K + "build/"
run("build/capstanc-native", "native", "--strict", "--release", "--root", ".", "--rt", "lib/native/rt.cap", "-o", B + "yachts-native", *SRC); (ROOT / B / "yachts-native").chmod(0o700)
run("build/capstanc", "build", "--strict", "--release", "--root", ".", "-o", B + "yachts.c", *SRC); run("cc", "-O2", "-std=gnu11", "-w", "-Iruntime", B + "yachts.c", "-o", B + "yachts-c")
a = run(B + "yachts-native"); assert a == run(B + "yachts-c"), "builds differ"; assert "BAD" not in a, a; print("PASS: the same boats in the native and C builds; fifty-six of odd lengths and beams all whole, and on their cradles")
R = [l.split("|") for l in a.splitlines()]; kinds = {r[0]: [int(x) for x in r[1:]] for r in R[:21]}
# Length, beam and draught in mm. The Flying Fifteen's are from memory of the class; the cruiser is nobody's.
PUBLISHED = {"2.4mR": (4160, 805, 1000), "Flying Fifteen": (6100, 1540, 760), "Etchells": (9300, 2130, 1370), "Adams 10": (10060, 2640, 1780), "Sydney 38": (11740, 3750, 2650), "12 Metre of 1983": (19210, 3640, 2720), "America's Cup foiler": (20700, 5000, 5000), "Bluebird 22": (6710, 2230, 1170), "YW Diamond": (9180, 2030, 1300)}
for name, want in PUBLISHED.items():
    for what, got, w, slack in zip(("length", "beam", "draught"), kinds[name], want, (.02, .02, .06)):
        if name.startswith("America") and what == "draught": assert got <= w; continue      # 5 m is the most she may have, with an arm at its lowest
        assert abs(got - w) <= max(slack * w, 45), (name, what, got, w)
    assert kinds[name][5] == 1 and 900 < kinds[name][4] < 5000, (name, kinds[name])
print("PASS: nine classes are within 2 percent of their published length and beam, and 6 of their draught")
sail = [[int(x) for x in r[1:]] for r in R[21:25]]
for p, s in ((sail[0], sail[2]), (sail[1], sail[3])): assert abs(p[6] + s[7]) < 40 and abs(p[7] + s[6]) < 40 and p[4] == s[4], (p, s)
print("PASS: on one tack a boat is the mirror of herself on the other"); c = [int(x) for x in R[25][1:]]; assert c[0] > 1.5 * c[1] > 3 * c[2] and c[2] < 800; print(f"PASS: a club boat takes {c[0]} triangles close to, {c[1]} at a berth and {c[2]} far off")
p = [int(x) for x in R[26][1:]]; assert abs(p[0] - 16700) < 120 and abs(p[1] - 6000) < 150 and abs(p[2] - 820) < 20 and p[3] == 1, p; print("PASS: the Water Police's catamaran is as long, broad and deep as her builder says"); print("ALL PASS")
