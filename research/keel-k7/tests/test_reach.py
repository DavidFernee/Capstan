#!/usr/bin/env python3
"""No arm does what an arm cannot: everybody dancing, everybody at work, and twenty thousand hands sent to places no hand can go.
For each, the furthest past its limit that a shoulder went behind the back and across the chest, and an elbow the wrong way
(16384ths of the whole, so 160 is about half a degree); and how much too tightly an elbow shut, and how deep a hand went into its own body (mm)."""
import subprocess
from pathlib import Path
K = Path(__file__).resolve().parents[1]; rows = [l.split() for l in subprocess.run([str(K / "build/party-native"), "reach"], capture_output=True, text=True, check=True).stdout.split("\n") if l]
assert [r[0] for r in rows] == ["dancing", "working", "anywhere"], rows
for name, *n in rows:
    behind, across, shut, wrong, inside = map(int, n); assert max(behind, across, wrong) <= 160 and shut <= 4 and inside <= 5, (name, n); print("PASS:", name, *n)
print("ALL PASS")
