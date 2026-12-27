#!/usr/bin/env python3
"""Makes the cars parked round the park light enough for a page.   pack_cars.py OUTPUT.bin PRINTED.txt...

PRINTED: what programs/bake_cars.cap prints. What nobody can see from outside goes, for the glass is dark; the rest is thinned part by part, so that each panel keeps its edge and the gaps between them stay.
OUTPUT, packed: a line of JSON (cars: for each size, the finest first, how many corners and triangles and where they start), then the corners (places in mm, three signed 2-byte numbers; which way it looks, three
signed bytes; what it is of, as town.js has it) and the triangles (2-byte numbers)."""
import gzip, json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'keel-people'))
from lay import casts, pieces, ways, welded
import pymeshlab
from scipy.spatial import cKDTree

SIZES = (8500, 1700); PAINT, GLASS, RUBBER, AHEAD, BEHIND, METAL, DARK = range(7)
def part(mat, rgb):
    r, b = rgb >> 16 & 255, rgb & 255
    return np.select([mat == 81, np.isin(mat, [82, 90]), np.isin(mat, [88, 17]), (mat == 87) & (r > 2 * b + 20), np.isin(mat, [83, 87]), np.isin(mat, [86, 6, 8, 10]) & (r > 80)], [PAINT, GLASS, RUBBER, BEHIND, AHEAD, METAL], DARK)
def looks(o):
    a, b = (o & 65535).astype(np.int64), (o >> 16 & 65535).astype(np.int64); a, b = [np.where(v > 32767, v - 65536, v) for v in (a, b)]; y = 32767 - abs(a) - abs(b); s = lambda v: np.where(v >= 0, 1, -1)
    x, z = np.where(y < 0, (32767 - abs(b)) * s(a), a), np.where(y < 0, (32767 - abs(a)) * s(b), b); n = np.stack([x, y, z], 1).astype(float); return n / np.linalg.norm(n, axis=1)[:, None]
def read(path):
    l = path.read_text().split('\n'); n = int(l[0].split()[2]); t = np.array(' '.join(l[1:1 + n]).split(), np.int64).reshape(n, 16); v = t[:, 1:].reshape(-1, 5); p = v[:, :3].astype(float); p[:, 0] -= (p[:, 0].min() + p[:, 0].max()) / 2
    return dict(p=p, n=looks(v[:, 3]), f=np.arange(n * 3).reshape(-1, 3)), part(t[:, 0], t[:, 5])
def seen(c, rays=100, least=4):
    """Which triangles can be seen from several sides, and so not only through a gap."""
    p, f = c['p'], c['f']; m = p[f].mean(1); g = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]]); g /= np.maximum(np.linalg.norm(g, axis=1), 1e-9)[:, None]; at, n = casts(c), np.zeros(len(f), int)
    for d in ways(rays):
        if d[1] < -.08: continue
        k = g @ d; q = np.flatnonzero((n < least) & (abs(k) > .1)); n[q] += ~at.intersects_any(m[q] + g[q] * (np.sign(k[q]) * .1)[:, None] + d * .05, np.tile(d, (len(q), 1)))
    return n >= least
def thinned(c, want):
    c = welded(c, 2); m = pymeshlab.MeshSet(verbose=False); m.add_mesh(pymeshlab.Mesh(c['p'], c['f'].astype(np.int32)))
    if len(c['f']) > want: m.meshing_decimation_quadric_edge_collapse(targetfacenum=int(want), qualitythr=.3, preserveboundary=False, boundaryweight=30., preservenormal=True, planarquadric=True, planarweight=.001)
    q = m.current_mesh(); return q.vertex_matrix(), q.face_matrix().astype(np.int64)
def main(out, *files):
    blobs, cars, at = [], [], 0
    def put(a):
        nonlocal at; b = a.tobytes(); b += b'\0' * (-len(b) % 4); blobs.append(b); at += len(b); return at - len(b)
    for f in files:
        c, of = read(Path(f)); see = seen(c); size = []
        A = np.linalg.norm(np.cross(c['p'][c['f'][:, 1]] - c['p'][c['f'][:, 0]], c['p'][c['f'][:, 2]] - c['p'][c['f'][:, 0]]), axis=1) / 2
        for want in SIZES:
            P, N, K, F, n = [], [], [], [], 0; share = {k: np.sqrt(A[see & (of == k)].sum() * (see & (of == k)).sum()) * {PAINT: 1.1, RUBBER: 1.5, METAL: 2.6}.get(k, 1) for k in range(7)}; whole = sum(share.values())
            for k in range(7):
                on = see & (of == k)
                if not on.any(): continue
                own = dict(p=c['p'][c['f'][on].ravel()], n=c['n'][c['f'][on].ravel()], f=np.arange(on.sum() * 3).reshape(-1, 3)); p, t = thinned(own, want * share[k] / whole); lab = pieces(dict(p=p, f=t)); a = np.bincount(lab, np.linalg.norm(np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]), axis=1) / 2); t = t[a[lab] > (60 if want > 3000 else 900)]
                # Each triangle's corners look where the skin did there; those that part company at an edge are parted.
                g = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]); g /= np.maximum(np.linalg.norm(g, axis=1), 1e-9)[:, None]; d, i = cKDTree(own['p']).query(p, 12); w = own['n'][i[t]]; dot = (w * g[:, None, None]).sum(3); best = (dot - d[t] / 60).argmax(2); q = np.take_along_axis(w, best[:, :, None, None], 2)[:, :, 0]; q = np.where((q * g[:, None]).sum(2)[:, :, None] > .3, q, g[:, None])
                v = np.column_stack([np.round(p[t].reshape(-1, 3)), np.round(q.reshape(-1, 3) * 24) * 5]).astype(np.int64); u, back = np.unique(v, axis=0, return_inverse=True); P.append(u[:, :3]); N.append(u[:, 3:]); K.append(np.full(len(u), k)); F.append(back.reshape(-1, 3) + n); n += len(u)
            # Behind the gaps it is dark: the same skin again, farther in, and what lies between the wheels.
            on = see & np.isin(of, [PAINT, GLASS]) & (abs(c['n'][c['f'][:, 0]][:, 1]) < .93); q = c['f'][on].ravel(); p, t = thinned(dict(p=c['p'][q] - c['n'][q] * 28, n=c['n'][q], f=np.arange(len(q)).reshape(-1, 3)), want * .11); g = np.zeros_like(p); g[:, 1] = 1
            half = c['p'].max(0); x, z = half[0] - 380, half[2] - 420; box = np.array([[a, b, d] for a in (-x, x) for b in (260., 760.) for d in (-z, z)]); sides = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])
            for a, b in ((p, t), (box, sides)): P.append(np.round(a).astype(np.int64)); N.append(np.tile([0, -120, 0], (len(a), 1))); K.append(np.full(len(a), DARK)); F.append(b + n); n += len(a)
            P, N, K, F = map(np.concatenate, (P, N, K, F)); size.append(dict(v=len(P), n=F.size, at=[put(P.astype('<i2')), put(np.column_stack([N, K]).astype('i1')), put(F.astype('<u2'))])); print(f, len(see), 'of which seen', int(see.sum()), 'now', len(F), len(P), {k: int((K == k).sum()) for k in range(7)}, flush=True)
        cars.append(size)
    head = json.dumps(dict(cars=cars), separators=(',', ':')).encode(); head += b' ' * (-(len(head) + 1) % 4) + b'\n'; z = gzip.compress(head + b''.join(blobs), 9, mtime=0); Path(out).write_bytes(z); print(at, 'bytes in', len(z))
if __name__ == '__main__': main(*sys.argv[1:])
