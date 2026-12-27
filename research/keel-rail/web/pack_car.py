#!/usr/bin/env python3
"""Makes the crossing's car, and the bus that replaces the trains, light enough for the page.   pack_car.py PRINTED.txt OUT.txt
Reads what programs/bake_car.cap or bake_bus.cap prints and writes the same kind of lines for web/pack_shapes.py. Each paint and stuff is simplified by itself (meshoptimizer), out of true by 4 mm at
most, so its edges stay together to within that; crumbs that nobody would see go."""
import ctypes, re, sys
import numpy as np
from meshoptimizer._loader import lib

STUFF = {80: 81, 82: 56, 83: 81, 84: 81, 90: 6, 86: 6}     # to what web/shaders.js knows: 81 car paint, 56 glass, 6 metal; the rest keep their own number and look plain
def simplified(p, f, off):
    V, Z = ctypes.c_void_p, ctypes.c_size_t; go = lib.meshopt_simplify; go.argtypes = [V, V, Z, V, Z, Z, Z, ctypes.c_float, ctypes.c_uint, V]; go.restype = Z
    src, q, out = f.astype(np.uint32).ravel().copy(), p.astype(np.float32).copy(), np.zeros(f.size, np.uint32); err = ctypes.c_float(); n = go(out.ctypes.data, src.ctypes.data, src.size, q.ctypes.data, len(q), 12, 0, off, 4, ctypes.byref(err)); return out[:n].reshape(-1, 3)      # 4: the error is in the units of the places
def packed(w):
    w = w / abs(w).sum(); u, v = (w[0], w[2]) if w[1] >= 0 else ((1 - abs(w[2])) * (1 if w[0] >= 0 else -1), (1 - abs(w[0])) * (1 if w[2] >= 0 else -1)); return (round(u * 32767) & 65535) | (round(v * 32767) & 65535) << 16
def light(t, name, near_=4., far_=9.):
    key = t[:, 0] << 24 | t[:, 5]; rows = []
    for k in np.unique(key):
        m = t[key == k]; c = m[:, 1:].reshape(-1, 5)[:, :4]; at, back = np.unique(c[:, :3], axis=0, return_inverse=True); f = back.reshape(-1, 3); f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
        if not len(f): continue
        stuff = k >> 24; f = simplified(at, f, near_ if stuff in (80, 82) else far_); face = np.cross(at[f[:, 1]] - at[f[:, 0]], at[f[:, 2]] - at[f[:, 0]]) / 2.; f = f[np.linalg.norm(face, axis=1) > 14]
        # The way a corner faces is taken from the full skin: of those that met there, the one that agrees best with the flat it now belongs to.
        near = np.argsort(back, kind='stable'); start = np.searchsorted(back[near], np.arange(len(at))); u = (c[:, 3] & 65535).astype(np.uint16).astype(np.int16) / 32767.; v = (c[:, 3] >> 16 & 65535).astype(np.uint16).astype(np.int16) / 32767.; y = 1 - abs(u) - abs(v); x = np.where(y < 0, (1 - abs(v)) * np.sign(u + 1e-9), u); z = np.where(y < 0, (1 - abs(u)) * np.sign(v + 1e-9), v); way = np.column_stack([x, y, z]); way /= np.linalg.norm(way, axis=1)[:, None]
        face = np.cross(at[f[:, 1]] - at[f[:, 0]], at[f[:, 2]] - at[f[:, 0]]).astype(float); face /= np.linalg.norm(face, axis=1)[:, None] + 1e-9
        for g, n in zip(f, face):
            line = [STUFF.get(int(stuff), int(stuff)) if stuff < 1000 else leaf(int(stuff))]
            # Mirrored halves are wound opposite ways, so the three are turned to one side: a flat whose corners face opposite ways would shade black where they meet. A corner that nothing
            # there agrees with takes the flat's own way.
            for q in g: own = near[start[q]:start[q + 1] if q + 1 < len(at) else None]; w = way[own[np.argmax(abs(way[own] @ n))]]; line += [*at[q], packed(n if abs(w @ n) < .6 else w if w @ n >= 0 else -w), int(k & 0xFFFFFF)]
            rows.append(' '.join(map(str, line)))
    print(name, len(t), 'to', len(rows)); return f'shape {name} {len(rows)}\n' + '\n'.join(rows) + '\n'
# A leaf of the bus's doors: 200 on for the front one of a pair and 210 on for the back one, and then which of these it is made of, as web/shaders.js slides them.
def leaf(stuff): k = [80, 56, 73, 10, 6]; q = STUFF.get(stuff % 1000, stuff % 1000); q = 80 if q == 81 else q; return 190 + stuff // 1000 * 10 + (k.index(q) if q in k else 3)
# The bus's board, in amber dots five by seven to a letter.
FONT = dict(A='01110 10001 10001 11111 10001 10001 10001', C='01111 10000 10000 10000 10000 10000 01111', E='11111 10000 10000 11110 10000 10000 11111', I='111 010 010 010 010 010 111', L='10000 10000 10000 10000 10000 10000 11111', M='10001 11011 10101 10101 10001 10001 10001', N='10001 11001 10101 10101 10011 10001 10001', P='11110 10001 10001 11110 10000 10000 10000', R='11110 10001 10001 11110 10100 10010 10001', S='01111 10000 10000 01110 00001 00001 11110', T='11111 00100 00100 00100 00100 00100 00100')
def board(words, x, y, wide):
    cols = []; [cols.extend([*zip(*FONT[c].split()), '0' * 7] if c != ' ' else ['0' * 7] * 3) for c in words]; k = wide / len(cols); rows = []
    for i, col in enumerate(cols):
        for j, on in enumerate(col):
            if on != '1': continue
            z, h = wide / 2 - (i + .5) * k, y + (3 - j) * k * 1.25; r = k * .42; q = [(x, h - r, z + r), (x, h - r, z - r), (x, h + r, z - r), (x, h + r, z + r)]; n = 32769 & 65535      # its face is to the front, -x
            for f in ((0, 1, 2), (0, 2, 3)): rows.append([10] + [v for m in f for v in (*map(round, q[m]), n, 0xFF9A1E)])
    return rows
def main(printed, out):
    text = open(printed).read()
    if 'part ' not in text: return open(out, 'w').write(light(np.loadtxt(printed, dtype=np.int64, comments='/'), 'hatch')) and None
    parts = []; middle = np.array(re.search(r'/ wheel (\S+) (\S+) (\S+)', text).groups(), dtype=np.int64)
    pieces = {p.split('\n', 1)[0]: p.split('\n', 1)[1] for p in text.split('part ')[1:]}; body = [l for l in pieces['bus'].split('\n') if l and l[0] != '/']; t = np.array([l.split() for l in body], dtype=np.int64)
    # The steering wheel, which turns: whatever lies wholly in its disc, 720 parts of 16384 of a turn from upright, about its own middle.
    o = np.stack([t[:, 1 + 5 * k:4 + 5 * k] for k in range(3)], 1) - middle; a = 720 / 4096 * 2 * np.pi; flat = o[..., 0] * np.cos(a) + o[..., 1] * np.sin(a); mine = ((np.linalg.norm(o, axis=2) < 262) & (np.abs(flat) < 66)).all(1)
    pieces['bus'] = '\n'.join(l for l, m in zip(body, mine) if not m); q = t[mine]
    for k in range(3): q[:, 1 + 5 * k:4 + 5 * k] -= middle
    pieces['bus_steer'] = '\n'.join(' '.join(map(str, r)) for r in q)
    for name, rest in pieces.items():
        t = np.array([l.split() for l in rest.split('\n') if l and l[0] != '/'], dtype=np.int64); t = t[~((t[:, 5] == 0xE08A1A) & (t[:, 2] > 2600))];
        s = light(t, name, *((1., 1.5) if name == 'bus_steer' else (4., 10.)))
        if name == 'bus': more = board('TRAIN REPLACEMENT', int(sys.argv[3]) if len(sys.argv) > 3 else -6, 2795, 1500); n = int(s.split()[2]); s = f'shape bus {n + len(more)}\n' + s.split('\n', 1)[1] + '\n'.join(' '.join(map(str, r)) for r in more) + '\n'
        parts.append(s)
    open(out, 'w').write(''.join(parts))
if __name__ == '__main__': main(*sys.argv[1:3])
