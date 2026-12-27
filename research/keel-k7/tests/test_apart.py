#!/usr/bin/env python3
"""Nobody aboard goes through the ship, a fender or anybody else, and no fender goes through the ship: every hand, all through the voyage, and in rain and wind while they shorten sail; every tenth of a second while they are aloft or putting the fenders out (see apart.c). Needs a C compiler."""
import os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; K = "research/keel-k7/"; sys.path.insert(0, str(ROOT / K)); from sources import GAME, PACK
B = K + "build/"; run = lambda *c, **o: subprocess.run(c, capture_output=True, **{"cwd": ROOT, **o})
def made(r): assert r.returncode == 0, (r.stdout + r.stderr).decode()[-2000:]; return r.stdout
for name, files in (("windward", GAME), ("apart_pack", PACK)): made(run("build/capstanc", "build", "--strict", "--release", "--root", ".", "-o", f"{B}{name}.c", *(K + n for n in files)))
made(run("cc", "-O2", "-std=gnu11", "-w", "-Iruntime", B + "apart_pack.c", "-o", B + "apart_pack")); (ROOT / B / "hullrig.k7").write_bytes(made(run(B + "apart_pack", "hullrig")))
made(run("cc", "-O2", "-std=gnu11", "-w", "-Iweb/shim", "-Ibuild", "-o", "build/apart", "tests/apart.c", "host/k7_admit.c", "-lm", cwd=ROOT / K))
def look(a): return run("build/apart", str(a[0]), cwd=ROOT / K, env={**os.environ, "FROM": str(a[1]), **({"TO": str(a[2])} if a[2] else {}), "DAY": str(a[3])})
with ThreadPoolExecutor(4) as pool: parts = list(pool.map(look, ((4, 0, 15000, 0), (4, 15000, 30700, 0), (2, 30700, 31260, 0), (4, 31260, 0, 0), (4, 10000, 18000, 1), (4, 18000, 27000, 1), (4, 22500, 32000, 2), (4, 11000, 27500, 3), (4, 22000, 28000, 4), (1, 2050, 3300, 0), (1, 31500, 33500, 0))))
for p in parts: print(p.stdout.decode(), end="")
sys.exit(any(p.returncode for p in parts))
