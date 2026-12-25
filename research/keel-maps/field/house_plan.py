#!/usr/bin/env python3
"""Joins the walls of the governor's house to its furniture and writes both storeys into school_plan.cap.
Usage: house_plan.py WALLS.txt (bake_school hplan) FURNITURE.txt (bake_wells) SCHOOL_PLAN.cap"""
import sys
W = 148
def trim(h):
    """Takes off single cells that stick out of a wall: hinges and frames, which a sleeve would catch on."""
    g = [int(b) for c in h for b in format(int(c, 16), '04b')]
    for _ in range(2):
        o = g[:]
        for i in range(W, len(g) - W):
            if o[i] and o[i - 1] + o[i + 1] + o[i - W] + o[i + W] < 2: g[i] = 0
    return ''.join('%x' % int(''.join(map(str, g[i:i + 4])), 2) for i in range(0, len(g), 4))
walls = [trim(x) for x in open(sys.argv[1]).read().split()]
things = [l.split()[1] for l in open(sys.argv[2]) if l.startswith('//PLAN')]
both = tuple(''.join('%x' % (int(a, 16) | int(b, 16)) for a, b in zip(x, y)) for x, y in zip(walls, things))
f = open(sys.argv[3]).read(); f = f[:f.index('// HOUSE')] if '// HOUSE' in f else f
open(sys.argv[3], 'w').write(f + '// HOUSE. The governor\'s, the same way, with its furniture marked as well: 148 across from -7400, 184 deep from -9200.\nexport string house_low() { return "%s"; }\nexport string house_high() { return "%s"; }\n' % both)
