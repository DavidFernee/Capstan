#!/usr/bin/env python3
"""Makes the page's people from what people/fairgoer.cap wrote and the outfits it was given.   pack_people.py FOLDER PAGE     people.bin, near.bin, faces.webp and locks.webp

Four sizes of each: near, a few metres off, across the square, and far. What a crowd's clothes and heads need most is their folds, which a few thousand corners lose: every corner carries how far it lies in
a hollow. Hair is one smooth shape that wears a picture of the person's own strands (locks.webp), with single locks over it. Skin that clothes cover is left out. A face's brows, lips and freckles are a picture (faces.webp), seen from in front.
FOLDER may have people of any numbers. Page axes: x backwards, y up, z to their left; places are 1/16 mm."""
import gzip, json, os, sys
from multiprocessing import Pool
from pathlib import Path
import fast_simplification, numpy as np, trimesh
from PIL import Image
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from skimage import measure
from trimesh.ray.ray_pyembree import RayMeshIntersector      # embreex

SKIN, EYEBALL, HAIR, CLOTH, NAIL = 1, 2, 3, 4, 18
# What the page's shader tells apart. DYED: tops whose colour each person in the crowd gets anew.
DYED, WORN, FLESH, STRAND, SHOE, EYE, PLAIN, CAP = 27, 28, 29, 30, 31, 32, 33, 35
HEAD, NECK = 9, 3
WANT = dict(face=(6000, 1500, 420, 60), limbs=(4600, 1400, 400, 70), cloth=(9500, 3400, 1000, 200), eyes=(220, 70, 16, 0), shoes=(1600, 500, 150, 30), teeth=(400, 80, 0, 0), cap=(1800, 700, 200, 50), locks=(1000, 350, 0, 0))
to_page = lambda a: np.stack([-a[..., 2], a[..., 1], a[..., 0]], -1)
class Text:
    def __init__(self, b): self.b, self.at = b, 0
    def take(self, n): self.at += n; return self.b[self.at - n:self.at]
    def whole(self, n): return int.from_bytes(self.take(n), 'little')
def corners(raw, n, hair_bit):
    """28 bytes a corner: place, slope, ink, kind, bones, shares."""
    a = np.frombuffer(raw, np.uint8).reshape(n, 28).astype(np.int64); p = np.stack([a[:, k] | a[:, k + 1] << 8 | a[:, k + 2] << 16 for k in (0, 3, 6)], 1) - 8388608; q = np.stack([a[:, k] | a[:, k + 1] << 8 for k in (9, 11, 13)], 1) - 32768
    ink = a[:, 15] | a[:, 16] << 8 | a[:, 17] << 16 | a[:, 18] << 24; rgb = np.stack([ink & 1023, ink >> 10 & 1023, ink >> 20 & 1023], 1) / 1023.; rgb = rgb ** (1 / 2.2)                         # it comes as light, and the page takes it as a screen's
    return dict(p=to_page(p / 32.), n=to_page(q / 16384.), rgb=rgb, kind=a[:, 19], bone=a[:, 20:24], share=a[:, 24:28] / 255.)
threes = lambda raw: (lambda a: (a[:, 0] | a[:, 1] << 8 | a[:, 2] << 16).reshape(-1, 3))(np.frombuffer(raw, np.uint8).reshape(-1, 3).astype(np.int64))
def outfit(path):
    t = Text(path.read_bytes()); assert t.take(4) == b'KWN1'; t.take(1); n, m = t.whole(4), t.whole(4); c = corners(t.take(n * 28), n, False); c['f'] = threes(t.take(m * 9)); return c
def person(path): return told(path.read_bytes() + path.with_name(path.name.replace('person', 'ways')).read_bytes())
def told(b):
    parts, poses, stride, hold, comes, shape = [], [], 0, {}, {}, None; t = Text(b); assert t.take(4) == b'KFG1'
    while (what := t.whole(1)) or t.at < len(t.b):
        if not what: assert t.take(4) == b'KFG1'; poses, hold = [], {}; continue
        if what == 1: of = t.whole(1); n, m = t.whole(4), t.whole(4); c = corners(t.take(n * 28), n, True); c['f'] = threes(t.take(m * 9)); c['of'] = of; parts.append(c)
        elif what == 2: name = t.take(t.whole(1)).decode(); poses.append((name, (np.frombuffer(t.take(64 * 48), '<u4').astype(np.int64) - 2 ** 31).reshape(64, 12)))
        elif what == 3: stride = t.whole(2)
        elif what == 4: hold[len(poses) - 1] = np.array([t.whole(3) - 8388608 for _ in range(9)]).reshape(3, 3) / np.array([32000., 8192., 32000.])[:, None]          # where the floss is, which way the stick points, and a tuft in the other hand
        elif what == 6: a = np.frombuffer(t.take(t.whole(4) * 18), np.uint8).reshape(-1, 3).astype(np.int64); a = ((a[:, 0] | a[:, 1] << 8 | a[:, 2] << 16) - 8388608).reshape(-1, 2, 3); shape = to_page(a[:, 0] / 32.), to_page(a[:, 1] / np.maximum(np.linalg.norm(a[:, 1], axis=1), 1)[:, None])
        else: name = ('', 'bite', 'tuft')[t.whole(1)]; comes[name] = t.whole(2)
    return parts, poses, stride, [np.round(to_page(hold[k]), 4).ravel().tolist() if k in hold else 0 for k in range(len(poses))], comes, shape
def bones_of(m):
    """Where a bone takes a place of the page's, m: three rows of four. What was written is three ways, x, y and z, and a shift."""
    A = m[:, :9].reshape(64, 3, 3) / 2 ** 20; s = m[:, 9:] / 256. / 32000.; P = np.array([[0, 0, -1], [0, 1, 0], [1, 0, 0]], float); return np.concatenate([P @ A @ P.T, (s @ P.T)[:, :, None]], 2)
def join(l):
    o, at = {}, 0; f = []
    for c in l: f.append(c['f'] + at); at += len(c['p'])
    for k in ('p', 'n', 'rgb', 'kind', 'bone', 'share', 'deep'):
        if all(k in c for c in l): o[k] = np.concatenate([c[k] for c in l])
    o['f'] = np.concatenate(f); return o
def only(c, keep):
    """Those of its triangles, and the corners they have."""
    f = c['f'][keep]; use, back = np.unique(f, return_inverse=True); o = {k: v[use] for k, v in c.items() if isinstance(v, np.ndarray) and k != 'f'}; o['f'] = back.reshape(-1, 3); return o
def welded(p, f, layer):
    """One corner where several lie in one place: a mesh cut along its seams can't be made simpler across them."""
    _, first, back = np.unique(np.column_stack([np.round(p * 20).astype(np.int64), layer]), axis=0, return_index=True, return_inverse=True); g = back.ravel()[f]; return first, g[(g[:, 0] != g[:, 1]) & (g[:, 1] != g[:, 2]) & (g[:, 0] != g[:, 2])]
def slopes(p, f):
    n = np.zeros_like(p); k = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
    for c in range(3): np.add.at(n, f[:, c], k)
    return n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
def hollows(p, n, f, wide, much=330):
    """How far each corner lies in a hollow (above nought) or on a ridge, as light would find it: how much what is round it, up to `wide` mm away, stands over its own slope. From 0, dark, by 128, flat, to 255."""
    tree = cKDTree(p); k = min(24, len(p)); d, i = tree.query(p, k, distance_upper_bound=wide); ok = np.isfinite(d) & (d > .5); i = np.where(ok, i, 0); v = p[i] - p[:, None]; up = (v * n[:, None]).sum(2) / np.maximum(np.linalg.norm(v, axis=2), .5); same = (n[i] * n[:, None]).sum(2) > -.2; w = ok & same
    a = (up * w).sum(1) / np.maximum(w.sum(1), 1); return np.clip(128 - a * much, 0, 255)
def outside(c, others, which=False):
    """Without what nobody can see: the inner of two layers of cloth, a hem's inside. Seen is what a straight line can leave, one way of forty, without meeting anything."""
    p, f = c['p'], c['f']; a = [c] + others; at = np.cumsum([0] + [len(x['p']) for x in a]); all_ = RayMeshIntersector(trimesh.Trimesh(np.concatenate([x['p'] for x in a]), np.concatenate([x['f'] + k for x, k in zip(a, at)]), process=False)); i = np.arange(40) + .5; up = 1 - i / 20; round_ = np.pi * (1 + 5 ** .5) * i; flat = np.sqrt(1 - up * up)
    mid = p[f].mean(1); n = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]; seen = np.zeros(len(f), bool)
    for d in np.stack([np.cos(round_) * flat, up, np.sin(round_) * flat], 1): k = np.flatnonzero(~seen & (n @ d > .08)); seen[k] |= ~all_.intersects_any(mid[k] + n[k] * .05 + d * .05, np.tile(d, (len(k), 1)))
    touch = np.zeros(len(p), bool); touch[f[seen]] = True; return seen | touch[f].any(1) if which else only(c, seen | touch[f].any(1))
def mended(v, f, most):
    """Its holes closed that are less than so many mm round."""
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); key = np.sort(e, 1); _, first, count = np.unique(key, axis=0, return_index=True, return_counts=True); on = {}; new, more = [v], []; at = len(v)
    for a, b in e[first[count == 1]]: on.setdefault(int(a), []).append(int(b))
    while on:
        a = start = next(iter(on)); ring = []
        while a in on:
            ring.append(a); b = on[a].pop()
            if not on[a]: del on[a]
            a = b
        if a != start or len(ring) < 3 or np.linalg.norm(v[ring] - v[np.roll(ring, -1)], axis=1).sum() > most: continue
        new.append(v[ring].mean(0)[None]); more += [(ring[(k + 1) % len(ring)], ring[k], at) for k in range(len(ring))]; at += 1
    return np.concatenate(new), np.concatenate([f, np.array(more, int).reshape(-1, 3)])
def garments(c, cell=5.):
    """Clothes come in several layers cut along their seams, which tear when they are made simpler. Each garment is made anew as one clean sheet: the outer side of all that lies within a cell of what can be seen of it."""
    _, to = np.unique(np.round(c['p'] * 4).astype(np.int64), axis=0, return_inverse=True); to = to.ravel(); g = to[c['f']]; m = to.max() + 1; own = connected_components(coo_matrix((np.ones(len(g) * 2), (np.r_[g[:, 0], g[:, 1]], np.r_[g[:, 1], g[:, 2]])), (m, m)), False)[1][g[:, 0]]; seen, keep = outside(c, [], True), []
    for one in np.unique(own):
        a = only(c, seen & (own == one)); t = a['p'][a['f']]
        if len(a['f']) < 60: continue
        # Points all over it, close enough together that no cell falls between them.
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); area = np.linalg.norm(n, axis=1) / 2; n /= np.maximum(area * 2, 1e-9)[:, None]; many = np.ceil(area / 5).astype(int); of = np.repeat(np.arange(len(t)), many); u = np.random.default_rng(3).random((len(of), 2)); u = np.where(u.sum(1)[:, None] > 1, 1 - u, u); q = t[of, 0] + (t[of, 1] - t[of, 0]) * u[:, :1] + (t[of, 2] - t[of, 0]) * u[:, 1:]; tree = cKDTree(q)
        low = np.floor(q.min(0) / cell).astype(int) - 3; size = np.floor(q.max(0) / cell).astype(int) - low + 4; near = np.zeros(size, bool); near[tuple((np.floor(q / cell).astype(int) - low).T)] = True; near = ndimage.binary_dilation(near, np.ones((3, 3, 3), bool), 3); at = np.argwhere(near); far = np.full(size, cell * 3, np.float32); far[tuple(at.T)] = tree.query((at + low) * cell, distance_upper_bound=cell * 3, workers=2)[0].clip(0, cell * 3)
        v, f, _, _ = measure.marching_cubes(far, cell * 1.05); v = (v + low) * cell; d, i = tree.query(v, 5, workers=2); foot, way = q[i].mean(1), n[of[i]].sum(1); out = ((v - foot) * way).sum(1) > 0; f = f[out[f].sum(1) >= 2]; m = slopes(v, f)
        if ((v - foot)[f] * m[f]).sum() < 0: f = f[:, ::-1]; m = -m
        parts = connected_components(coo_matrix((np.ones(len(f) * 2), (np.r_[f[:, 0], f[:, 1]], np.r_[f[:, 1], f[:, 2]])), (len(v), len(v))), False)[1][f[:, 0]]; f = f[np.bincount(parts)[parts] > 150]
        if not len(f): continue
        use, back = np.unique(f, return_inverse=True); f = back.reshape(-1, 3); v, f = mended(v[use] - m[use] * cell * .8, f, 260.); e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); key = np.sort(e, 1); _, first, count = np.unique(key, axis=0, return_index=True, return_counts=True); rim = e[first[count == 1]]; both = np.concatenate([e, e[:, ::-1]]); num = np.bincount(both[:, 0], minlength=len(v)); edge = np.concatenate([rim, rim[:, ::-1]]); rims = np.bincount(edge[:, 0], minlength=len(v))
        for step in range(10):                                                   # its hems run even, and between them only the steps of the cells go
            w = np.column_stack([np.bincount(edge[:, 0], v[edge[:, 1], k], len(v)) for k in range(3)]); mean = np.column_stack([np.bincount(both[:, 0], v[both[:, 1], k], len(v)) for k in range(3)]) / num[:, None]; v = np.where(rims[:, None] > 0, v * .5 + w / np.maximum(rims, 1)[:, None] * .5, v + (mean - v) * (.5 if step % 2 == 0 else -.52) * (step < 4))
        a['kind'][:] = 0 if np.median(a['kind']) == 0 else 1; usual = np.median(a['rgb'], 0); odd = np.abs(a['rgb'] - usual).max(1) > .12
        if odd.mean() < .16: a['rgb'][odd] = usual                                 # a small print or a badge would be a smudge at this size: it is left off
        j = cKDTree(a['p']).query(v)[1]; o = {k: x[j] for k, x in a.items() if isinstance(x, np.ndarray) and k not in ('f', 'p', 'n')}; o.update(p=v, n=slopes(v, f), f=f); keep.append(o)
    return keep
def fewer(c, want):
    """The same shape with about so many triangles; every corner keeps what the nearest corner of the whole shape had that looks the same way."""
    if not want or not len(c['f']): return None
    if len(c['f']) <= want * 1.05: return c
    first, f = welded(c['p'], c['f'], c['kind']); p = c['p'][first]; q, g, to = p, f, np.arange(len(p))
    for agg in (3, 5, 7, 9):
        if len(g) <= want * 1.25: break
        _, _, steps = fast_simplification.simplify(p.astype(np.float32), f.astype(np.int32), target_count=int(want), agg=agg, return_collapses=True); q, g, to = fast_simplification.replay_simplification(p.astype(np.float32), f.astype(np.int32), steps)
    cell = 8.
    while len(g) > want * 1.4:                                                      # cloth in many layers will not go further so: corners that share a cube become one
        key = np.floor(p / cell).astype(np.int64); _, to = np.unique(key, axis=0, return_inverse=True); to = to.ravel(); q = np.column_stack([np.bincount(to, p[:, k]) for k in range(3)]) / np.bincount(to)[:, None]; g = to[f]; g = g[(g[:, 0] != g[:, 1]) & (g[:, 1] != g[:, 2]) & (g[:, 0] != g[:, 2])]; g = g[np.unique(np.sort(g, 1), axis=0, return_index=True)[1]]; cell *= 1.12
    g = g[(g[:, 0] != g[:, 1]) & (g[:, 1] != g[:, 2]) & (g[:, 0] != g[:, 2])]; q = np.asarray(q, float); m = slopes(q, g)
    # Of the corners that have become one, the nearest that looks its way lends it what it has: never one of another layer.
    n = c['n'][first]; size = max(np.linalg.norm(q[g[:, 0]] - q[g[:, 1]], axis=1).mean(), 2.); ok = (to >= 0) & (to < len(q)); i = np.flatnonzero(ok); cost = np.linalg.norm(p[i] - q[to[i]], axis=1) + size * (1 - (n[i] * m[to[i]]).sum(1)); i = i[np.argsort(-cost)]; best = np.full(len(q), -1); best[to[i]] = i
    lost = best < 0
    if lost.any(): best[lost] = cKDTree(p).query(q[lost])[1]
    use, back = np.unique(g, return_inverse=True); near = first[best[use]]; o = {k: v[near] for k, v in c.items() if isinstance(v, np.ndarray) and k not in ('f', 'p')}; o['p'], o['f'] = q[use], back.reshape(-1, 3)
    # Which way it looks: the middle of all it stands for, so that small folds shade as they did.
    N = np.column_stack([np.bincount(to[ok], n[ok][:, k], len(q)) for k in range(3)])[use]; N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]; o['n'] = np.where(((N * m[use]).sum(1) < .3)[:, None], m[use], N); return o

def moved(c, m):
    """Its corners in a pose, metres and back to mm, and the turn and shift that each had."""
    A = (c['share'][:, :, None, None] * m[c['bone']]).sum(1); return np.einsum('nij,nj->ni', A[:, :, :3], c['p']) + A[:, :, 3] * 1000, A
def followed(cloth):
    """Cloth where a sleeve meets the side follows the arm or the chest by whichever was nearer when it was cut, so that as the arm comes down its corners part and it bunches. Here each follows as its neighbours do."""
    _, first, to = np.unique(np.column_stack([np.round(cloth['p'] * 20).astype(np.int64), cloth['kind']]), axis=0, return_index=True, return_inverse=True); to = to.ravel(); f = to[cloth['f']]; e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); e = np.unique(np.concatenate([e, e[:, ::-1]]), axis=0); n = len(first); near = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)).tocsr(); near = near.multiply(1 / np.maximum(near.sum(1), 1)).tocsr()
    W = np.zeros((n, 64)); np.add.at(W, (np.arange(n)[:, None], cloth['bone'][first]), cloth['share'][first]); limb = np.array([b >= 10 and (b - 10) % 27 in (1, 2, 3) for b in range(64)]); arm = W[:, limb].sum(1); pit = ((arm > .04) & (arm < .96)).astype(float)
    for _ in range(9): pit = np.maximum(pit * .93, near @ pit)
    pit = np.where(pit < .03, 0, np.clip(pit * 1.6, 0, 1))[:, None]
    for _ in range(60): W += (near @ W - W) * pit * .8
    top = np.argsort(-W, 1)[:, :4]; share = np.take_along_axis(W, top, 1); share /= share.sum(1)[:, None]; k = pit[to][:, 0] > 0; cloth['bone'][k] = top[to][k]; cloth['share'][k] = share[to][k]

def fitted(cloth, shape, pose, level, neck=235, near=(7., 20.)):
    """Clothes are cut on arms held out, where a sleeve hangs well clear of the arm below it. Let down, it would stand up from the shoulder like a puffed one, and crumple: so sleeves and shoulders are laid
    on their wearer's bare shape as they stand (shape, pose), smoothed there, and taken back to where they were made. `near`: how far off the skin they lie, mm, at the shoulder and at a sleeve's end."""
    out = np.isin((cloth['bone'] - 10) % 27, (0, 1, 2, 3)) & (cloth['bone'] >= 10); arm = (cloth['share'] * out).sum(1); q, A = moved(cloth, pose); part = np.clip(np.maximum(arm * 1.8, (q[:, 1] - level + neck + 70) / 70), 0, 1); part = part * part * (3 - 2 * part); part[q[:, 1] < level - 720] = 0; top = np.clip((cloth['n'][:, 1] + .45) / .6, 0, 1); part *= 1 - (1 - top) * np.clip((level - 215 - cloth['p'][:, 1]) / 40, 0, 1)                    # under the arm it may fold as it will
    if part.max() < .02: return
    _, first, to = np.unique(np.column_stack([np.round(cloth['p'] * 20).astype(np.int64), cloth['kind']]), axis=0, return_index=True, return_inverse=True); to = to.ravel(); f = to[cloth['f']]; e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); e = e[e[:, 0] != e[:, 1]]; n = len(first); e, count = np.unique(np.concatenate([e, e[:, ::-1]]), axis=0, return_counts=True); rim = np.zeros(n, bool); rim[e[count == 1]] = True; e = e[(count == 1) | ~rim[e[:, 0]]];                    # a hem is smoothed along itself
    many = np.maximum(np.bincount(e[:, 0], minlength=n), 1)
    even = lambda v: np.column_stack([np.bincount(e[:, 0], v[e[:, 1], c], n) for c in range(3)]) / many[:, None]; W = part[first]
    for _ in range(12): W = W * .5 + even(np.repeat(W[:, None], 3, 1))[:, 0] * .5
    part = W[to]; i = np.flatnonzero(W > .01); v = q[first].copy(); tree = cKDTree(shape[0]); d, j = tree.query(v[i], 6); far = ((v[i] - shape[0][j].mean(1)) * shape[1][j].mean(1)).sum(1); down = np.clip((level - neck - v[i][:, 1]) / 220, 0, 1) * np.clip(arm[first][i] * 1.5, 0, 1); want = np.clip(far, near[0], near[0] + (near[1] - near[0]) * down + 3)
    for step in range(24):
        v[i] += (even(v)[i] - v[i]) * (W[i] * .6)[:, None]; _, j = tree.query(v[i], 6); foot, way = shape[0][j].mean(1), shape[1][j].mean(1); way /= np.maximum(np.linalg.norm(way, axis=1), 1e-6)[:, None]; v[i] += way * ((want - ((v[i] - foot) * way).sum(1)) * W[i] * .6)[:, None]
    new = v[to]; k = np.flatnonzero(part > .01); back = np.linalg.solve(A[k][:, :, :3], (new[k] - A[k][:, :, 3] * 1000)[:, :, None])[:, :, 0]; m = slopes(v, f)[to][k]; m = np.einsum('nji,nj->ni', A[k][:, :, :3], m); m /= np.maximum(np.linalg.norm(m, axis=1), 1e-9)[:, None]; same = np.sign((m * cloth['n'][k]).sum()); m = cloth['n'][k] * (1 - part[k][:, None]) + m * np.where(same == 0, 1, same) * part[k][:, None]
    cloth['p'][k] = back; cloth['n'][k] = m / np.maximum(np.linalg.norm(m, axis=1), 1e-9)[:, None]

def as_near(c, v, f):
    """A new surface with the colour of the skin nearest to it, moving as that does."""
    n = c['n']; m = slopes(v, f); d, i = cKDTree(c['p']).query(v, 12)
    if (m * n[i[:, 0]]).sum() < 0: m = -m
    face = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); f = f if (face * m[f[:, 0]]).sum() > 0 else f[:, ::-1]; w = 1 / (d + 3); w /= w.sum(1)[:, None]; W = np.zeros((len(v), 64)); np.add.at(W, (np.arange(len(v))[:, None, None], c['bone'][i]), c['share'][i] * w[:, :, None]); top = np.argsort(-W, 1)[:, :4]; share = np.take_along_axis(W, top, 1)
    return dict(p=v, n=m, rgb=(c['rgb'][i] * w[:, :, None]).sum(1), bone=top, share=share / share.sum(1)[:, None], f=f)
def shank(c, low, high, exact=0, cell=5., round_=56):
    """A leg made again as how far its skin is from its middle, all round and all the way up: what is missing follows what is beside it, and ledges and small dents go: a small person's knees and elbows can come with holes in them."""
    p = c['p']; ys = np.arange(low, high + cell, cell); ys = ys[ys <= high + .01]; mid = np.zeros((len(ys), 2))
    for k, y in enumerate(ys):
        q = p[np.abs(p[:, 1] - y) < 9][:, [0, 2]]
        mid[k] = np.nan
        if len(q) > 30: a = np.column_stack([2 * q, np.ones(len(q))]); m = np.linalg.lstsq(a, (q ** 2).sum(1), rcond=None)[0][:2]; turn = np.sort(np.arctan2(*(q - m).T)); mid[k] = m if np.diff(np.r_[turn, turn[0] + 2 * np.pi]).max() < 2.4 and np.hypot(*(q - m).T).max() < 130 else np.nan      # only where most of the way round is there
    ok = np.isfinite(mid[:, 0]); mid = np.column_stack([np.interp(ys, ys[ok], ndimage.median_filter(mid[ok, a], 9, mode='nearest')) for a in (0, 1)]); mid = ndimage.gaussian_filter1d(mid, 6, axis=0, mode='nearest')
    row = np.clip((p[:, 1] - low) / cell, 0, len(ys) - 1.001); at = np.column_stack([np.interp(row, np.arange(len(ys)), mid[:, a]) for a in (0, 1)]); d = p[:, [0, 2]] - at; far = np.hypot(*d.T); turn = np.arctan2(d[:, 1], d[:, 0]) / (2 * np.pi) * round_; I = np.round(row).astype(int), np.round(turn).astype(int) % round_; near = (p[:, 1] >= low - cell) & (p[:, 1] <= high + cell)
    total, many = np.zeros((len(ys), round_)), np.zeros((len(ys), round_)); np.add.at(total, tuple(a[near] for a in I), far[near]); np.add.at(many, tuple(a[near] for a in I), 1); r = total / np.maximum(many, 1); has = (many > 0).astype(float); full = np.where(has > 0, r, np.nan)
    for wide in (1.5, 3., 6., 12.):
        w = ndimage.gaussian_filter(has, wide, mode=('nearest', 'wrap')); v = ndimage.gaussian_filter(r * has, wide, mode=('nearest', 'wrap')); gap = np.isnan(full) & (w > .06 if wide < 12 else w > 0); full[gap] = v[gap] / w[gap]
    full = np.where(np.isnan(full), np.nanmedian(full), full); rough = full; k = np.clip((ys - high) / max(exact, 1) + 1, 0, 1)[:, None] * (exact > 0); full = ndimage.median_filter(np.pad(full, ((0, 0), (6, 6)), 'wrap'), (11, 9), mode='nearest')[:, 6:-6]; full = ndimage.gaussian_filter(full, (2.2, 1.2), mode=('nearest', 'wrap')) * (1 - k) + rough * k             # `exact`: over how much of its end it meets what comes next, the hand, as it did
    t = np.arange(round_) / round_ * 2 * np.pi; v = np.stack([mid[:, None, 0] + full * np.cos(t), np.repeat(ys[:, None], round_, 1), mid[:, None, 1] + full * np.sin(t)], -1).reshape(-1, 3); a = (np.arange(len(ys) - 1)[:, None] * round_ + np.arange(round_)).ravel(); b = (np.arange(len(ys) - 1)[:, None] * round_ + (np.arange(round_) + 1) % round_).ravel()
    f = np.concatenate([np.column_stack([a, a + round_, b]), np.column_stack([b, a + round_, b + round_])]); return as_near(c, v, f)
def arm_of(c):
    """An arm made whole in the same way, along its own length."""
    p = c['p']; o = p.mean(0); way = np.linalg.svd(p[::7] - o, full_matrices=False)[2][0]; way = way * np.sign(way[2] * o[2] + 1e-9); x = np.cross(way, [0, 1., 0]); x /= np.linalg.norm(x); T = np.stack([x, way, np.cross(x, way)]); q = (p - o) @ T.T; low, high = q[:, 1].min(), q[:, 1].max()
    r = shank(dict(c, p=q, n=c['n'] @ T.T), low + 8, high - 1, 40); return dict(r, p=r['p'] @ T + o, n=r['n'] @ T)
def limbs_of(body):
    """The skin of the body with its legs, below the hips, and its arms, down to the wrists, made whole."""
    l = []; HIP = 690
    for c in body:
        c = eased(only(c, np.ones(len(c['f']), bool))); part = np.where(c['bone'][:, 0] >= 10, (c['bone'][:, 0] - 10) % 27, 99)
        if len(c['p']) > 12000 and np.isin(part, (1, 2, 3)).mean() > .5: l.append(arm_of(c)); continue
        leg = np.isin(part, (7, 8, 9)) & (c['p'][:, 1] < HIP + 40)
        if leg.sum() < 4000: l.append(c); continue
        l.append(only(c, ~((np.isin(part, (7, 8, 9)) & (c['p'][:, 1] < HIP))[c['f']].all(1))))
        for side in (-1, 1):
            mine = only(c, (leg & (c['p'][:, 2] * side > 0))[c['f']].all(1))
            if len(mine['p']) > 1500: l.append(shank(mine, mine['p'][:, 1].min(), min(HIP, mine['p'][:, 1].max() - 2)))
    return l
def eased(skin):
    """The skin where it was drawn in under a sleeve or a hem (crowd's under_cloth_), without the ledge that leaves: hands and feet are left alone."""
    _, first, to = np.unique(np.round(skin['p'] * 20).astype(np.int64), axis=0, return_index=True, return_inverse=True); to = to.ravel(); f = to[skin['f']]; v = skin['p'][first].copy(); n = len(v); e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); e = e[e[:, 0] != e[:, 1]]; e = np.unique(np.concatenate([e, e[:, ::-1]]), axis=0); many = np.maximum(np.bincount(e[:, 0], minlength=n), 1)
    even = lambda a: np.column_stack([np.bincount(e[:, 0], a[e[:, 1], k], n) for k in range(a.shape[1])]) / many[:, None]
    m = slopes(v, f)
    for _ in range(12): m = m * .3 + even(m) * .7
    m /= np.maximum(np.linalg.norm(m, axis=1), 1e-6)[:, None]; way = v[e[:, 1]] - v[e[:, 0]]; far = np.linalg.norm(way, axis=1); rise = np.abs((way * m[e[:, 0]]).sum(1)); bone = skin['bone'][first][:, 0]; arm = np.where(bone >= 10, (bone - 10) % 27, 99); limb = np.isin(arm, (1, 2, 3, 4)) | (bone < 3)
    step = e[(rise > 2.) & (rise > far * .6), 0]; step = step[limb[step] & (v[step][:, 1] > 200)]
    if len(step) < 4: return skin
    w = np.clip(1.3 - cKDTree(v[step]).query(v)[0] / 32, 0, 1) * limb * (np.bincount(e[:, 0], minlength=n) > 0)
    for _ in range(90): v += (even(v) - v) * (w * .8)[:, None]
    p = v[to]; new = slopes(v, f)[to]; new *= np.sign((new * skin['n']).sum()); k = np.clip(w[to] * 3, 0, 1)[:, None]; n_ = skin['n'] * (1 - k) + new * k; return dict(skin, p=p, n=n_ / np.maximum(np.linalg.norm(n_, axis=1), 1e-9)[:, None])
def covered(p, n, cloth, at):
    """Which places of the skin clothes lie over."""
    f = cloth['f']; t = at[f]; m = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); m /= np.maximum(np.linalg.norm(m, axis=1), 1e-9)[:, None]; ray = RayMeshIntersector(trimesh.Trimesh(at, f, process=False)); over = np.zeros(len(p), bool)
    for way, most in ((n, 75.), (-n, 16.)): hit = ray.intersects_first(p + way * .01, way); k = np.flatnonzero(hit >= 0); fall = (way[k] * m[hit[k]]).sum(1); far = ((t[hit[k], 0] - p[k]) * m[hit[k]]).sum(1) / np.where(np.abs(fall) < .05, 1e-6, fall); over[k] |= (far < most) & (far >= 0) & ((n[k] * m[hit[k]]).sum(1) > -.2)
    return over
def under(skin, cloth, pose):
    """The skin without what clothes cover, but for a border inside each hem, which is drawn in a little so that it never comes through."""
    p, n, f = skin['p'], skin['n'], cloth['f']; q, A = moved(skin, pose); over = covered(p, n, cloth, cloth['p']) & ((skin['bone'][:, 0] < 10) | covered(q, np.einsum('nij,nj->ni', A[:, :, :3], n), cloth, moved(cloth, pose)[0]))      # an arm with it held out and let down: a sleeve hangs lower on an arm held out
    over &= skin['bone'][:, 0] != HEAD; e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); _, first, count = np.unique(np.sort(e, 1), axis=0, return_index=True, return_counts=True); hem = cloth['p'][e[first[count == 1]].ravel()]; near = cKDTree(hem).query(p)[0] < 34; gap = cKDTree(p[~over]).query(p)[0]; bare = gap < 30; skin['p'] = p - n * (7 * np.clip(gap / 24, 0, 1))[:, None]; return only(skin, ~(over & ~(near & bare))[skin['f']].all(1))
def eyes(c):
    """Where on the eye each corner is, and which colour of eye it has: the page's shader draws the rest."""
    left = c['p'][:, 2] > np.median(c['p'][:, 2]); o = c['p'] * 0.; ahead = np.zeros(len(left), bool)
    for s in (False, True):
        m = left == s; p = c['p'][m]; mid = (p.min(0) + p.max(0)) / 2; o[m] = p - mid; ahead[m] = p[:, 0] < mid[0] - 1.5
    d = np.hypot(o[:, 1], o[:, 2]); iris = c['rgb'][ahead & (d > 3) & (d < 5)].mean(0) if (ahead & (d > 3) & (d < 5)).any() else np.array([.2, .12, .06]); light = iris.max(); blue = iris[2] / max(iris[0], 1e-3)
    which = 0 if blue > 1.05 else 1 if light > .3 and blue > .6 else 2 if light < .16 else 4 if light > .3 else 3; r = c.copy(); r['rgb'] = np.column_stack([128 + o[:, 1] * 10, 128 + o[:, 2] * 10, np.full(len(o), 20 + 40 * which)]) / 255.; return only(r, ahead[c['f']].any(1)), iris

def locks(c, mid, want, wide, bits):
    """So many of the head's hairs, each a ribbon as wide as makes up for the rest, narrowing to its end."""
    n = len(c['p']); on = np.zeros(n, bool); on[c['f'][:, 1]] = True; on[c['f'][:, 2]] = True; start = np.flatnonzero(~on); end = np.r_[start[1:], n]; order = np.arange(n);              # hair by hair, each of two corners at a time: only its very first corner is never second or third in a triangle
    long_ = end - start; ok = np.flatnonzero(long_ >= 4); take = ok[np.linspace(0, len(ok) - 1, min(want, len(ok))).astype(int)] if len(ok) else []
    P, N, C, F, B, S = [], [], [], [], [], []; at = 0; rng = np.random.default_rng(5)
    for t in np.unique(take):
        j = order[start[t]:end[t]]; m = len(j) // 2; line = (c['p'][j[0:2 * m:2]] + c['p'][j[1:2 * m:2]]) / 2; far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
        if far[-1] < 4: continue
        k = int(np.clip(np.ceil(far[-1] / 34), 2, bits)); s = np.linspace(0, far[-1], k + 1); q = np.column_stack([np.interp(s, far, line[:, a]) for a in range(3)]); way = np.gradient(q, axis=0); way /= np.maximum(np.linalg.norm(way, axis=1), 1e-6)[:, None]; out = q - mid; out /= np.linalg.norm(out, axis=1)[:, None]; side = np.cross(way, out); side /= np.maximum(np.linalg.norm(side, axis=1), 1e-6)[:, None]; out = np.cross(side, way)
        w = wide * rng.uniform(.6, 1.2) * np.minimum(1, (1 - np.linspace(0, 1, k + 1)) * 2.2 + .12) / 2; tone = c['rgb'][j].mean(0) * rng.uniform(.85, 1.15); P += [q - side * w[:, None], q + side * w[:, None]]; N += [out - side * .5, out + side * .5]; C.append(np.tile(np.clip(tone, 0, 1), (2 * (k + 1), 1))); a = np.arange(k) + at; b = a + k + 1; F += [np.column_stack([a, a + 1, b]), np.column_stack([b, a + 1, b + 1])]
        e = np.interp(s, far, np.arange(m)).astype(int); g = j[e * 2]; B += [c['bone'][g]] * 2; S += [c['share'][g]] * 2; at += 2 * (k + 1)
    if not P: return None
    n = np.concatenate(N); return dict(p=np.concatenate(P), n=n / np.linalg.norm(n, axis=1)[:, None], rgb=np.concatenate(C), bone=np.concatenate(B), share=np.concatenate(S), f=np.concatenate(F), deep=np.full(at, 128.), kind=np.zeros(at, int))
LOCKS = (512, 256)                 # the picture of a head of hair, all round it from its middle: web/shaders.js reads it by the same figures
def comb(hair, head, mid):
    """What is seen of the hairs themselves from all round the head: how light each is beside the rest, and how much of the skin they hide."""
    W, H = LOCKS; k = 3; a = (np.arange(W * k) + .5) / (W * k) * 2 * np.pi - np.pi; b = (np.arange(H * k) + .5) / (H * k) * np.pi; A, B = np.meshgrid(a, b); d = np.stack([-np.cos(A) * np.sin(B), np.cos(B), np.sin(A) * np.sin(B)], -1).reshape(-1, 3); all_ = RayMeshIntersector(trimesh.Trimesh(np.concatenate([hair['p'], head['p']]), np.concatenate([hair['f'], head['f'] + len(hair['p'])]), process=False)); hit = all_.intersects_first(mid + d * 260, -d); on = (hit >= 0) & (hit < len(hair['f'])); f = hair['f'][hit[on]]; p = hair['p'][f].mean(1); r = np.full(len(d), np.nan); r[on] = np.linalg.norm(p - mid, axis=1)
    tone = np.zeros(len(d)); tone[on] = hair['rgb'][f].mean((1, 2)); r = r.reshape(H * k, W * k); full = np.where(np.isfinite(r), r, 0); w = np.isfinite(r).astype(float); blur = lambda x, s: ndimage.gaussian_filter(x, s, mode=('nearest', 'wrap')); level = lambda s: blur(full, s) / np.maximum(blur(w, s), 1e-3); high = np.where(w > 0, r - level(9), 0); lock = np.where(w > 0, level(5) - level(36), 0); light = np.clip(1 + high * .10 + lock * .09, .25, 1.7) * tone.reshape(H * k, W * k) * (.55 + .45 * np.clip(level(14) * blur(w, 14) / np.maximum(level(14), 1e-3), 0, 1) ** 2); few = lambda x: x.reshape(H, k, W, k).mean((1, 3)); share = few(w); light = few(np.where(w > 0, light, 0)) / np.maximum(share, 1e-6); usual = np.median(light[share > .8]) if (share > .8).any() else 1.; near = ndimage.distance_transform_edt(share < .3, return_distances=False, return_indices=True); light = np.where(share < .3, light[near[0], near[1]], light) / max(usual, 1e-3)
    return np.stack([np.clip(light * 128, 0, 255), np.clip(share * 255, 0, 255)], -1).astype(np.uint8)
def cap_of(c, mid, head):
    """The hair as one smooth shape, as far out as most hairs reach. The page's shader lays the picture that `comb` makes on it, which also frays its edge."""
    cell = 5.; low = np.floor(c['p'].min(0) / cell).astype(np.int64) - 4; size = np.floor(c['p'].max(0) / cell).astype(np.int64) - low + 5; box = np.zeros(size, np.float32); np.add.at(box, tuple((np.floor(c['p'] / cell).astype(np.int64) - low).T), 1); full = ndimage.gaussian_filter(np.minimum(box, 6), 1.5)
    v, f, _, _ = measure.marching_cubes(full, .8); v = (v + low + .5) * cell; n = slopes(v, f)
    if (n * (v - mid)).sum(1).mean() < 0: f = f[:, ::-1]; n = -n
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]]); many = np.maximum(np.bincount(e[:, 0], minlength=len(v)), 1); even = lambda a: np.column_stack([np.bincount(e[:, 0], a[e[:, 1], k], len(v)) for k in range(a.shape[1])]) / many[:, None]
    tree = cKDTree(c['p']); near = tree.query(v, 80)[1]; lie = np.sort(((c['p'][near] - v[:, None]) * n[:, None]).sum(2), 1)[:, 66]; v = v + n * np.clip(lie, -10, 8)[:, None]
    for _ in range(8): v = v * .4 + even(v) * .6
    n = slopes(v, f); thick = tree.query_ball_point(v, 7., return_length=True).astype(float); thick = np.clip(thick / max(np.percentile(thick, 60), 1) * 1.5, 0, 1)
    for _ in range(2): thick = thick * .5 + even(thick[:, None])[:, 0] * .5
    i = tree.query(v)[1]; return outside(dict(p=v, n=n, rgb=np.zeros((len(v), 3)), bone=c['bone'][i], share=c['share'][i], f=f, deep=thick * 255, kind=np.zeros(len(v), int)), [head])

FACE = (384, 496)                # the picture of a face, seen from in front: 170 mm wide, and 220 high from 104 mm over the eyes; web/shaders.js reads it by the same figures
def face(skin, hair, level):
    """What is seen from in front, four looks to a point: the skin, and over it brows, lashes and beard. How much it counts, last: less where the skin turns away."""
    W, H = FACE; k = 2; y, z = np.meshgrid(level + 104 - (np.arange(H * k) + .5) * 220 / (H * k), (np.arange(W * k) + .5) * 170 / (W * k) - 85, indexing='ij'); both = join([dict(p=c['p'], f=c['f'], rgb=c['rgb'], kind=np.full(len(c['p']), of)) for c, of in ((skin, 0), (hair, 1)) if c is not None]); hit = RayMeshIntersector(trimesh.Trimesh(both['p'], both['f'], process=False)).intersects_first(np.stack([np.full(y.size, -400.), y.ravel(), z.ravel()], 1), np.tile([1., 0., 0.], (y.size, 1)))
    on = hit >= 0; f = both['f'][hit[on]]; t = both['p'][f]; n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); ahead = np.abs(n[:, 0]) / np.maximum(np.linalg.norm(n, axis=1), 1e-9); pic = np.zeros((y.size, 5)); pic[on, :3] = both['rgb'][f].mean(1) * 255; pic[on, 3] = np.where(both['kind'][f[:, 0]] == 1, 1, np.clip((ahead - .2) / .3, 0, 1)) * (t[:, 0, 0] < 0); pic[on, 4] = 1; pic = pic.reshape(H, k, W, k, 5).mean((1, 3)); seen_ = pic[:, :, 4] > .2; pic[:, :, :3] /= np.maximum(pic[:, :, 4:], .2)
    at = ndimage.distance_transform_edt(~seen_, return_distances=False, return_indices=True); hold = ndimage.gaussian_filter(np.where(seen_, pic[:, :, 3], 0), 4.); high = 104 - (np.arange(H) + .5) * 220 / H; hold *= np.clip((60 - high) / 16, 0, 1)[:, None] * np.clip((high + 108) / 14, 0, 1)[:, None]
    pic = pic[at[0], at[1]]; pic[:, :, 3] = 255 * hold; return np.clip(pic[:, :, :4], 0, 255).astype(np.uint8)

def figure(path):
    parts, poses, stride, hold, comes, shape = person(path); cloth = outfit(path.with_name(path.name.replace('person_', 'outfit_').replace('.kfg', '.kwn'))); ball = [c for c in parts if c['of'] == EYEBALL]; eye, iris = eyes(join(ball)); balls = join(ball)['p']; level = (balls[:, 1].min() + balls[:, 1].max()) / 2
    skins = [c for c in parts if c['of'] in (SKIN, NAIL)]; heads = [c for c in skins if c['p'][:, 1].max() > level + 40]; body = [c for c in skins if c['p'][:, 1].max() <= level + 40]; head = join(heads); mid = np.array([(balls[:, 0].mean()) + 78, level + 22, balls[:, 2].min() / 2 + balls[:, 2].max() / 2])
    # Hair of the head stands above the brows or behind the eyes; the rest, brows, lashes and beard, goes into the picture.
    hairs = [c for c in parts if c['of'] == HAIR]; top = [c for c in hairs if c['p'][:, 1].max() > level + 50]; small = [c for c in hairs if c['p'][:, 1].max() <= level + 50]; others = [c for c in parts if c['of'] not in (SKIN, NAIL, EYEBALL, HAIR) and c['p'][:, 1].max() > 400]; shod = [c for c in parts if c['of'] not in (SKIN, NAIL, EYEBALL, HAIR) and c['p'][:, 1].max() <= 400]
    pic = face(head, join(small) if small else None, level); limbs = join(limbs_of(body)); cloth = join(garments(cloth)); followed(cloth); fitted(cloth, shape, next(bones_of(m) for n, m in poses if n == 'stand'), level); arm = (cloth['share'] * (cloth['bone'] >= 10) * np.isin((cloth['bone'] - 10) % 27, (0, 1, 2, 3))).sum(1); cloth['deep'] = np.maximum(hollows(cloth['p'], cloth['n'], cloth['f'], 30., 240), 104 * np.clip(arm * 8, 0, 1))          # where a sleeve folds under the arm is no hollow to be seen into
    limbs = under(limbs, cloth, next(bones_of(m) for n, m in poses if n == 'stand'))
    for c in (head, limbs): c['kind'] = np.zeros(len(c['p']), int)
    both = join([head, limbs]); both = hollows(both['p'], both['n'], both['f'], 14., 130); head['deep'], limbs['deep'] = both[:len(head['p'])], both[len(head['p']):]
    shoes, teeth = (join(l) if l else None for l in (shod, others)); sizes = []
    for c in (shoes, teeth):
        if c: c['deep'] = hollows(c['p'], c['n'], c['f'], 12.); c['kind'] = np.zeros(len(c['p']), int)
    crown = join(top) if top else None; cap = cap_of(crown, mid, head) if crown else None; hue = np.percentile(crown['rgb'], 60, axis=0) if crown else np.zeros(3); stuff = lambda c, of: None if c is None else dict(c, stuff=np.full(len(c['p']), of))
    eye.update(kind=np.zeros(len(eye['p']), int), deep=np.full(len(eye['p']), 128.)); whole = dict(face=(head, FLESH), limbs=(limbs, FLESH), cloth=(cloth, None), shoes=(shoes, SHOE), teeth=(teeth, PLAIN), eyes=(eye, EYE), cap=(cap, CAP))
    for k in range(4):                                                              # each size is made from the one before it
        l = []
        for n, (c, of) in whole.items():
            if c is None or not WANT[n][k]: continue
            c = fewer(c, WANT[n][k]); whole[n] = c, of; l.append(stuff(c, of) if of else dict(c, stuff=np.choose(c['kind'], [WORN, DYED, DYED])))          # a team's two colours are one here: nobody comes to the fair in a team's
        if cap and WANT['locks'][k]: l.append(stuff(locks(crown, mid, WANT['locks'][k], (2.2, 4.)[k], (5, 3)[k]), STRAND))
        l = [c for c in l if c is not None and len(c['f'])]; o = join(l); o['stuff'] = np.concatenate([c['stuff'] for c in l]); sizes.append(o)
    return dict(sizes=sizes, hold=hold, comes=comes, hair=np.round(hue, 3).tolist(), mid=np.round(mid / 1000, 4).tolist(), locks=comb(crown, head, mid) if crown else np.zeros((LOCKS[1], LOCKS[0], 2), np.uint8), poses=[(n, bones_of(m)) for n, m in poses], stride=stride / 1000, level=level / 1000, tall=float(head['p'][:, 1].max() / 1000), pic=pic, counts=[(len(o['p']), len(o['f'])) for o in sizes])

def lined_up(o):
    """The same shape with its triangles in order of place, a stuff at a time, and its corners in the order they are first used: neighbours then follow one another, and differences are small."""
    f = o['f']; c = o['p'][f].mean(1); q = np.clip((c - o['p'].min(0)) / np.maximum(np.ptp(o['p'], axis=0).max(), 1) * 1023, 0, 1023).astype(np.int64); code = sum(((q[:, a] >> b) & 1) << (3 * b + a) for b in range(10) for a in range(3)); f = f[np.lexsort((code, o['stuff'][f[:, 0]]))]
    used, first, back = np.unique(f.ravel(), return_index=True, return_inverse=True); order = np.argsort(first); to = np.empty(len(order), np.int64); to[order] = np.arange(len(order)); keep = used[order]
    return {k: (to[back].reshape(-1, 3) if k == 'f' else v[keep]) for k, v in o.items()}

def planes(o, share, rgb):
    """What the page is sent of one size: each figure as its difference from the corner before, all of one kind together, and the two bytes of a wide one apart. web/draw.js adds them up again."""
    def wide(a):
        d = np.diff(np.round(a).astype(np.int64), axis=0, prepend=0); d = np.where(d < 0, -2 * d - 1, 2 * d) & 0xffff; d = d.T.ravel(); return np.concatenate([d & 255, d >> 8]).astype('u1')
    low = lambda a: (np.diff(np.round(a).astype(np.int64), axis=0, prepend=0) & 255).T.ravel().astype('u1')
    f = o['f'].reshape(-1); high = np.maximum.accumulate(np.r_[-1, f])[:-1] + 1; back = high - f; assert back.min() >= 0 and back.max() < 65536 and np.abs(o['p']).max() * 16 < 32767                       # a triangle's corner: how many before the next new one
    return [wide(o['p'] * 16), low(o['n'] / np.maximum(np.linalg.norm(o['n'], axis=1), 1e-6)[:, None] * 127), o['bone'].astype('u1').T.ravel(), share.astype('u1').T.ravel(), low(np.column_stack([rgb, o['deep']])), o['stuff'].astype('u1'), np.concatenate([back & 255, back >> 8]).astype('u1')]

def main(folder, out):
    paths = sorted(folder.glob('person_*.kfg'), key=lambda p: int(p.stem[7:])); index, bones = dict(people=[], poses=[]), []; blobs, fine = [], []; at = {0: 0, 1: 0}                                   # the nearest size goes into a file of its own, near.bin, which the page fetches once the park is open
    def put(a, near=False):
        b = a.tobytes(); b += b'\0' * (-len(b) % 4); (fine if near else blobs).append(b); at[near] += len(b); return at[near] - len(b)
    def pack(name, index, blobs): head = json.dumps(index, separators=(',', ':')).encode(); head += b' ' * (-(len(head) + 1) % 4) + b'\n'; z = gzip.compress(head + b''.join(blobs), 9, mtime=0); (out / name).write_bytes(z); print(name, sum(map(len, blobs)), 'bytes in', len(z))
    with Pool(int(os.environ.get('WORKERS', 4)), maxtasksperchild=1) as pool: made = pool.map(figure, paths, 1)
    for path, m in zip(paths, made):
        index['poses'] = [n for n, _ in m['poses']]; e = dict(of=path.stem[7:], tall=round(m['tall'], 3), level=round(m['level'], 4), stride=m['stride'], hold=m['hold'], comes=m['comes'], hair=m['hair'], mid=m['mid'], sizes=[])
        for k, o in enumerate(m['sizes']):
            o = lined_up(o); s = np.round(o['share'] * 255).astype(int); s[:, 0] += 255 - s.sum(1); rgb = np.clip(np.round(o['rgb'] * 255), 0, 255); f = o['f']; wide = len(o['p']) > 65535; assert not wide, path
            e['sizes'].append(dict(v=len(o['p']), n=int(f.size), at=[put(a, k == 0) for a in planes(o, s, rgb)]))
        index['people'].append(e); bones += [b for _, b in m['poses']]; print(path.stem, m['counts'], len(m['poses']), 'poses', m['stride'], m['tall'], flush=True)
    b = np.array(bones); b[..., :3] *= 16384; b[..., 3] *= 8192; index['bones'] = put(np.round(b).clip(-32768, 32767).astype('<i2')); blank = np.zeros_like(made[0]['pic']); pics = [m['pic'] for m in made] + [blank] * (16 - len(made)); Image.fromarray(np.concatenate([np.concatenate(pics[k:k + 8], 1) for k in (0, 8)])).save(out / 'faces.webp', quality=88, method=6, exact=True)
    pics = [np.concatenate([m['locks'][:, :, :1]] * 3, 2) for m in made]; pics = [np.concatenate([a, m['locks'][:, :, 1:].repeat(3, 2)], 0) for a, m in zip(pics, made)] + [np.zeros((LOCKS[1] * 2, LOCKS[0], 3), np.uint8)] * (16 - len(made))      # how light, and below it how much is hidden
    Image.fromarray(np.concatenate([np.concatenate(pics[k:k + 4], 1) for k in range(0, 16, 4)])).convert('L').save(out / 'locks.webp', quality=80, method=6)
    pack('people.bin', index, blobs); pack('near.bin', dict(sizes=[e['sizes'][0] for e in index['people']]), fine)
if __name__ == '__main__': main(Path(sys.argv[1]), Path(sys.argv[2]))
