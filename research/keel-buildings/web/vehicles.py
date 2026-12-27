# The project's own car and tipper (research/keel-twin/road), made light enough for a page: build/web/vehicles.js.   pip install numpy fast-simplification
#   vehicles.py OUT.js HALF_LENGTH:MIDDLE_HEIGHT:FILE ...       FILE: what programs/vehicle_shapes.cap printed; lengths in mm
import sys, base64, struct
import numpy as np
import fast_simplification as fs
# What is kept of each stuff: seats and lining are only seen through glass.
KEEP = {89: .03, 85: .05, 88: .07, 86: .14, 81: .5, 80: .5, 82: .5, 84: .5, 6: .12, 17: .04}
def weld(p):
    q, back = np.unique(np.round(p.reshape(-1, 3)).astype(np.int64), axis=0, return_inverse=True); f = back.reshape(-1, 3)
    return q.astype(float), f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
# Small things (ribs, stitching, tread) become as coarse as the step, mm; what is flattened by it goes.
STEP = {89: 45, 85: 26, 88: 22, 86: 14, 17: 45, 6: 20, 87: 10, 83: 10}
def coarser(v, f, step):
    q, back = np.unique(np.round(v / step).astype(int), axis=0, return_inverse=True); back = back.reshape(-1); m = np.zeros((len(q), 3)); np.add.at(m, back, v); m /= np.bincount(back)[:, None]; f = back[f]; f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    return m, f[np.unique(np.sort(f, 1), axis=0, return_index=True)[1]]
def normals(v, f, crease=.72):
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); size = np.linalg.norm(n, axis=1); f = f[size > 1e-6]; n = n[size > 1e-6]; one = n / np.linalg.norm(n, axis=1)[:, None]
    round_ = [[] for _ in range(len(v))]
    for i, t in enumerate(f):
        for k in t: round_[k].append(i)
    out = np.zeros((len(f), 3, 3))
    for i, t in enumerate(f):
        for j, k in enumerate(t):
            near = np.array(round_[k]); s = n[near[one[near] @ one[i] > crease]].sum(0); out[i, j] = s / max(np.linalg.norm(s), 1e-9)
    return f, out
def lighter(path, half, mid):
    a = np.array([list(map(int, l.split())) for l in open(path)]); V, F, seen = [], [], 0
    for part in range(3):
        for stuff in np.unique(a[a[:, 0] == part][:, 1]):
            for rgb in np.unique(a[(a[:, 0] == part) & (a[:, 1] == stuff)][:, 2]):
                v, f = weld(a[(a[:, 0] == part) & (a[:, 1] == stuff) & (a[:, 2] == rgb)][:, 3:].astype(float)); keep = KEEP.get(int(stuff), .3)
                if len(f) == 0: continue
                if stuff in STEP: v, f = coarser(v, f, STEP[stuff] * (1.7 if half > 3000 else 1))
                if len(f) == 0: continue
                if len(f) > 60: v, f = fs.simplify(v.astype(np.float32), f.astype(np.int32), 1 - keep, agg=5); v = v.astype(float)
                f, n = normals(v, f)
                # Its front goes towards +x, and its place is told from the middle of the box that stands for it.
                p = np.stack([-v[:, 0], v[:, 1] - mid, -v[:, 2]], 1); p = p[f].reshape(-1, 3); n = (n * [-1, 1, -1]).reshape(-1, 3)
                r = np.zeros((len(p), 12), np.int64); r[:, :3] = np.round(p); r[:, 3] = part; r[:, 4:7] = np.round(n * 127); r[:, 8:11] = [rgb >> 16 & 255, rgb >> 8 & 255, rgb & 255]; r[:, 11] = stuff; V.append(r)
    print({int(k): sum(len(r) // 3 for r in V if r[0, 11] == k) for k in {r[0, 11] for r in V}})
    v, back = np.unique(np.concatenate(V), axis=0, return_inverse=True); v[:, 0] += half - v[:, 0].max()
    print(path, len(a), 'to', len(back) // 3, 'triangles,', len(v), 'corners; high', v[:, 1].max(), 'low', v[:, 1].min(), 'back', v[:, 0].min(), 'wide', v[:, 2].max())
    out = np.zeros(len(v), np.dtype([('p', '<i2', 4), ('n', 'i1', 4), ('c', 'u1', 4)])); out['p'] = v[:, :4]; out['n'] = v[:, 4:8]; out['c'] = v[:, 8:]; assert len(v) < 65536
    return struct.pack('<II', len(v), len(back)) + out.tobytes() + back.astype('<u2').tobytes()
all_ = [lighter(p, int(h), int(m)) for h, m, p in (x.split(':', 2) for x in sys.argv[2:])]
open(sys.argv[1], 'w').write("'use strict';\n// Made by web/vehicles.py from research/keel-twin/road; not written by hand.\nconst VEHICLES = [" + ', '.join("'" + base64.b64encode(x).decode() + "'" for x in all_) + '];\n')
