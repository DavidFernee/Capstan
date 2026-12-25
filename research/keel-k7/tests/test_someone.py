#!/usr/bin/env python3
"""Somebody made from words and measurements: the body asked for is the body made, what is rare is said to be, what cannot be is not made; and names suit ages."""
import subprocess
from pathlib import Path
K = Path(__file__).resolve().parents[1]; run = lambda m: subprocess.run([str(K / "build/party-native"), m], capture_output=True, text=True, check=True).stdout.splitlines()
kinds = {"fits": 0, "unusual": 0, "impossible": 0}
for l in run("sized"):
    kind, _, h, w, hips, bust, *rest = l.replace("|", " | ").split(); kinds[kind] += 1
    if kind == "impossible": assert "got" not in rest, l; continue
    g = [int(x) for x in rest[1:5]]; want = [int(x) for x in (h, w, hips, bust)]
    assert g[0] == want[0] and abs(g[1] - want[1]) <= 15 and abs(g[2] - want[2]) <= 20 and abs(g[3] - want[3]) <= 20, l
assert min(kinds.values()) > 0, kinds; print("PASS: bodies are within 2 cm and 1.5 kg of what was asked for, or are refused:", kinds)
names = run("names"); assert names[-1].startswith("Grace, "); young, old = (set(l.split(": ")[1].replace("/", " ").split()) for l in (names[-6], names[-2])); assert len(young & old) < 6, (young, old); print("PASS: a name can be given, and those that are made up suit the age")
print("ALL PASS")
