#!/usr/bin/env python3
"""Every part that belongs on Enterprize's side is there and can be seen from alongside: chain plates, preventer plates, channels, deadeyes, ratlines, wale, freeing slots, open eyes, anchors, and planking that no daylight comes through. On the ship whole, and on both of the plainer copies a telephone has (see capstan/whole_test.cap). Uses the native compiler."""
import re, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; K = "research/keel-k7/"; sys.path.insert(0, str(ROOT / K)); from sources import WHOLE
B = K + "build/"; run = lambda *c: subprocess.run(c, cwd=ROOT, capture_output=True, text=True)
# The plainer copies are made here as the packs' program makes them: if that changes, so must this.
pack = (ROOT / K / "capstan/pack.cap").read_text(); test = (ROOT / K / "capstan/whole_test.cap").read_text()
for name, at in (("phone", r'name=="hullrig"[^{]*\{return new Coarse\{cell:(\d+),slender:(\d+)'), ("first", r'if\(name=="hullrig"\)\{return new Coarse\{cell:(\d+),slender:(\d+)')):
    assert re.search(at, pack).groups() == re.search(rf'a\[0\]=="{name}"\)\{{cell=(\d+);slender=(\d+);', test).groups(), name
r = run("build/capstanc-native", "native", "--strict", "--release", "--root", ".", "--rt", "lib/native/rt.cap", "-o", B + "whole-native", *(K + n for n in WHOLE)); assert r.returncode == 0, r.stdout + r.stderr
(ROOT / B / "whole-native").chmod(0o700); bad = 0
for kind in ("whole", "phone", "first"): p = run(B + "whole-native", kind); print(kind + "\n" + p.stdout, end=""); bad += p.returncode != 0
sys.exit(bad > 0)
