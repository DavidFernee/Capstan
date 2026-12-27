#!/usr/bin/env python3
"""Lays the page's files out so that they squeeze to about half: nothing in them is lost.   plait.py FILE.bin...        each is rewritten in place; run once, before gzip
Numbers of one sort are put together, each as how much it differs from the one before it, or, for somebody who moves, from the same corner a moment earlier; then all their low bytes, and all
their high ones. The first line of the file, JSON, gets `plait`: [where, rows, bytes in a row, how wide each number is, moments]; gl.js undoes it. Needs numpy."""
import json
import sys

import numpy as np

KIND = {1: np.uint8, 2: np.uint16, 4: np.uint32}


def plaited(d, rows, wide, widths, moments):
    a = np.frombuffer(d, np.uint8).reshape(moments, rows, wide)
    out, at = [], 0
    for w in widths:
        v = a[:, :, at:at + w].copy().view(KIND[w])[..., 0]
        at += w
        x = v.copy()
        x[1:] -= v[:-1]
        x = x.reshape(-1)
        y = x.copy()
        y[1:] -= x[:-1]
        half = y >> (8 * w - 1)
        z = (y << 1).astype(KIND[w]) ^ (0 - half).astype(KIND[w])
        out += [((z >> (8 * i)) & 255).astype(np.uint8).tobytes() for i in range(w)]
    return b''.join(out)


def regions(name, h):
    lists = lambda f, w=2: [[at, n, w, [w], 1] for at, n in f if n]
    moves = lambda first, v, n: [[first, v, 8, [2, 2, 2, 1, 1], n]]
    if name.startswith('rider'):
        return [[h['c'], h['v'], 4, [1] * 4, 1]] + lists(h['f']) + moves(h['poses'][0][2], h['v'], len(h['poses']))
    if name.startswith('fans'):
        return [r for e in h for r in [[e['c'], e['v'], 4, [1] * 4, 1], [e['t'], e['f'], 2, [2], 1]] + moves(e['poses'][0], e['v'], len(e['poses']))]
    if name.startswith('horse'):
        return [r for g in h.values() for e in g['m'] for r in [[e['at'], e['v'], 20, [2] * 6 + [1] * 8, 1]] + lists(e['f'])]
    if name.startswith('cars'):
        return [r for e in h.values() for r in [[e['at'], e['v'] // 24, 24, [4] * 3 + [1] * 8 + [2] * 2, 1]] + lists(e['f'])]
    if name.startswith('course'):
        got = []
        for k, v in h.items():
            if not (isinstance(v, list) and len(v) == 2 and k not in ('post', 'run', 'out')) or not v[1]:
                continue
            wide = 4 if k.endswith('_i') or k + '_i' not in h and not k.startswith('at_') and k not in ('ground', 'trees', 'crowd', 'path') else 24 if k + '_i' in h else {'ground': 20, 'trees': 16, 'crowd': 16, 'path': 8}.get(k, 32)
            got.append([v[0], v[1] // wide, wide, [4] * 3 + [1] * 8 + [2] * 2 if wide == 24 else [4] * (wide // 4), 1])
        return got
    return []


for path in sys.argv[1:]:
    b = open(path, 'rb').read()
    i = b.index(b'\n')
    h, d = json.loads(b[:i]), bytearray(b[i + 1:])
    many = isinstance(h, list)
    r = regions(path.split('/')[-1], h)
    if not r or not many and 'plait' in h:
        continue
    for at, rows, wide, widths, moments in r:
        n = rows * wide * moments
        d[at:at + n] = plaited(bytes(d[at:at + n]), rows, wide, widths, moments)
    top = json.dumps(dict(plait=r, all=h), separators=(',', ':')).encode()
    top += b' ' * (-(len(top) + 1) % 4) + b'\n'
    open(path, 'wb').write(top + d)
