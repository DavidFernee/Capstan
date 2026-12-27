#!/usr/bin/env python3
"""Keel people: lay. One light person from a whole one: a shape of a few thousand corners in several sizes, and one picture that carries what those corners cannot: colour, folds, pores, seams, stubble.

    lay.py person.kfg outfit.kwn OUT [ways.kfg]      gives OUT.klp, OUT.webp (colour, with the light that reaches into each hollow) and OUT-slope.webp (which way each point looks, at rest)

ways.kfg: how they hold themselves, whose first way is how they mostly stand: their sleeves are hung as they fall then, since clothes are cut on arms held out.
Nothing of anybody is made here: everything comes from what programs/whole.cap and keel-modern's `packed` wrote. When those improve, this is run again. FORMAT.md says what is in the file.
Axes: x backwards, y up, z to their left; mm."""
import ctypes as C, io, json, struct, sys, time
from pathlib import Path
import fast_simplification, numpy as np, trimesh, xatlas
from PIL import Image
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from skimage import measure
from trimesh.ray.ray_pyembree import RayMeshIntersector      # embreex
import pymeshlab
from meshoptimizer._loader import lib as shrink_
from told import Text

SKIN, EYEBALL, HAIR, CLOTH, RUBBER, PLAIN, SOCK, TOOTH, NAIL = 1, 2, 3, 4, 5, 9, 11, 12, 18
# What a reader is told of each corner. Which cloth takes the colours that a seat or a team gives is in the picture: OWN keeps its own, ONE and TWO wait for those two.
K_CLOTH, K_SKIN, K_HAIR, K_SHOE, K_EYE, K_LOCK, K_HARD = range(7)
OWN, ONE, TWO = 255, 170, 85
SIDE = 1024
STRIPS = 8                             # pictures of a few hairs side by side, for single locks
SIZES = (1., .27)                      # of the first size's triangles: these two wear the picture
FAR = (2300, 620)                      # triangles in the two that are only ever seen from far off: each of their corners has a colour of its own
START = time.time()
def say(*a): print(f'{time.time() - START:6.1f} s', *a, file=sys.stderr, flush=True)

# ---- reading ----
class Told(Text):
    """The same, with shapes in it."""
    def shape(self):
        n, m = self.whole(4), self.whole(4); a = self.many([3, 3, 3, 2, 2, 2, 4, 1, 1, 1, 1, 1, 1, 1, 1, 1], n); p, q, ink = a[:, :3] - 8388608, a[:, 3:6] - 32768, a[:, 6]
        rgb = np.stack([ink & 1023, ink >> 10 & 1023, ink >> 20 & 1023], 1) / 1023.; turn = lambda a: np.stack([-a[:, 2], a[:, 1], a[:, 0]], 1); d = turn(q / 16384.)
        return dict(p=turn(p / 32.), n=d / np.maximum(np.linalg.norm(d, axis=1), 1e-6)[:, None], rgb=rgb, kind=a[:, 7], bone=a[:, 8:12], share=a[:, 12:16] / 255., f=self.many([3, 3, 3], m))
def person(path):
    t = Told(path); assert t.named(b'KFG1'); l = []
    while t.whole(1) == 1:
        of = t.whole(1); c = t.shape(); c['of'] = of; l.append(c)
    return l
def outfit(path): t = Told(path); assert t.named(b'KWN1'); t.whole(1); return t.shape()

def stands(path):
    """The ways that a file of them has, the first one being how they stand: for each bone, three rows of four, mm. Of ways with one name, as in a walk, every third."""
    l, many = [], {}
    t = Told(path); assert t.named(b'KFG1')
    while what := t.whole(1):
        if what != 2: break
        name = tuple(t.many([1], t.whole(1)).ravel()); m = t.many([4] * 12, 66) - 2 ** 31; A = m[:, :9].reshape(66, 3, 3) / 2 ** 20; P = np.array([[0, 0, -1], [0, 1, 0], [1, 0, 0]], float); many[name] = many.get(name, 0) + 1
        if many[name] % 3 == 1: l.append(np.concatenate([P @ A @ P.T, (m[:, 9:] / 256. / 32. @ P.T)[:, :, None]], 2))
    return l
# ---- shapes ----
def only(c, keep):
    f = c['f'][keep]; use, back = np.unique(f, return_inverse=True); o = {k: v[use] for k, v in c.items() if isinstance(v, np.ndarray) and k != 'f'}; o['f'] = back.reshape(-1, 3); return o
def join(l):
    o, at, f = {}, 0, []
    for c in l: f.append(c['f'] + at); at += len(c['p'])
    for k in l[0]:
        if k != 'f' and all(isinstance(c.get(k), np.ndarray) for c in l): o[k] = np.concatenate([c[k] for c in l])
    o['f'] = np.concatenate(f); return o
def pieces(c): n = len(c['p']); f = c['f']; return connected_components(coo_matrix((np.ones(len(f) * 2, np.int8), (np.r_[f[:, 0], f[:, 1]], np.r_[f[:, 1], f[:, 2]])), (n, n)), False)[1][f[:, 0]]
def welded(c, by=20):
    _, first, to = np.unique(np.round(c['p'] * by).astype(np.int64), axis=0, return_index=True, return_inverse=True); f = to.ravel()[c['f']]; f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]; o = {k: v[first] for k, v in c.items() if isinstance(v, np.ndarray) and k != 'f'}; o['f'] = f; return o
def slopes(p, f):
    n = np.zeros_like(p); k = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
    for c in range(3): np.add.at(n, f[:, c], k)
    return n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
def area(c): p, f = c['p'], c['f']; return np.linalg.norm(np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]]), axis=1).sum() / 2
def fewer(c, want, close=40):
    """The same shape with about so many triangles; its edges, where cloth ends, keep their line. Small tears are closed first."""
    p, f = c['p'], c['f']; w = int(want)
    # The quick way as far as it goes well, which leaves every edge as it was; then the careful one.
    if len(f) > 60000: p, f = fast_simplification.simplify(p.astype(np.float32), f.astype(np.int32), target_count=50000, agg=4)[:2]
    if len(f) > w:
        if close: q = mended(dict(p=p, f=f), close); p, f = q['p'], q['f']          # pymeshlab's own way of closing holes can go on for ever
        m = pymeshlab.MeshSet(verbose=False); m.add_mesh(pymeshlab.Mesh(p.astype(float), f.astype(np.int32)))
        m.meshing_decimation_quadric_edge_collapse(targetfacenum=w, selected=False, qualitythr=.4, preserveboundary=False, boundaryweight=1000., preservenormal=True, planarquadric=True, planarweight=.002); q = m.current_mesh(); p, f = q.vertex_matrix(), q.face_matrix().astype(np.int64)
    lab = pieces(dict(p=p, f=f)); many = np.bincount(lab); wide = np.bincount(lab, np.linalg.norm(np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]]), axis=1) / 2); f = f[(many[lab] > 6) | (wide[lab] > 250)] if many.max() > 6 else f; use, back = np.unique(f, return_inverse=True); p, f = p[use], back.reshape(-1, 3)
    n = slopes(p, f); d, i = cKDTree(c['p']).query(p, 8)
    # Where few triangles meet at a sharp fold a corner can be put far outside: it goes back to the nearest place there was.
    far = np.flatnonzero(d[:, 0] > 25) if len(c['p']) > 3000 else []
    if len(far): p[far] = c['p'][i[far, 0]]; n = slopes(p, f); d, i = cKDTree(c['p']).query(p, 8)
    near = (c['n'][i] * n[:, None]).sum(2) > .2; w = np.where(near, 1, .02) / (d + 1); w /= w.sum(1)[:, None]; W = np.zeros((len(p), 66)); np.add.at(W, (np.arange(len(p))[:, None, None], c['bone'][i]), c['share'][i] * w[:, :, None]); bone, share = four(W)
    if np.sign((c['n'][i] * n[:, None]).sum(2)).max(1).sum() < 0: n = -n; f = f[:, ::-1]
    return dict(p=p, f=f, n=n, bone=bone, share=share, kind=c['kind'][i[:, 0]])
def four(W): top = np.argsort(-W, 1)[:, :4]; s = np.take_along_axis(W, top, 1); return top, s / np.maximum(s.sum(1), 1e-9)[:, None]
def ways(n): i = np.arange(n) + .5; up = 1 - 2 * i / n; r = np.pi * (1 + 5 ** .5) * i; s = np.sqrt(1 - up * up); return np.stack([np.cos(r) * s, up, np.sin(r) * s], 1)
def casts(c): return RayMeshIntersector(trimesh.Trimesh(c['p'], c['f'], process=False))
def seen(c, all_, rays=40, both=True, low=-1.):
    """Which of its triangles can be seen from anywhere, or from no lower than `low`, with everything they have on."""
    p, f = c['p'], c['f']; m = p[f].mean(1); n = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]; on = np.zeros(len(f), bool)
    for d in (w for w in ways(rays) if w[1] > low):
        k = n @ d; q = np.flatnonzero(~on & (np.abs(k) > .06 if both else k > .06))
        if len(q): on[q] = ~all_.intersects_any(m[q] + n[q] * (np.sign(k[q]) * .06)[:, None] + d * .02, np.tile(d, (len(q), 1)))
    return on
def tucked(c, on, by, deep, within=7):
    """Those triangles and what is round them, `by` mm further; what is hidden goes in a little, more the further under it is, so that it never comes through what covers it."""
    o = grown(c, on, by); d = cKDTree(c['p'][np.unique(c['f'][on])]).query(o['p'])[0]; o['p'] = o['p'] - slopes(o['p'], o['f']) * (deep * np.clip((d - 1) / within, 0, 1))[:, None]; o['shown'] = cKDTree(c['p'][np.unique(c['f'][on])]); return o
def big(c, on, least):
    """Of those triangles, the patches of at least so many mm2: a speck that shows through is not meant to be seen."""
    if not on.any(): return on
    o = on.copy(); f = c['f'][on]; lab = pieces(dict(p=c['p'], f=f)); a = np.linalg.norm(np.cross(c['p'][f[:, 1]] - c['p'][f[:, 0]], c['p'][f[:, 2]] - c['p'][f[:, 0]]), axis=1) / 2; o[on] = np.bincount(lab, a)[lab] >= least; return o
def rim(c, hat=None):
    """Where a shape ends: its edges with one side only, as a tree to ask how far off they are. Where hair was cut away under a hat it does not end: it goes on in there."""
    e = np.sort(np.concatenate([c['f'][:, [0, 1]], c['f'][:, [1, 2]], c['f'][:, [2, 0]]]), axis=1); u, n = np.unique(e, axis=0, return_counts=True); at = c['p'][u[n == 1]].mean(1); at = at[cKDTree(np.concatenate([hat['p'], hat['p'][hat['f']].mean(1)])).query(at)[0] > 16] if hat is not None and len(at) else at; return cKDTree(at) if len(at) else None
def grown(c, on, by):
    """Those triangles and all that have a corner within `by` mm of one."""
    v = np.unique(c['f'][on]); near = cKDTree(c['p'][v]).query(c['p'], distance_upper_bound=by)[0] <= by if len(v) else np.zeros(len(c['p']), bool); return only(c, near[c['f']].any(1))

def uncovered(c, all_, others, least=.08):
    if not others: return c
    m = c['p'][c['f']].mean(1); n = np.cross(c['p'][c['f'][:, 1]] - c['p'][c['f'][:, 0]], c['p'][c['f'][:, 2]] - c['p'][c['f'][:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]; on = big(c, open_(c, all_) > least, 1500); way = np.where((slopes(c['p'], c['f'])[c['f'][:, 0]] * n).sum(1, keepdims=True) < 0, -n, n); o = join(others); ray = casts(o); i = ray.intersects_first(m + way * .05, way); d = np.linalg.norm(o['p'][o['f'][np.maximum(i, 0), 0]] - m, axis=1); under = (i >= 0) & (d < 90) & ~on
    if not under.any(): return c
    keep = big(c, ~under, 6000); 
    if not keep.any(): return None
    q = tucked(c, keep, 120, 12., 30); level = big(c, open_(c, all_, low=-.25) > .12, 1500); q['shown'] = cKDTree(c['p'][np.unique(c['f'][level])]) if level.any() else q['shown']; return q          # none of it shows

def mended(c, most, but=None):
    """Holes no wider than `most` mm are closed, each round its middle; but not one that ends on what `but` holds, as an arm does on a body."""
    f = c['f']; N = len(c['p']); d = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); key = np.sort(d, axis=1); _, back, k = np.unique(key[:, 0] * N + key[:, 1], return_inverse=True, return_counts=True); r = d[k[back] == 1]
    if not len(r): return c
    ids, at = np.unique(connected_components(coo_matrix((np.ones(len(r)), (r[:, 0], r[:, 1])), (N, N)), False)[1][r[:, 0]], return_inverse=True); p = c['p'][r].mean(1); lo = np.full((len(ids), 3), 1e9); hi = -lo; np.minimum.at(lo, at, p); np.maximum.at(hi, at, p); ok = (hi - lo).max(1) < most; many = np.bincount(at)
    if but is not None: ok &= np.bincount(at, but.query(p)[0] > 12) > many * .2
    mid = np.stack([np.bincount(at, p[:, a]) / many for a in range(3)], 1)
    # Thousands of triangles round one corner take for ever to make fewer: each 40 mm of a hole's edge has a middle of its own, all in one place.
    _, one, by = np.unique(np.column_stack([at, np.floor(p / 40)]).astype(np.int64), axis=0, return_index=True, return_inverse=True); by = by.ravel(); mid, ok, ids, at = mid[at[one]], ok[at[one]], one, by; first = np.zeros(len(ids), int); first[at] = r[:, 0]; new = np.full(len(ids), -1); new[ok] = np.arange(ok.sum()) + N; use = ok[at]
    o = {k_: np.concatenate([v, v[first[ok]]]) for k_, v in c.items() if isinstance(v, np.ndarray) and k_ != 'f'}; o['p'][N:] = mid[ok]; o['f'] = np.concatenate([f, np.column_stack([r[use][:, 1], r[use][:, 0], new[at[use]]])]); return o
def open_(c, all_, rays=48, low=-1.):
    """What part of all it could see, from no lower than `low`, each triangle does see."""
    p, f = c['p'], c['f']; m = p[f].mean(1); n = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]; got, full = np.zeros(len(f)), np.zeros(len(f)); m = m + n * 1.6
    for d in (w for w in ways(rays) if w[1] > low): i = np.flatnonzero(n @ d > .15); full[i] += 1; got[i] += ~all_.intersects_any(m[i], np.tile(d, (len(i), 1)))
    return got / np.maximum(full, 1)
def bare(c, hat, mid):
    """Hair without what a hat covers."""
    if not hat: return c
    d = c['p'] - mid; ray = casts(hat); on = ray.intersects_any(c['p'], d / np.linalg.norm(d, axis=1)[:, None]) | ray.intersects_any(c['p'], np.tile([0., 1., 0.], (len(d), 1))) & (cKDTree(hat['p'][hat['f']].mean(1)).query(c['p'])[0] < 8); return only(c, ~on[c['f']].all(1))
def cloth_of(c, all_, cell=3., thick=6.):
    """Knitted and gathered cloth comes with thousands of small cracks, and making it light would tear it at them. So it is made again as one skin round all of it, which has no cracks: the
    surface `thick` mm from it, drawn back in, and of that the cloth's own outer side."""
    low = c['p'].min(0) - 5 * cell; size = np.ceil((c['p'].max(0) - low) / cell).astype(int) + 6; box = np.zeros(size, bool); box[tuple(np.round((c['p'] - low) / cell).astype(int).T)] = True; near = np.argwhere(ndimage.binary_dilation(box, iterations=4)); m = c['p'][c['f']].mean(1); tree = cKDTree(np.concatenate([c['p'], m])); far = np.full(size, 4. * cell, np.float32); far[tuple(near.T)] = np.minimum(tree.query(near * cell + low, distance_upper_bound=4 * cell, workers=-1)[0], 4 * cell)
    v, f, _, _ = measure.marching_cubes(far, thick); v = v * cell + low; n = slopes(v, f); d = tree.query(v + n * 2., workers=-1)[0].mean()
    if d < thick: n = -n; f = f[:, ::-1]
    i = cKDTree(c['p']).query(v, 9, workers=-1)[1]; same = (c['n'][i].mean(1) * n).sum(1); o = dict(p=v - n * (thick - .4), n=n, f=f.astype(np.int64)); o.update({k: c[k][i[:, 0]] for k in ('bone', 'share', 'kind')}); m = same[o['f']].mean(1); some = np.random.default_rng(3).permutation(len(f))[:20000]; on = seen(dict(o, p=o['p'] + n * 1., f=o['f'][some]), all_, 12, False); m *= np.sign(m[some][on].sum()); o = only(o, (m > .05) | (open_(o, all_) > .27)); lab = pieces(o); many = np.bincount(lab); o = mended(only(o, many[lab] > 400), 70.)
    # Its edges came out in steps of a cell: they are drawn smooth along their own line.
    e = np.sort(np.concatenate([o['f'][:, [0, 1]], o['f'][:, [1, 2]], o['f'][:, [2, 0]]]), axis=1); u, k = np.unique(e, axis=0, return_counts=True); a, b = u[k == 1].T; N = len(o['p']); near = coo_matrix((np.ones(len(a) * 2), (np.r_[a, b], np.r_[b, a])), (N, N)).tocsr(); many = np.asarray(near.sum(1)).ravel(); e = np.flatnonzero(many)
    for _ in range(50): o['p'][e] += ((near @ o['p'])[e] / many[e][:, None] - o['p'][e]) * .6
    o['n'] = slopes(o['p'], o['f']); return o
def rounded(p, f, n, on, wide=44., most=6.5):
    """What is worn over a bust is held round by what is under it, a bra always being worn. Cloth let fall from one point there would stand out as a tent does from its pole: taken over `wide` mm, no place of the
    corners `on` stands more than `most` mm proud of the cloth about it. Gives where they go."""
    k = np.flatnonzero(on)
    if len(k) < 40: return p
    a = np.zeros(len(p)); g = np.linalg.norm(np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]]), axis=1); [np.add.at(a, f[:, j], g) for j in range(3)]; a, x, N = a[k] + 1e-6, p[k].copy(), n[k]; tree = cKDTree(x); m = tree.sparse_distance_matrix(tree, wide * 2, output_type='coo_matrix'); a_, b_, d = m.row, m.col, m.data
    weigh = lambda by, also=1.: coo_matrix((np.exp(-d * d / by ** 2) * a[b_] * also, (a_, b_)), m.shape).tocsr(); w, near = weigh(wide, (N[a_] * N[b_]).sum(1) > .1), weigh(wide * .5); each, all_ = np.asarray(w.sum(1)), np.asarray(near.sum(1)).ravel(); first = None
    for _ in range(40): h = ((x - w @ x / each) * N).sum(1); first = h.max() if first is None else first; go = near @ (h - most).clip(0) / all_; x -= N * go[:, None]
    say('rounded', len(k), 'corners: stood', round(float(first), 1), 'mm proud, now', round(float(h.max()), 1), 'moved', round(float(np.linalg.norm(x - p[k], axis=1).max()), 1)); o = p.copy(); o[k] = x; return o
def halved(c):
    """Each triangle as four, so that what is long and plain can bend."""
    f, N = c['f'], len(c['p']); e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1); u, back = np.unique(e, axis=0, return_inverse=True); a, b, d = back.reshape(3, -1) + N; o = {k: np.concatenate([v, (v[u[:, 0]] + v[u[:, 1]]) / 2 if k in ('p', 'n', 'rgb') else v[u[:, 0]]]) for k, v in c.items() if isinstance(v, np.ndarray) and k != 'f'}
    x, y, z = f.T; o['f'] = np.concatenate([np.column_stack(t) for t in ((x, a, d), (a, y, b), (d, b, z), (a, b, d))]); return o
ARMS = np.array([10 <= b < 64 and (b - 10) % 27 != 0 for b in range(66)])
def snug(l, on):
    """A long strap lies on what it is worn over: it is drawn in to it, but for the ends by its bag, and brought out wherever it went into it."""
    # A strap that goes under an arm lies on the side, not on the sleeve that hangs beside it.
    o = []; sleeve = (on['share'] * ARMS[on['bone']]).sum(1) > .4; on = only(on, ~sleeve[on['f']].any(1)) if sleeve.any() else on; tree = cKDTree(on['p']); casts_ = casts(on)
    for j, x in enumerate(l):
        long_ = np.linalg.norm(np.ptp(x['p'], axis=0)); x = dict(x)
        if long_ > 450 and area(x) / long_ < 330:
            while len(x['f']) < 3000: x = halved(x)
            others = [y['p'] for i, y in enumerate(l) if i != j and area(y) > 40000]; fade = np.clip(cKDTree(np.concatenate(others)).query(x['p'])[0] / 200, 0, 1) if others else np.ones(len(x['p'])); by = cKDTree(x['p']).query_ball_point(x['p'], 90); close_ = cKDTree(x['p']).query_ball_point(x['p'], 25)
            for _ in range(3): d, i = tree.query(x['p'], workers=-1); go = (on['p'][i] - x['p']) * (np.maximum(d - 9, 0) / np.maximum(d, 1e-6))[:, None]; go = np.stack([go[k].mean(0) for k in by]); x['p'] = x['p'] + go * fade[:, None]
            # Out of the body, over whatever is outermost there: an open shirt and what is under it are two heights, and the nearest cloth may be the inside of the shirt. What goes over a step does so in one line.
            for _ in range(4):
                out = x['p'] - np.stack([np.zeros(len(x['p'])), x['p'][:, 1].clip(800, 1330), np.zeros(len(x['p']))], 1); out /= np.linalg.norm(out, axis=1)[:, None]; hit, ray, _ = casts_.intersects_location(x['p'] + out * 45, -out, multiple_hits=False); rise = np.zeros(len(x['p'])); rise[ray] = 45 - np.linalg.norm(hit - (x['p'] + out * 45)[ray], axis=1) + 5; rise = rise.clip(0, 45)
                if rise.max() < .5: break
                high_ = np.array([rise[k].max() for k in close_]); x['p'] = x['p'] + out * np.array([high_[k].mean() for k in close_])[:, None]
        o.append(x)
    return o
def hatted(hair, hat, mid):
    """Hair goes under a hat: what stands out through it is brought in to just inside."""
    d = hair['p'] - mid; far = np.linalg.norm(d, axis=1); d = d / far[:, None]; ray = casts(hat); k = np.flatnonzero(hair['p'][:, 1] > hat['p'][:, 1].min() - 20); i = ray.intersects_first(np.tile(mid, (len(k), 1)), d[k]); on = i >= 0; k, i = k[on], i[on]
    t = hat['p'][hat['f'][i]]; n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); way = (n * d[k]).sum(1); reach = ((t[:, 0] - mid) * n).sum(1) / np.where(np.abs(way) < 1e-9, 1e-9, way); q = dict(hair); q['p'] = hair['p'].copy(); short = far[k] > reach - 13; q['p'][k[short]] = mid + d[k[short]] * (reach[short] - 13)[:, None]
    # A cap has an opening at the back, over its strap. Hair is seen in it, but is held in there as it is beside it.
    A, E = np.meshgrid(np.radians(np.arange(-180, 180, 4)), np.radians(np.arange(-16, 60, 4)), indexing='ij'); v = np.stack([np.cos(E) * np.cos(A), np.sin(E), np.cos(E) * np.sin(A)], -1).reshape(-1, 3); at, w, _ = ray.intersects_location(np.tile(mid, (len(v), 1)), v, multiple_hits=False); far_ = np.full(len(v), np.nan); far_[w] = np.linalg.norm(at - mid, axis=1); hit = np.isfinite(far_).reshape(A.shape)
    side = lambda h, by: np.logical_or.reduce([np.roll(h, by * t, 0) for t in range(1, 11)]); hole = ~hit & side(hit, 1) & side(hit, -1) & (np.cumsum(hit[:, ::-1], 1)[:, ::-1] > 0)
    if hole.any():
        near = cKDTree(v[w]); g = v[hole.ravel()]; o_ = np.flatnonzero(hair['p'][:, 1] > mid[1] - 60); a_ = d[o_]; d_, _ = cKDTree(g).query(a_); o_ = o_[d_ < .05]; _, j = near.query(d[o_], k=8); most = np.median(far_[w][j], axis=1) - 9; r = np.linalg.norm(q['p'][o_] - mid, axis=1); s_ = r > most; q['p'][o_[s_]] = mid + d[o_[s_]] * most[s_][:, None]; say('hair held in at the opening of a cap:', int(s_.sum()), 'corners')
    return q

# ---- how clothes hang ----
def borne(c, m): A = (c['share'][:, :, None, None] * m[c['bone']]).sum(1); return A, np.einsum('nij,nj->ni', A[:, :, :3], c['p']) + A[:, :, 3]
def eased(W, x, e, poses, may):
    """Who a garment's corners follow, so that no way of standing pulls two neighbours far apart: under an arm that goes up, one corner follows it and the next one the side, and the cloth between them would be drawn out as a
    wing. Where that happens they come to follow more alike, a little at a time. `x` is where they are in the first way, `e` who is joined to whom, `may` how freely each may change: what lies on a shoulder goes on following it, or it would come out."""
    a, b = e.T; n = len(x); near = coo_matrix((np.ones(len(e) * 2), (np.r_[a, b], np.r_[b, a])), (n, n)).tocsr(); many = np.maximum(np.asarray(near.sum(1)).ravel(), 1); rest = np.linalg.norm(x[a] - x[b], axis=1); W = W.copy()
    def far(l):
        bone, share = four(W); q = dict(bone=bone, share=share, p=x); A = (share[:, :, None, None] * poses[0][bone]).sum(1); q['p'] = np.linalg.solve(A[:, :, :3], (x - A[:, :, 3])[:, :, None])[:, :, 0]; o = []
        for m in l: y = borne(q, m)[1]; now = np.linalg.norm(y[a] - y[b], axis=1); o.append((now > 1.5 * rest) & (now > rest + 14))
        return o
    first = far(poses[1:]); worst = np.argsort([-o.sum() for o in first])[:6]; use = [poses[1 + i] for i in worst]; was = sum(o.sum() for o in first)
    if not was: return W
    for _ in range(60):
        bad = np.any(far(use), 0)
        if bad.sum() < 5: break
        on = np.zeros(n); on[a[bad]] = on[b[bad]] = 1; on = np.maximum(on, .6 * (near @ on > 0)); W += (near @ W / many[:, None] - W) * (.6 * on * may)[:, None]
    say('drawn out as they move:', int(was), 'edges, now', int(sum(o.sum() for o in far(poses[1:])))); return W
def skirted(W, x, f, tall):
    """A skirt hangs from the hips over both legs at once. Cut on the body, each corner of it followed the leg it was nearest, and as somebody walked it was drawn in between them like trousers. So across its width it goes over
    from the one leg to the other little by little, and it follows the shin less than a trouser leg does. `x`: as they stand."""
    lab = pieces(dict(p=x, f=f)); W = W.copy(); L, R = [16, 17, 18, 19, 20, 21], [43, 44, 45, 46, 47, 48]; zm = np.median(x[:, 2])
    for b in np.unique(lab):
        g = f[lab == b]; t = x[g]; z = t[:, :, 2] - zm; m = (z.min(1) < 0) & (z.max(1) > 0) & (np.abs(t[:, :, 1].mean(1) - .34 * tall) < .05 * tall); own = np.unique(g); low_ = [np.quantile(x[own[x[own, 2] * s_ > zm * s_ + 40], 1], .02) if (x[own, 2] * s_ > zm * s_ + 40).any() else 9e9 for s_ in (-1, 1)]; hem = max(low_) + .05 * tall; deep = (z.min(1) < 0) & (z.max(1) > 0) & (t[:, :, 1].min(1) < hem)          # trousers, and shorts, have nothing between the legs at their hems
        if m.sum() < 4 or np.ptp(t[m][:, :, 0].mean(1)) < 150 or deep.sum() < 4 or np.ptp(t[deep][:, :, 0].mean(1)) < 150: continue
        k = np.unique(g); k = k[x[k, 1] < .56 * tall]; low = np.clip((.56 * tall - x[k, 1]) / (.12 * tall), 0, 1); half = np.array([np.abs(x[k[np.abs(x[k, 1] - y) < 40], 2] - zm).max() for y in x[k, 1]]); s = np.clip((x[k, 2] - zm) / np.maximum(half, 60) * .5 + .5, 0, 1); s = s * s * (3 - 2 * s)
        legs = W[k][:, L + R].sum(1); shin = np.clip((.26 * tall - x[k, 1]) / (.10 * tall), 0, 1) * .45; new = np.zeros((len(k), 66)); keep = W[k].copy(); keep[:, L + R] = 0; new += keep
        for side, part in ((L, s), (R, 1 - s)): new[:, side[1]] += legs * part * (1 - shin) * .9; new[:, side[3]] += legs * part * shin * .9
        new[:, 0] += legs * .1; W[k] += (new - W[k]) * low[:, None]; say('a skirt,', len(k), 'corners')
    return W
def evened(x, f, turns=12):
    """Hems, cuffs and armholes in one line: made of fewer corners, an edge comes out as teeth. Each corner of it goes towards the middle of its two neighbours and a little back, so that the whole does not draw in."""
    g = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1); u, many = np.unique(g, axis=0, return_counts=True); a, b = u[many == 1].T; n = len(x); line = coo_matrix((np.ones(len(a) * 2), (np.r_[a, b], np.r_[b, a])), (n, n)).tocsr(); two = np.flatnonzero(np.asarray(line.sum(1)).ravel() == 2); y = x.copy()
    for i in range(turns * 2): y[two] += ((line @ y)[two] / 2 - y[two]) * (.5 if i % 2 == 0 else -.44)
    return y
def hung(c, on, skin, poses, gap=6.):
    """Clothes are cut on arms held out. Let down, a sleeve stands up from the shoulder like a puffed one and crumples under the arm. So what lies near the arms (of the corners `on`) is let fall while they stand: it may
    not stretch, it gives a little where it is pushed together, and it stays off the skin. Then it is taken back to where it was made. Changes c's places, slopes, bones and shares."""
    m = poses[0]; k = np.flatnonzero(on); _, first, to = np.unique(np.column_stack([np.round(c['p'][k] * 20).astype(np.int64), c['part'][k]]), axis=0, return_index=True, return_inverse=True); to = to.ravel(); back = np.full(len(on), -1); back[k] = to; f = back[c['f'][on[c['f']].all(1)]]; n = len(first)
    q = {a: c[a][k][first].copy() for a in ('p', 'n', 'bone', 'share')}; e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1); e = np.unique(e[e[:, 0] != e[:, 1]], axis=0); a, b = e.T; long_ = np.linalg.norm(q['p'][a] - q['p'][b], axis=1); near = coo_matrix((np.ones(len(e) * 2), (np.r_[a, b], np.r_[b, a])), (n, n)).tocsr(); many = np.maximum(np.asarray(near.sum(1)).ravel(), 1)
    # Where a sleeve meets the side, each corner follows the arm or the chest by whichever was nearer when it was cut. Here each follows much as its neighbours do.
    W = np.zeros((n, 66)); np.add.at(W, (np.arange(n)[:, None], q['bone']), q['share']); limb = np.array([10 <= i < 64 and (i - 10) % 27 in (0, 1, 2, 3) for i in range(66)]); upper = np.array([10 <= i < 64 and (i - 10) % 27 in (1, 2, 3) for i in range(66)]); arm = W[:, upper].sum(1)
    near_skin = cKDTree(skin['p']).query(q['p'], workers=-1); close = np.clip((24 - near_skin[0]) / 14, 0, 1)[:, None]; V = np.zeros((n, 66)); np.add.at(V, (np.arange(n)[:, None], skin['bone'][near_skin[1]]), skin['share'][near_skin[1]])
    for _ in range(3): V = (V + near @ V / many[:, None]) / 2
    if (arm > .6).mean() < .03:
        W = W * (1 - close) + V * close; q['bone'], q['share'] = four(W); x = evened(borne(q, m)[1], f); q['bone'], q['share'] = four(eased(skirted(W, x, f, skin['p'][:, 1].max()), x, e, poses, 1.)); A = borne(q, m)[0]; q['p'] = np.linalg.solve(A[:, :, :3], (x - A[:, :, 3])[:, :, None])[:, :, 0]
        for a_ in ('p', 'bone', 'share'): c[a_][k] = q[a_][to]
        return
    pit = ((arm > .04) & (arm < .96)).astype(float)
    for _ in range(4): pit = np.maximum(pit * .8, near @ pit / many)
    for _ in range(14): W += (near @ W / many[:, None] - W) * (np.clip(pit * 1.4, 0, 1) * .6)[:, None]
    W = W * (1 - close) + V * close; q['bone'], q['share'] = four(W); A, x = borne(q, m); _, body = borne(skin, m); way = np.einsum('nij,nj->ni', (skin['share'][:, :, None, None] * m[skin['bone']]).sum(1)[:, :, :3], skin['n']); way /= np.maximum(np.linalg.norm(way, axis=1), 1e-6)[:, None]; tree = cKDTree(body)
    free = np.clip(1.6 - cKDTree(x[arm > .3]).query(x)[0] / 90, 0, 1); high = np.quantile(x[:, 1], .995) - x[:, 1]; free *= np.clip((np.abs(x[:, 2] - np.median(x[:, 2])) - 105 + high * .35) / 70, 0, 1)
    # A collar stays round the neck, whatever its width: what is by the edge that goes round there is held.
    g = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1); u, sides = np.unique(g, axis=0, return_counts=True); edge = np.unique(u[sides == 1]); edge = edge[(high[edge] < 170) & (arm[edge] < .5) & (np.abs(x[edge, 2] - np.median(x[:, 2])) < 190)]
    if len(edge): free *= np.clip((cKDTree(x[edge]).query(x)[0] - 22) / 80, 0, 1)
    rest = x.copy(); a_, b_ = u[sides == 1].T; line = coo_matrix((np.ones(len(a_) * 2), (np.r_[a_, b_], np.r_[b_, a_])), (n, n)).tocsr(); two = np.flatnonzero(np.asarray(line.sum(1)).ravel() == 2)
    # Below the armpits, what lies on the body is kept off the body, and an arm that hangs beside it is kept outside it: held off whichever skin was nearest, a loose side came out through the arm.
    limb_ = (skin['share'] * upper[skin['bone']]).sum(1) > .5; own_ = np.flatnonzero(~limb_); body_tree = cKDTree(body[own_]); tops_ = np.quantile(body[limb_, 1], .998) if limb_.any() else 9e9; side = np.flatnonzero((arm < .35) & (free > 0) & (x[:, 1] < tops_ - 110)); zm = np.median(x[:, 2]); hand_ = np.array([10 <= i < 64 and (i - 10) % 27 > 3 for i in range(66)]); arms_ = body[limb_ & ((skin['share'] * hand_[skin['bone']]).sum(1) < .5)]; row = lambda y: ((y - body[:, 1].min()) / 15).astype(int); rows = row(body[:, 1]).max() + 2; within = np.full((2, rows), 1e4)
    for s_ in (0, 1): m_ = (arms_[:, 2] > zm) == bool(s_); np.minimum.at(within[s_], row(arms_[m_, 1]), np.abs(arms_[m_, 2] - zm)); within[s_] = ndimage.minimum_filter1d(within[s_], 5)
    span = (arms_[:, 0].min() - 15, arms_[:, 0].max() + 15) if len(arms_) else (0, 0)
    top_e = np.flatnonzero(((free[a] > 0) | (free[b] > 0)) & (np.minimum(x[a, 1], x[b, 1]) > tops_ - 130))
    def clear(at_=None):
        half = (x[a[top_e]] + x[b[top_e]]) / 2; at_ = tree.query(half, workers=-1)[1] if at_ is None else at_
        push = np.clip(3.5 - ((half - body[at_]) * way[at_]).sum(1), 0, 12)[:, None] * way[at_] * .7; s = np.zeros_like(x); np.add.at(s, a[top_e], push * (free[a[top_e]] > 0)[:, None]); np.add.at(s, b[top_e], push * (free[b[top_e]] > 0)[:, None])
        hit = np.bincount(np.r_[a[top_e], b[top_e]], np.r_[push.any(1), push.any(1)], n); x[:] += s / np.maximum(hit, 1)[:, None]; return at_
    for step in range(320):
        was = x.copy(); x[:, 1] -= .35 * free; mean = near @ x / many[:, None]; x += (mean - x) * (.06 * free)[:, None]
        for _ in range(4):
            d = x[b] - x[a]; l = np.linalg.norm(d, axis=1); off = l - long_; pull = np.where(off > 0, .9, .12) * off / np.maximum(l, 1e-6); w = free[a] + free[b]; g = d * (pull / np.maximum(w, 1e-6))[:, None]; g[w < 1e-3] = 0; s = np.zeros_like(x); np.add.at(s, a, g * free[a][:, None]); np.add.at(s, b, -g * free[b][:, None]); x += s / np.sqrt(many)[:, None]
        if step % 3 == 0 or step > 310: i = tree.query(x, workers=-1)[1]; i[side] = own_[body_tree.query(x[side], workers=-1)[1]]
        deep = gap - ((x - body[i]) * way[i]).sum(1); x += way[i] * (np.clip(deep, 0, 12) * (free > 0) * .7)[:, None]; x += (was - x) * ((.55 + .43 * np.clip((way[i, 1] - .3) / .3, 0, 1)) * (deep > -3) * free)[:, None]          # and what lies on the skin does not slide, least of all on top of a shoulder
        # A shoulder is round and the cloth is drawn in flat pieces: the middle of an edge stays off the skin too, or the shoulder comes out between corners that are both outside it.
        if step % 3 == 0 or step > 310: at_ = None
        at_ = clear(at_)
        z_ = x[side, 2] - zm; most_ = np.maximum(within[(z_ > 0).astype(int), row(x[side, 1]).clip(0, rows - 1)] - 5, 60); out_ = (np.abs(z_) > most_) & (x[side, 0] > span[0]) & (x[side, 0] < span[1]); x[side[out_], 2] = zm + np.sign(z_[out_]) * (np.abs(z_[out_]) - np.minimum(np.abs(z_[out_]) - most_[out_], 6))
    for _ in range(8): x[two] += ((line @ x)[two] / 2 - x[two]) * (.5 * np.clip(free[two] * 3, 0, 1))[:, None]          # a hem hangs in one line
    x = rest + (x - rest) * np.clip(free * 3, 0, 1)[:, None]; way_ = slopes(x, f); way_ *= np.sign((way_ * q['n']).sum(1))[:, None]; side_ = np.abs(x[:, 2] - np.median(x[:, 2])); x = rounded(x, f, way_, (arm < .3) & (high > 150) & (high < 480) & (side_ < 200) & (way_[:, 0] < -.1)); free = np.maximum(free, np.linalg.norm(x - rest, axis=1) > .5)
    x = evened(x, f)
    for _ in range(12 if len(top_e) else 0): clear()          # smoothing drew some of it in again
    q['bone'], q['share'] = four(eased(skirted(W, x, f, skin['p'][:, 1].max()), x, e, poses, np.where(x[:, 1] < tops_ - 110, 1., np.clip((((x - body[tree.query(x)[1]]) * way[tree.query(x)[1]]).sum(1) - 10) / 15, 0, 1)))); A = borne(q, m)[0]; q['p'] = np.linalg.solve(A[:, :, :3], (x - A[:, :, 3])[:, :, None])[:, :, 0]; new = slopes(q['p'], f); new *= np.sign((new * q['n']).sum(1))[:, None]; soft = np.clip(free * 3, 0, 1)[:, None]; new = q['n'] * (1 - soft) + new * soft; q['n'] = new / np.maximum(np.linalg.norm(new, axis=1), 1e-6)[:, None]
    say('hung', int((free > 0).sum()), 'of', n, 'corners, moved', round(float(np.linalg.norm(x - rest, axis=1)[free > .5].mean()), 1), 'mm')
    for a_ in ('p', 'n', 'bone', 'share'): c[a_][k] = q[a_][to]
def carried(c, was, on, top, m):
    """Straps go where the cloth under them went when it was let fall, and follow the same bones from then on, but for the arms': a raised arm would pull a strap out long. `m` is how they stood."""
    k, h = np.flatnonzero(on & ((c['share'] * ARMS[c['bone']]).sum(1) < .4)), np.flatnonzero(top)
    if not len(k) or not len(h): return
    d, i = cKDTree(was[k]).query(was[h], 6, workers=-1); w = 1 / (d + 2); w /= w.sum(1)[:, None]; A, now = borne({a: c[a][k] for a in ('p', 'bone', 'share')}, m); off = was[h] - (was[k][i] * w[..., None]).sum(1); there = (now[i] * w[..., None]).sum(1) + np.einsum('nij,nj->ni', (A[:, :, :3][i] * w[..., None, None]).sum(1), off)
    W, V = np.zeros((2, len(h), 66)); r = np.arange(len(h))[:, None]; np.add.at(V, (r, c['bone'][h]), c['share'][h]); np.add.at(W, (r[:, :, None], c['bone'][k][i]), c['share'][k][i] * w[..., None])
    arms = np.array([10 <= b < 64 and (b - 10) % 27 != 0 for b in range(66)]); W[:, arms] = 0; full = W.sum(1); near = (np.clip((45 - d[:, 0]) / 15, 0, 1) * (full > .02))[:, None]; W /= np.maximum(full, 1e-6)[:, None]
    _, old = borne({a: c[a][h] for a in ('p', 'bone', 'share')}, m); c['bone'][h], c['share'][h] = four(W * near + V * (1 - near)); A, _ = borne({a: c[a][h] for a in ('p', 'bone', 'share')}, m); to = there * near + old * (1 - near); c['p'][h] = np.linalg.solve(A[:, :, :3], (to - A[:, :, 3])[:, :, None])[:, :, 0]
BEHIND = {K_SKIN: 48., K_CLOTH: 24.}
def behind(c, o):
    """How many mm farther off than it is each corner is to be drawn. Skin, and what is worn beneath, can come through the clothes as somebody moves, for each follows the bones a little differently. A page
    that draws what was hidden so much farther off shows the clothes there all the same; and where an opening moves off it, it is still there to be seen."""
    far = np.zeros(len(c['p']))
    for j, q in enumerate(o):
        kind = int(q['kind'][0])
        if 'shown' in q and kind in BEHIND: k = np.flatnonzero(c['part'] == j); far[k] = np.clip((q['shown'].query(c['p'][k])[0] - 1) / 7, 0, 1) * BEHIND[kind]
    # So does what is worn beneath a hem: trousers under a shirt that hangs over them.
    wear = [np.flatnonzero(c['part'] == j) for j, q in enumerate(o) if int(q['kind'][0]) == K_CLOTH and q.get('falls')]
    for low in wear:
        for over in wear:
            t, h = c['p'][low, 1].max(), c['p'][over, 1]
            if h.max() > t + 100 and h.min() < t - 40: far[low] = np.maximum(far[low], 28 * np.clip((70 - cKDTree(c['p'][over]).query(c['p'][low])[0]) / 20, 0, 1))
    # Bare skin beside cloth, as at a neckline or a sleeve's end, goes back a little too: from below the chin on, it may be covered a moment later.
    worn = np.isin(c['part'], [j for j, q in enumerate(o) if int(q['kind'][0]) == K_CLOTH and q.get('falls')]); bare = np.isin(c['part'], [j for j, q in enumerate(o) if int(q['kind'][0]) == K_SKIN]) & (c['p'][:, 1] < c['p'][worn, 1].max() if worn.any() else False)
    if worn.any() and bare.any(): far[bare] = np.maximum(far[bare], 22 * np.clip((40 - cKDTree(c['p'][worn]).query(c['p'][bare])[0]) / 10, 0, 1))
    return far
def turned(v, a, b):
    """v, turned as a turns to b."""
    k = np.cross(a, b); c = (a * b).sum(1, keepdims=True); return v * c + np.cross(k, v) + k * (k * v).sum(1, keepdims=True) / np.maximum(1 + c, .05)

# ---- hair ----
HAIR_FAR = []
ENDS = []                              # of long hair: which way from the middle each low corner of its shape is, and how high
def cap_of(c, mid, head, whole=False):
    """What lies under the outer hairs, as one closed shape: as far out as they are thick. `locks` go over it."""
    curly = coiled(c); cell = 4.; low = np.floor(c['p'].min(0) / cell).astype(np.int64) - 5; size = np.floor(c['p'].max(0) / cell).astype(np.int64) - low + 6; box = np.zeros(size, np.float32); np.add.at(box, tuple((np.floor(c['p'] / cell).astype(np.int64) - low).T), 1); full = ndimage.gaussian_filter(np.minimum(box, 8), 1.7)
    v, f, _, _ = measure.marching_cubes(full, .9 if short_(c) or curly else 2.2); v = (v + low + .5) * cell; n = slopes(v, f)
    if (n * (v - mid)).sum(1).mean() < 0: f = f[:, ::-1]; n = -n
    if whole:          # for far off, where no lock goes over it and no hair can be told on the skin
        i = cKDTree(c['p']).query(v)[1]; j = cKDTree(c['p'][::7]).query(v, k=60)[1]; return dict(p=v, n=n, bone=c['bone'][i], share=c['share'][i], f=f, kind=np.full(len(v), 0), rgb=c['rgb'][::7][j].mean(1))
    d, i = cKDTree(head['p']).query(v); off = ((v - head['p'][i]) * head['n'][i]).sum(1); v = v if short_(c) else v - n * np.where(d > 25, 11, np.clip(off - 2, 0, 11))[:, None] * (.45 if curly else 1.); f = f[((off > .4) | (d > 25))[f].all(1)]          # what lies in the skin, or on it, is left to the picture of the skin
    lab = pieces(dict(p=v, f=f)); f = f[np.bincount(lab)[lab] > 300]; use, back = np.unique(f, return_inverse=True); v, f = v[use], back.reshape(-1, 3); n = slopes(v, f); i = cKDTree(c['p']).query(v)[1]; return dict(p=v, n=n, bone=c['bone'][i], share=c['share'][i], f=f, kind=np.full(len(v), 0))
def strands(c):
    """Each hair as its two edges' corners, one row after another: only its very first corner is never second or third in a triangle."""
    n = len(c['p']); on = np.zeros(n, bool); on[c['f'][:, 1]] = True; on[c['f'][:, 2]] = True; start = np.flatnonzero(~on); return start, np.r_[start[1:], n]
def lengths(c): start, end = strands(c); return start, end, np.linalg.norm(c['p'][end - 1] - c['p'][start], axis=1)
DEEP = .62                             # how much of its hairs' own lightness a mass of short or coiled hair shows, by eye beside the full hair
def short_(c): return np.median(lengths(c)[2]) < 22
def crooks(c):
    """Whether hairs run so crooked, half as long again as they reach, that they stand as one soft mass and no strip can follow them."""
    start, end, span = lengths(c); ratio = []
    for t in np.random.default_rng(3).permutation(len(start))[:300]:
        if end[t] - start[t] >= 6: j = np.arange(start[t], end[t] - 1, 2); line = (c['p'][j] + c['p'][j + 1]) / 2; ratio.append(np.linalg.norm(np.diff(line, axis=0), axis=1).sum() / max(span[t], 1))
    return np.median(ratio) if ratio else 1.
def coiled(c): return crooks(c) > 1.9 and not short_(c)
def crooked(c): return crooks(c) > 1.45
def tufts(c, cap, most, size=27., sunk=7.):
    """For coils: small leaves all over the mass, each with a picture of a tuft of them, leaning every way about straight out, so that the edge is soft from any side."""
    rng = np.random.default_rng(5); v, f = cap['p'], cap['f']; a, b, d = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]; big = np.linalg.norm(np.cross(b - a, d - a), axis=1); t = np.searchsorted(np.cumsum(big) / big.sum(), (np.arange(most * 6) + .5) / (most * 6)); w = rng.dirichlet((1, 1, 1), len(t)); at = a[t] * w[:, :1] + b[t] * w[:, 1:2] + d[t] * w[:, 2:]
    # As far apart from one another as they can be.
    pick = [0]; far = np.full(len(at), 1e9)
    for _ in range(most - 1): far = np.minimum(far, ((at - at[pick[-1]]) ** 2).sum(1)); pick.append(int(far.argmax()))
    at = at[pick]; i = cKDTree(v).query(at)[1]; out = cap['n'][i]; r_ = rng.normal(size=(most, 3)); r_ -= out * (r_ * out).sum(1)[:, None]; r_ /= np.linalg.norm(r_, axis=1)[:, None]; lean = np.radians(rng.uniform(15, 62, most))[:, None]; up = out * np.cos(lean) + r_ * np.sin(lean); side = np.cross(up, out); side /= np.linalg.norm(side, axis=1)[:, None]
    one = (size * rng.uniform(.75, 1.25, most))[:, None]; low = at - out * sunk - up * one * .25; col = rng.integers(0, STRIPS, most); n = np.arange(most); P = np.concatenate([low - side * one / 2, low + side * one / 2, low + up * one - side * one / 2, low + up * one + side * one / 2]); N = np.concatenate([out * 1.6 - side * .35, out * 1.6 + side * .35, out * 1.6 + up * .5 - side * .35, out * 1.6 + up * .5 + side * .35])
    U = np.concatenate([np.column_stack([(col + e) / STRIPS, np.full(most, h)]) for h in (0., 1.) for e in (.04, .96)]); F = np.concatenate([np.column_stack([n, n + most, n + 2 * most]), np.column_stack([n + 2 * most, n + most, n + 3 * most])]); return dict(p=P, n=N / np.linalg.norm(N, axis=1)[:, None], f=F, bone=np.tile(cap['bone'][i], (4, 1)), share=np.tile(cap['share'][i], (4, 1)), kind=np.zeros(4 * most, int), swatch=U)
def locks(c, mid, most, wide):
    """Hairs standing for those beside them, each a strip that wears a picture of many (`STRIPS` of them along the top of the picture). They are chosen so that no part of the head is without."""
    start, end, size = lengths(c); ok = np.flatnonzero((end - start >= 6) & (size > 14)); rng = np.random.default_rng(5)
    if len(ok) < 200: return None
    long_ = np.median(size[ok]); want = int(np.clip(most * (.45 + long_ / 260), 260, most)); ok = ok[np.sort(rng.permutation(len(ok))[:want * 14])]
    # Far apart by where they lie halfway: the next is always the one farthest from those there are.
    tip = c['p'][end[ok] - 1]; root = c['p'][start[ok]]; at = np.column_stack([root * .5, tip]); far = np.full(len(ok), 1e9); pick = [0]
    for _ in range(min(want, len(ok)) - 1): far = np.minimum(far, ((at - at[pick[-1]]) ** 2).sum(1)); pick.append(int(far.argmax()))
    P, N, F, B, S, U, at_ = [], [], [], [], [], [], 0
    for t in ok[pick]:
        j = np.arange(start[t], end[t]); m = len(j) // 2; line = (c['p'][j[0:2 * m:2]] + c['p'][j[1:2 * m:2]]) / 2; far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
        k = int(np.clip(np.ceil(far[-1] / 34), 2, 6)); s = np.linspace(0, far[-1], k + 1); q = np.column_stack([np.interp(s, far, line[:, a]) for a in range(3)]); way = np.gradient(q, axis=0); way /= np.maximum(np.linalg.norm(way, axis=1), 1e-6)[:, None]; out = q - np.column_stack([np.full(k + 1, mid[0]), np.minimum(q[:, 1], mid[1]), np.full(k + 1, mid[2])]); out /= np.linalg.norm(out, axis=1)[:, None]; side = np.cross(way, out); side /= np.maximum(np.linalg.norm(side, axis=1), 1e-6)[:, None]; side[1:] *= np.sign((side[1:] * side[:-1]).sum(1))[:, None]; up = np.cross(side, way); up *= np.sign((up * (q - mid)).sum(1))[:, None]
        w = wide * rng.uniform(.7, 1.3) / 2 * np.linspace(1, .55, k + 1)[:, None]; q = q + up * rng.uniform(-1, 2.); P += [q - side * w, q + side * w]; N += [out - side * .35, out + side * .35]; a = np.arange(k) + at_; b = a + k + 1; F += [np.column_stack([a, a + 1, b]), np.column_stack([b, a + 1, b + 1])]; g = j[np.minimum(np.interp(s, far, np.arange(m)).astype(int), m - 1) * 2]; B += [c['bone'][g]] * 2; S += [c['share'][g]] * 2; at_ += 2 * (k + 1); col = rng.integers(0, STRIPS); v = np.linspace(0, 1, k + 1); U += [np.column_stack([np.full(k + 1, (col + .04) / STRIPS), v]), np.column_stack([np.full(k + 1, (col + .96) / STRIPS), v])]
    n = np.concatenate(N); return dict(p=np.concatenate(P), n=n / np.linalg.norm(n, axis=1)[:, None], f=np.concatenate(F), bone=np.concatenate(B), share=np.concatenate(S), kind=np.zeros(at_, int), swatch=np.concatenate(U))

# ---- the picture ----
def points(uv, f, side):
    """Every point of the picture that lies in a triangle: where it is, in which, and how much of each corner."""
    X, Y, T, A = [], [], [], []; t = uv[f] * side - .5
    for k, q in enumerate(t):
        x0, y0 = np.floor(q.min(0) - .5).astype(int); x1, y1 = np.ceil(q.max(0) + .5).astype(int); x, y = np.meshgrid(np.arange(max(x0, 0), min(x1, side - 1) + 1), np.arange(max(y0, 0), min(y1, side - 1) + 1)); x, y = x.ravel(), y.ravel(); a, b, c = q; d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(d) < 1e-9: continue
        u = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])) / d; v = ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / d; e = .6 * np.sqrt(((b - a) ** 2).sum() + ((c - a) ** 2).sum()) / max(abs(d), .3); e = min(e, .5); ok = (u >= -e) & (v >= -e) & (u + v <= 1 + e); X.append(x[ok]); Y.append(y[ok]); T.append(np.full(ok.sum(), k)); w = np.stack([1 - u - v, u, v], 1)[ok].clip(0, 1); A.append(w / w.sum(1)[:, None])
    return np.concatenate(X), np.concatenate(Y), np.concatenate(T), np.concatenate(A)
def struck(high, rays, p, n, out, deep):
    """What lies first along each slope from outside in: its colour and way, and whether anything did."""
    o = p + n * out; i = rays.intersects_first(o, -n); ok = i >= 0; f = high['f'][np.where(ok, i, 0)]; t = high['p'][f]; N = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); den = -(N * n).sum(1); k = ((t[:, 0] - o) * N).sum(1) / np.where(np.abs(den) < 1e-12, 1e-12, den); ok &= (k >= 0) & (k < out + deep)
    q = o - n * k[:, None]; e0, e1, e2 = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0], q - t[:, 0]; a, b, c, d, e = (e0 * e0).sum(1), (e0 * e1).sum(1), (e1 * e1).sum(1), (e2 * e0).sum(1), (e2 * e1).sum(1); z = np.maximum(a * c - b * b, 1e-12); v, w = ((c * d - b * e) / z).clip(0, 1), ((a * e - b * d) / z).clip(0, 1); W = np.stack([(1 - v - w).clip(0, 1), v, w], 1)
    rgb = (high['rgb'][f] * W[..., None]).sum(1); which = high['kind'][f][np.arange(len(f)), W.argmax(1)]; m = (high['n'][f] * W[..., None]).sum(1); m /= np.maximum(np.linalg.norm(m, axis=1), 1e-9)[:, None]; turn = (m * n).sum(1) < 0; m[turn] *= -1; return ok, rgb, m, q, which
def lit(all_, q, n, rays=32, far=260.):
    """How much of the sky each place sees past everything near it, more from above."""
    got, full = np.zeros(len(q)), np.zeros(len(q)); o = q + n * 3.
    for d in ways(rays * 2):
        k = n @ d; w = np.where(k > .05, k * (1 + .5 * d[1]), 0); i = np.flatnonzero(w > 0); hit = all_.intersects_any(o[i], np.tile(d, (len(i), 1))); full += w; got[i] += w[i] * ~hit
    return got / np.maximum(full, 1e-6)

# ---- one person ----
def under_shirts(sewn, lab, level):
    """A waistband that has come out through the shirt worn over it goes back inside: what lies above the shirt's hem is brought to just within the shirt, all the way round. Of a shirt tucked in, or of a dress, nothing changes."""
    many = np.bincount(lab); own = [np.unique(sewn['f'][lab == b]) for b in np.flatnonzero(many >= 6000)]; bits = [np.unique(sewn['f'][lab == b]) for b in np.flatnonzero((many > 300) & (many < 6000))]; l = [dict(p=sewn['p'][k]) for k in own]; o = dict(sewn); o['p'] = sewn['p'].copy()
    for low, its in zip(l, own):
        top, foot = low['p'][:, 1].max(), low['p'][:, 1].min()
        # A strip of the band that is not sewn to the rest goes where the band goes.
        loose = [q for q in bits if top - 70 < sewn['p'][q, 1].min() and sewn['p'][q, 1].max() < top + 15]
        if loose: its = np.concatenate([its] + loose); low['p'] = o['p'][its]
        if not (.5 * level < top < .8 * level and foot < .5 * level): continue
        for over in l:
            q = over['p']; q = q[(q[:, 1] < top + 30) & (q[:, 1] > .4 * level)]
            if over is low or over['p'][:, 1].max() < top + 100 or len(q) < 500: continue
            waist = low['p'][low['p'][:, 1] > top - 40]; mid = (np.quantile(waist[:, [0, 2]], .02, axis=0) + np.quantile(waist[:, [0, 2]], .98, axis=0)) / 2; turn = lambda v: ((np.arctan2(v[:, 2] - mid[1], v[:, 0] - mid[0]) / np.pi + 1) * 48).astype(int) % 96; out = lambda v: np.hypot(v[:, 0] - mid[0], v[:, 2] - mid[1]); rows = int((top + 40 - .4 * level) / 6) + 1; row = lambda v: ((v[:, 1] - .4 * level) / 6).astype(int)
            hem = np.full(96, 9e9); np.minimum.at(hem, turn(q), q[:, 1]); near = np.full((96, rows), 9e9); np.minimum.at(near, (turn(q), row(q)), out(q)); p = low['p'].copy(); r, a = out(p), turn(p)
            # Is it worn outside? Then at its hem it is the outer of the two.
            at = np.flatnonzero(hem < 9e8); inner = [np.median(r[(a == k) & (np.abs(p[:, 1] - hem[k] - 8) < 12)]) if ((a == k) & (np.abs(p[:, 1] - hem[k] - 8) < 12)).any() else np.nan for k in at]; edge = [np.median(out(q)[(turn(q) == k) & (q[:, 1] < hem[k] + 20)]) for k in at]
            if len(at) < 30 or not np.nanmean(np.array(edge) > np.array(inner)) > .6: continue
            near = np.where(near > 8e8, 9e9, near); near = ndimage.minimum_filter(near, (3, 3), mode=('wrap', 'nearest')); k = np.flatnonzero((p[:, 1] > hem[a] + 5) & (hem[a] < 9e8)); most = near[a[k], row(p[k]).clip(0, rows - 1)] - 4; deep = np.clip((p[k, 1] - hem[a[k]] - 5) / 9, 0, 1) * np.clip(r[k] - most, 0, 70); on = deep > .1
            if not on.any(): continue
            k, deep = k[on], deep[on]; way = (p[k][:, [0, 2]] - mid) / r[k][:, None]; p[k[:, None], [0, 2]] -= way * deep[:, None]; low['p'] = p; o['p'][its] = p; say('waistband under a shirt:', len(k), 'corners, at most', round(float(deep.max()), 1), 'mm')
    return o
def calmed(c, lab):
    """Stripes finer than the corners they are painted at come out as a noise of dark and light, with rings in it that nobody wove. A garment painted so takes what its stripes come to together, as they look from a few steps off."""
    f = c['f']; tone = np.sqrt(c['rgb'].mean(1)); many = np.bincount(lab); rgb = c['rgb'].copy()
    for b in np.flatnonzero(many >= 6000):
        g = f[lab == b]; k, at = np.unique(g, return_inverse=True); at = at.reshape(-1, 3); step = np.abs(tone[g[:, 0]] - tone[g[:, 1]]).mean()
        if step < .03 or step < .35 * tone[k].std(): continue
        i, j = np.concatenate([at[:, [0, 1]], at[:, [1, 2]], at[:, [2, 0]]]).T; n = len(k); W = coo_matrix((np.ones(2 * len(i)), (np.r_[i, j], np.r_[j, i])), (n, n)).tocsr(); W.data[:] = 1.; all_ = np.asarray(W.sum(1)).ravel()[:, None]; x = rgb[k]
        for _ in range(60): x = x * .3 + (W @ x) / all_ * .7
        rgb[k] = np.median(x, 0) + (x - np.median(x, 0)) * .12; say('stripes finer than their corners:', n, 'corners')
    return dict(c, rgb=rgb)
def laid(parts, cloth, near=11000, pose=None):
    eyes = [c for c in parts if c['of'] == EYEBALL]; balls = join(eyes); level = (balls['p'][:, 1].min() + balls['p'][:, 1].max()) / 2; mid = np.array([balls['p'][:, 0].mean() + 78, level + 22, (balls['p'][:, 2].min() + balls['p'][:, 2].max()) / 2])
    hair = [c for c in parts if c['of'] == HAIR]; mane = [c for c in hair if c['p'][:, 1].max() > level + 45]; face_ = [c for c in hair if c['p'][:, 1].max() <= level + 45]; skins = [c for c in parts if c['of'] == SKIN]; nails = [c for c in parts if c['of'] == NAIL]; heads = [c for c in skins if c['p'][:, 1].max() > level + 40]; limbs = [c for c in skins if c['p'][:, 1].max() <= level + 40]; shod = [c for c in parts if c['of'] in (RUBBER, PLAIN)]; socks = [c for c in parts if c['of'] in (SOCK, CLOTH)]; teeth = [c for c in parts if c['of'] == TOOTH]
    # Panels sewn together are one sheet, or they would come apart when they hang. Buttons and stitching that lie on a sheet go into its picture; straps, hats, bags and glasses have a shape of their own.
    sewn = welded(cloth); lab = pieces(sewn); sewn = calmed(sewn, lab); cloth = sewn = under_shirts(sewn, lab, level); many = np.bincount(lab); sheets = [only(sewn, lab == b) for b in np.flatnonzero(many >= 6000)]; rest = [only(sewn, lab == b) for b in np.flatnonzero((many > 0) & (many < 6000))]; near_by = cKDTree(np.concatenate([x['p'] for x in sheets])); off_ = [np.mean(near_by.query(x['p'])[0]) for x in rest]; hard = [x for x, d in zip(rest, off_) if d > 8. or area(x) > 5000 and not (np.ptp(x['p'][:, 1]) < 28 and x['p'][:, 1].max() < .75 * level)]; hats = [x for x in hard if x['p'][:, 1].mean() > level + 25 or x['p'][:, 1].mean() > level - 10 and area(x) > 20000]
    if hats and mane: mane = [hatted(c, join(hats), mid) for c in mane]; hair = mane + face_
    hard_ = hard = [x for x in hard if not any(x is y for y in hats)]; hats_ = hats; hats = [x for x in hats if area(x) > 2500 and np.ptp(x['p'][:, 2]) > 60] and join(hats)
    say('sheets', [len(x['f']) for x in sheets], 'other things', len(hard))
    solid = join([dict(c, kind=np.zeros(len(c['p']), int)) for c in skins + shod + socks + eyes] + [cloth]); all_ = casts(solid); o = []
    def put(c, want, kind, high, out, deep, scale=1., close=40):
        if c is None or not len(c['f']): return False
        q = fewer(c, want, close); q['kind'] = np.full(len(q['p']), kind); q.update(high=high, out=out, deep=deep, scale=scale)
        if 'shown' in c: q['shown'] = c['shown']
        q['p'] = q['p'] + q['n'] * (2. if high in ('cloth', 'shoe', 'shod') else 0.); o.append(q); return True
    # What hides what is asked of the clothes as they will be drawn: through the cracks in the cloth as it came, all would seem to be seen.
    skins_ = [cloth_of(c, all_) for c in sheets]; hard = join(snug(hard, join(skins_))) if hard else None; as_worn = [dict(c, rgb=np.zeros((len(c['p']), 3))) for c in skins_]; bare_ = lambda c: {k: c[k] for k in ('p', 'f')}; solid_ = lambda: casts(join([bare_(c) for c in skins + shod + socks + eyes + as_worn + ([hard] if hard else []) + ([hats] if hats else [])])); all_ = solid_()
    # What a body wears of its own comes out here and there round the edges of what is worn over it. Unless a good part of it is meant to be seen, only what lies well inside is kept.
    inner = []
    for c in [c for c in socks if c['p'][:, 1].max() > level * .5]:
        q = welded(c); on = open_(q, all_) > .08; big_ = np.linalg.norm(np.cross(q['p'][q['f'][:, 1]] - q['p'][q['f'][:, 0]], q['p'][q['f'][:, 2]] - q['p'][q['f'][:, 0]]), axis=1); part_ = float(big_[on].sum() / big_.sum()); say('own clothes, of which is seen', round(part_, 2))
        if part_ > .3: continue
        socks = [x for x in socks if x is not c]; d = cKDTree(q['p'][q['f'][on]].mean(1)).query(q['p'])[0] if on.any() else np.full(len(q['p']), 1e3); keep = (d > 90)[q['f']].all(1)
        if keep.sum() > 50: inner.append(only(q, keep))
    if len(inner) or len(socks) < len([c for c in parts if c['of'] in (SOCK, CLOTH)]): all_ = solid_()
    skin_high = join(heads + limbs + nails); A = [area(x) for x in sheets]; share = near / 9000.
    neck_ = None
    for c in heads:
        c = welded(c); on = seen(c, all_, both=False); q = tucked(c, on, 10, 14., 8) if hats else grown(c, on, 8); low_ = q['p'][:, 1] < q['p'][:, 1].min() + 45; e = rim(q); d = e.query(q['p'])[0] if e else np.full(len(q['p']), 99.); q['p'] = q['p'] - slopes(q['p'], q['f']) * (4 * np.clip(1 - d / 14, 0, 1) * low_)[:, None]; neck_ = q['p'][low_ & (d < 12)]          # where it ends on the neck it goes in, so that no step is seen
        put(q, 4400 * share, K_SKIN, 'skin', 3., 6., 2.8)
    top_ = cKDTree(join(heads)['p'])
    # An arm is a sleeve of its own over the shoulder's end, and made light by itself it would leave a step there. So the body and its arms are made again as one skin, as a garment is.
    arms_ = [x for x in limbs if np.abs(x['p'][:, 2]).min() > 150 and np.ptp(np.abs(x['p'][:, 2])) > 250]; body_ = [x for x in limbs if np.ptp(x['p'][:, 1]) > 700]; one_ = cloth_of(welded(join(body_ + arms_)), all_) if body_ and arms_ else None; made_ = [one_] + [x for x in limbs if not any(x is y for y in body_ + arms_)] if one_ else limbs
    for was in made_:
        c = was
        # A body comes without what its clothes lie on. Such holes are closed: what is by an opening may be seen as an arm goes up.
        c = mended(welded(c), 1e5, cKDTree(np.concatenate([x['p'][::5] for x in skins if not any(x is y for y in [was] + body_ + arms_)]))) if np.ptp(c['p'][:, 1]) > 700 else welded(c)
        level_ = open_(c, all_, low=-.25) > .12; see = open_(c, all_); s = big(c, see > .08, 900); f_ = c['f'][s]; lab = pieces(dict(p=c['p'], f=f_)); most = np.zeros(lab.max() + 1 if len(lab) else 1); np.maximum.at(most, lab, see[s]); s[np.flatnonzero(s)[most[lab] < .3]] = False; d, i = top_.query(c['p']); under = ((d < 7) & (cKDTree(neck_).query(c['p'])[0] > 6 if neck_ is not None and len(neck_) else True))[c['f']].all(1); s &= ~under
        if s.sum() < 50: continue
        o_ = cKDTree(c['p'][np.unique(c['f'][s & level_])]) if (s & level_).any() else None; c = tucked(c, s, 190 if was is one_ else 80, 14., 30); c['shown'] = o_ or c['shown'];          # a sleeve rides up as an elbow bends: the arm goes on well inside it
        hand = np.isin(c['bone'][:, 0], range(14, 37)).mean() > .5 or c['p'][:, 1].min() > level * .5 and len(limbs) > 3 and np.ptp(c['p'][:, 2]) < 200; put(c, (650 if hand else np.clip(2700 * area(c) / 1e6, 700, 2700) if was is one_ else 2700 if np.ptp(c['p'][:, 1]) > 700 else 420) * share, K_SKIN, 'skin', 3. if hand else 9., 6., 1.3 if hand else 1.); o[-1]['trunk'] = was is one_ or np.ptp(c['p'][:, 1]) > 700
    say('skin')
    trim = [x for x in rest if not any(x is y for y in hard_) and not any(x is y for y in hats_)]; own = {}
    for c, a, made in zip(sheets, A, skins_):
        # Only what lies under another garment is left out: a fold that is hidden now may open when an arm is raised.
        if not put(uncovered(made, all_, [x for x in skins_ if x is not made]), max(1.3 * 4300 * share * a / sum(A), 150), K_CLOTH, 'cloth', 7., 16., close=0): continue
        # What was cut off from the rest, under an arm mostly, would hang there as a scrap.
        v_, at_ = np.unique(np.round(o[-1]['p'] * 4).astype(np.int64), axis=0, return_inverse=True); lab = pieces(dict(p=v_, f=at_.ravel()[o[-1]['f']])); many = np.bincount(lab)
        if many.max() > .8 * len(lab): o[-1] = {**o[-1], **only(o[-1], many[lab] > .03 * len(lab))}
        o[-1]['falls'] = True; at = cKDTree(c['p']); own[len(own)] = join([c] + [x for x in trim if np.mean(at.query(x['p'])[0]) < 6]); o[-1]['high'] = f'cloth{len(own) - 1}'
    if hard is not None:
        # Glasses and earrings have few triangles of their own and are looked at from near: they keep them. Shared out with a bag and its strap, a round lens came to four corners.
        lab = pieces(hard); up_ = np.bincount(lab, hard['p'][hard['f'][:, 0], 1]) / np.maximum(np.bincount(lab), 1) > level - 90; fine = up_[lab]
        if fine.any(): put(only(hard, fine), 1200 * share, K_HARD, 'cloth_hard', 4., 5., 2., 0)
        if not fine.all(): bag_ = only(hard, ~fine); put(grown(bag_, seen(bag_, all_), 25), 1500 * share, K_HARD, 'cloth_hard', 4., 5., 1.3)
        q = o[-1]; low_ = q['p'][:, 1] < level - 90
        if low_.any():
            # A strap lies on what it is worn over and goes where that goes; the bag on it goes as one, with the hips or the back it hangs by.
            on_ = join(sheets); d, i = cKDTree(on_['p']).query(q['p'], workers=-1); W = np.zeros((len(d), 66)); np.add.at(W, (np.arange(len(d))[:, None], on_['bone'][i]), on_['share'][i]); arms = np.array([10 <= b < 64 and (b - 10) % 27 not in (0,) for b in range(66)]); W[:, arms] = 0; W += 1e-6 * np.isin(np.arange(66), on_['bone'][i[low_]][:, 0]) ; W /= W.sum(1)[:, None]; far = low_ & (d > 30)
            if far.any(): t = np.clip((d - 20) / 30, 0, 1)[:, None]; W = W * (1 - t) + W[far].mean(0) * t
            b, w = four(W); q['bone'][low_], q['share'][low_] = b[low_], w[low_]; q['p'][low_] += q['n'][low_] * 2.
    if hats: put(only(hats, seen(hats, all_)), 1500 * share, K_CLOTH, 'cloth', 2., 3., 1.3)
    for c in shod: put(c, 420 * share, K_SHOE, 'shod', 5., 9.)          # its colours come from the shoe alone, or a hem that brushes it leaves its own there
    for c in inner: put(dict(c, p=c['p'] - slopes(c['p'], c['f']) * 16, shown=cKDTree([[0., -1e4, 0.]])), 160 * share, K_CLOTH, 'shoe', 4., 8.)
    for c in socks:
        c = welded(c)
        if c['p'][:, 1].max() > level * .5: put(uncovered(c, all_, sheets, .16), 520 * share, K_CLOTH, 'shoe', 4., 8.)          # what the body wears under its outfit
        else: put(grown(c, seen(c, all_), 15), 130 * share, K_CLOTH, 'shoe', 4., 8.)
    for c in eyes:
        c = welded(c); ahead = only(c, seen(c, all_, both=False)); q = grown(c, seen(c, all_, both=False), 3)
        put(q, 180 * share, K_EYE, 'eye', .5, 1., 4.4)
    for c in teeth: put(c, 60, K_HARD, 'tooth', 1., 2.)
    if mane: m = join(mane); top = join([welded(c) for c in heads]); put(bare(cap_of(m, mid, top), hats, mid), 900 * share, K_HAIR, 'hair', 9., 16., 1.5)
    if mane and not short_(m):
        # Hair combed flat lies two millimetres off the crown, and in few triangles it would go in and out of the scalp, which then looks bald.
        q = o[-1]; h_ = join(heads); e = rim(q); d, i = cKDTree(h_['p']).query(q['p']); over_c = ((q['p'] - h_['p'][i]) * h_['n'][i]).sum(1); crown_ = (d < 15) & (q['p'][:, 1] > level + 30) & ((e.query(q['p'])[0] > 9) if e else True); q['p'][crown_] += h_['n'][i[crown_]] * (6 - over_c[crown_]).clip(0)[:, None]; lower_ = q['p'][:, 1] < level - 60; ENDS[:] = [np.arctan2(q['p'][lower_, 2] - mid[2], q['p'][lower_, 0] - mid[0]), q['p'][lower_, 1]]
    # A long trouser leg ends in the shoe it falls on. Whatever of it lies at the shoe's skin or in it goes deeper in and is carried by the foot, or it comes out again in shreds.
    feet_ = [q for q in o if q['kind'] is not None and np.all(q['kind'] == K_SHOE)]
    if feet_:
        s_ = join([{k_: q[k_] for k_ in ('p', 'f', 'bone', 'share')} for q in feet_]); of_ = cKDTree(s_['p']); t_ = s_['p'][s_['f']]; n_ = np.cross(t_[:, 1] - t_[:, 0], t_[:, 2] - t_[:, 0]); n_ /= np.maximum(np.linalg.norm(n_, axis=1), 1e-9)[:, None]; W_ = np.array([[a_, b_, 8 - a_ - b_] for a_ in range(9) for b_ in range(9 - a_)]) / 8; at_ = np.einsum('wk,tkj->twj', W_, t_).reshape(-1, 3); n_ = np.repeat(n_, len(W_), 0); tree_ = cKDTree(at_)
        for q in o:
            if not str(q['high']).startswith('cloth') or q['high'] == 'cloth_hard': continue
            d_, i_ = tree_.query(q['p'], distance_upper_bound=40); k_ = np.flatnonzero(np.isfinite(d_)); s2 = ((q['p'][k_] - at_[i_[k_]]) * n_[i_[k_]]).sum(1); toe_ = (q['p'][k_, 0] - s_['p'][:, 0].min()) < .62 * np.ptp(s_['p'][:, 0]); in_ = (s2 < np.where(toe_, 16, 3)) & (d_[k_] < 25)
            if in_.any(): q['p'][k_[in_]] -= n_[i_[k_[in_]]] * np.clip(s2[in_] + 11, 0, 27)[:, None]; w_ = of_.query(q['p'][k_[in_]])[1]; q['bone'][k_[in_]] = s_['bone'][w_]; q['share'][k_[in_]] = s_['share'][w_]; say('cloth tucked into a shoe:', int(in_.sum()), 'corners')
    rim_ = rim(o[-1], hats or None) if mane else None; HAIR_FAR[:] = [bare(cap_of(m, mid, top, True), hats, mid)] if mane else []
    say('made light', [len(q['f']) for q in o])
    # one picture for all of it
    p = np.concatenate([q['p'] * q['scale'] for q in o]); at = np.cumsum([0] + [len(q['p']) for q in o]); f = np.concatenate([q['f'] + k for q, k in zip(o, at)]); atlas = xatlas.Atlas(); atlas.add_mesh(p.astype(np.float32), f.astype(np.uint32), np.concatenate([q['n'] for q in o]).astype(np.float32)); a, b = xatlas.ChartOptions(), xatlas.PackOptions(); a.max_iterations = 2; a.normal_deviation_weight = .6; a.normal_seam_weight = .5; a.roundness_weight = .005; a.straightness_weight = 1.; a.max_cost = 24.; b.resolution = SIDE - 48; b.padding = 3; b.bilinear = True; b.create_image = False; atlas.generate(a, b)
    say('atlas', atlas.width, atlas.height, 'pages', atlas.atlas_count, 'charts', atlas.chart_count, 'full', round(float(atlas.utilization), 2)); to, tri, uv = atlas[0]; whole = max(atlas.width, atlas.height); uv = uv * np.array([atlas.width, atlas.height]) / whole * ((SIDE - 48) / SIDE); uv[:, 1] += 48 / SIDE          # the top strip is kept for single locks of hair
    of = np.searchsorted(at, to, 'right') - 1; c = {k: np.concatenate([q[k] for q in o])[to] for k in ('p', 'n', 'bone', 'share', 'kind')}; c['part'] = of; c.update(uv=uv.astype(np.float32), f=tri.astype(np.int64)); part = of[c['f'][:, 0]]; c['under'] = behind(c, o)
    plain = lambda c: dict(c, rgb=np.where(np.isin(c['kind'], (1, 2))[:, None], .6, c['rgb'])); high = dict({f'cloth{j}': plain(x) for j, x in own.items()}, skin=skin_high, cloth=plain(cloth), cloth_hard=plain(hard) if hard is not None else None, shoe=join(shod + socks) if shod else None, shod=join(shod) if shod else None, eye=balls, tooth=join(teeth) if teeth else None, hair=join(mane) if mane else None); K = 2; side = SIDE * K; x, y, t, w = points(c['uv'], c['f'], side); P = (c['p'][c['f'][t]] * w[..., None]).sum(1); N = (c['n'][c['f'][t]] * w[..., None]).sum(1); N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
    say('points', len(x)); part_w = w; rgb = np.zeros((len(x), 3)); slope = N.copy(); real = P.copy(); full = np.ones(len(x)); mine = part[t]; dye = np.full(len(x), OWN, float)
    for name in dict.fromkeys(q['high'] for q in o):
        h = high[name]; ray = casts(h)
        for j, q in enumerate(o):
            if q['high'] != name: continue
            i = np.flatnonzero(mine == j)
            if not len(i): continue
            ok, col, m, r, wh = struck(h, ray, P[i], N[i], q['out'], q['deep']); miss = np.flatnonzero(~ok)
            if name == 'hair':
                d, k = cKDTree(skin_high['p']).query(P[i], workers=-1); d = ((P[i] - skin_high['p'][k]) * skin_high['n'][k]).sum(1); d = np.where(np.linalg.norm(P[i] - skin_high['p'][k], axis=1) > 20, 20, d); in_ = rim_.query(P[i], workers=-1)[0] if rim_ is not None else 99.; 
                # Long hair thins towards its ends, some hairs before others; short hair ends at once.
                low_ = P[i][:, 1] < level - 90; hair_ = (np.arctan2(P[i][:, 2] - mid[2], P[i][:, 0] - mid[0]) * 60 + 400).astype(int) % 800; ends_ = np.random.default_rng(8).uniform(-.45, .45, 800)[hair_]; over_ = np.full(len(i), 99.)
                if ENDS and low_.any():
                    a_ = np.arctan2(P[i][low_, 2] - mid[2], P[i][low_, 0] - mid[0]); w_ = np.array([min([y_ for y_ in ENDS[1][np.abs((ENDS[0] - b_ + np.pi) % (2 * np.pi) - np.pi) < .12]], default=9e9) for b_ in np.linspace(-np.pi, np.pi, 97)]); w_ = np.minimum(w_, ndimage.minimum_filter1d(w_, 3, mode='wrap')) if np.isfinite(w_).all() else w_; over_[low_] = P[i][low_, 1] - np.interp(a_, np.linspace(-np.pi, np.pi, 97), np.where(w_ > 8e9, -9e3, w_)); over_[low_ & (N[i][:, 1] < -.7)] = np.minimum(over_[low_ & (N[i][:, 1] < -.7)], 0)
                full[i] = np.where(low_, np.clip((np.minimum(in_, over_) - 3) / 70 + ends_, 0, 1), np.clip(np.maximum(ok * (d - 2) / 6, (in_ - 3) / 14) + np.random.default_rng(4).uniform(-.25, .25, len(i)), 0, 1))
            if len(miss): d, k = cKDTree(h['p']).query(P[i[miss]], workers=-1); col[miss] = h['rgb'][k]; there = P[i[miss]]; rise = ((h['p'][k] - there) * N[i[miss]]).sum(1).clip(0, 25); r[miss] = there + N[i[miss]] * rise[:, None]; m[miss] = N[i[miss]]
            if name == 'hair' and (short_(h) or coiled(h)):          # grey hairs among dark ones are a shade from here, not spots: each place takes the mean of the hair about it
                start, end, _ = lengths(h); own_ = np.add.reduceat(h['rgb'], start) / (end - start)[:, None]; where = h['p'][(start + end) // 2]; _, k = cKDTree(where).query(P[i[::5]], k=60, workers=-1); mean = np.repeat(own_[k].mean(1), 5, 0)[:len(i)]
                # A fine grain, as light catches one coil and not the next; and a mass of dark hair keeps most of the light that goes into it.
                col = mean * np.random.default_rng(6).uniform(.35, 1.5, len(i))[:, None] * DEEP
            inside = ((r - P[i]) * N[i]).sum(1) < 0; r[inside] = P[i][inside]; rgb[i], slope[i], real[i] = col, m, r
            if name.startswith('cloth'): wh[miss] = h['kind'][k] if len(miss) else 0; dye[i] = np.choose(np.clip(wh, 0, 2), (OWN, ONE, TWO))
    # Stubble, brows and lashes, and the roots of the hair, lie on the skin of the head.
    if hair:
        h = join(hair); ray = casts(h); i = np.flatnonzero(np.isin(mine, np.arange(len(heads)))); a = np.cross(N[i], [.3, .9, .1]); a /= np.maximum(np.linalg.norm(a, axis=1), 1e-6)[:, None]; b = np.cross(N[i], a); got, sum_ = np.zeros(len(i)), np.zeros((len(i), 3))
        for u, v in ((-.3, -.1), (.1, -.3), (.3, .1), (-.1, .3), (0, 0)): ok, col, _, _, _ = struck(h, ray, P[i] + a * u + b * v, N[i], 5., 2.); got += ok; sum_[ok] += col[ok]
        k = np.flatnonzero(got); w = (got[k] / 5 * .92)[:, None]; rgb[i[k]] = rgb[i[k]] * (1 - w) + sum_[k] / got[k][:, None] * w
        if mane: root = P[i] + N[i] * .5; j = ray.intersects_first(root, N[i]); ok = (j >= 0) & (np.linalg.norm(h['p'][h['f'][np.maximum(j, 0), 0]] - root, axis=1) < 25) & (P[i][:, 1] > level - 25); m_ = join(mane); rgb[i[ok]] = rgb[i[ok]] * .1 + np.median(m_['rgb'], 0) * .9 * DEEP; top_i = np.flatnonzero(P[i][:, 1] > level + 30); d = cKDTree(m_['p'][::2]).query(P[i[top_i]], distance_upper_bound=12., workers=-1)[0]; w = (np.clip((8 - d) / 4, 0, 1) * .93)[:, None]; rgb[i[top_i]] = rgb[i[top_i]] * (1 - w) + np.median(m_['rgb'], 0) * DEEP * w          # under hair there is shade and not skin
    # The skin of a trunk that was wholly under cloth has the cloth's colour: where the two are drawn so close that some of it comes through, or an open shirt moves off what is under it, more of the garment is seen and not bare patches.
    for j, q in enumerate(o):
        if not q.get('trunk'): continue
        i = np.flatnonzero((mine == j)); i = i[~np.isin(c['bone'][c['f'][t[i], 0], 0], [b for b in range(10, 64) if 1 <= (b - 10) % 27 <= 5 or (b - 10) % 27 > 10])]
        if not len(i): continue
        from_ = P[i] + N[i] * -12; ray = casts(cloth); k = ray.intersects_first(from_, N[i]); ok = k >= 0; on_ = cloth['p'][cloth['f'][np.maximum(k, 0)]].mean(1); ok &= np.linalg.norm(on_ - P[i], axis=1) < 70; bare_at = cKDTree(P[i[~ok]]) if (~ok).any() else None; deep_ = bare_at.query(P[i], distance_upper_bound=20., workers=-1)[0] > 12 if bare_at else np.ones(len(i), bool); g = np.flatnonzero(ok & deep_); rgb[i[g]] = cloth['rgb'][cloth['f'][k[g], 0]]
        say('trunk under cloth', len(g), 'of', len(i))
    say('colours'); fewfold = np.flatnonzero((x % K == 0) & (y % K == 0)); sky = lit(all_, real[fewfold], slope[fewfold]); thin = np.flatnonzero((sky < .4) & np.isin(mine[fewfold], [j for j, q in enumerate(o) if q.get('falls')])); sky[thin] = np.maximum(sky[thin], lit(all_, real[fewfold[thin]], -slope[fewfold[thin]]) * .9)          # a collar is seen from both sides: whichever is outside
    neck = np.flatnonzero(np.isin(mine[fewfold], np.arange(len(heads), len(heads) + len(limbs)))); d = top_.query(P[fewfold[neck]], workers=-1)[0]; sky[neck[d < 16]] = np.maximum(sky[neck[d < 16]], .7); sky[neck] = np.maximum(sky[neck], .42); neck = np.flatnonzero(np.isin(mine[fewfold], np.arange(len(heads)))); d = cKDTree(join(limbs)['p'][::3]).query(P[fewfold[neck]], distance_upper_bound=16., workers=-1)[0]; sky[neck[d < 16]] = np.maximum(sky[neck[d < 16]], .7); say('light')
    folds = np.isin(mine[fewfold], [j for j, q in enumerate(o) if q.get('falls')]); sky[folds] = np.maximum(sky[folds], .5)          # a fold that is shut now is opened by an arm that goes up, and would show black
    grid = np.zeros((SIDE, SIDE)); has = np.zeros((SIDE, SIDE), bool); grid[y[fewfold] // K, x[fewfold] // K] = sky; has[y[fewfold] // K, x[fewfold] // K] = True; near_ = ndimage.distance_transform_edt(~has, return_distances=False, return_indices=True); grid = grid[near_[0], near_[1]]
    def picture(v, fill=True):
        s = np.zeros((SIDE, SIDE, v.shape[1])); n = np.zeros((SIDE, SIDE)); np.add.at(s, (y // K, x // K), v); np.add.at(n, (y // K, x // K), 1); s /= np.maximum(n, 1)[..., None]; e = ndimage.distance_transform_edt(n == 0, return_distances=False, return_indices=True); return s[e[0], e[1]], n > 0
    if pose is not None:
        c['n'] = c['n'].astype(float); was = c['p'].copy(); hung(c, np.isin(c['part'], [j for j, q in enumerate(o) if q.get('falls')]), {k_: v[::max(len(skin_high['p']) // 90000, 1)] for k_, v in skin_high.items() if k_ != 'f'}, pose); carried(c, was, np.isin(c['part'], [j for j, q in enumerate(o) if q.get('falls')]), (c['kind'] == K_HARD) & (was[:, 1] < level - 90), pose[0]); c['kind'][(c['kind'] == K_HARD) & (was[:, 1] < level - 90)] = K_SHOE; M = (c['n'][c['f'][t]] * part_w[..., None]).sum(1); M /= np.maximum(np.linalg.norm(M, axis=1), 1e-9)[:, None]; go = (M * N).sum(1) < .9999; slope[go] = turned(slope[go], N[go], M[go])
    fur_ = np.isin(c['kind'][c['f'][t, 0]], (K_HAIR,)); rgb[fur_] = (rgb[fur_] * .7 + np.median(rgb[fur_], 0) * .3) * (1. if not mane or short_(join(mane)) else .62) if fur_.any() else rgb[fur_]
    col, on = picture(np.column_stack([rgb, full])); col[..., 3] = ndimage.gaussian_filter(col[..., 3], .8); turn, _ = picture(np.column_stack([slope, dye])); dyed, turn = turn[..., 3], turn[..., :3]; turn /= np.maximum(np.linalg.norm(turn, axis=2), 1e-6)[..., None]; shade = .3 + .7 * np.clip(grid * 1.15, 0, 1); fur, _ = picture((np.isin(c['kind'][c['f'][t, 0]], (K_HAIR,)) * .62 + (c['kind'][c['f'][t, 0]] == K_EYE) * .9)[:, None]); shade = np.maximum(shade, fur[..., 0]); col[..., :3] *= shade[..., None]; colour = np.clip(col[..., :3], 0, 1) ** (1 / 2.2)
    if mane:          # a parting or a crown with hair combed flat on it shines as hair does, not as skin
        v_ = np.flatnonzero(np.isin(c['part'], np.arange(len(heads))) & (c['kind'] == K_SKIN) & (c['p'][:, 1] > level + 55)); c['kind'][v_[cKDTree(join(mane)['p'][::2]).query(c['p'][v_], workers=-1)[0] < 4]] = K_HAIR
    # single locks: four swatches of strands along the top
    if mane:
        rng = np.random.default_rng(9); tone = (np.median(high['hair']['rgb'], 0) * (1. if crooked(join(mane)) else DEEP)) ** (1 / 2.2); U = np.arange(SIDE); one = SIDE // STRIPS; v = np.linspace(0, 1, 44)[:, None]; light = np.zeros((44, SIDE)); hide = np.zeros((44, SIDE)); X = np.arange(one)[None]
        for z in range(STRIPS):
            # Some forty hairs, each with its own shade, that run together towards the tip and end one before another.
            own, thick = np.zeros((44, one)), np.zeros((44, one)); base = rng.uniform(.78, 1.22)
            for _ in range(42): x0, x1 = rng.uniform(.06, .94) * one, rng.uniform(.2, .8) * one; x = x0 + (x1 - x0) * v ** 1.6 * .6; h = np.exp(-((X - x) / rng.uniform(1.3, 2.6)) ** 2) * np.clip((rng.uniform(.5, 1.) - v) * 9, 0, 1) * np.clip((v - rng.uniform(0, .06)) * 22 + .15, 0, 1); own = np.where(h > thick, base * rng.uniform(.62, 1.45), own); thick = np.maximum(thick, h)
            light[:, z * one:(z + 1) * one] = np.where(own > 0, own, base); hide[:, z * one:(z + 1) * one] = np.clip(thick * 1.7, 0, 1)
        if crooked(join(mane)):        # a tuft: coils that lie close at the foot and come apart towards the edge
            fine_ = 4; yy, xx = np.mgrid[0:44 * fine_, 0:one * fine_]
            for z in range(STRIPS):
                own, thick = np.zeros((44 * fine_, one * fine_)), np.zeros((44 * fine_, one * fine_)); base = rng.uniform(.93, 1.07) * DEEP ** (1 / 1.6 * 1.)
                for _ in range(190):
                    reach = rng.beta(2.2, 1.6); a0 = rng.uniform(-.95, .95); cx, cy = (.5 + .46 * a0 * (1 - (2 * reach - .9) ** 2 * .6)) * one * fine_, reach * .84 * 44 * fine_; rx = rng.uniform(6, 11) * one / 128 * fine_; ry = rng.uniform(3., 5.) * fine_; ring = np.abs(np.hypot((xx - cx) / rx, (yy - cy) / ry) - 1); h_ = np.clip(1.25 - ring * 3.2, 0, 1) * (1. if reach < .5 else rng.uniform(.45, 1)); own = np.where(h_ > thick, base * rng.uniform(.75, 1.25), own); thick = np.maximum(thick, h_)
                foot = np.clip(1.15 - np.hypot((xx / (one * fine_) - .5) * 2.1, yy / (44. * fine_) * 1.45), 0, 1) * 2.2; thick = np.maximum(thick, np.clip(foot, 0, 1)); own = np.where(own > 0, own, base * .75); fold = lambda q: q.reshape(44, fine_, one, fine_).mean((1, 3)); light[:, z * one:(z + 1) * one] = fold(own); hide[:, z * one:(z + 1) * one] = fold(thick)
        colour[:44] = np.clip(tone * (light * (.72 + .36 * np.clip(v * 3, 0, 1)))[..., None] ** (1 / 1.6), 0, 1); col[:44, :, 3] = hide; col[41:48, :, 3] = 0; turn[:44] = (0, 1, 0)
        k = tufts(join(mane), o[-1], 1700) if coiled(join(mane)) else tufts(join(mane), o[-1], 1500, 13., 3.) if crooked(join(mane)) else locks(join(mane), mid, 620, 17.); k = bare(k, hats, mid) if k else k
        if k is not None: say('locks', len(k['f'])); n = len(c['p']); k['uv'] = np.column_stack([k['swatch'][:, 0], (k['swatch'][:, 1] * 42 + 1) / SIDE]).astype(np.float32); k['kind'][:] = K_LOCK
    else: k = None
    alpha = np.where(np.arange(SIDE)[:, None] < 48, col[..., 3], np.where(on, col[..., 3], 1)); image = Image.fromarray((np.dstack([colour, alpha]) * 255 + .5).astype(np.uint8), 'RGBA'); slopes_ = Image.fromarray(np.dstack([(turn * .5 + .5) * 255 + .5, dyed]).astype(np.uint8), 'RGBA'); return c, k, image, slopes_, dict(level=float(level), mid=mid.tolist(), tall=float(max(q['p'][:, 1].max() for q in o)))

# ---- sizes ----
simp = shrink_.meshopt_simplifyWithAttributes; V = C.c_void_p; simp.argtypes = [V, V, C.c_size_t, V, C.c_size_t, C.c_size_t, V, C.c_size_t, V, C.c_size_t, V, C.c_size_t, C.c_float, C.c_uint, V]; simp.restype = C.c_size_t
PAINTED = 128                          # added to a corner's kind: it has a colour where others have a place in the picture
def sizes(c):
    """Fewer triangles of the same corners, so that the second size is only another list."""
    p = np.ascontiguousarray(c['p'].astype(np.float32)); a = np.ascontiguousarray(np.column_stack([c['n'], c['uv'] * 4]).astype(np.float32)); w = np.full(5, .02, np.float32); i = c['f'].astype(np.uint32).ravel(); l = [i.copy()]
    for s in SIZES[1:]: d = np.zeros_like(i); e = np.zeros(1, np.float32); want = int(len(i) * s) // 3 * 3; k = simp(d.ctypes.data, l[-1].ctypes.data, len(l[-1]), p.ctypes.data, len(p), 12, a.ctypes.data, 20, w.ctypes.data, 5, None, want, 1., 0, e.ctypes.data); say('size', want // 3, k // 3, float(e[0])); l.append(d[:k].copy())
    return l
def far_off(c, image, turn, want):
    """A size of its own for far off, of about `want` triangles; its colours are the middle of the picture's round each corner. Every garment and limb is made by itself, so that no colour runs from one into the next."""
    pic = np.asarray(image.resize((SIDE // 4, SIDE // 4), Image.BOX)).astype(float); mid = c['uv'][c['f']].mean(1); look = lambda a, n: a[(mid[:, 1] * n).astype(int).clip(0, n - 1), (mid[:, 0] * n).astype(int).clip(0, n - 1)]; col = look(pic, SIDE // 4); which = look(np.asarray(turn)[..., 3], SIDE); at = c['p'][c['f']].mean(1); part = c['part'][c['f'][:, 0]]; l = []
    # A face, a hand or a shoe is small but what the eye goes to, so it gets more than its size would give.
    worth = {K_CLOTH: 1., K_SKIN: 1.7, K_HAIR: 2.2, K_SHOE: 1.7, K_EYE: 3., K_HARD: 1.}; jobs = []
    for j in np.unique(part):
        if HAIR_FAR and int(c['kind'][c['f'][part == j][0, 0]]) == K_HAIR: jobs.append((None, HAIR_FAR[0], area(HAIR_FAR[0]) * worth[K_HAIR])); continue
        mine = np.flatnonzero(part == j); q = only(c, mine); jobs.append((mine, q, area(q) * worth[int(q['kind'][0])]))
    total = sum(a for _, _, a in jobs)
    for mine, q, a in jobs:
        kind = K_HAIR if mine is None else int(q['kind'][0]); own = q; q = q if mine is None else welded(q); n = max(int(want * a / total), 8)
        if len(q['f']) > n:
            m = pymeshlab.MeshSet(verbose=False); m.add_mesh(pymeshlab.Mesh(q['p'].astype(float), q['f'].astype(np.int32))); m.meshing_decimation_quadric_edge_collapse(targetfacenum=n, selected=False, qualitythr=.6, preserveboundary=False, boundaryweight=300., preservenormal=True, planarquadric=True, planarweight=.004, optimalplacement=True); g = m.current_mesh(); p, f = g.vertex_matrix(), g.face_matrix().astype(np.int64); use, back = np.unique(f, return_inverse=True); p, f = p[use], back.reshape(-1, 3)
        else: p, f = q['p'], q['f']
        if not len(f): continue
        if mine is None:
            i = cKDTree(q['p']).query(p)[1]; n_ = slopes(p, f) * .5 + q['n'][i] * .5; up_ = (n_[:, 1:2] * .5 + .5).clip(0, 1) * .3 + .7; l.append(dict(p=p, f=f, n=n_, bone=q['bone'][i], share=q['share'][i], under=np.zeros(len(p)), rgb=(own['rgb'][i] * DEEP * up_).clip(0, 1) ** (1 / 2.2) * 255, kind=np.full(len(p), K_HAIR + PAINTED), uv=np.zeros((len(p), 2)), dye=np.full(len(p), OWN))); continue
        i = cKDTree(q['p']).query(p)[1]; near = mine[cKDTree(at[mine]).query(p, min(6, len(mine)))[1]].reshape(len(p), -1); k = np.full(len(p), kind); l.append(dict(p=p, f=f, n=slopes(p, f) * .5 + q['n'][i] * .5, bone=q['bone'][i], share=q['share'][i], under=q['under'][i], rgb=col[near].mean(1)[:, :3], kind=k + PAINTED, uv=np.zeros((len(p), 2)), dye=np.array([OWN, TWO, ONE, OWN])[np.round(which[near[:, 0]] / 85).astype(int).clip(0, 3)]))
    o = join(l); o['n'] /= np.maximum(np.linalg.norm(o['n'], axis=1), 1e-6)[:, None]; return o
def written(path, c, k, about, image, turn):
    l = sizes(c); n = len(c['p']); more = [c]
    if k is not None:          # the second size has the first of the locks, which lie farthest apart
        l[0] = np.r_[l[0], (k['f'] + n).astype(np.uint32).ravel()]; l[1] = np.r_[l[1], (k['f'][:len(k['f']) * 55 // 100] + n).astype(np.uint32).ravel()]; more.append(k); n += len(k['p'])
    for w in FAR: q = far_off(c, image, turn, w); l.append((q['f'] + n).astype(np.uint32).ravel()); n += len(q['p']); more.append(q); say('far', len(q['f']), len(q['p']))
    all_ = {q: np.concatenate([x[q] for x in more]) for q in ('p', 'n', 'uv', 'bone', 'share', 'kind')}; under = np.concatenate([x.get('under', np.zeros(len(x['p']))) for x in more]); rgb = np.concatenate([x['rgb'] if 'rgb' in x else np.zeros((len(x['p']), 3)) for x in more])
    # The corners of the smallest size come first, so that a page can read only the front of the file.
    order = np.concatenate(l[::-1]); _, first = np.unique(order, return_index=True); use = order[np.sort(first)]; back = np.zeros(n, np.int64); back[use] = np.arange(len(use)); l = [back[q].astype('<u2') for q in l]; g = {q: v[use] for q, v in all_.items()}; counts = [int(q.max()) + 1 for q in l]; assert len(use) < 65536
    rec = np.zeros(len(use), np.dtype([('p', '<i2', 3), ('kind', 'u1'), ('under', 'u1'), ('n', 'i1', 3), ('__', 'i1'), ('uv', '<u2', 2), ('bone', 'u1', 4), ('share', 'u1', 4)])); rec['p'] = np.round(g['p'] * 16).clip(-32767, 32767); rec['kind'] = g['kind']; rec['under'] = np.round(under[use]); rec['n'] = np.round(g['n'] * 127).clip(-127, 127); rec['uv'] = np.round(g['uv'].clip(0, 1) * 65535); s = np.round(g['share'] * 255).astype(int); s[:, 0] += 255 - s.sum(1); rec['bone'] = g['bone']; rec['share'] = s.clip(0, 255)
    paint = g['kind'] >= PAINTED; b = np.zeros((len(use), 4), np.uint8); b[:, :3] = np.round(rgb[use]).clip(0, 255); b[:, 3] = np.concatenate([x['dye'] if 'dye' in x else np.full(len(x['p']), OWN) for x in more])[use]; rec['uv'][paint] = b[paint].copy().view('<u2')
    head = json.dumps(dict(about, version=1, corners=counts, triangles=[len(q) // 3 for q in l], stride=rec.itemsize), separators=(',', ':')).encode(); head += b' ' * (-len(head) % 4); path.write_bytes(b'KLP1' + struct.pack('<I', len(head)) + head + rec.tobytes() + b''.join(q.tobytes() for q in l[::-1])); say(path.name, path.stat().st_size, counts, [len(q) // 3 for q in l])
if __name__ == '__main__':
    out = Path(sys.argv[3]); c, k, image, turn, about = laid(person(sys.argv[1]), outfit(sys.argv[2]), pose=stands(sys.argv[4]) if len(sys.argv) > 4 else None); image.save(out.with_name(out.name + '.webp'), quality=82, method=5, exact=True); turn.resize((SIDE // 2, SIDE // 2), Image.BOX).save(out.with_name(out.name + '-slope.webp'), quality=80, method=5, exact=True); written(out.with_name(out.name + '.klp'), c, k, about, image, turn); say('done')
