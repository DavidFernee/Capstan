#!/usr/bin/env python3
"""Makes the crossing's car light enough for the page.   pack_car.py PRINTED.txt OUT.txt
Reads what programs/bake_car.cap prints and writes the same kind of lines for web/pack_shapes.py. Each paint and stuff is simplified by itself (meshoptimizer), out of true by 4 mm at
most, so its edges stay together to within that; crumbs that nobody would see go."""
import ctypes, sys
import numpy as np
from meshoptimizer._loader import lib

STUFF = {80: 81, 82: 56, 83: 81, 84: 81, 90: 6, 86: 6}     # to what web/shaders.js knows: 81 car paint, 56 glass, 6 metal; the rest keep their own number and look plain
def simplified(p, f, off):
    V, Z = ctypes.c_void_p, ctypes.c_size_t; go = lib.meshopt_simplify; go.argtypes = [V, V, Z, V, Z, Z, Z, ctypes.c_float, ctypes.c_uint, V]; go.restype = Z
    src, q, out = f.astype(np.uint32).ravel().copy(), p.astype(np.float32).copy(), np.zeros(f.size, np.uint32); err = ctypes.c_float(); n = go(out.ctypes.data, src.ctypes.data, src.size, q.ctypes.data, len(q), 12, 0, off, 4, ctypes.byref(err)); return out[:n].reshape(-1, 3)      # 4: the error is in the units of the places
def main(printed, out):
    t = np.loadtxt(printed, dtype=np.int64, comments='/'); key = t[:, 0] << 24 | t[:, 5]; rows = []
    for k in np.unique(key):
        m = t[key == k]; c = m[:, 1:].reshape(-1, 5)[:, :4]; at, back = np.unique(c[:, :3], axis=0, return_inverse=True); f = back.reshape(-1, 3); f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
        if not len(f): continue
        stuff = k >> 24; f = simplified(at, f, 4. if stuff in (80, 82) else 9.); face = np.cross(at[f[:, 1]] - at[f[:, 0]], at[f[:, 2]] - at[f[:, 0]]) / 2.; f = f[np.linalg.norm(face, axis=1) > 14]
        # The way a corner faces is taken from the full skin: of those that met there, the one that agrees best with the flat it now belongs to.
        near = np.argsort(back, kind='stable'); start = np.searchsorted(back[near], np.arange(len(at))); u = (c[:, 3] & 65535).astype(np.uint16).astype(np.int16) / 32767.; v = (c[:, 3] >> 16 & 65535).astype(np.uint16).astype(np.int16) / 32767.; y = 1 - abs(u) - abs(v); x = np.where(y < 0, (1 - abs(v)) * np.sign(u + 1e-9), u); z = np.where(y < 0, (1 - abs(u)) * np.sign(v + 1e-9), v); way = np.column_stack([x, y, z]); way /= np.linalg.norm(way, axis=1)[:, None]
        face = np.cross(at[f[:, 1]] - at[f[:, 0]], at[f[:, 2]] - at[f[:, 0]]).astype(float); face /= np.linalg.norm(face, axis=1)[:, None] + 1e-9
        for g, n in zip(f, face):
            line = [STUFF.get(int(stuff), int(stuff))]
            for q in g: own = near[start[q]:start[q + 1] if q + 1 < len(at) else None]; line += [*at[q], c[own[np.argmax(abs(way[own] @ n))], 3], int(k & 0xFFFFFF)]
            rows.append(' '.join(map(str, line)))
    open(out, 'w').write(f'shape hatch {len(rows)}\n' + '\n'.join(rows) + '\n'); print(len(t), 'to', len(rows))
if __name__ == '__main__': main(*sys.argv[1:])
