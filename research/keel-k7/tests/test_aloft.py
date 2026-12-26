#!/usr/bin/env python3
"""The two who go aloft: a hand and a foot fast at every moment on the ratlines, and nobody on the topsail yard while it moves."""
import subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; K = "research/keel-k7/"; sys.path.insert(0, str(ROOT / K)); from sources import ALOFT
SRC = [K + n for n in ALOFT]; B = K + "build/"
run = lambda *c: subprocess.run(c, cwd=ROOT, capture_output=True, text=True)
for c in (("build/capstanc-native", "native", "--strict", "--release", "--root", ".", "--rt", "lib/native/rt.cap", "-o", B + "aloft-native", *SRC),): r = run(*c); assert r.returncode == 0, r.stdout + r.stderr
(ROOT / B / "aloft-native").chmod(0o700); r = run(B + "aloft-native"); print(r.stdout, end=""); sys.exit(r.returncode)
