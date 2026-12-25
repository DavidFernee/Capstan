#!/usr/bin/env python3
"""The sounds that are worked out: bars of oak, the push of a gun, and splashes, against the formulas; and the native build against the C one. --quick leaves out the native build."""
import math, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; H = Path(__file__).resolve().parents[1]; K = "research/keel-k7/"; sys.path.insert(0, str(H)); from sources import SOUNDS_TRACE
SRC = [K + n for n in SOUNDS_TRACE]
def run(*c): return subprocess.run(c, cwd=ROOT, check=True, capture_output=True, text=True).stdout
def ok(cond, what): assert cond, "FAIL: " + what; print("PASS: " + what)
(H / "build").mkdir(exist_ok=True)
run("build/capstanc", "build", "--strict", "--release", "--root", ".", "-o", K + "build/sounds_trace.c", *SRC); run("cc", "-O2", "-std=gnu11", "-w", "-Iruntime", K + "build/sounds_trace.c", "-o", K + "build/sounds-c")
out = run(K + "build/sounds-c")
if "--quick" not in sys.argv:
    run("build/capstanc-native", "native", "--strict", "--release", "--root", ".", "--rt", "lib/native/rt.cap", "-o", K + "build/sounds-native", *SRC); (H / "build/sounds-native").chmod(0o700)
    ok(run(K + "build/sounds-native") == out, "every kind of sound is the same, sample for sample, in the native and C builds")
N = lambda k: [[int(x) for x in l.split()[1:]] for l in out.splitlines() if l.split()[0] == k]
for l, h, turns in N("bar"): want = 1.028 * h / 1000 / (l / 1000) ** 2 * math.sqrt(13.8e9 / 820); assert abs(turns - want / 10) <= 1.5, (l, turns, want)
ok(True, "a bar of oak rings at Euler and Bernoulli's note for its length and thickness")
w = (4.84 * .32) ** (1 / 3)
for m, us in N("push"): z = m / w; want = w * 980 * (1 + (z / .54) ** 10) / ((1 + (z / .02) ** 3) * (1 + (z / .74) ** 6) * math.sqrt(1 + (z / 6.9) ** 2)) * 1000; assert abs(us / want - 1) < .03, (m, us, want)
ok(True, "the push of a gun lasts as long as Kinney and Graham say: " + ", ".join(f"{us / 1000:.1f} ms at {m} m" for m, us in N("push")))
(top, down, least), = N("front"); t = min((1 - x / 1000) * math.exp(-x / 1000) for x in range(8000)); ok(abs(down - 2400) <= 1 and abs(least / top - t) < .01, "it goes up at once, is spent when it should be, and pulls after it a seventh as hard as it pushed")
S = N("splash"); ok(all(a[1] < b[1] for a, b in zip(S, S[1:])), "the faster a thing falls in, the louder it is")
C = N("cloud"); pace = math.sqrt(1.4 * 101325 / (1025 * .1 * .9)); assert all(abs(hz / (pace * 1e6 / (4 * mm)) - 1) < .03 for mm, hz in C), C      # Wood: how fast sound goes through water a tenth full of air
ok(len(C) == 5, "a cloud of bubbles rings as one body, four times as long as it is deep: " + ", ".join(f"{hz / 1000:.0f} Hz at {mm / 1000} m" for mm, hz in C))
(far, back), = N("wall"); ok(abs(back / (2e6 / far) - 1) < .12, f"a plain wall gives back what a mirror would, the crack and its image in the water: {back} in a million, and {2e6 / far:.0f}")
Q = N("sea"); db = [20 * math.log10(p / 20) for w, p, white, m in Q]; assert all(abs(white / (3840 * (w / 10) ** 3.41) - 1) < .03 for w, p, white, m in Q), Q
ok(35 < db[0] < db[1] < db[2] < 60, "a sea with a light wind on it is as quiet as a library, and louder as the wind gets up: " + ", ".join(f"{d:.0f} dB at {w / 10:g} m/s" for d, (w, *_) in zip(db, Q)))
print("ALL PASS")
