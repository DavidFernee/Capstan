#!/usr/bin/env python3
"""No sail, yard, gaff or boom of Victory's goes through her shrouds, stays or masts, set or taken in, at every four degrees she can be braced to."""
import subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; K = "research/keel-k7/"; sys.path.insert(0, str(ROOT / K)); from sources import VICTORY_CLIPS
B = K + "build/victory-clips"; run = lambda *c: subprocess.run(c, cwd=ROOT, capture_output=True, text=True)
r = run("build/capstanc", "build", "--strict", "--release", "--root", ".", "-o", B + ".c", *(K + n for n in VICTORY_CLIPS)); assert r.returncode == 0, r.stdout + r.stderr
r = run("cc", "-O2", "-std=gnu11", "-w", "-Iruntime", B + ".c", "-o", B); assert r.returncode == 0, r.stderr
r = run(B); print(r.stdout, end=""); sys.exit(r.returncode)
