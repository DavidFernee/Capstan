#!/usr/bin/env python3
"""Hold lib/physics against closed-form answers, and the native build against the C one."""
import math, re, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; K = "research/keel-k7/"
SRC = [K + n for n in ("lib/materials/materials.cap", "lib/core/noise.cap", "lib/core/mesh.cap", "lib/ships/hull.cap", "capstan/ships.cap", "capstan/channel.cap", "lib/physics/rope.cap", "lib/physics/ship.cap", "lib/physics/berthing.cap", "capstan/physics_test.cap")]
run = lambda *c: subprocess.run(c, cwd=ROOT, check=True, capture_output=True, text=True).stdout
run("build/capstanc-native", "native", "--strict", "--release", "--root", ".", "--rt", "lib/native/rt.cap", "-o", K + "build/physics-native", *SRC); (ROOT / K / "build/physics-native").chmod(0o700)
run("build/capstanc", "build", "--strict", "--release", "--root", ".", "-o", K + "build/physics.c", *SRC); run("cc", "-O2", "-std=gnu11", "-w", "-Iruntime", K + "build/physics.c", "-o", K + "build/physics-c")
a, b = run(K + "build/physics-native"), run(K + "build/physics-c"); assert a == b, "native and C builds differ"; print("PASS: physics identical in the native and C builds")
R = {}
for l in a.splitlines(): w = l.split(); R.setdefault(w[0], []).append([int(x) for x in re.findall(r"-?\d+", l)])
def near(got, want, tol, what): assert abs(got - want) <= tol * abs(want), f"{what}: {got} against {want:.1f}"; print(f"PASS: {what}: {got} against {want:.0f} by theory")
lo, hi = .1, 100.
for _ in range(200):
    m = (lo + hi) / 2; lo, hi = (m, hi) if 2 * m * math.sinh(4 / m) > 8.4 else (lo, m)
near(R["hang"][0][0], 1000 * lo * (math.cosh(4 / lo) - 1), .04, "sag of 8.4 m of rope over 8 m, mm (catenary)")
assert R["deck"][0][0] == 3000; print("PASS: slack rope lies on the deck, not through it")
near(R["pull"][0][2], .75 * 9.81 * 81 / 8 / 300 * 1000, .01, "sag of a 9 m line under 300 N, mm"); assert R["pull"][0][:2] == [0, 450]
near(R["push"][0][0], 1000 / (100000 * 1.8) * 1e6, .05, "sideways speed after 1,000 N for a second, 1/1000 mm/s"); assert R["push"][0][1:] == [0, 0]
near(R["turn"][0][1], 8000 / (100000 * 256 / 15 * 1.6) * 572.96 * 1000, .10, "rate of turn from the same push at the bow")
end = R["b"][-1]; assert abs(end[1]) < 60 and abs(end[2]) < 60 and abs(end[3]) < 10, end; print(f"PASS: she comes to rest {abs(end[1])} mm along and {abs(end[2])} mm off her berth, {abs(end[3])/10} degrees out of line")
print("ALL PASS")
