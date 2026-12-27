#!/usr/bin/env python3
"""Puts a tape round what programs/girths prints: breadth, depth and girth over the cloth, mm, at each height.   girths.py FILE"""
import sys
import numpy as np


def turn(a, b):
    return a[0] * b[1] - a[1] * b[0]


def tape(p):
    p = p[np.lexsort((p[:, 1], p[:, 0]))]

    def half(q):
        h = []
        for a in q:
            while len(h) > 1 and turn(h[-1] - h[-2], a - h[-2]) <= 0:
                h.pop()
            h.append(a)
        return h[:-1]
    h = np.array(half(p) + half(p[::-1]))
    return np.linalg.norm(h - np.roll(h, 1, 0), axis=1).sum()


at = {}
for line in open(sys.argv[1]):
    if line.startswith("tall"):
        print(line.strip())
    elif line[:2] == "1 ":
        _, h, x, z = line.split()
        at.setdefault(int(h), []).append((int(x) / 32, int(z) / 32))
for h in sorted(at, reverse=True):
    p = np.array(at[h])
    print(f"{h:5d}  breadth {np.ptp(p[:, 0]):4.0f}  depth {np.ptp(p[:, 1]):4.0f}  girth {tape(p):5.0f}")
