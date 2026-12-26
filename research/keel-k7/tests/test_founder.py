#!/usr/bin/env python3
"""Victory's guns against Redoutable: shot against oak, a ship afloat and flooding, and the engagement; and the native build against the C one.
--quick leaves out the native build."""
import math, re, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; H = Path(__file__).resolve().parents[1]; K = "research/keel-k7/"; sys.path.insert(0, str(H)); from sources import FOUNDER
SRC = [K + n for n in FOUNDER]
def run(*c): return subprocess.run(c, cwd=ROOT, check=True, capture_output=True, text=True).stdout
def ok(cond, what): assert cond, "FAIL: " + what; print("PASS: " + what)
(H / "build").mkdir(exist_ok=True)
run("build/capstanc", "build", "--strict", "--release", "--root", ".", "-o", K + "build/founder.c", *SRC); run("cc", "-O2", "-std=gnu11", "-w", "-Iruntime", K + "build/founder.c", "-o", K + "build/founder-c")
out = run(K + "build/founder-c")
if "--quick" not in sys.argv:
    run("build/capstanc-native", "native", "--strict", "--release", "--root", ".", "--rt", "lib/native/rt.cap", "-o", K + "build/founder-native", *SRC); (H / "build/founder-native").chmod(0o700)
    ok(run(K + "build/founder-native") == out, f"identical in the native and C builds, {len(out.splitlines())} lines")
L = [l.split() for l in out.splitlines()]; N = lambda k: [[int(x) for x in re.findall(r"-?\d+", " ".join(l[1:]))] for l in L if l[0] == k]
# --- shot and oak ---
for (yards, speed, depth), inches in zip(N("oak"), (42, 31.5)): ok(abs(depth / 25.4 - inches) < 2, f"a 32-pounder goes {depth / 25.4:.1f} in into solid oak at {yards} yards; {inches} by trial")
left, none, rest, whole = N("left")[0]; ok(none == 0 and abs(620 + rest - whole) < 15, f"it comes through 620 mm at {left} m/s with {rest} mm more in it, against {whole} from the start; and not through 1,200 mm")
A, B, m, bore = 62e6, 108, 14.515, .157; a = math.pi * bore ** 2 / 4; v = math.sqrt(max((450 ** 2 + A / B) * math.exp(-2 * B * a * .62 / m) - A / B, 0)); ok(abs(v - left) < 12, f"the closed form says {v:.0f}")
# --- a ship afloat ---
t, gx, gy, blocks, _ = N("hulk")[0]; ok(abs(t - 3069) / 3069 < .03, f"Redoutable's lines displace {t:,} t; published, 3,069")
s, lean, trim, water = N("still")[0]; ok(abs(s) < 5 and abs(lean) < 50 and abs(trim) < 50 and water == 0, "left alone she floats where she was drawn, upright, and dry")
n, span = N("rolls")[0]; period = 2 * span / 1000 / (n - 1); k = 2 * math.pi * 5.7 * math.sqrt(1.2) / math.sqrt(9.81 * 1.5); ok(k * .9 < period < k * 1.25, f"she rolls in {period:.1f} s; {k:.1f} by the formula, undamped and without her pitching")
sunk, water, _, plane = N("poured")[0]; ok(abs(-sunk - water / 1.025 / plane) < 12, f"300 t poured in sets her down {-sunk} mm; {water / 1.025 / plane:.0f} by the area of her waterline")
q = N("orifice")[0][0]; ok(abs(q - .6 * .1 * math.sqrt(2 * 9.81 * 1) * 1000) < 3, f"a hole a tenth of a metre square in area, a metre down, passes {q} litres a second")
# --- the engagement ---
R = {r[0]: r[1:] for r in ([int(x) for x in re.findall(r"\d+", " ".join(l))] for l in L if l[0] == "rounds")}
for r, (shots, hits, through, low, skipped, gone, *_1) in R.items(): assert shots == 52 * r and through <= hits <= shots and low <= through
ok(R[1][5] == 0 and R[2][5] == 0, "one broadside does not sink her, nor two"); going = [R[r][5] for r in sorted(R) if R[r][5]]; ok(going == sorted(going, reverse=True), "the more holes, the sooner she goes")
shots, hits, through, low, skipped, gone = R[6][:6]; ok(gone > 0, f"six broadsides: {hits} of {shots} shots strike, {through} come through, {low} of them at the waterline; she goes in {gone // 3600} h {gone % 3600 // 60} min")
G = [g for g in N("log")]; ok(all(b[4] >= a[4] - 1 for a, b in zip(G, G[1:])), "the water in her only gains"); ok(G[-1][1] < -40000, f"and she is under, {-G[-1][1] / 1000:.0f} m down at the last")
S = N("shot"); ok(all(z[6] < z[5] for z in S), "no shot is quicker for having gone through oak")
print("ALL PASS")
