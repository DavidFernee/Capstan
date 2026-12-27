#!/usr/bin/env python3
"""No sail or spar of Enterprize's goes through her shrouds, stays or lines: on three trims, ten ways set, and at every height as each goes up and comes down, in fair weather and in foul, when she gybes, and with the square course."""
import subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; K = "research/keel-k7/"; sys.path.insert(0, str(ROOT / K)); from sources import CLIPS
B = K + "build/"; run = lambda *c: subprocess.run(c, cwd=ROOT, capture_output=True, text=True)
r = run("build/capstanc-native", "native", "--strict", "--release", "--root", ".", "--rt", "lib/native/rt.cap", "-o", B + "clips-native", *(K + n for n in CLIPS)); assert r.returncode == 0, r.stdout + r.stderr
(ROOT / B / "clips-native").chmod(0o700)
with ThreadPoolExecutor(4) as pool: parts = list(pool.map(lambda a: run(B + "clips-native", *a), (("set", "0"), ("set", "1"), ("set", "2"), ("hoist",), ("front",), ("gybe",), ("course",))))
for p in parts: print(p.stdout, end="")
sys.exit(any(p.returncode for p in parts))
