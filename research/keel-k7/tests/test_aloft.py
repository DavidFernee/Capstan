#!/usr/bin/env python3
"""The two who go aloft: a hand and a foot fast at every moment on the ratlines, and nobody on the topsail yard while it moves."""
import subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; K = "research/keel-k7/"; sys.path.insert(0, str(ROOT / K)); from sources import ALOFT
SRC = [K + n for n in ALOFT]; B = K + "build/"
run = lambda *c: subprocess.run(c, cwd=ROOT, capture_output=True, text=True)
for c in (("build/capstanc-native", "native", "--strict", "--release", "--root", ".", "--rt", "lib/native/rt.cap", "-o", B + "aloft-native", *SRC),): r = run(*c); assert r.returncode == 0, r.stdout + r.stderr
(ROOT / B / "aloft-native").chmod(0o700); rs = [subprocess.Popen([B + "aloft-native", d], cwd=ROOT, stdout=subprocess.PIPE, text=True) for d in ("fair", "front", "rain", "squalls", "cup")]   # and in the days when the sails come in early
for r in rs: print(r.communicate()[0], end="")
sys.exit(any(r.returncode for r in rs))
