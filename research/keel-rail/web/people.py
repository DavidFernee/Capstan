#!/usr/bin/env python3
"""The page's people, from what people/passengers.cap prints: each in three sizes, some 15,000, 5,000 and 1,000 triangles, with the bones that bend them.   people.py OUTPUT.bin PERSON.txt...
Needs numpy, scipy, scikit-image, meshoptimizer and fast-simplification. Skin, cloth and shoes are simplified apart, and take their colours and the way they face from the full figure. Hair becomes one
smooth shape round where its strands are; brows, beards and the scalp take its colour. The file: gzip of a line of JSON, then the numbers."""
import ctypes, gzip, json, sys
import numpy as np
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
import fast_simplification
from skimage import measure
from meshoptimizer._loader import lib

SHIRT, CLOTH, SKIN, HAIR, SHOE, EYE = 27, 28, 29, 30, 31, 32          # what the shaders are told; a shirt takes its colour from whoever wears it
EYES = [0x6E8C9A, 0x6B7A5A, 0x3A2616, 0x4A3220, 0x4F3622]
rgb_of = lambda c: np.column_stack([c >> 16 & 255, c >> 8 & 255, c & 255]).astype(float)

def unfold(v):
    x = (((v & 65535) ^ 32768) - 32768) / 32767.; z = (((v >> 16 & 65535) ^ 32768) - 32768) / 32767.; y = 1 - abs(x) - abs(z); m = y < 0
    x2 = np.where(m, (1 - abs(z)) * np.where(x < 0, -1, 1), x); z2 = np.where(m, (1 - abs(x)) * np.where(z < 0, -1, 1), z); n = np.column_stack([x2, y, z2]); return n / np.linalg.norm(n, axis=1)[:, None]

def shell(points, weight, cell, blur, level):
    """A smooth closed surface round a cloud of points."""
    lo = points.min(0) - 6 * cell; n = np.ceil((points.max(0) - lo) / cell).astype(int) + 7; g = np.zeros(n); i = ((points - lo) / cell).astype(int); np.add.at(g, tuple(i.T), weight); g = ndimage.gaussian_filter(np.minimum(g, level * 5), blur); parts, _ = ndimage.label(g > level); size = np.bincount(parts.ravel()); size[0] = 0; g[(parts > 0) & (size[parts] < size.max() * .02)] = 0
    p, f, _, _ = measure.marching_cubes(g, level); return (p + .5) * cell + lo, f[:, ::-1].astype(int)

def smooth_normals(p, f):
    n = np.zeros_like(p); a = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
    for k in range(3): np.add.at(n, f[:, k], a)
    return n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]

def fewer(p, f, want, n=None, care=1., still=None):
    """Fewer triangles out of the same corners; n and care: keep to the way the surface faces, and more so in some places; still: which corners are left as they are."""
    if len(f) <= want: return p, f
    if n is None: n = smooth_normals(p, f)
    a = np.ascontiguousarray(n * np.reshape(care, (-1, 1)), dtype=np.float32); o = np.zeros(f.size, np.uint32); pts = np.ascontiguousarray(p, dtype=np.float32)
    w = np.array([.6] * 3, np.float32); src = f.astype(np.uint32).ravel(); go = lib.meshopt_simplifyWithAttributes; V, Z, U = ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint; go.argtypes = [V, V, Z, V, Z, Z, V, Z, V, Z, V, Z, ctypes.c_float, U, V]; go.restype = Z
    k = go(o.ctypes.data, src.ctypes.data, src.size, pts.ctypes.data, len(pts), 12, a.ctypes.data, 12, w.ctypes.data, 3, None if still is None else still.ctypes.data, int(want) * 3, 1., 0, None)
    if k > want * 3.3:                                                   # too many places where skins meet badly: another way, which minds less
        if want < 1100: c_ = 5 if want > 450 else 11; _, a_, b_ = np.unique(np.round(p / c_).astype(int), axis=0, return_index=True, return_inverse=True); p, f = p[a_], b_.ravel()[f]; f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]; f = f[np.unique(np.sort(f, 1), axis=0, return_index=True)[1]]
        q, g = fast_simplification.simplify((p / 1000).astype(np.float32), f.astype(np.int32), target_count=int(want), agg=5); return q.astype(float) * 1000, g.astype(int)
    f = o[:k].reshape(-1, 3).astype(int); used, back = np.unique(f, return_inverse=True); return p[used], back.reshape(-1, 3)

def person(path):
    rows, poses = [], []
    for l in open(path):
        w = l.split()
        if w[0] == 'pose': poses.append((w[1], np.array(w[2:], float)))
        elif w[0] != 'body': rows.append(w)
    t = np.array(rows, dtype=np.int64); mat = t[:, 0]; c = t[:, 1:].reshape(-1, 3, 8); p = c[:, :, :3] / 40.; cloth = c[:, 0, 7]
    hair = p[mat == 21].reshape(-1, 3); hue = rgb_of(c[mat == 21][:, 0, 7]).mean(0); ball = np.isin(c[:, 0, 7], EYES) & (mat == 32) & (p[:, :, 1].min(1) > 1550); eye = ball.copy()
    centres = np.array([p[eye & ((p[:, :, 2].mean(1) > 0) == s)].reshape(-1, 3).mean(0) for s in (False, True)]); roots = cKDTree(hair[::3])
    eye &= p[:, :, 0].mean(1) < np.where(p[:, :, 2].mean(1) > 0, centres[1, 0], centres[0, 0]) - 2                                    # the back of an eyeball is never seen
    kinds = []                                                           # (which triangles, what the shaders call them, how many to keep in each size)
    head = (mat == 32) & ~ball & (p[:, :, 1].mean(1) > 1475); shoe = (mat == 17) & (p[:, :, 1].max(1) < 150); top = (mat == 17) & (cloth >> 16 == 0xB4) & ~shoe; edge = (mat == 17) & (cloth >> 16 > 0xB4) & (cloth >> 16 < 0xC4) & (np.abs((cloth >> 16) - (cloth & 255)) < 6) & ~shoe; top |= edge
    kinds += [(head, SKIN, (8600, 2000, 280)), (eye, EYE, (240, 90, 20)), ((mat == 32) & ~ball & ~head, SKIN, (3000, 900, 170)), (top, SHIRT, (2600, 1000, 200)), ((mat == 17) & ~top & ~shoe, CLOTH, (1700, 700, 150)), (shoe, SHOE, (700, 280, 70))]
    out = [[], [], []]
    def add(k, q, f, src, tree, stuff, of_eye=0):
        i = tree.query(q)[1]; rgb = src['rgb'][i].copy()
        if stuff == EYE: m = centres[(q[:, 2] > centres.mean(0)[2]).astype(int)]; rgb = np.column_stack([128 + (q[:, 1] - m[:, 1]) * 10, 128 + (q[:, 2] - m[:, 2]) * 10, np.full(len(q), 20 + 40 * EYES.index(of_eye))])          # where on the eye, and which colour of eye: the shader draws the rest
        elif stuff == SKIN: hid = np.clip((roots.query_ball_point(q, np.where((q[:, 0] < -55) & (q[:, 1] < centres[0, 1] + 32), 2.6, 5.5), return_length=True) - 4) / np.where((q[:, 0] < -55) & (q[:, 1] < centres[0, 1] + 32), 40., 22.), 0, np.where((q[:, 0] < -55) & (q[:, 1] < centres[0, 1] + 32), .62, .85)) * (q[:, 1] > 1500); rgb = rgb * (1 - hid[:, None]) + np.where((q[:, 0] < -55) & (q[:, 1] < centres[0, 1] + 32), .8, .62)[:, None] * hue * hid[:, None]
        out[k].append((q, src['n'][i], src['bone'][i], np.clip(rgb, 0, 255), np.full(len(q), stuff), f))
    # Skin is made of patches that do not quite meet. Corners less than 0.8 mm apart are one, or the cracks between them hold the simplifier back and a face loses its shape.
    for m, stuff, sizes in kinds:
        if not m.any(): continue
        a = p[m].reshape(-1, 3); d = c[m].reshape(-1, 8); grid = 1.25 if stuff == SKIN else 4.; v, first, back = np.unique(np.round(a * grid).astype(int), axis=0, return_index=True, return_inverse=True); f = back.reshape(-1, 3); f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
        part = connected_components(coo_matrix((np.ones(len(f) * 2), (np.r_[f[:, 0], f[:, 1]], np.r_[f[:, 1], f[:, 2]])), shape=(len(v),) * 2))[1][f[:, 0]]; f = f[np.bincount(part)[part] > 30]                        # crumbs
        src = dict(n=unfold(d[first, 6]), bone=np.column_stack([np.minimum(d[first, 3], 12), np.minimum(d[first, 4], 12), np.where(d[first, 3] < 13, d[first, 5], 0) // 257]), rgb=rgb_of(d[first, 7])); of_eye = int(d[0, 7]); tree = cKDTree(v / grid); q = v / grid; care = still = None
        if m is head:                                                    # the face counts for most: eyes, nose, mouth and ears
            care = .6 + 3 * np.exp(-((q[:, 0] + 85) / 28) ** 2 - ((q[:, 1] - centres[0, 1] + 35) / 55) ** 2); skull = (q, src['n'])
            # Round the eyes and the mouth a finer piece of skin meets the rest. Close to where they meet, the way they face is taken from both, or a line shows; and near by nothing there is moved.
            e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1); u, n = np.unique(e, axis=0, return_counts=True); i = np.unique(u[n == 1]); i = i[(q[i, 0] < -40) & (q[i, 1] > 1530)]; rim_ = q[i]; still = np.zeros(len(q), np.uint8); still[i] = 1
            if len(rim_):
                off = cKDTree(rim_).query(q)[0]; band = np.flatnonzero(off < 9); near_ = cKDTree(q[band]); mean = np.array([src['n'][band[l]].mean(0) for l in near_.query_ball_point(q[band], 5.)]); mean /= np.maximum(np.linalg.norm(mean, axis=1), 1e-6)[:, None]; w = np.clip(1.2 - off[band] / 7.5, 0, 1)[:, None] * ((mean * src['n'][band]).sum(1) > .75)[:, None]
                mixed = src['n'].copy(); mixed[band] = mean * w + mixed[band] * (1 - w); src['n'] = mixed / np.linalg.norm(mixed, axis=1)[:, None]
        if stuff in (SHIRT, CLOTH):                                      # cloth hangs over what is under it: smoothed, its edges left where they are
            if stuff == SHIRT:                                           # the belly's hollow leaves a ring of holes in the cloth over it: cut out and covered
                def rim(f): e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1); u, n = np.unique(e, axis=0, return_counts=True); return u[n == 1]
                r = np.unique(rim(f)); r = r[(q[r, 0] < 0) & (np.abs(q[r, 2]) < 60) & (q[r, 1] > 960) & (q[r, 1] < 1130)]
                if len(r):
                    m_ = np.median(q[r], 0); wide = np.percentile(np.hypot(q[r, 1] - m_[1], q[r, 2] - m_[2]), 90) + 9; c_ = q[f].mean(1); f = f[(c_[:, 0] > 0) | (np.hypot(c_[:, 1] - m_[1], c_[:, 2] - m_[2]) > wide)]; e = rim(f); e = e[(q[e[:, 0], 0] < 0) & (np.hypot(q[e[:, 0], 1] - m_[1], q[e[:, 0], 2] - m_[2]) < wide + 14) & (np.hypot(q[e[:, 1], 1] - m_[1], q[e[:, 1], 2] - m_[2]) < wide + 14)]
                    k_ = len(q); mid = q[np.unique(e)].mean(0); q = np.vstack([q, mid]); near_ = np.unique(e)[0]; src = {x: np.concatenate([y, y[near_:near_ + 1]]) for x, y in src.items()}; f = np.vstack([f, np.column_stack([e, np.full(len(e), k_)])])
                    w_ = f[:, 2] == k_; t_ = np.cross(q[f[:, 1]] - q[f[:, 0]], q[f[:, 2]] - q[f[:, 0]])[:, 0] > 0; f[w_ & t_] = f[w_ & t_][:, [1, 0, 2]]
            e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1); u, n = np.unique(e, axis=0, return_counts=True); hold = np.zeros(len(q), bool); hold[u[n == 1]] = True; A = coo_matrix((np.ones(len(u) * 2), (np.r_[u[:, 0], u[:, 1]], np.r_[u[:, 1], u[:, 0]])), shape=(len(q),) * 2).tocsr(); deg = np.maximum(A.sum(1).A1 if hasattr(A.sum(1), 'A1') else np.asarray(A.sum(1)).ravel(), 1)
            # A hem is cut through the figure's triangles, which leaves it ragged: it is drawn straight by smoothing it along itself first.
            hem = u[n == 1]; E = coo_matrix((np.ones(len(hem) * 2), (np.r_[hem[:, 0], hem[:, 1]], np.r_[hem[:, 1], hem[:, 0]])), shape=(len(q),) * 2).tocsr(); ends = np.asarray(E.sum(1)).ravel(); run = ends > 1
            for _ in range(24): q = np.where(run[:, None], q + .55 * (E @ q / np.maximum(ends, 1)[:, None] - q), q)
            for _ in range(14 if stuff == SHIRT else 5): q = np.where(hold[:, None], q, q + .6 * (A @ q / deg[:, None] - q))
            n = smooth_normals(q, f); src['n'] = np.where((n * src['n']).sum(1, keepdims=True) < 0, -n, n); tree = cKDTree(q)
        for k, want in enumerate(sizes): u, g = fewer(q, f, want, src['n'], 1. if care is None else care, still if k == 0 else None); add(k, u, g, src, tree, stuff, of_eye)
    # Hair: solid from inside the skull out to where its strands lie, and never less than 3 mm above the skin it grows from.
    q, normal = skull; many = roots.query_ball_point(q, 8, return_length=True); grows = (many > 10) & ~((q[:, 0] < -55) & (q[:, 1] < centres[0, 1] + 32)); scalp = q[grows & (q[:, 1] > centres[0, 1] - 60)]; mid = np.array([5., centres[0, 1] + 25, 0]); fill = np.concatenate([mid + (scalp - mid) * k for k in np.arange(.5, 1.0, .06)])
    lock = hair[(hair[:, 0] > -60) | (hair[:, 1] > centres[0, 1] + 50)]; far = cKDTree(q).query(lock)[0]; pts = np.concatenate([lock, fill]); mop = np.median(far) > 12 and np.mean(lock[:, 1] < centres[0, 1] - 40) < .08          # thick hair that stays up: one round shape, not a spike for every curl
    w = np.concatenate([np.full(len(lock), 1.), np.full(len(fill), 1.5)]); q2, f = shell(pts, w, 5., 2.4 if mop else 1.15, .30 * np.median(roots.query_ball_point(scalp, 5, return_length=True)).clip(3))
    if mop: near, i = cKDTree(q).query(q2); q2 = q[i] + (q2 - q[i]) * (np.minimum(near, 30 + 25 * (1 - np.exp(-np.maximum(near - 30, 0) / 60))) / np.maximum(near, 1e-6))[:, None]
    near, i = cKDTree(q).query(q2); lift = np.einsum('ij,ij->i', q2 - q[i], normal[i]); up = grows[i] & (near < 16) & (lift < 3.5); q2[up] = q[i[up]] + normal[i[up]] * 3.5; down = ~grows[i] & (near < 9); q2[down] = q[i[down]] - normal[i[down]] * 5
    for k, want in enumerate((3200, 1000, 220)):
        u, g = fewer(q2, f, want); low = np.clip((u[:, 1] - 1480) / 60, 0, 1); bone = np.column_stack([np.full(len(u), 2), np.full(len(u), 1), (110 * (1 - low))]).astype(int); shade = .8 + .3 * np.clip((u[:, 1] - 1560) / 160, 0, 1)
        out[k].append((u, smooth_normals(u, g), bone, np.clip(hue * shade[:, None], 0, 255), np.full(len(u), HAIR), g))
    tall = p[:, :, 1].max()
    r = []
    for parts in out:
        at = 0; F = []
        for x in parts: F.append(x[5] + at); at += len(x[0])
        r.append([np.concatenate([x[k] for x in parts]) for k in range(5)] + [np.concatenate(F)])
    return r, poses, tall

def main(out, *files):
    index, blobs, at = dict(people=[], poses=[]), [], 0; bones = []
    def put(a):
        nonlocal at
        b = a.tobytes(); b += b'\0' * (-len(b) % 4); blobs.append(b); at += len(b); return at - len(b)
    for path in files:
        r, poses, tall = person(path); e = dict(tall=round(tall / 1000, 3), sizes=[]); bones += [m for _, m in poses]; index['poses'] = [n for n, _ in poses]
        for q, n, bone, rgb, stuff, f in r:
            place = np.column_stack([np.round(q * 16), np.zeros(len(q))]).astype('<i2'); look = np.column_stack([np.round(n * 127), np.zeros(len(q))]).astype('i1'); e['sizes'].append(dict(v=len(q), n=int(f.size), at=[put(place), put(look), put(np.column_stack([bone, stuff]).astype('u1')), put(np.column_stack([rgb, np.zeros(len(q))]).astype('u1')), put(f.astype('<u2').ravel())]))
        index['people'].append(e); print(path, [(s['v'], s['n'] // 3) for s in e['sizes']])
    m = np.array(bones).reshape(-1, 13, 3, 4); m[..., :3] /= 16384; m[..., 3] /= 1000; index['bones'] = put(m.astype('<f4')); head = json.dumps(index, separators=(',', ':')).encode(); head += b' ' * (-(len(head) + 1) % 4) + b'\n'; z = gzip.compress(head + b''.join(blobs), 9, mtime=0); open(out, 'wb').write(z); print(at, 'bytes in', len(z))

if __name__ == '__main__': main(*sys.argv[1:])
