#!/usr/bin/env python3
"""HMS Victory: her published dimensions, her passage down the river on the wind alone, and her broadside; and the native build against the C one.
--quick leaves out the native build."""
import math, re, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; H = Path(__file__).resolve().parents[1]; K = "research/keel-k7/"; sys.path.insert(0, str(H)); from sources import VICTORY
SRC = [K + n for n in VICTORY + ["capstan/victory_trace.cap"]]
def run(*c): return subprocess.run(c, cwd=ROOT, check=True, capture_output=True, text=True).stdout
def ok(cond, what): assert cond, "FAIL: " + what; print("PASS: " + what)
(H / "build").mkdir(exist_ok=True)
run("build/capstanc", "build", "--strict", "--release", "--root", ".", "-o", K + "build/victory_trace.c", *SRC); run("cc", "-O2", "-std=gnu11", "-w", "-Iruntime", K + "build/victory_trace.c", "-o", K + "build/victory-trace-c")
out = run(K + "build/victory-trace-c")
if "--quick" not in sys.argv:
    run("build/capstanc-native", "native", "--strict", "--release", "--root", ".", "--rt", "lib/native/rt.cap", "-o", K + "build/victory-trace-native", *SRC); (H / "build/victory-trace-native").chmod(0o700)
    ok(run(K + "build/victory-trace-native") == out, f"passage, frames and broadside identical in the native and C builds, {len(out.splitlines())} lines")
L = out.splitlines(); T = [[int(x) for x in l.split()] for l in L if re.match(r"\d", l)]; total, bridge, _ = map(int, L[0].split()[1:])
N = "t e n heading speed along off heel brace canvas wind height depth edge bank beacon company draws poses let_go hash".split(); P = [dict(zip(N, r)) for r in T]
# --- the passage ---
under = [p for p in P if p["t"] > 2300 and not p["let_go"]]
ok(P[-1]["let_go"] > 0 and P[-1]["t"] < 190000, f"she reaches her anchorage in {P[-1]['let_go'] / 600:.0f} minutes with no engine")
way = max(p["off"] for p in under if p["along"] > 100); ok(way < 9000, f"never more than {way / 1000:.0f} m from the track once she has way on")
ok(max(p["bank"] for p in P) < -15, f"no nearer than {-max(p['bank'] for p in P)} m to a bank, corners included")
near = min(p["beacon"] for p in P); ok(near - 7.9 > 12, f"her side passes no nearer than {near - 8:.0f} m to a beacon")
deep = [p for p in P if p["depth"]]; ok(min(p["depth"] for p in deep) - 87.6 > 10, f"at least {(min(p['depth'] for p in deep) - 87.6) / 10:.1f} m under her keel wherever a depth is declared, at Chart Datum")
last = [p for p in P if p["let_go"]]; ok(all(p["edge"] < -8 and p["depth"] >= 155 for p in last), "she swings to her anchor inside the declared channel")
ok(max(p["speed"] for p in P) < 3100, f"never over {max(p['speed'] for p in P) / 514.4:.1f} knots")
gate = [p for p in P if abs(p["along"] - bridge) < 200]; ok(gate and all(p["height"] == 46630 for p in gate), "under the West Gate Bridge with her topgallant masts down: 46.6 m, against 50.1 m clear at high water")
ok(all(not (p["height"] == 46630 and p["canvas"] > 2100) for p in P), "no topgallant or royal is set while its mast is down")
ok(max(abs(p["heel"]) for p in P) < 5000 and all(p["heel"] * p["wind"] >= 0 for p in under if abs(p["wind"]) < 1500), f"she heels away from the wind, {max(abs(p['heel']) for p in P) / 1000:.1f} degrees at most")
ok(min(abs(p["wind"]) for p in under if p["speed"] > 0) > 560, f"never closer to the wind than {min(abs(p['wind']) for p in under if p['speed'] > 0) / 10:.0f} degrees")
ok(min(p["company"] for p in under) > 75, f"Enterprize stays at least {min(p['company'] for p in under)} m ahead"); ok(max(p["draws"] for p in P) <= 72, f"{max(p['draws'] for p in P)} draws at most, of 72")
# --- the broadside ---
B = next(l for l in L if l.startswith("broadside")); guns, iron, kick = [int(x) for x in re.findall(r"\d+", B)]; ok(guns == 52, "fifty-two guns on one side of 104"); ok(abs(iron / 453.592 - 1148) < 2, f"{iron / 453.592:.0f} lb of iron, as published (1,148)")
A = {int(m[1]): int(m[2]) for m in (re.match(r"after (-?\d+) heel (-?\d+)", l) for l in L) if m}; top = max(A.values())
# All at once, the kick would roll her by w/omega; fired over two seconds of a nine and a half second roll it must come out less, and not by much.
arm = 4.6; most = kick * arm / (3556e3 * 6.0 ** 2) / (2 * math.pi / 9.5) * 57.296 * 1000; ok(.55 * most < top < 1.05 * most, f"she rolls {top / 1000:.2f} degrees to it; {most / 1000:.2f} by theory if every gun went together")
G = [[int(x) for x in re.findall(r"\d+", l)] for l in L if l.startswith("gun")]
for g in G:
    if g[1] == 14515: ok(350 < g[4] < 750 and g[5] * 300 / 100 < g[4] * 1.35, f"a 32-pounder's shot laid nearly level first strikes the sea at {g[4]} m, {g[5] / 100:.1f} s later")
ok(all(g[7] > g[4] for g in G), "and skips on beyond it"); ok(all(300 < g[3] < 2350 for g in G), "every gun is brought up by its breeching or before")
# --- her size, from the numbers she is drawn with ---
S = "".join((H / "capstan" / n).read_text() for n in ("victory_form.cap",)); V = {m[1]: int(m[2]) for m in re.finditer(r"const int (VIC_\w+)=(-?\d+);", S)}; ft = 304.8
for got, want, what in ((V["VIC_LENGTH"], 186 * ft, "gun deck"), (V["VIC_BEAM"], (51 + 10 / 12) * ft, "breadth"), (V["VIC_DRAUGHT"], 28.75 * ft, "draught"), (V["VIC_TRUCK"], 205 * ft, "water to main truck"), (V["VIC_TAFFRAIL"] - V["VIC_FIGURE"], 227.5 * ft, "figurehead to taffrail")): ok(abs(got - want) < 60, f"{what} {got / 1000:.2f} m, published {want / 1000:.2f}")
# And from the models themselves, if they have been built (build_packs.py): nothing aloft stands higher than is claimed when she goes under the bridge.
def bounds(name):
    b = (H / "build" / f"{name}.k7").read_bytes(); w = lambda o: int.from_bytes(b[o:o + 4], "little", signed=True); at = 64 + 96 * w(16); m = [[w(at + 48 * i + 16 + 4 * k) for k in range(6)] for i in range(w(12))]
    return [min(x[k] for x in m) for k in range(3)] + [max(x[k] for x in m) for k in range(3, 6)]
if all((H / "build" / f"{n}.k7").exists() for n in ("vicship", "vichoused", "vicupper")):
    ship, low, up = bounds("vicship"), bounds("vichoused"), bounds("vicupper"); ok(max(ship[4], low[4]) < 46900, f"highest thing drawn with her masts down: {max(ship[4], low[4]) / 1000:.2f} m"); ok(abs(up[4] - 62500) < 200, f"and with them up: {up[4] / 1000:.2f} m"); ok(-9000 < ship[1] < -8600, f"keel at {-ship[1] / 1000:.2f} m")
print("ALL PASS")
