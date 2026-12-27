"""Packs what Capstan wrote down of the dancer (programs/bake, programs/plan) for the page: numbers as a graphics chip reads them, and coarser cuts of her for far off and for shadows.
      python3 -I pack.py FOLDER OUT       writes OUT/her-1.bin and her-2.bin (one row of numbers in two halves, each gzip), OUT/cloth.webp, OUT/boards.webp; and FOLDER/order.npy, which of her corners went where, for the check"""
import sys, os, json, gzip, ctypes; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, meshoptimizer as mo, kept, blades
from PIL import Image
from meshoptimizer import simplifier
SKIN, EYE, HAIR, NET, FEATHER, SATIN, TIGHT, BODICE, SHOE = 1, 2, 3, 42, 43, 44, 45, 46, 50
KINDS = {EYE: 2, FEATHER: 3, TIGHT: 4, BODICE: 5, SHOE: 6, HAIR: 7}                 # 0: plain, 1: skin, 6: satin that shines along its thread
MID = 28800                                                                          # a rest place's height is told from here, 1/32 mm, so that it goes in 16 bits
HAIR_ITEM = 0
_z, _p = ctypes.c_size_t, ctypes.c_void_p; simplifier.lib.meshopt_simplifyWithAttributes.argtypes = [_p, _p, _z, _p, _z, _z, _p, _z, _p, _z, _p, _z, ctypes.c_float, ctypes.c_uint, _p]      # the package leaves them to be guessed, and guesses wrong
def i16(a): a = np.asarray(a); return np.clip(a, -32768, 32767).astype(np.int16)
def two(a, b): return (np.asarray(a).astype(np.int64) & 65535 | (np.asarray(b).astype(np.int64) & 65535) << 16).astype(np.uint32)
def octa(n):
    n = n.astype(float); n = n / np.maximum(np.abs(n).sum(1), 1e-9)[:, None]; x, y = n[:, 0], n[:, 1]; low = n[:, 2] < 0; sx, sy = np.where(x >= 0, 1, -1), np.where(y >= 0, 1, -1)
    return two(np.round(np.where(low, (1 - np.abs(y)) * sx, x) * 32767), np.round(np.where(low, (1 - np.abs(x)) * sy, y) * 32767))
def root(c, most, bits): return np.round(np.sqrt(np.clip(c / most, 0, 1)) * ((1 << bits) - 1)).astype(np.uint32)
def looks_packed(l):
    c = root(l[:, 0], 4096, 11) | root(l[:, 1], 4096, 11) << 11 | root(l[:, 2], 4096, 10) << 22
    q = lambda v, most: np.clip(np.round(np.maximum(v, 0) * 255 / most), 0, 255).astype(np.uint32)
    return c, q(l[:, 3], 1000) | root(l[:, 4], 16384, 8) << 8 | q(l[:, 5], 5200) << 16 | q(l[:, 6], 1024) << 24
def threads(pos, grain, tri):
    """Which way the thread of the satin runs: across the slope of its third grain, in the sheet."""
    p = pos.astype(float); a, b, c = tri.T; e1, e2 = p[b] - p[a], p[c] - p[a]; d1, d2 = (grain[b, 2] - grain[a, 2])[:, None], (grain[c, 2] - grain[a, 2])[:, None]
    t = np.cross(np.cross(e1, e2), e2 * d1 - e1 * d2); t /= np.maximum(np.linalg.norm(t, axis=1), 1e-9)[:, None]; o = np.zeros_like(p)
    for k in range(3): np.add.at(o, tri[:, k], t)
    o[np.linalg.norm(o, axis=1) < 1e-6] = (1, 0, 0); return o
HEAD_ = 2; WEIGHTS = np.array([9.] * 3 + [60.] * 3 + [9.] * 3, np.float32)       # how far wrong a slope, a colour or the bones followed may go before it counts as much as a place a whole step out
def follows(bone, share):
    """Three numbers that change where the bones a corner follows change, so that the coarser cuts keep corners at her joints."""
    k = np.random.default_rng(1).normal(size=(256, 3)); return (k[bone] * (share / 1024)[:, :, None]).sum(1)
def bends(gives, n, new):
    """The same for what gives: where a fold or a muscle begins to move her, as three numbers in 1/32 mm and three of slope, each thing pulling its own way."""
    k = np.random.default_rng(2).normal(size=(256, 1)); o = np.zeros((n, 6), np.float32)
    for i, e in gives:
        v = new[e[:, 0] // 3]; ok = v >= 0; np.add.at(o, v[ok], (e[ok, 1:7] * k[i] * (.6 / 16, .6 / 16, .6 / 16, .6 / 16384, .6 / 16384, .6 / 16384)).astype(np.float32))
    return o
def inside_nose(pos, nor, tri, lip):
    """How open to the room each corner about her nostrils is, 0 to 1: the page's small lamps throw no shadows, and lit her nostrils to the bottom."""
    from scipy.spatial import cKDTree
    o = np.ones(len(pos)); p = pos / 32.; m = p[lip].mean(0); up = np.flatnonzero((abs(p[:, 0] - m[0]) < 12) & (p[:, 1] > m[1] + 8) & (p[:, 1] < m[1] + 45)); tip = p[up[p[up, 2].argmax()]]
    box = (abs(p[:, 0] - m[0]) < 24) & (p[:, 1] > tip[1] - 22) & (p[:, 1] < tip[1] + 22) & (p[:, 2] > tip[2] - 45); t = tri[box[tri].all(1)].astype(np.uint32).reshape(-1); f = np.ascontiguousarray(p.astype(np.float32)); less = np.zeros(t.size, np.uint32); less = less[:int(mo.simplify(less, t, f, target_index_count=9000, target_error=.3, options=mo.SIMPLIFY_ERROR_ABSOLUTE))].reshape(-1, 3)
    who = np.flatnonzero(box); cell = np.unique(np.c_[np.floor(p[who] / 1.2), nor[who, 1] < 0].astype(np.int64), axis=0, return_index=True)[1]; who_ = who[cell]; n = nor[who_] / np.maximum(np.linalg.norm(nor[who_], axis=1), 1)[:, None]; k = np.arange(48) + .5; y = np.sqrt(1 - k / 48); a = k * 2.399963; ray = np.stack([np.cos(a) * np.sqrt(k / 48), np.sin(a) * np.sqrt(k / 48), y], 1)
    x = np.cross(n, np.where(abs(n[:, :1]) < .7, [[1., 0, 0]], [[0, 1., 0]])); x /= np.linalg.norm(x, axis=1)[:, None]; z = np.cross(n, x); v0 = p[less[:, 0]]; e1, e2 = p[less[:, 1]] - v0, p[less[:, 2]] - v0; seen = np.zeros(len(who_))
    for r in ray:
        d = x * r[0] + z * r[1] + n * r[2]; q = p[who_] + n * .25
        for at in range(0, len(who_), 400):
            k = slice(at, at + 400); h = np.cross(d[k, None], e2[None]); det = (e1 * h).sum(2); det = np.where(abs(det) < 1e-9, 1e-9, det); w = q[k, None] - v0; u = (w * h).sum(2) / det; c = np.cross(w, e1); v = (d[k, None] * c).sum(2) / det; far = (e2 * c).sum(2) / det; seen[k] += ~((u >= 0) & (v >= 0) & (u + v <= 1) & (far > 0) & (far < 30)).any(1)
    d, j = cKDTree(np.c_[p[who_], n * 2]).query(np.c_[p[who], nor[who] / 16384 * 2], k=4); w = 1 / (d + .1); o[who] = (seen[j] / 48 * w).sum(1) / w.sum(1); return o
# Spots: a few thousand places that stand for all of her when light is passed from one part to another. Places finer than these share the light of the four nearest.
UNDER = (TIGHT, SHOE)                                                             # what hangs below the skirt, which it keeps apart from the rest
def spots(items, V, order, meta):
    from scipy.spatial import cKDTree
    put = []; near = np.zeros((len(V), 3), np.uint32); tops = {}; sizes = {}
    legs = max((it for it in meta['items'] if it['matter'] == TIGHT), key=lambda it: np.ptp(items[it['i']]['pos'][:, 1]))['i']      # her other tights are close clothes under these and under the bodice
    for it in meta['items']:
        t = items[it['i']]; k = slice(it['base'], it['base'] + it['n']); old = order[k, 1]; p = t['pos'].astype(float); n = t['nor'] / 16384; tri = t['tri']; sizes[it['i']] = np.ptp(p, 0).max(); area = np.zeros(len(p)); w = np.linalg.norm(np.cross(p[tri[:, 1]] - p[tri[:, 0]], p[tri[:, 2]] - p[tri[:, 0]]), axis=1) / 6
        for c in range(3): np.add.at(area, tri[:, c], w)
        hidden = it['matter'] == TIGHT and it['i'] != legs; small = it['n'] < 14000 or it['matter'] in (FEATHER, HAIR, EYE)
        if hidden or small: continue
        cell = np.where(p[:, 1] > 1520 * 32, 13, 30) * 32. if it['matter'] == SKIN and sizes[it['i']] < 330 * 32 else np.full(len(p), 32 * 32.); cell = np.full(len(p), 13 * 32.) if it['matter'] == SKIN and sizes[it['i']] < 230 * 32 else cell
        key = np.c_[np.floor(p / cell[:, None]).astype(np.int64), (n > 0).astype(np.int64)]; _, of = np.unique(key[old], axis=0, return_inverse=True); of = of.reshape(-1); m = of.max() + 1; a = np.bincount(of, area[old], m); mid = np.stack([np.bincount(of, p[old, c] * area[old], m) for c in range(3)], 1) / np.maximum(a, 1e-9)[:, None]
        off = ((p[old] - mid[of]) ** 2).sum(1); sort = np.lexsort((off, of)); first = np.r_[True, of[sort][1:] != of[sort][:-1]]; who = sort[first]; big = a > np.median(a) * .12; who, a = who[big], a[big]
        c = V[k][who, 5]; rgb = np.stack([(c & 2047) / 2047, (c >> 11 & 2047) / 2047, (c >> 22) / 1023], 1) ** 2; tops[it['i']] = (sum(len(x) for x in put), p[old][who], n[old][who]); put.append(np.c_[who + it['base'], a * area[old].sum() / a.sum() / 32000 ** 2, rgb, np.full(len(who), it['matter'] in UNDER)])
    put = np.concatenate(put); every = (0, np.concatenate([t[1] for t in tops.values()]), np.concatenate([t[2] for t in tops.values()]))
    for it in meta['items']:
        t = items[it['i']]; k = slice(it['base'], it['base'] + it['n']); old = order[k, 1]; at, p, n = tops.get(it['i'], every); q = np.c_[t['pos'][old], t['nor'][old] / 16384 * 700.]; d, j = cKDTree(np.c_[p, n * 700.]).query(q, k=5); w = np.maximum(1 / np.maximum(d[:, :4], 1) - 1 / np.maximum(d[:, 4:], 1), 1e-9) ** 1; w = w / w.sum(1)[:, None]; b = np.round(w * 255).astype(np.uint32); b[:, 0] += (255 - b.sum(1)).astype(np.uint32); j = (j + at).astype(np.uint32)
        near[k] = np.stack([j[:, 0] | j[:, 1] << 16, j[:, 2] | j[:, 3] << 16, b[:, 0] | b[:, 1] << 8 | b[:, 2] << 16 | b[:, 3] << 24], 1)
    print('spots', len(put)); o = np.zeros((len(put), 8), np.float32); o[:, 0] = put[:, 1]; o[:, 1:4] = put[:, 2:5]; u = o.view(np.uint32); u[:, 4] = put[:, 0].astype(np.uint32); u[:, 5] = put[:, 5].astype(np.uint32); return u, near
def _give(k): return _given(k)                                                     # one of the things that give, in a process of its own
BONES = 66                                                                          # how many bones Capstan tells of (BORNE_BONES)
DRAWN, RELAXED = 140, 48                                                            # how many times lib/supple draws the skin about her shoulders smooth, and again where an arm is raised: twice its own numbers, for each goes half as far here
def eased(V, order, items, G, who, part, first, ring, cuts, spot, up):
    """The skin about her shoulders, drawn smooth (keel-swan's lib/supple), made ready beforehand. Drawing a sheet smooth is a sum over its corners, and each corner is a sum over her bones; so where a
    corner ends up is a sum over her bones as well, whose terms never change. What is kept for a corner and each bone it feels: what to add to its place, and two edges of the sheet there, smooth and as it was, whose slopes say how far it has turned.
    Over a raised arm it gives a little more, so much as that arm is raised: more terms, for bones of their own, which the page keeps after the others (up: whose arm, how much, and whether an edge holds the corner there).
    What gives (a breath, a muscle) is drawn smooth here too, and then turned as the corner itself is."""
    from scipy import sparse
    n = len(who); local = np.full(len(V), -1); local[who] = np.arange(n); out = np.unique(ring[local[ring] < 0]); local[out] = n + np.arange(len(out)); all_ = np.r_[who, out]; M = len(all_); count = np.diff(first); row = np.repeat(np.arange(n), count); e = local[ring]
    A = sparse.csr_matrix((np.repeat(1 / (2 * np.maximum(count, 1)), count * 2), (np.repeat(row, 2), e.reshape(-1))), (n, M)); A = sparse.vstack([A, sparse.csr_matrix((np.ones(M - n), (np.arange(M - n), n + np.arange(M - n))), (M - n, M))]).tocsr()
    def smooth(x):
        for _ in range(DRAWN): x = A @ x
        return x
    x = np.concatenate([items[i]['pos'][order[all_[order[all_, 0] == i], 1]] for i in np.unique(order[all_, 0])]).astype(float); by_item = np.concatenate([np.flatnonzero(order[all_, 0] == i) for i in np.unique(order[all_, 0])]); y = np.empty_like(x); y[by_item] = x; x = y
    v = V[all_]; bone = np.stack([v[:, 3] >> s & 255 for s in (0, 8, 16, 24)], 1).astype(np.int64); sh = np.stack([v[:, 4] >> s & 1023 for s in (0, 10, 20)], 1) / 1024; sh = np.c_[1 - sh.sum(1), sh]; here = np.unique(bone[sh > 0]); col = np.searchsorted(here, bone).clip(0, len(here) - 1); B = len(here)
    W = np.zeros((M, B)); [np.add.at(W, (np.arange(M), col[:, c]), sh[:, c]) for c in range(4)]; X = (W[:, :, None] * np.c_[x, np.ones(M)][:, None, :]); m = np.r_[part / 1024, np.zeros(M - n)][:, None]
    lost = np.c_[x - smooth(x), np.zeros(M)]; L = X * (1 - m)[:, :, None] + m[:, :, None] * (smooth(X.reshape(M, -1)).reshape(M, B, 4) + W[:, :, None] * lost[:, None, :])
    # Over a raised arm: the same drawn smooth again, a little, with the edges held.
    held = sparse.diags(np.r_[up[:, 2] > 0, np.zeros(M - n)].astype(float)); again = (sparse.identity(M) - held) @ A + held; E = L.reshape(M, -1)
    for _ in range(RELAXED): E = again @ E
    E = (E.reshape(M, B, 4) - L) * np.r_[np.where(up[:, 0] >= 0, up[:, 1], 0) * part / 1048576, np.zeros(M - n)][:, None, None]; arm = np.r_[up[:, 0], np.zeros(M - n, int)].clip(0); E = np.concatenate([E * (arm == s)[:, None, None] for s in (0, 1)], 1); raised = np.concatenate([here + BONES + 2 + s * BONES for s in (0, 1)])
    want = np.zeros(len(V), bool); want[spot] = True
    for c in cuts: want[c] = True
    pick = np.flatnonzero(want[who]); put = []; names = []; firsts = [(0, 0)]; q = 0; slopes = []
    before = X; W = W[:n]; X = X[:n]
    for i in pick:
        k = np.arange(first[i], first[i + 1]); nb = np.unique(e[k]); a, b = x[e[k, 0]] - x[i], x[e[k, 1]] - x[i]; nor = np.cross(a, b).sum(0); long = np.linalg.norm(nor)
        nor = nor / max(long, 1e-9) if long > 1e-9 else np.array([0, 1., 0]); u = np.cross(nor, [1., 0, 0] if abs(nor[0]) < .7 else [0, 1., 0]); u /= np.linalg.norm(u); w = np.cross(nor, u); d = x[nb] - x[i]; c = np.linalg.pinv(np.stack([d @ u, d @ w], 1), rcond=1e-3); edge = np.concatenate([np.einsum('ck,kbd->cbd', c, l[nb] - l[i][None]) for l in (L, before)]); slopes += [(r, i, z, h) for r in (0, 1) for z, h in ((i, -c[r].sum()), *zip(nb, c[r]))]
        D = L[i] - X[i]; heavy = np.abs(D[:, 3]) * 8000 + np.abs(L[i][:, 3]) * 200 + np.abs(edge[:, :, :3]).sum((0, 2)) * 100 + W[i] * 1e6; top = np.argsort(-heavy)[:8]; top = top[heavy[top] > 1]; rest = np.setdiff1d(np.arange(B), top); D[top[0]] += D[rest].sum(0); edge[:, top[0]] += edge[:, rest].sum(1)
        put.append(np.concatenate([D[top], *(edge[z][top] for z in range(4))], 1)); names.append(here[top]); firsts[-1] = (who[i], q); q += len(top)
        if np.abs(E[nb]).max() > 1e-5 or np.abs(E[i]).max() > 1e-5:
            D_, edge_ = E[i], np.einsum('ck,kbd->cbd', c, E[nb] - E[i][None])
            for s in (0, 1):
                D, edge = D_[s * B:s * B + B].copy(), edge_[:, s * B:s * B + B].copy(); heavy = np.abs(D[:, 3]) * 8000 + np.abs(D[:, :3]).sum(1) * 4 + np.abs(edge[:, :, :3]).sum((0, 2)) * 100; top = np.argsort(-heavy)[:6]; top = top[heavy[top] > 1]
                if len(top): rest = np.setdiff1d(np.arange(B), top); D[top[0]] += D[rest].sum(0); edge[:, top[0]] += edge[:, rest].sum(1); put.append(np.concatenate([D[top], edge[0][top], edge[1][top], np.zeros((len(top), 8))], 1)); names.append(raised[s * B + top]); q += len(top)
        firsts.append((0, q))
    # What gives: its place goes with the rest of what gives, and what it does to the edges is kept by itself.
    a = np.array(slopes); edges_of = [sparse.csr_matrix((a[a[:, 0] == r, 3], (a[a[:, 0] == r, 1].astype(int), a[a[:, 0] == r, 2].astype(int))), (n, M)) for r in (0, 1)]
    inside = local[G[:, 0]]; mine = (inside >= 0) & (inside < n); other = [G[~mine]]; WM = np.zeros((M, B)); [np.add.at(WM, (np.arange(M), col[:, c]), sh[:, c]) for c in range(4)]; extra = []; place = np.full(n, -1); place[pick] = np.arange(len(pick))
    def given(k):
        r = G[(G[:, 7] == k) & (inside >= 0)]; g = np.zeros((M, 6)); np.add.at(g, local[r[:, 0]], r[:, 1:7]); gb = WM[:, :, None] * g[:, None, :3]; used = np.flatnonzero(np.abs(gb).max((0, 2)) > 0); gb = gb[:, used]; gb = (1 - m)[:, :, None] * gb + m[:, :, None] * smooth(gb.reshape(M, -1)).reshape(gb.shape)
        s = g.copy(); s[:, :3] = gb.sum(1); ok = np.flatnonzero((np.abs(s[:n, :3]).max(1) >= 3) | (np.abs(s[:n, 3:]).max(1) >= 60)); ok = ok[want[who[ok]]]; t = np.concatenate([edges_of[r] @ l[:, :3] for l in (s, g) for r in (0, 1)], 1) * 256; f = np.flatnonzero((np.abs(t).max(1) >= 12) & (place >= 0))
        # Where the skin about a corner follows other bones than it does, what gives there turns another way: the rest of it, bone by bone.
        d = -W[:, :, None] * s[:n, None, :3]; d[:, used] += gb[:n]; i, b = np.nonzero((np.abs(d).max(2) >= 40) & (place >= 0)[:, None])
        return np.c_[who[ok], np.round(s[ok]).astype(np.int64), np.full(len(ok), k)], np.c_[place[i], np.round(d[i, b]).astype(np.int64), np.full(len(i), k), here[b]], np.c_[place[f], np.round(t[f]).astype(np.int64), np.full(len(f), k)]
    import multiprocessing as mp; global _given; _given = given
    with mp.get_context('fork').Pool(4) as pool: done = pool.map(_give, np.unique(G[mine, 7]).tolist(), 1)
    other += [d[0] for d in done]; extra = [d[1] for d in done]; tilt = np.concatenate([d[2] for d in done]); tilt = tilt[np.argsort(tilt[:, 0], kind='stable')]; begin2 = np.r_[0, np.cumsum(np.bincount(tilt[:, 0], minlength=len(pick)))]; tilt = np.stack([*(two(tilt[:, c], tilt[:, c + 1]) for c in range(1, 13, 2)), tilt[:, 13].astype(np.uint32), tilt[:, 13].astype(np.uint32)], 1); print('tilting:', len(tilt))
    print('drawn smooth:', n, 'corners,', len(pick), 'of them sent,', q / max(len(pick), 1), 'bones each;', B, 'bones'); extra = np.concatenate(extra); extra = extra[np.argsort(extra[:, 0], kind='stable')]; begin = np.r_[0, np.cumsum(np.bincount(extra[:, 0], minlength=len(pick)))]; print('turning another way:', len(extra)); extra = np.stack([two(extra[:, 1], extra[:, 2]), two(extra[:, 3], extra[:, 4] | extra[:, 5] << 8)], 1)
    return np.concatenate(other), np.c_[np.array(firsts), begin, begin2], extra, tilt, np.concatenate(names), np.concatenate(put)
def thinned(p, begin, end, mm):
    """Which points of many strands to keep so that none of the others is further than `mm` from the line between those kept: the furthest is kept, and each half looked at again."""
    keep = np.zeros(len(p), bool); keep[begin] = keep[end] = True; a, b = begin, end
    while len(a):
        ok = b - a > 1; a, b = a[ok], b[ok]
        if not len(a): break
        n = b - a - 1; at = np.repeat(np.cumsum(n) - n, n); i = np.arange(n.sum()) - at + np.repeat(a, n) + 1; o, w = p[a], p[b] - p[a]; w2 = np.maximum((w * w).sum(1), 1e-9); d = p[i] - np.repeat(o, n, 0); W = np.repeat(w, n, 0); t = np.clip((d * W).sum(1) / np.repeat(w2, n), 0, 1); e = ((d - W * t[:, None]) ** 2).sum(1)
        first = np.cumsum(n) - n; most = np.maximum.reduceat(e, first); hit = np.flatnonzero(e == np.repeat(most, n)); own = np.repeat(np.arange(len(a)), n)[hit]; _, u = np.unique(own, return_index=True); at = i[hit[u]]; far = most > mm * mm; keep[at[far]] = True; a, b = np.r_[a[far], at[far]], np.r_[at[far], b[far]]
    return keep
def main(folder, out):
    os.makedirs(out, exist_ok=True); d = kept.dancer(folder); look, more, head = kept.looks(folder, len(d['items'])); items = d['items']; parts = {}; m = kept.moment(folder); ways = blades.Ways(kept.blades(folder)); AIRY = len(m['by']) - 18; assert len(m['moves']) == BONES; meta = dict(things=AIRY, blades=ways.page(), bones=len(m['moves']), mid=MID, eye=d['eye'].tolist(), head=head.tolist(), items=[])
    # What bare skin has learnt of a bent elbow is let go, as lib/supple's `elbows_unlearnt` has it: the last two of each side's folds, before a breath and the 16 creases.
    for t in items:
        if t['parts'][0, 0] == SKIN and len(t['gives']):
            for k in (AIRY - 34, AIRY - 35, AIRY - 18, AIRY - 19): t['gives'][k] = t['gives'][k][:0]
    V = []; order = []; base = 0; gives = []; learn_of = []; learn = []; who_all = []; up_all = []; ring = []; first = [0]; part_w = []; edge_total = 0; cuts = {k: [] for k in range(4)}; learnt = {l[0]: l for l in d['learnt']}
    for i, t in enumerate(items):
        if i == HAIR_ITEM: continue
        n0 = len(t['pos']); tri = t['tri'].astype(np.uint32); used = np.zeros(n0, bool); used[tri] = True; tri = np.ascontiguousarray(tri)
        buf = np.zeros(tri.size, np.uint32); mo.optimize_vertex_cache(buf, tri.reshape(-1), tri.size, n0); tri = buf.reshape(-1, 3)
        seen, at = np.unique(tri.reshape(-1), return_index=True); old = seen[np.argsort(at)]; new = np.full(n0, -1, np.int64); new[old] = np.arange(len(old)); n = len(old); tri = new[tri].astype(np.uint32)
        pos, nor, grain, bone, share, l = t['pos'][old], t['nor'][old], t['grain'][old], t['bone'][old].copy(), t['share'][old], look[i][old]; matter = np.zeros(n0, np.int64)
        for c in range(3): matter[t['tri'][:, c]] = t['parts'][t['of'], 0]
        matter = matter[old]; seed = t['parts'][0, 2]; kind = np.array([KINDS.get(m, 0) for m in matter]); kind[l[:, 6] == -1] = 1
        if matter[0] == SHOE and seed != 0: kind[:] = 0
        if i == d['eyes']: q = (pos - head[0]) @ head[1:].T / 1048576; bone[:, 0] = np.where(q[:, 0] < 0, meta['bones'] + 1, meta['bones'])
        g = np.zeros(n, np.uint32)
        if matter[0] == BODICE: g = two(grain[:, 0], grain[:, 1] - 80000)
        if matter[0] == EYE: g = two(grain[:, 0] + 1024, grain[:, 1] + 1024 + 32768 * (grain[:, 2] < 0))
        if matter[0] == FEATHER: g = (np.clip(grain[:, 0], 0, 1023) | np.clip(grain[:, 1] + 1000, 0, 2047) << 10 | (grain[:, 2] & 2047) << 21).astype(np.uint32)
        # Lips and black round the eyes are laid on where they are looked at, not at the corners (keel-swan's lib/limelight), so that their edges stay sharp.
        paint = np.zeros((n, 2))
        if matter[0] == SKIN: head_ = np.zeros(n0, bool); head_[t['tri'][(t['parts'][t['of'], 3] - 1) % 32 == HEAD_]] = True; paint = np.clip(grain[:, 1:3], 0, 2000) * [1, 1]; paint[~head_[old], 0] = 0; g = two(paint[:, 0].astype(int), paint[:, 1].astype(int)); g[kind != 1] = 0
        if matter[0] == SKIN and (paint[:, 0] > 300).sum() > 200: l = l.copy(); l[:, :3] = l[:, :3] * np.clip((inside_nose(pos, nor, tri, paint[:, 0] > 300) - .12) / .4, .05, 1)[:, None]
        if matter[0] == SHOE and seed == 0: g = octa(threads(pos, grain, tri))
        c, r = looks_packed(l); s = share; packed = np.stack([two(pos[:, 0], pos[:, 1] - MID), two(pos[:, 2], kind | i << 8), octa(nor), (bone[:, 0] | bone[:, 1] << 8 | bone[:, 2] << 16 | bone[:, 3] << 24).astype(np.uint32),
            (np.minimum(s[:, 1], 1023) | np.minimum(s[:, 2], 1023) << 10 | np.minimum(s[:, 3], 1023) << 20).astype(np.uint32), c, r, g], 1); V.append(packed); order.append(np.stack([np.full(n, i), old], 1))
        # What gives: which corner, how far, how its slope changes, by what. After what Capstan tells come a breath in, the shapes of her shoulder blades, and what is there always.
        slid = ways.gives(t['over'], t['nor']); several = [(AIRY + 1 + k, slid[slid[:, 7] == k][:, :7]) for k in range(blades.SHAPES * 2 + 1)]
        for k, e in [*enumerate(t['gives']), *several]:
            if len(e): v = new[e[:, 0] // 3]; ok = (v >= 0) & ((np.abs(e[:, 1:4]).max(1) >= 6) | (np.abs(e[:, 4:]).max(1) >= 60)); gives.append(np.concatenate([(v[ok] + base)[:, None], e[ok, 1:], np.full((ok.sum(), 1), k)], 1))
        e = more[i]['airy']
        if len(e): v = new[e[:, 0]]; ok = v >= 0; gives.append(np.concatenate([(v[ok] + base)[:, None], e[ok, 1:] * 16, np.zeros((ok.sum(), 3), int), np.full((ok.sum(), 1), AIRY)], 1))
        if i in learnt:
            _, who, about, by = learnt[i]; v = new[who]; ok = (v >= 0) & (np.abs(by).max((0, 2)) > 0); rows = by.transpose(1, 0, 2)[ok].reshape(-1, 30); learn_of.append(np.stack([v[ok] + base, about[ok]], 1)); learn.append(rows)
        # Shoulders: each corner drawn smooth, with the two others of every triangle it is in, the right way round.
        w = np.zeros(n0, int); w[more[i]['who']] = more[i]['part']; w = w[old]; who = np.flatnonzero(w)
        if len(who):
            a, b, c = tri.astype(np.int64).T; e = np.concatenate([np.stack([a, b, c], 1), np.stack([b, c, a], 1), np.stack([c, a, b], 1)]); e = e[w[e[:, 0]] > 0]; e = e[np.argsort(e[:, 0], kind='stable')]; count = np.bincount(e[:, 0], minlength=n)[who]
            u_ = np.zeros((n0, 3), int); u_[more[i]['who']] = np.stack([more[i]['side'], more[i]['relax'], more[i]['edge']], 1); up_all.append(u_[old][who]); who_all.append(who + base); part_w.append(w[who]); ring.append(e[:, 1:] + base); first.extend((np.cumsum(count) + edge_total).tolist()); edge_total += len(e)
        # Coarser cuts of the same corners: within 0.1, 0.2, 0.7 and 2.5 mm. Only corners that one of these keeps are sent.
        whole = tri.reshape(-1); f = np.ascontiguousarray(pos.astype(np.float32)); thin = matter[0] in (FEATHER, HAIR)
        marks = np.ascontiguousarray(np.concatenate([nor / 16384, np.sqrt(np.maximum(l[:, :3], 0) / 4096), follows(bone, share), paint / 1000, bends([*enumerate(t['gives']), *several], n, new)], 1).astype(np.float32))
        # Where lips and eye black begin and end, every corner stays in the two finest cuts: with fewer, their edges were ragged close to.
        edge = np.zeros(n, np.uint8)
        if matter[0] == SKIN: q = np.c_[np.clip(paint[:, 0] * 1.3 - 200, 0, 1000), np.clip((paint[:, 1] - 1000) * 1.3, 0, 940)]; edge[tri[(np.ptp(q[tri], axis=1) > 60).any(1)]] = 1
        for k, mm in ((0, .1), (1, .2), (2, .7), (3, 2.5)):
            if thin: cuts[k].append(whole + base); continue
            o = np.zeros(whole.size, np.uint32); got = int(mo.simplify_with_attributes(o, whole.astype(np.uint32), f, marks, (np.r_[WEIGHTS * mm * 32, [40. * mm * 32] * 2, [1.] * 3, [9. * mm * 32] * 3] / np.ptp(pos, 0).max()).astype(np.float32), target_index_count=12, target_error=mm * 32, vertex_lock=edge if k < 2 else None, options=mo.SIMPLIFY_ERROR_ABSOLUTE)); o = o[:got]; o2 = np.zeros(got, np.uint32); mo.optimize_vertex_cache(o2, o, got, n); cuts[k].append(o2 + base)
        meta['items'].append(dict(i=i, matter=int(matter[0]), base=base, n=n, cuts=[int(cuts[k][-1].size) for k in range(4)])); base += n
    V = np.concatenate(V); order = np.concatenate(order); G = np.concatenate(gives); cuts = [np.concatenate(cuts[k]).astype(np.int64) for k in range(4)]; lof = np.concatenate(learn_of); learn = np.concatenate(learn)
    spot, by = spots(items, V, order, meta); G, first, extra, tilt, bones, soft_ = eased(V, order, items, G, np.concatenate(who_all), np.concatenate(part_w), np.array(first), np.concatenate(ring).astype(np.int64), cuts, spot[:, 4], np.concatenate(up_all))
    # From here on, only the corners that are drawn or that light is worked out at.
    kept_ = np.zeros(len(V), bool); kept_[spot[:, 4]] = True
    for c in cuts: kept_[c] = True
    new = np.cumsum(kept_) - 1; sizes = np.bincount(order[kept_, 0], minlength=len(items)); at = 0
    for it in meta['items']: it['base'], it['n'] = at, int(sizes[it['i']]); at += it['n']
    V, order, by = V[kept_], order[kept_], by[kept_]; N = len(V); np.save(os.path.join(folder, 'order.npy'), order); cuts = [new[c] for c in cuts]; spot[:, 4] = new[spot[:, 4]]
    G = G[kept_[G[:, 0]]]; G[:, 0] = new[G[:, 0]]; G = G[np.argsort(G[:, 0], kind='stable')]; start = np.zeros(N + 1, np.uint32); start[1:] = np.cumsum(np.bincount(G[:, 0], minlength=N)); ok = kept_[lof[:, 0]]; lof, learn = lof[ok], learn.reshape(len(ok), -1)[ok]; lid = np.full(N, 0xFFFFFFFF, np.uint32); lid[new[lof[:, 0]]] = np.arange(len(lof)) | lof[:, 1] << 28
    small = lambda a: np.clip(np.round(a / 128), -127, 127).astype(np.int64) & 255       # a change of slope, 1/2^14 over 128
    parts['V'] = V; parts['start'] = start; parts['lid'] = lid; parts['gives'] = np.stack([two(G[:, 1], G[:, 2]), two(G[:, 3], G[:, 7] | small(G[:, 4]) << 8), (small(G[:, 5]) | small(G[:, 6]) << 8).astype(np.uint32)], 1)[:, :3]
    parts['learn'] = i16(learn); parts['soft_first'] = np.stack([new[first[:, 0]].clip(0), first[:, 1], first[:, 2], first[:, 3]], 1).astype(np.uint32); parts['soft_bone'] = bones.astype(np.uint32); parts['soft'] = soft_.astype(np.float32); parts['soft_gives'] = extra; parts['soft_tilts'] = tilt; meta['soft'] = len(first) - 1
    for k in range(4): parts[f'cut{k}'] = cuts[k].astype(np.uint32)
    parts['spots'], parts['by_spots'] = spot, by
    # Hair: each strand a row of places along its middle, the strands in no order, so that any first part of them is thinner hair of the same shape.
    t = items[HAIR_ITEM]; p = t['pos']; m = (p[0::2] + p[1::2]) / 2; wide = np.linalg.norm(p[0::2] - p[1::2], axis=1); tr = t['tri']; a, b = tr.min(1) // 2, tr.max(1) // 2; link = np.zeros(len(m), bool); link[a[b == a + 1]] = True; ends = np.flatnonzero(~link); begins = np.r_[0, ends[:-1] + 1]; l = look[0][0::2]
    rng = np.random.default_rng(3); pick = rng.permutation(len(ends)); rows = []; seg = []; at = 0; mid = np.round(head[0]).astype(int); amount = []
    for s in pick:
        z, e = begins[s], ends[s]
        if e - z < 2: continue
        k = np.arange(z, e + 1); rows.append(k); seg.append(np.arange(at, at + len(k) - 1)); at += len(k); amount.append(len(k) - 1)
    # Points that the strand passes within 0.2 mm of anyway are left out; those that would still be there at 1.5 mm are marked, for hair seen from far off and for its shadow.
    k = np.concatenate(rows); amount = np.array(amount); q = m[k] / 32; z = np.cumsum(amount + 1) - amount - 1; near_, far_ = thinned(q, z, z + amount, .2), thinned(q, z, z + amount, 1.5); near_ |= far_; amount = np.add.reduceat(near_.astype(int), z) - 1; k, far_ = k[near_], far_[near_]
    c, _ = looks_packed(l[k]); q = np.round((m[k] - mid) * 4); parts['hair'] = np.stack([two(q[:, 0], q[:, 1]), two(q[:, 2], np.round(wide[k] * 16).astype(int) | far_ * 32768), c], 1); parts['long'] = amount.astype(np.uint16); meta['hair'] = dict(mid=mid.tolist(), points=len(k), strands=len(amount)); print('hair:', at, 'points,', len(k), 'sent,', far_.sum(), 'for far off')
    plan = kept.Row(os.path.join(folder, 'plan.txt')); meta['per'] = plan.one(); net = plan.all().reshape(-1, 4); fea = plan.all().reshape(-1, 12); assert plan.done()
    parts['net'] = net.astype(np.int32); parts['plume'] = fea.astype(np.int32); parts['sheet'] = np.concatenate([[len(a), *a] for a in (d['rest'], d['spoke'], d['hoop'])]).astype(np.int32)
    ready = kept.Row(os.path.join(folder, 'ready.txt')); r = ready.n; parts['ready'] = r.astype(np.int32); meta['stage'] = []
    sv = []; si = []; at = 0; to = 0
    for matter, pos, nor, tri, l in kept.stage(folder):
        c, r = looks_packed(l); f = pos.astype(np.float32); o = np.zeros((len(pos), 8), np.uint32); o[:, :3] = f.view(np.uint32); o[:, 3] = octa(nor); o[:, 4] = c; o[:, 5] = r; o[:, 6] = matter; sv.append(o); si.append(tri.reshape(-1) + at); meta['stage'].append(dict(matter=matter, first=to, count=int(tri.size))); at += len(pos); to += tri.size
    parts['set'] = np.concatenate(sv); parts['set_tri'] = np.concatenate(si).astype(np.uint32)
    where = {}; at = 0; blobs = []
    for k, a in parts.items():
        a = np.ascontiguousarray(a); b = a.tobytes(); b += b'\0' * (-len(b) % 4); where[k] = [at, a.size, a.dtype.str, len(b)]; blobs.append(b); at += len(b); print(f'{k:8} {a.shape} {len(b)/1e6:.2f} MB')
    meta['parts'] = where; h = json.dumps(meta).encode(); h += b' ' * (-len(h) % 4); raw = np.array([len(h)], np.uint32).tobytes() + h + b''.join(blobs); cut = where['cut0'][0]; body = b''.join(blobs)
    for name, b in (('her-1.bin', raw[:4 + len(h) + cut]), ('her-2.bin', body[cut:])): z = gzip.compress(b, 6); open(os.path.join(out, name), 'wb').write(z); print('whole', name, len(b) / 1e6, 'packed', len(z) / 1e6, 'corners', N)
    for name, w, h in (('cloth', 1024, 632), ('boards', 1024, 704)):
        im = Image.new('RGB', (w * 4, h * 4))
        for q in range(16): im.paste(Image.open(os.path.join(folder, f'{name}-{q}.png')).convert('RGB'), (q % 4 * w, q // 4 * h))
        im.save(os.path.join(out, name + '.webp'), quality=93, method=4)
if __name__ == '__main__': main(*sys.argv[1:3])
