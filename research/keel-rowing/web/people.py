#!/usr/bin/env python3
"""The page's crews, from what programs/crew_down prints.   people.py OUT.bin PERSON.txt...        or, to make them one at a time and put them together afterwards, people.py OUT.bin PERSON.bin...
Everybody is one set of corners and triangles, and those corners again in every pose, so nothing is bent on the page that Keel's bodies did not bend. Simplified by keeping some of the corners, so the
same ones do for every pose. Needs numpy, scipy, meshoptimizer.   OUT: a line of JSON, then for each person colours (four bytes), triangles, and poses: three 16-bit places in 1/4 mm, and a slope folded into two bytes."""
import ctypes, json, mmap, sys
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from meshoptimizer._loader import lib
SKIN, NAIL, EYE, HAIR, CLOTH, OTHER = 30, 31, 32, 33, 34, 35; WANT = {1: 13000, 4: 6500, 3: 5000, 2: 500, 11: 2600, 9: 2400, 5: 500}          # triangles kept, by Keel's name for the stuff
def joined(f, places, size):                                                                # corners closer than `size` in all the places given are made one
    u, q = np.unique(f, return_inverse=True); _, first, back = np.unique(np.round(places[u] / size).astype(np.int64), axis=0, return_index=True, return_inverse=True); f = u[first[back.ravel()][q.reshape(-1, 3)]]
    return np.unique(f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])], axis=0)
def fewer(p, n, f, want, care, places, still=None):
    f = fewest(p, n, f, want, care, still); size = 6.
    while len(f) > want * 1.25: size *= 1.25; f = fewest(p, n, joined(f, places, size), want, care, still)        # cloth and hair are many small sheets, which only come down once they touch
    return f
def fewest(p, n, f, want, care, still=None):                                                    # `still`: corners two pieces share, which stay where they are, or light would show between them
    if len(f) <= want: return f
    a = np.ascontiguousarray(np.column_stack([n, care[:, None]]), np.float32); pts = np.ascontiguousarray(p, np.float32); w = np.array([.5, .5, .5, 1.], np.float32); src = f.astype(np.uint32).ravel(); o = np.zeros(src.size, np.uint32); V, Z = ctypes.c_void_p, ctypes.c_size_t
    go = lib.meshopt_simplifyWithAttributes; go.argtypes = [V, V, Z, V, Z, Z, V, Z, V, Z, V, Z, ctypes.c_float, ctypes.c_uint, V]; go.restype = Z; k = go(o.ctypes.data, src.ctypes.data, src.size, pts.ctypes.data, len(pts), 12, a.ctypes.data, 16, w.ctypes.data, 4, None if still is None else still.ctypes.data, int(want) * 3, 1., 0, None)
    return o[:k].reshape(-1, 3).astype(int)
def slopes(p, f, same):
    n = np.zeros((same.max() + 1, 3)); a = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
    for k in range(3): np.add.at(n, same[f[:, k]], a)
    n = n[same]; return n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
def hems(f, same, cloth):                                                                   # the open edges of the clothes, each corner of one with the two beside it: they were cut in steps, and are drawn out smooth
    g = same[f[cloth[f].all(1)]]; e = np.concatenate([g[:, [0, 1]], g[:, [1, 2]], g[:, [2, 0]]]); k, many = np.unique(np.sort(e, axis=1), axis=0, return_counts=True); k = k[(k[:, 0] != k[:, 1]) & (many == 1)]; n = same.max() + 1; a = np.concatenate([k, k[:, ::-1]]); a = a[np.argsort(a[:, 0], kind='stable')]; deg = np.bincount(a[:, 0], minlength=n); ok = np.flatnonzero(deg == 2); at = np.concatenate([[0], np.cumsum(deg)])[ok]; return ok, a[at, 1], a[at + 1, 1]
def smooth(q, same, hem):
    ok, one, two = hem; p = np.zeros((same.max() + 1, 3)); p[same] = q; was = p.copy()
    for by in (.5, -.52) * 8: p[ok] += by * ((p[one] + p[two]) / 2 - p[ok])                 # in and out by turns, so that a loop does not shrink
    return q + (p - was)[same]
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
def unlike(P): return max(len(P) // 2 - 1, 0)                                              # the pose least like the first: the finish, which is the last of the half with the blade out of the water
def beneath(v, f, P, low, high):                                                            # which of the corners `low` have `high` just outside them in both of two poses: what clothes hide is left out, so that it can never show through
    if not len(low) or not len(high): return low[:0]
    both = np.ones(len(low), bool)
    for q in (P[0][1], P[unlike(P)][1]):
        q = q / 32.; g = f[np.isin(f[:, 0], low) | np.isin(f[:, 0], high)]; n = np.zeros_like(q); a = np.cross(q[g[:, 1]] - q[g[:, 0]], q[g[:, 2]] - q[g[:, 0]])
        for k in range(3): np.add.at(n, g[:, k], a)
        n = n[low]; n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]; t = cKDTree(q[high]); hit = np.zeros(len(low), bool)
        for out in (-3., 2., 7., 13., 20., 28., 36.): hit |= t.query(q[low] + n * out, distance_upper_bound=9.)[0] < 9.
        hit = hit[cKDTree(q[low]).query(q[low], 24)[1]].mean(1) > .5; w = cKDTree(q[low][~hit]); hit &= ~(w.query(q[low], distance_upper_bound=26.)[0] < 26.) if (~hit).any() else True; both &= hit             # and a margin is kept beneath every hem
    return low[both]
def nets(d, iso):                                                                           # the surface where a block of numbers passes `iso`: a corner in each cell it goes through, and a face across each edge
    s = d > iso; X = np.stack(np.meshgrid(*[np.arange(n - 1) for n in d.shape], indexing='ij'), -1).reshape(-1, 3); C = np.array([[i, j, k] for i in (0, 1) for j in (0, 1) for k in (0, 1)]); at = lambda b, o: b[X[:, 0] + o[0], X[:, 1] + o[1], X[:, 2] + o[2]]
    n = sum(at(s, o).astype(int) for o in C); X = X[(n > 0) & (n < 8)]; total = np.zeros((len(X), 3)); many = np.zeros(len(X)); D = [at(d, o) for o in C]
    for a in range(8):
        for b in range(a + 1, 8):
            if np.abs(C[a] - C[b]).sum() == 1: cut = (D[a] > iso) != (D[b] > iso); u = np.where(cut, (iso - D[a]) / np.where(cut, D[b] - D[a], 1), 0); total += (C[a] + u[:, None] * (C[b] - C[a])) * cut[:, None]; many += cut
    p = X + total / many[:, None]; of = np.full([n - 1 for n in d.shape], -1); of[tuple(X.T)] = np.arange(len(X)); F = []
    for k in range(3):
        u, w = [q for q in range(3) if q != k]; e = np.eye(3, dtype=int); a = X[(X[:, u] > 0) & (X[:, w] > 0)]; a0, a1 = s[tuple(a.T)], s[tuple((a + e[k]).T)]; a, in_ = a[a0 != a1], a0[a0 != a1]; q = np.stack([of[tuple((a - m).T)] for m in (0 * e[u], e[u], e[u] + e[w], e[w])], 1); q = q[(ok := (q >= 0).all(1))]; in_ = in_[ok] ^ (k == 1); q[~in_] = q[~in_][:, ::-1]; F += [q[:, [0, 1, 2]], q[:, [0, 2, 3]]]
    return p, np.concatenate(F)
def shell(v, f, P, p0, mid, hair, skin):
    """Hair is hundreds of thousands of locks. From where the page stands it is one soft shape, so a skin is drawn round all of them, and carried through the poses by the locks nearest to it."""
    size = 3.; h = hair[np.linspace(0, len(hair) - 1, min(len(hair), 400000)).astype(int)]; p = p0[h]; low = p.min(0) - 15; g = np.zeros(((p.max(0) + 15 - low) / size).astype(int) + 2, np.float32); np.add.at(g, tuple(((p - low) / size).astype(int).T), 1); q, F = nets(gaussian_filter(np.minimum(g, 2.) / 2, 1.5), .16); q = (q + .5) * size + low
    n = slopes(q, F, np.arange(len(q))); flat = p0[skin]; n *= np.sign(np.median((n * (q - p.mean(0))).sum(1)) or 1); d, _ = cKDTree(flat).query(q + n * 2., distance_upper_bound=12.); core = np.median(p, 0); inside = (n * (q - core)).sum(1) < -.15 * np.linalg.norm(q - core, axis=1)       # the side that lies on the scalp is never seen
    F = F[~(inside & np.isfinite(d))[F].all(1)]; used, i = np.unique(F, return_inverse=True); F = i.reshape(-1, 3); q = q[used]; near = cKDTree(p).query(q, 24)[1]; m0 = p[near].mean(1); w = np.zeros((len(q), v.shape[1]), v.dtype); w[:, :3] = np.round(q * 32); w[:, 3:6] = np.round(n[used] * 16384); w[:, 6:9] = np.median(v[h][:, 6:9][near], 1); w[:, 9] = 3; carried = []
    some = h[np.linspace(0, len(h) - 1, min(len(h), 4000)).astype(int)]; a = p0[some] - p0[some].mean(0)
    for k, o in P: b = o[some] / 32.; U, _, Vt = np.linalg.svd(a.T @ (b - b.mean(0))); R = Vt.T @ np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]) @ U.T; carried.append(np.round((o[h][near].mean(1) / 32. + (q - m0) @ R.T) * 32).astype(o.dtype))
    return w, F, carried
def joins(f):                                                                                # which corners an edge runs between, both ways, and the edges with a face on one side only
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); k, many = np.unique(np.sort(e, axis=1), axis=0, return_counts=True); return np.concatenate([k, k[:, ::-1]]), k[many == 1]
def evened(f, poses, rounds=60):
    """Where a corner of a suit was carried off by the wrong bone, the cloth is drawn into a string, or crumples in the crease of the hip. There it is laid evenly between the cloth round it, in each pose for itself."""
    used, i = np.unique(f, return_inverse=True); e, open_ = joins(i.reshape(-1, 3)); n = len(used); near = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)).tocsr(); even = diags(1 / np.maximum(np.asarray(near.sum(1)).ravel(), 1)) @ near; edge = np.zeros(n, bool); edge[open_] = True; out = []
    two = np.concatenate([open_, open_[:, ::-1]]); along = coo_matrix((np.ones(len(two)), (two[:, 0], two[:, 1])), shape=(n, n)).tocsr(); along = diags(1 / np.maximum(np.asarray(along.sum(1)).ravel(), 1)) @ along      # a hem is evened along itself, so that it stays where it was cut
    long = [np.linalg.norm(o[used][e[:, 0]] / 32. - o[used][e[:, 1]] / 32., axis=1) for o in poses]; rest = np.median(long, axis=0)      # a thread is as long as it is in most poses
    for o, l in zip(poses, long):
        p = o[used] / 32.; usual = np.median(l); bad = np.zeros(n); bad[e[(l > usual * 2.6) | (l < usual * .22) | (l > rest * 1.8) & (l > usual * 1.2) | (l < rest * .3)].ravel()] = 1
        for _ in range(4): bad = np.maximum(bad, .8 * (near @ bad > 0) * np.minimum(even @ bad * 3, 1))
        bad = np.clip(bad, 0, 1); hem = np.where(edge, bad, 0); bad[edge] = 0
        for _ in range(12): hem = np.where(edge, np.maximum(hem, .97 * (along @ hem)), 0)
        for k in range(5): bad = np.where(edge, 0, np.maximum(bad, (near @ np.maximum(hem, bad) > .5) * (1 - k * .2)))
        for _ in range(rounds): p += (bad * .7)[:, None] * (even @ p - p) + (hem * .7)[:, None] * (along @ p - p)
        for by in (.5, -.52) * 5: q = by * (even @ p - p); q[edge] = 0; p += q
        o = o.copy(); o[used] = np.round(p * 32); out.append(o)
    return out
def lipless(f, cloth):
    """The cut edge of a suit is turned under to the skin. That lip is two millimetres deep, too small to be seen from a boat's length, and thinned with the rest it frays the edge: it is left off, by the corners that only it has."""
    lip = np.zeros(len(cloth), bool); lip[joins(f[cloth[f[:, 0]]])[1]] = True; return f[~(cloth[f[:, 0]] & lip[f].any(1))]
def drawn(f, poses, rounds=24):
    """The hems of a suit, each made smooth along itself, in and out by turns so that none shrinks. The cloth for a centimetre beside goes with it.
    Over the shoulders a tight knit does not crumple when an arm comes forward, and there the whole of it is evened, over a few centimetres."""
    used, i = np.unique(f, return_inverse=True); e, rim = joins(i.reshape(-1, 3)); n = len(used); two = np.concatenate([rim, rim[:, ::-1]]); deg = np.bincount(two[:, 0], minlength=n); edge = deg == 2; along = diags(1 / np.maximum(deg, 1)) @ coo_matrix((np.ones(len(two)), (two[:, 0], two[:, 1])), shape=(n, n)).tocsr()
    near = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)).tocsr(); even = diags(1 / np.maximum(np.asarray(near.sum(1)).ravel(), 1)) @ near; out = []; y = poses[0][used, 1] / 32.; low, top = np.percentile(y, [1, 99.5]); high = np.clip(((y - low) / (top - low) - .66) / .12, 0, 1)[:, None]
    for o in poses:
        p = o[used] / 32.; was = p.copy()
        for by in (.5, -.515) * rounds: p[edge] += by * (along @ p - p)[edge]
        go = p - was
        for _ in range(6): go = np.where(edge[:, None], go, even @ go)
        p = was + go
        for by in (.5, -.51) * 60: p += by * high * (np.where(edge[:, None], along @ p, even @ p) - p)
        o = o.copy(); o[used] = np.round(p * 32); out.append(o)
    return out
def met(f, p):
    """A body is made in pieces of finer and coarser net, and where two of them end their rims lie half a centimetre apart. The rim with more corners is sewn to the other, so that no step or gap shows at an elbow or the neck."""
    _, rim = joins(f); n = len(p); loop = connected_components(coo_matrix((np.ones(len(rim)), (rim[:, 0], rim[:, 1])), shape=(n, n)), directed=False)[1]; many = np.bincount(loop[rim[:, 0]], minlength=loop.max() + 1); c = np.unique(rim); to = np.arange(n); sewn = 0; seam = [np.zeros(0, int)]
    for a in sorted((a for a in np.flatnonzero(many) if many[a] >= 60), key=lambda a: -many[a]):
        mine = c[loop[c] == a]; rest = c[(loop[c] != a) & (many[loop[c]] >= 40)]; d, k = cKDTree(p[rest]).query(p[mine]); ok = d < 9.
        if ok.mean() < .6: continue
        b = np.bincount(loop[rest[k[ok]]]).argmax()
        if many[b] > many[a] or to[c[loop[c] == b]].tolist() != c[loop[c] == b].tolist(): continue
        rest = c[loop[c] == b]; d, k = cKDTree(p[rest]).query(p[mine]); to[mine[d < 14.]] = rest[k[d < 14.]]; many[a] = many[b] = 0; sewn += 1; seam.append(rest)
        lost = np.setdiff1d(rest, to[mine])                                                 # a corner of the other rim that nothing came to goes to the nearest that something did
        if len(lost): kept = np.setdiff1d(rest, lost); to[lost] = kept[cKDTree(p[kept]).query(p[lost])[1]]; to = to[to]
    f = to[f]; print('  rims sewn', sewn); return f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])], np.unique(to[np.concatenate(seam)])
def eased(f, seam, poses, reach=60.):
    """The two sides of a seam were carried a little differently, which leaves a step of up to a centimetre when an elbow bends: it is spread over the few centimetres round it."""
    if not len(seam): return poses
    p = poses[0] / 32.; used = np.unique(f); used = used[cKDTree(p[seam]).query(p[used], distance_upper_bound=reach + 15)[0] < reach + 15]; at = np.full(len(p), -1); at[used] = np.arange(len(used)); e = joins(f[(at[f] >= 0).all(1)])[0]; n = len(used); near = coo_matrix((np.ones(len(e)), (at[e[:, 0]], at[e[:, 1]])), shape=(n, n)).tocsr(); even = diags(1 / np.maximum(np.asarray(near.sum(1)).ravel(), 1)) @ near
    d = cKDTree(p[seam]).query(p[used])[0]; w = np.clip(1.6 * (1 - d / reach), 0, 1)[:, None]; out = []
    for o in poses:
        q = o[used] / 32.
        for _ in range(25): q += .9 * w * (even @ q - q)
        for by in (.6, -.615) * 160: q += by * w * (even @ q - q)                              # out and in again, or the arm would grow thin
        o = o.copy(); o[used] = np.round(q * 32); out.append(o)
    return out
def unfolded(f, poses, but, short=2.2):
    """Inside a bent elbow or knee the skin of a body carried by its bones folds over itself, and shows as a hard corner. There it is laid evenly between what is round it, in each pose for itself.
    `but`: corners to leave alone. So are places with a fine net, which is hands and feet: between fingers there are real folds."""
    used, i = np.unique(f, return_inverse=True); g = i.reshape(-1, 3); n = len(used); e, rim = joins(g); near = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)).tocsr(); deg = np.maximum(np.asarray(near.sum(1)).ravel(), 1); even = diags(1 / deg) @ near; p0 = poses[0][used] / 32.
    ok = np.bincount(e[:, 0], np.linalg.norm(p0[e[:, 0]] - p0[e[:, 1]], axis=1), n) / deg > short; ok &= ~but[used]; ok[rim] = False; ok = even @ (even @ ok.astype(float)) > .97
    q = np.sort(np.concatenate([g[:, [0, 1]], g[:, [1, 2]], g[:, [2, 0]]]), 1); face = np.tile(np.arange(len(g)), 3); k = np.lexsort((q[:, 1], q[:, 0])); q, face = q[k], face[k]; two = np.flatnonzero((q[1:] == q[:-1]).all(1)); q, a, b = q[two], face[two], face[two + 1]; out = []
    for o in poses:
        p = o[used] / 32.; m = np.cross(p[g[:, 1]] - p[g[:, 0]], p[g[:, 2]] - p[g[:, 0]]); m /= np.maximum(np.linalg.norm(m, axis=1), 1e-9)[:, None]; bad = np.zeros(n); bad[q[(m[a] * m[b]).sum(1) < .35]] = 1; bad *= ok
        bad = np.where(even @ bad > .15, 1., 0.) * ok                                         # one sharp edge alone is no fold
        for _ in range(9): bad = np.maximum(bad, .9 * np.minimum(even @ bad * 2.5, 1)) * ok
        for _ in range(70): p += (.8 * bad)[:, None] * (even @ p - p)
        o = o.copy(); o[used] = np.round(p * 32); out.append(o)
    return out
def over(skin, cloth, f, poses, by=2.5):
    """Cloth that has sunk into the skin beneath it is lifted out."""
    g = f[np.isin(f[:, 0], skin)]; out = []
    for o in poses:
        p = o / 32.; n = np.zeros((len(p), 3)); a = np.cross(p[g[:, 1]] - p[g[:, 0]], p[g[:, 2]] - p[g[:, 0]])
        for k in range(3): np.add.at(n, g[:, k], a)
        n = n[skin]; n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]; d, k = cKDTree(p[skin]).query(p[cloth], 4, distance_upper_bound=30.); ok = np.isfinite(d).all(1); k = np.where(np.isfinite(d), k, 0); m = n[k].mean(1); m /= np.maximum(np.linalg.norm(m, axis=1), 1e-9)[:, None]; h = ((p[cloth][:, None] - p[skin][k]) * n[k]).sum(2).mean(1); up = np.where(ok, np.clip(by - h, 0, 25), 0); o = o.copy(); o[cloth] = np.round((p[cloth] + m * up[:, None]) * 32); out.append(o)
    return out
def shod(sock, shoe, f, poses, by=2.):
    """A sock goes with the shin and the foot, and a shoe with the foot alone, so at a bent ankle the one comes out through the other. What is out of a shoe's side is put back in; what stands above its opening is left."""
    g = f[np.isin(f[:, 0], shoe)]; used = np.unique(g); out = []
    if not len(used) or not len(sock): return poses
    _, rim = joins(g); edge = np.zeros(len(poses[0]), bool); edge[rim] = True
    for o in poses:
        p = o / 32.; n = np.zeros((len(p), 3)); a = np.cross(p[g[:, 1]] - p[g[:, 0]], p[g[:, 2]] - p[g[:, 0]])
        for k in range(3): np.add.at(n, g[:, k], a)
        n = n[used]; n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]; d, k = cKDTree(p[used]).query(p[sock], distance_upper_bound=22.); ok = np.isfinite(d); k = np.where(ok, k, 0); h = ((p[sock] - p[used][k]) * n[k]).sum(1); ok &= ~edge[used[k]] & (h > -by); q = o.copy(); q[sock[ok]] = np.round((p[sock] - n[k] * (h + by)[:, None])[ok] * 32); out.append(q)
    return out
def person(path):
    v, f, seats, P = written(path)
    mat = v[:, 9]; p0 = v[:, :3] / 32.; n0 = v[:, 3:6] / 16384.; print(path, len(v), len(f), {int(m): int((mat[f[:, 0]] == m).sum()) for m in np.unique(mat)}, len(P), 'poses', flush=True)
    eyes = p0[mat == 2]; mid = eyes.mean(0) if len(eyes) else p0.mean(0); keep = []
    # corners within about a millimetre of each other, in two very different poses, are one; hair, which is locks laid side by side, is joined more loosely so that it becomes a head of hair
    at_ = p0 - mid; brow = (mat == 3) & ((np.linalg.norm(at_, axis=1) < 62) | (np.linalg.norm(at_, axis=1) < 85) & (np.abs(at_[:, 1]) < 34) & (at_[:, 2] > -42))                              # eyebrows and lashes are hair too, and are kept finer
    if len(locks := np.flatnonzero((mat == 3) & ~brow)):
        skin_ = np.flatnonzero((mat == 1) & (np.linalg.norm(p0 - mid, axis=1) < 260)); beard = (p0[locks, 1] < mid[1] - 28) & (p0[locks, 2] > mid[2] - 95) & (np.linalg.norm(p0[locks] - mid, axis=1) < 140); near = cKDTree(p0[locks]).query(p0[skin_], 6)[0].max(1); low = p0[skin_, 1] < mid[1] - 28; far = np.linalg.norm(p0[skin_] - mid, axis=1); dyed = skin_[(near < 9.) & (~low | (far < 140) & (p0[skin_, 2] > mid[2] - 95) & beard.any())]; tone = np.median(v[locks, 6:9], 0)
        # the skin beneath is given the hair's colour, so that none shows at its edge; a beard is that and nothing more
        a = cKDTree(p0[locks]).query(p0[dyed], 6)[0].max(1); mix = np.clip((9. - a) / 5., 0, 1)[:, None] * np.where(p0[dyed, 1] < mid[1] - 28, .8, 1.)[:, None]; v[dyed, 6:9] = np.round(v[dyed, 6:9] * (1 - mix) + tone * mix)
        w, F, moved = shell(v, f, P, p0, mid, locks[~beard] if (~beard).sum() > 1000 else locks, skin_); f = f[~((mat == 3) & ~brow)[f[:, 0]]]; F = F + len(v); v = np.concatenate([v, w]); f = np.concatenate([f, F]); P = [(k, np.concatenate([o, m])) for (k, o), m in zip(P, moved)]; mat = v[:, 9]; p0 = v[:, :3] / 32.; n0 = v[:, 3:6] / 16384.; brow = np.concatenate([brow, np.zeros(len(w), bool)])
    # skin is sewn before its corners are joined loosely: the two rims at a wrist lie a millimetre apart, and joined first they ran into each other here and there, and were no rims any more
    ours = mat[f[:, 0]] == 1; g = f[ours]; u = np.unique(g); _, first, back = np.unique(np.round(np.column_stack([p0[u], P[unlike(P)][1][u] / 32.]) * 5).astype(np.int64), axis=0, return_index=True, return_inverse=True); to = np.arange(len(v)); to[u] = u[first[back.ravel()]]; g = to[g]
    g = g[(g[:, 0] != g[:, 1]) & (g[:, 1] != g[:, 2]) & (g[:, 0] != g[:, 2])]; g, seam = met(np.unique(g, axis=0), p0); f = np.concatenate([f[~ours], g])
    f = lipless(f, mat == 4)
    for loose, those in ((1., (mat != 3) & (mat != 4)), (.3, mat == 4), (.3, (mat == 3) & ~brow), (1.5, brow)):
        key = np.round(np.column_stack([p0 / loose, P[unlike(P)][1] / 32. / loose, mat * 100.])).astype(np.int64); key[~those] = -1; _, first, back = np.unique(key, axis=0, return_index=True, return_inverse=True); to = np.where(those, first[back.ravel()], np.arange(len(v))); f = to[f]; seam = to[seam]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]; f = np.unique(f, axis=0); used = np.unique(f); cloth = used[(mat[used] == 4) | (mat[used] == 11)]; skin = used[mat[used] == 1]
    sewn = f[mat[f[:, 0]] == 1]; seam = np.unique(seam); wear = f[(mat[f[:, 0]] == 4) | (mat[f[:, 0]] == 11)]; but = np.linalg.norm(p0 - mid, axis=1) < 240; but[skin] |= cKDTree(p0[cloth]).query(p0[skin])[0] < 22 if len(cloth) else False
    whole = evened(wear, unfolded(sewn, eased(sewn, seam, [o for _, o in P]), but)); used = np.unique(f); whole = evened(wear, over(used[mat[used] == 1], np.unique(wear), f, whole), 10)
    if (mat[wear[:, 0]] == 4).any(): suit = wear[mat[wear[:, 0]] == 4]; whole = over(used[mat[used] == 1], np.unique(suit), f, drawn(suit, whole)); whole = drawn(suit, whole, 8)
    # only below the ribs: a reaching arm really does stretch the cloth of the armpit, which must not be evened away
    worn = np.unique(wear); low, high = np.percentile(p0[worn[mat[worn] == 4], 1], [1, 99]) if (mat[worn] == 4).any() else (0., 1.); up = np.where(mat[worn] == 4, np.clip((.62 - (p0[worn, 1] - low) / (high - low)) / .12, 0, 1), 1.)[:, None]
    for (_, o), q in zip(P, whole): q[worn] = np.round(o[worn] + (q[worn] - o[worn]) * up)
    whole = shod(used[mat[used] == 11], used[mat[used] == 9], f, whole)
    P = [(k, o) for (k, _), o in zip(P, whole)]; v = v.copy(); v[:, :3] = whole[0]; p0 = v[:, :3] / 32.
    gone = np.zeros(len(v), bool); gone[beneath(v, f, P, skin, cloth)] = True; print('  hidden', gone.sum(), 'of', len(used)); f = f[~gone[f].all(1)]; places = np.column_stack([p0, P[unlike(P)][1] / 32., v[:, 6] / 40.]); near = np.linalg.norm(p0[f].mean(1) - mid, axis=1); care = v[:, 6] / 4096.
    for m in np.unique(mat[f[:, 0]]):
        here = mat[f[:, 0]] == m; want = WANT.get(int(m), 500)
        of = brow[f[:, 0]]; still = np.zeros(len(v), np.uint8)
        if m == 1: still[np.intersect1d(f[here & (near < 135)], f[here & (near >= 135)])] = 1
        for part, share in ((here & (near < 135), .45), (here & (near >= 135), .55)) if m == 1 else ((here & ~of, 1.), (here & of, .2)) if m == 3 else ((here, 1.),): g = fewer(p0, n0, f[part], want * share, care, places, still if m == 1 else None); keep.append(g); print('  matter', m, part.sum(), 'to', len(g))
    # where the eyes are, and how wide the head is and how far it goes fore and aft of them at the brow, metres: what a coxswain wears is fitted to it, and goes round the hair, whose corners stand outside an oval
    brow_ = p0[(np.abs(p0[:, 1] - mid[1] - 45) < 14) & (np.linalg.norm(p0 - mid, axis=1) < 260)] - mid; middle, long_, wide = (brow_[:, 2].max() + brow_[:, 2].min()) / 2, np.ptp(brow_[:, 2]) / 2, np.abs(brow_[:, 0]).max(); more = max(np.percentile(np.hypot(brow_[:, 0] / wide, (brow_[:, 2] - middle) / long_), 99.5) - .02, 1.); head = [round(float(x) / 1000, 4) for x in (*mid, wide * more, middle + long_ * more, middle - long_ * more)]
    return dict(v=v, p0=p0, P=P, body=np.concatenate(keep), seats=seats, head=head)
if __name__ == '__main__':
    out, blob = [], b''
    for path in sys.argv[2:]:
        if path.endswith('.bin'):
            b = open(path, 'rb').read(); cut = b.index(b'\n') + 1
            for e in json.loads(b[:cut]): e['c'] += len(blob); e['t'] += len(blob); e['poses'] = [q[:-1] + [q[-1] + len(blob)] for q in e['poses']]; out.append(e)
            blob += b[cut:]; continue
        d = person(path); f = d['body']; used, i = np.unique(f, return_inverse=True); f = i.reshape(-1, 3); v = d['v'][used]; same = np.unique(np.round(d['p0'][used] * 8).astype(int), axis=0, return_inverse=True)[1].ravel(); kind = np.select([v[:, 9] == 1, v[:, 9] == 2, v[:, 9] == 3, (v[:, 9] == 4) | (v[:, 9] == 11)], [SKIN, EYE, HAIR, CLOTH], OTHER)
        c = np.column_stack([np.clip(np.sqrt(np.clip(v[:, 6:9], 0, 4096) / 4096.) * 255, 0, 255), kind]).astype(np.uint8); e = dict(v=len(used), f=f.size, c=len(blob), seats=d['seats'], head=d['head'], poses=[], t=0); blob += c.tobytes(); e['t'] = len(blob); blob += f.astype("<u2").tobytes() + b"\0" * (f.size % 2 * 2)
        hem = hems(f, same, kind == CLOTH)
        for h, p in d['P']:
            q = smooth(p[used] / 32., same, hem); n = slopes(q, f, same); q[kind == CLOTH] += n[kind == CLOTH] * 3.
            o = np.zeros(len(q), np.dtype([('p', '<i2', 3), ('n', 'i1', 2)])); o['p'] = np.clip(np.round(q * 4), -32767, 32767); u = n / np.maximum(np.abs(n).sum(1), 1e-9)[:, None]; w = u[:, :2].copy(); low = u[:, 2] < 0; w[low] = (1 - np.abs(u[low][:, 1::-1])) * np.where(u[low][:, :2] < 0, -1, 1); o['n'] = np.round(w * 127); e['poses'].append(h + [len(blob)]); blob += o.tobytes()
        out.append(e); print(len(used), 'corners', len(f), 'triangles')
    j = json.dumps(out, separators=(',', ':')).encode(); j += b' ' * (-(len(j) + 1) % 4) + b'\n'; open(sys.argv[1], 'wb').write(j + blob); print(len(j) + len(blob))
