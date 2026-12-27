"""Makes world.bin or crews.bin about a third of the size to send: nothing is lost, and web/unsqueeze.js puts back every byte.

    squeeze.py IN.bin OUT.bin

Both are a line of JSON and then numbers. Neighbouring corners, and one pose and the next, are much alike, so what is kept is the
difference between them, with first all the low bytes and then all the high ones; and that squeezes well.
"""
import json
import sys
import zlib

import numpy as np

CORNERS, TRIANGLES, SHORT_TRIANGLES, COLOURS, POSE = range(5)
POSED = np.dtype([('p', '<i2', 3), ('n', 'i1', 2)])


def columns(a, wide):
    return a.view(np.uint8).reshape(-1, wide).T.tobytes()


def steps_of(head):
    if isinstance(head, dict):
        for v, nv, f, nf in head['meshes'].values():
            yield [CORNERS, v, nv, 0]
            yield [TRIANGLES, f, nf, 0]
        return
    for e in head:
        yield [COLOURS, e['c'], e['v'], 0]
        yield [SHORT_TRIANGLES, e['t'], e['f'], 0]
        before = -1
        for q in e['poses']:
            yield [POSE, q[-1], e['v'], before]
            before = q[-1]


def squeezed(blob, kind, at, n, before):
    if kind == CORNERS or kind == COLOURS:
        wide = 20 if kind == CORNERS else 4
        return columns(np.frombuffer(blob, np.uint8, n * wide, at).copy(), wide)
    if kind == TRIANGLES or kind == SHORT_TRIANGLES:
        t = '<u4' if kind == TRIANGLES else '<u2'
        return columns(np.diff(np.frombuffer(blob, t, n, at).astype(np.int64), prepend=0).astype(t), int(t[2]))
    now = np.frombuffer(blob, POSED, n, at)
    p, s = now['p'].astype(np.int64), now['n'].astype(np.int64)
    if before >= 0:
        was = np.frombuffer(blob, POSED, n, before)
        p, s = p - was['p'], s - was['n']
    p = np.diff(p, axis=0, prepend=0).astype('<i2')
    return b''.join(columns(p[:, k].copy(), 2) for k in range(3)) + s.astype('i1').T.tobytes()


b = open(sys.argv[1], 'rb').read()
cut = b.index(b'\n') + 1
blob = b[cut:]
steps = list(steps_of(json.loads(b[:cut])))
body = zlib.compress(b''.join(squeezed(blob, *s) for s in steps), 9)
first = json.dumps(dict(size=len(blob), steps=steps), separators=(',', ':')).encode() + b'\n'
open(sys.argv[2], 'wb').write(first + b[:cut] + body)
print(len(b), 'bytes to', len(first) + cut + len(body))
