#!/usr/bin/env python3
"""Writes the seat tables of ../trooper.cap from what bake_horses.cap printed. Usage: seats.py own.txt trooper.cap"""
import re, sys
t = {}
for l in open(sys.argv[1]):
    m = re.match(r'// seat (\w+) (\d+): (-?\d+) (\d+) -?\d+ up (-?\d+)', l)
    if m: t.setdefault(m[1], []).append((int(m[3]), int(m[4]), int(m[5])))
s = open(sys.argv[2]).read(); n = {'walk': 1, 'canter': 2, 'gallop': 3}
for fn, k in (('seat_x', 0), ('seat_y', 1), ('seat_tip', 2)):
    i = s.index(f'int {fn}(int pace, int f) {{'); j = s.index('\n}\n', i)
    body = f'int {fn}(int pace, int f) {{\n' + ''.join(f'    if (pace == {n[g]}) {{ return numbers("{" ".join(str(r[k]) for r in t[g])}")[f]; }}\n' for g in n) + f'    return {t["halt"][0][k]};'
    s = s[:i] + body + s[j:]
open(sys.argv[2], 'w').write(s)
