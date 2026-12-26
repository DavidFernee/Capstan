#!/usr/bin/env python3
"""The page's crews, from what programs/crew_down prints.   people.py OUT.bin PERSON.txt...
Everybody is one set of corners and triangles, and those corners again in every pose, so nothing is bent on the page that Keel's bodies did not bend. Simplified by keeping some of the corners, so the
same ones do for every pose. Needs numpy, scipy, meshoptimizer.   OUT: a line of JSON, then for each person colours (four bytes), triangles, and poses: three 16-bit places in 1/4 mm, and a slope folded into two bytes."""
import ctypes, json, mmap, sys
import numpy as np
from scipy.spatial import cKDTree
from meshoptimizer._loader import lib
SKIN, NAIL, EYE, HAIR, CLOTH, OTHER = 30, 31, 32, 33, 34, 35; WANT = {1: 13000, 4: 5000, 3: 5000, 2: 500, 11: 1600}          # triangles kept, by Keel's name for the stuff
def joined(f, places, size):                                                                # corners closer than `size` in all the places given are made one
    u, q = np.unique(f, return_inverse=True); _, first, back = np.unique(np.round(places[u] / size).astype(np.int64), axis=0, return_index=True, return_inverse=True); f = u[first[back.ravel()][q.reshape(-1, 3)]]
    return np.unique(f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])], axis=0)
def fewer(p, n, f, want, care, places):
    f = fewest(p, n, f, want, care); size = 6.
    while len(f) > want * 1.25: size *= 1.25; f = fewest(p, n, joined(f, places, size), want, care)        # cloth and hair are many small sheets, which only come down once they touch
    return f
def fewest(p, n, f, want, care):
    if len(f) <= want: return f
    a = np.ascontiguousarray(np.column_stack([n, care[:, None]]), np.float32); pts = np.ascontiguousarray(p, np.float32); w = np.array([.5, .5, .5, 1.], np.float32); src = f.astype(np.uint32).ravel(); o = np.zeros(src.size, np.uint32); V, Z = ctypes.c_void_p, ctypes.c_size_t
    go = lib.meshopt_simplifyWithAttributes; go.argtypes = [V, V, Z, V, Z, Z, V, Z, V, Z, V, Z, ctypes.c_float, ctypes.c_uint, V]; go.restype = Z; k = go(o.ctypes.data, src.ctypes.data, src.size, pts.ctypes.data, len(pts), 12, a.ctypes.data, 16, w.ctypes.data, 4, None, int(want) * 3, 1., 0, None)
    return o[:k].reshape(-1, 3).astype(int)
def slopes(p, f, same):
    n = np.zeros((same.max() + 1, 3)); a = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
    for k in range(3): np.add.at(n, same[f[:, k]], a)
    n = n[same]; return n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
def numbers(text, wide): return np.fromstring(text.translate(None, b'vt'), dtype=np.int64, sep=' ').astype(np.int32).reshape(-1, wide)
def written(path):
    with open(path, 'rb') as o, mmap.mmap(o.fileno(), 0, access=mmap.ACCESS_READ) as all_:                 # millions of lines, so read as blocks and never line by line
        starts, i = [], all_.find(b'\npose')
        while i >= 0: starts.append(i + 1); i = all_.find(b'\npose', i + 1)
        first = all_[:starts[0]].splitlines(keepends=True); seats = {int(l.split()[1]): [int(x) for x in l.split()[2:]] for l in first if l[:1] == b's'}; v = numbers(b''.join(l for l in first if l[:1] == b'v'), 10); f = numbers(b''.join(l for l in first if l[:1] == b't'), 3).astype(np.int64); del first; P = []
        for a, b in zip(starts, starts[1:] + [len(all_)]):
            e = all_.find(b'\n', a); l = all_[e:b]; s = l.find(b'seat')
            if s >= 0: w = l[s:].split(); seats[int(w[1])] = [int(x) for x in w[2:5]]; l = l[:s]
            P.append(([int(x) for x in all_[a:e].split()[1:]], numbers(l, 3)))
    return v, f, seats, P
def beneath(v, f, P, low, high):                                                            # which of the corners `low` have `high` just outside them in both of two poses: what clothes hide is left out, so that it can never show through
    if not len(low) or not len(high): return low[:0]
    both = np.ones(len(low), bool)
    for q in (P[0][1], P[len(P) // 2][1]):
        q = q / 32.; g = f[np.isin(f[:, 0], low) | np.isin(f[:, 0], high)]; n = np.zeros_like(q); a = np.cross(q[g[:, 1]] - q[g[:, 0]], q[g[:, 2]] - q[g[:, 0]])
        for k in range(3): np.add.at(n, g[:, k], a)
        n = n[low]; n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]; t = cKDTree(q[high]); hit = np.zeros(len(low), bool)
        for out in (-3., 2., 7., 13., 20., 28., 36.): hit |= t.query(q[low] + n * out, distance_upper_bound=9.)[0] < 9.
        hit = hit[cKDTree(q[low]).query(q[low], 24)[1]].mean(1) > .5; w = cKDTree(q[low][~hit]); hit &= ~(w.query(q[low], distance_upper_bound=14.)[0] < 14.) if (~hit).any() else True; both &= hit             # and a margin is kept beneath every hem
    return low[both]
def person(path):
    v, f, seats, P = written(path)
    mat = v[:, 9]; p0 = v[:, :3] / 32.; n0 = v[:, 3:6] / 16384.; print(path, len(v), len(f), {int(m): int((mat[f[:, 0]] == m).sum()) for m in np.unique(mat)}, len(P), 'poses', flush=True)
    eyes = p0[mat == 2]; mid = eyes.mean(0) if len(eyes) else p0.mean(0); keep = []
    # corners within about a millimetre of each other, in two very different poses, are one; hair, which is locks laid side by side, is joined more loosely so that it becomes a head of hair
    brow = (mat == 3) & (np.linalg.norm(p0 - mid, axis=1) < 62)                              # eyebrows and lashes are hair too, and are kept finer
    for loose, those in ((1., (mat != 3) & (mat != 4)), (5., mat == 4), (6., (mat == 3) & ~brow), (1.5, brow)):
        key = np.round(np.column_stack([p0 / loose, P[len(P) // 2][1] / 32. / loose, mat * 100.])).astype(np.int64); key[~those] = -1; _, first, back = np.unique(key, axis=0, return_index=True, return_inverse=True); to = np.where(those, first[back.ravel()], np.arange(len(v))); f = to[f]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]; f = np.unique(f, axis=0); used = np.unique(f); cloth = used[(mat[used] == 4) | (mat[used] == 11)]; skin = used[mat[used] == 1]
    gone = np.zeros(len(v), bool); gone[beneath(v, f, P, skin, cloth)] = True; print('  hidden', gone.sum(), 'of', len(used)); f = f[~gone[f].all(1)]; places = np.column_stack([p0, P[len(P) // 2][1] / 32., v[:, 6] / 40.]); near = np.linalg.norm(p0[f].mean(1) - mid, axis=1); care = v[:, 6] / 4096.
    for m in np.unique(mat[f[:, 0]]):
        here = mat[f[:, 0]] == m; want = WANT.get(int(m), 500)
        of = brow[f[:, 0]]
        for part, share in ((here & (near < 135), .45), (here & (near >= 135), .55)) if m == 1 else ((here & ~of, 1.), (here & of, .2)) if m == 3 else ((here, 1.),): g = fewer(p0, n0, f[part], want * share, care, places); keep.append(g); print('  matter', m, part.sum(), 'to', len(g))
    # the scalp beneath the hair is given its colour, so that no skin shows between the locks
    hair = np.flatnonzero((mat == 3) & ~brow)
    if len(hair): head = np.flatnonzero((mat == 1) & (np.linalg.norm(p0 - mid, axis=1) < 220)); d = cKDTree(p0[hair]).query(p0[head], 6)[0].max(1); head = head[d < 9.]; v[head, 6:9] = np.median(v[hair, 6:9], 0); v[head, 9] = 3
    return dict(v=v, p0=p0, P=P, body=np.concatenate(keep), seats=seats)
if __name__ == '__main__':
    out, blob = [], b''
    for path in sys.argv[2:]:
        d = person(path); f = d['body']; used, i = np.unique(f, return_inverse=True); f = i.reshape(-1, 3); v = d['v'][used]; same = np.unique(np.round(d['p0'][used] * 8).astype(int), axis=0, return_inverse=True)[1].ravel(); kind = np.select([v[:, 9] == 1, v[:, 9] == 2, v[:, 9] == 3, (v[:, 9] == 4) | (v[:, 9] == 11)], [SKIN, EYE, HAIR, CLOTH], OTHER)
        c = np.column_stack([np.clip(np.sqrt(np.clip(v[:, 6:9], 0, 4096) / 4096.) * 255, 0, 255), kind]).astype(np.uint8); e = dict(v=len(used), f=f.size, c=len(blob), seats=d['seats'], poses=[], t=0); blob += c.tobytes(); e['t'] = len(blob); blob += f.astype("<u2").tobytes() + b"\0" * (f.size % 2 * 2)
        for h, p in d['P']:
            q = p[used] / 32.; n = slopes(q, f, same); q[kind == CLOTH] += n[kind == CLOTH] * 3.; tuft = kind == HAIR
            if tuft.any(): r = q[tuft] - q[tuft].mean(0); r /= np.linalg.norm(r, axis=1)[:, None] + 1e-9; r = n[tuft] * np.sign((n[tuft] * r).sum(1) + 1e-9)[:, None] * .2 + r; n[tuft] = r / np.linalg.norm(r, axis=1)[:, None]
            o = np.zeros(len(q), np.dtype([('p', '<i2', 3), ('n', 'i1', 2)])); o['p'] = np.clip(np.round(q * 4), -32767, 32767); u = n / np.maximum(np.abs(n).sum(1), 1e-9)[:, None]; w = u[:, :2].copy(); low = u[:, 2] < 0; w[low] = (1 - np.abs(u[low][:, 1::-1])) * np.where(u[low][:, :2] < 0, -1, 1); o['n'] = np.round(w * 127); e['poses'].append(h + [len(blob)]); blob += o.tobytes()
        out.append(e); print(len(used), 'corners', len(f), 'triangles')
    j = json.dumps(out, separators=(',', ':')).encode(); j += b' ' * (-(len(j) + 1) % 4) + b'\n'; open(sys.argv[1], 'wb').write(j + blob); print(len(j) + len(blob))
