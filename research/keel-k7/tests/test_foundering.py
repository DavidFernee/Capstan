#!/usr/bin/env python3
"""How Redoutable goes, deck by deck, and what comes away from her; and the native build against the C one. --quick leaves out the native build."""
import math, re, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; H = Path(__file__).resolve().parents[1]; K = "research/keel-k7/"; sys.path.insert(0, str(H)); from sources import FOUNDERING
SRC = [K + n for n in FOUNDERING]
def run(*c): return subprocess.run(c, cwd=ROOT, check=True, capture_output=True, text=True).stdout
def ok(cond, what): assert cond, "FAIL: " + what; print("PASS: " + what)
(H / "build").mkdir(exist_ok=True)
run("build/capstanc", "build", "--strict", "--release", "--root", ".", "-o", K + "build/foundering.c", *SRC); run("cc", "-O2", "-std=gnu11", "-w", "-Iruntime", K + "build/foundering.c", "-o", K + "build/foundering-c")
out = run(K + "build/foundering-c")
if "--quick" not in sys.argv:
    run("build/capstanc-native", "native", "--strict", "--release", "--root", ".", "--rt", "lib/native/rt.cap", "-o", K + "build/foundering-native", *SRC); (H / "build/foundering-native").chmod(0o700)
    ok(run(K + "build/foundering-native") == out, f"identical in the native and C builds, {len(out.splitlines())} lines")
N = lambda k: [[int(x) for x in re.findall(r"-?\d+", l)] for l in out.splitlines() if l.split()[0] == k]
# --- decks ---
(_, hold, _), (_, deck, _) = N("poured"); ok(hold < 700 and deck > 3000, f"450 t in her hold and she stands up again; the same on her gun deck, and she lies over {deck / 1000:.1f} degrees")
low, mid, high = N("down")[0]; ok(abs(low + mid + high - 200000) < 50 and low > 190000, f"water goes from deck to hold by the hatchways, and none is made or lost: {low + mid + high:,} kg of 200,000")
lean, push, weight = N("wind")[0]; want = math.degrees(push / (weight * 1.5)); ok(abs(lean / 1000 - want) < .15, f"the wind leans her {lean / 1000:.2f} degrees; {want:.2f} by the formula")
# --- how she goes ---
gone, start, frames = N("gone")[0]; ok(start < gone < start + frames / 24, f"she goes in {gone // 3600} h {gone % 3600 // 60} min, and it is all in the film")
L = N("lies"); lean, trim = max(math.degrees(r[2] / 1e6) for r in L), max(math.degrees(r[3] / 1e6) for r in L); ok(lean > 20 and trim > 30, f"she falls {lean:.0f} degrees to leeward and goes down by the head, {trim:.0f} degrees")
ok(all(b[1] < a[1] + 40 for a, b in zip(L, L[1:])), "and does not come up again"); ok(max(a[1] - b[1] for a, b in zip(L, L[1:])) < 6000, "never faster than six metres a second")
# --- her topmasts ---
M = N("mast")
for i, bears, across, load, broke, _ in M: want = 40e6 * math.pi * (across // 10 / 100) ** 3 / 32 / 1000; assert abs(bears - want) / want < .01, (bears, want); assert (broke >= 0) == (load > bears), M
ok(True, "a topmast bears what pi d3 / 32 says of pine, its thickness to the centimetre below, and breaks if it is asked for more, and only then"); ok(0 < M[0][4] < min(M[1][4], M[2][4]) and M[0][5] < 0 < M[2][5], "the fore goes first, with its break in the sea, and the mizzen with its own still in the air: " + ", ".join(f"{n} at {m[4] / 24:.1f} s" for n, m in zip(("fore", "main", "mizzen"), M)))
# --- what floats off ---
D = N("loose"); ok(all(d[3] >= 0 for d in D), f"all {len(D)} loose things float off her"); up = [d for d in D if abs(d[5]) < d[2] + 250]; ok(len(up) > len(D) * .9, f"and {len(up)} of them are at the surface when it is over")
# --- canvas ---
C = N("cloth"); ok(max(c[1] for c in C) < 1120, f"no thread of her topsails is stretched more than {(max(c[1] for c in C) - 1000) / 10:.0f} per cent"); ok(C[0][2] == 0 and C[-1][2] > 300, "they go into the sea with her")
print("ALL PASS")
