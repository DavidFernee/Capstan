#!/usr/bin/env python3
"""The numbers that Capstan, the host and the shaders must agree on: materials and flags. Two branches that each add one are likely to choose the same."""
import re
from collections import defaultdict
from pathlib import Path
H = Path(__file__).resolve().parents[1]; read = lambda p: (H / p).read_text()
def ok(cond, what): assert cond, "FAIL: " + what; print("PASS: " + what)
def once(pairs, what):
    d = defaultdict(set)
    for name, n in pairs: d[int(n)].add(name)
    twice = {n: sorted(v) for n, v in d.items() if len(v) > 1}; ok(not twice, f"no two {what} share a number{': ' + str(twice) if twice else ''}"); return d
src = read("lib/materials/materials.cap"); m = once(re.findall(r"^export const int ([A-Z_]+)=(\d+);", src, re.M), "materials"); n = int(re.search(r"material_count\(\)\{return (\d+);", src)[1])
ok(sorted(m) == list(range(n)), f"the {n} materials are numbered from nought with none left out")
ok(int(re.search(r"v\[23\]>(\d+)\)return K7_E_FORMAT", read("host/k7_admit.c"))[1]) == n - 1, "the host admits those and no others")
ok(set(re.findall(r"vec4 (?:FINISH|DETAIL)\[(\d+)\]", read("shaders/materials.glsl"))) == {str(n)}, "and the shaders have a finish for each")
# What a flag is painted with is chosen by number in flagArt. Two rules that begin at the same number, or one that begins inside another, mean two flags with one number.
art = read("shaders/mesh.frag"); art = art[art.index("vec3 flagArt("):]; art = art[:art.index("\n}\n")]
bands = [(float(a), float(b or 0)) for a, b in re.findall(r"^  if\(id>([\d.]+)(?:&&id<([\d.]+))?\)\{", art, re.M)]; starts = [a for a, _ in bands]
ok(len(set(starts)) == len(starts) and not any(a < c < b for a, b in bands for c in starts), f"no two flags are painted for one number: rules begin at {sorted(starts)}"); print("ALL PASS")
