#!/usr/bin/env python3
"""Victory's gunports: how a lid goes up and falls, and that the batteries do as they are ordered and no harm; and the native build against the C one. --quick leaves out the native build."""
import math, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; H = Path(__file__).resolve().parents[1]; K = "research/keel-k7/"; sys.path.insert(0, str(H)); from sources import PORTS_TRACE, GUNPORTS
def run(*c, **k): return subprocess.run(c, cwd=ROOT, check=True, capture_output=True, text=True, **k).stdout
def ok(cond, what): assert cond, "FAIL: " + what; print("PASS: " + what)
def built(name, files):
    src = [K + n for n in files]; run("build/capstanc", "build", "--strict", "--release", "--root", ".", "-o", K + f"build/{name}.c", *src); run("cc", "-O2", "-std=gnu11", "-w", "-Iruntime", K + f"build/{name}.c", "-o", K + f"build/{name}-c"); return src
(H / "build").mkdir(exist_ok=True); src = built("ports_trace", PORTS_TRACE); out = run(K + "build/ports_trace-c")
if "--quick" not in sys.argv:
    run("build/capstanc-native", "native", "--strict", "--release", "--root", ".", "--rt", "lib/native/rt.cap", "-o", K + "build/ports_trace-native", *src); (H / "build/ports_trace-native").chmod(0o700)
    ok(run(K + "build/ports_trace-native") == out, f"identical in the native and C builds, {len(out.splitlines())} lines")
N = lambda k: [[int(x) for x in l.split()[1:]] for l in out.splitlines() if l.split()[0] == k]
last = max(l for _, l in N("last"))
for deck, up, kilos, high, done, struck, speed, most, first, end in N("lid"):
    if up: ok(first == 0 and end == 100000 and done + last < 2750, f"deck {deck}: a lid of {kilos} kg is up in {done / 1000:.2f} s"); need = kilos * 9.81 * 1.86 / (2 * .86); assert most > need, (most, need)
    else:
        # Let go and unhindered it would strike at the speed its fall gives it, sqrt(3 g h (1 - cos 100)); the tackle and the air must take some of that and not most.
        free = math.sqrt(3 * 9.81 * high / 1000 * (1 + math.sin(math.radians(10)))); ok(.55 * free < speed / 1000 < .97 * free and end == 0, f"deck {deck}: let go, it strikes at {speed / 1000:.1f} m/s after {struck / 1000:.2f} s; {free:.1f} if nothing held it")
A = N("at"); LAST = 65
for t, o3, in3, l3, o4, in4, l4, o0, in0, l0 in A:
    for open_, gun, lid in ((o3, in3, l3), (o4, in4, l4), (o0, in0, l0)): assert not (open_ == 0 and lid > 0 and gun < 1560), t; assert not (open_ == 1 and lid < LAST and gun < 1560), t
ok(True, "no lid moves while a gun is out through its port"); ok(all(a[7:] == [1, 0, LAST] for a in A), "a battery that is not ordered does nothing")
shut = next(a[0] for a in A if a[1] == 0); again = next(a[0] for a in A if a[0] > shut and a[1] == 1); ok(again - shut >= 5650 - 100 and A[-1][1:4] == [1, 0, LAST], "told to open while it is shutting, it finishes and then opens"); ok(A[-1][4:7] == [0, 1560, LAST], "and the one told only to shut stays shut")
ok(all(d <= 72 and p <= 32 for _, d, p, _ in N("frame")), f"{max(d for _, d, _, _ in N('frame'))} draws at most, of 72")
built("gunports", GUNPORTS); said = run(K + "build/gunports-c", input="close lower\nfire\nopen starboard lower\nclose all\nopen port upper\nstop\n").split("Aye aye.\n")
S = [[" open" in l.split(":")[1] for l in s.splitlines() if ":" in l and l.startswith("  ")] for s in said[1:]]; ok(S == [[False, True, True, False, True, True], [True, True, True, False, True, True], [False] * 6, [False] * 5 + [True]] and "Not understood." in said[1], "typed orders are obeyed, by side and by deck, and nonsense is not"); print("ALL PASS")
