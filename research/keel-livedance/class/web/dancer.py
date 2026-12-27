"""One of the class for the page, out of what programs/class_told wrote down.
      python3 -I dancer.py FOLDER WHO OUT [COARSER]       writes OUT/dancer-WHO.bin; COARSER, such as 1.2: how much further off cloth may be, for somebody who comes to more than 65,535 corners"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(1, os.path.join(sys.path[0], '..', '..', 'web'))
import numpy as np, meshoptimizer as mo, forms as F, pack as P
from boxed import boxed, two, octa, coloured, looked
SKIN, EYE, HAIR, NAIL, JERSEY, HOSE, SLIPPER, STRETCH = 1, 2, 3, 18, 70, 71, 72, 83; KIND = {SKIN: 1, EYE: 2, HAIR: 3, HOSE: 4, JERSEY: 5}
EYES = F.ALL; B = EYES + 2; HEAD = 9; FOLDS = F.CREASES; LIDS = 110; STRAPS = 112; HIPS = 120; STRANDS = 5000; THINGS = 132; CUTS = (.2, .6, 3.)                  # two bones more for the eyes; the lids give twice over, once for half shut and once for shut; how far wrong each cut may be, mm
def shut_to(p, by, about, eye, s):
    """The face with the lids so far shut, 1 for all the way: a lid goes round the eye and not through it (keel-swan's lib/acting)."""
    q = p + by * s; k = about > 0
    if k.any(): g = eye[about[k] - 1]; r0 = np.linalg.norm(p[k] - g, axis=1); r = r0 + (np.linalg.norm(p[k] + by[k] - g, axis=1) - r0) * s; q[k] = g + (q[k] - g) * (r / np.maximum(np.linalg.norm(q[k] - g, axis=1), 1))[:, None]
    return q
def poses(X, R, S, many=5):
    """The same corners as the class bends them, at the moments when they are least alike: a cut has to hold there as well, or skin that lies flat at rest loses the corners that a bent knuckle needs."""
    b = np.flatnonzero(np.abs(X).max((0, 2)) > 0); X, R, S = X[:, b], R[:, b], S[:, b]
    few = np.linspace(0, len(X) - 1, 64).astype(int); at = np.arange(0, len(R), 4); p = np.einsum('nbk,tbck->tnc', X[few][:, :, :3], R[at]) + np.einsum('nb,tbc->tnc', X[few][:, :, 3], S[at]); v = np.linalg.norm(p[:, :, None] - p[:, None], axis=3).reshape(len(at), -1)
    rest = X[few][:, :, :3].sum(1); far = np.abs(v - np.linalg.norm(rest[:, None] - rest[None], axis=2).reshape(-1)).max(1); got = []
    for _ in range(many): k = far.argmax(); got.append(at[k]); far = np.minimum(far, np.abs(v - v[k]).max(1))
    return np.concatenate([F.placed(X, R[k], S[k]) for k in got], 1)
def cut_of(pos, tri, marks, mm, bent=None):
    size = np.ptp(pos, 0).max(); o = np.zeros(tri.size, np.uint32); f = np.ascontiguousarray(pos, np.float32); w = P.WEIGHTS * mm * 32 / size; marks, w = (marks, w) if bent is None else (np.c_[marks, bent - bent.mean(0)], np.r_[w, np.full(bent.shape[1], 1 / size)]); w = w.astype(np.float32); got = int(mo.simplify_with_attributes(o, tri.reshape(-1).astype(np.uint32), f, np.ascontiguousarray(marks, np.float32), w, target_index_count=12, target_error=mm * 32, options=mo.SIMPLIFY_ERROR_ABSOLUTE)); o = o[:got]; o2 = np.zeros(got, np.uint32); mo.optimize_vertex_cache(o2, o, got, len(pos)); return o2
def giving(d):
    """What gives in the base's skin, thing by thing and bone by bone: [(thing, bone)] and [corner, that pair, 3]."""
    t = d['base']; n = len(t['pos']); w = F.shares(t, F.ALL); pairs = []; cols = []
    for k, g in enumerate(t['gives']):
        if not len(g): continue
        o = np.zeros((n, 3), np.float32); np.add.at(o, g[:, 0] // 3, g[:, 1:4] / 16); u = w[g[:, 0] // 3]
        for b in np.flatnonzero(u.max(0) > .02): pairs.append((k, b)); cols.append(o * w[:, b:b + 1])
    X = np.stack(cols, 1); del cols
    for g in d['give'][:2]:
        # only the corners drawn smooth, and those beside them
        who = np.unique(np.r_[g['who'], g['next']]); at = np.full(n, -1); at[who] = np.arange(len(who)); X[who] = F.eased(X[who], dict(g, who=at[g['who']], next=at[g['next']]))
    return np.array(pairs), X
def spots(pos, nor, area, colour, size=(105, 48)):
    """A few hundred places that stand for all of somebody where light goes from one part of them to another, and for each corner the four that it goes by."""
    from scipy.spatial import cKDTree
    small = (pos[:, 1] > 1400 * 32) | (np.abs(pos[:, 0]) > 600 * 32); cell = np.where(small, size[1], size[0]) * 32.; key = np.c_[np.floor(pos / cell[:, None]), nor > 0].astype(np.int64); _, of = np.unique(key, axis=0, return_inverse=True); of = of.reshape(-1); m = of.max() + 1; a = np.bincount(of, area, m); mean = lambda v: np.stack([np.bincount(of, v[:, c] * area, m) for c in range(v.shape[1])], 1) / np.maximum(a, 1e-9)[:, None]
    mid, rgb = mean(pos), mean(colour); off = ((pos - mid[of]) ** 2).sum(1); s = np.lexsort((off, of)); who = s[np.r_[True, of[s][1:] != of[s][:-1]]]; big = a > np.median(a) * .15; who, a, rgb = who[big], a[big] * a.sum() / a[big].sum(), rgb[big]
    t = cKDTree(np.c_[pos[who], nor[who] * 1500.]); r, j = t.query(np.c_[pos, nor * 1500.], k=5); w = np.maximum(1 / np.maximum(r[:, :4], 1) - 1 / np.maximum(r[:, 4:], 1), 1e-9); w /= w.sum(1)[:, None]; b = np.round(w * 255).astype(np.uint32); b[:, 0] += (255 - b.sum(1)).astype(np.uint32); j = j.astype(np.uint32)
    o = np.zeros((len(who), 8), np.uint32); f = o.view(np.float32); f[:, 0] = a / 32000 ** 2; f[:, 1:4] = rgb / 4096; o[:, 4] = who; return o, np.stack([j[:, 0] | j[:, 1] << 16, j[:, 2] | j[:, 3] << 16, b[:, 0] | b[:, 1] << 8 | b[:, 2] << 16 | b[:, 3] << 24], 1)
def under_hair(m, k, rest):
    """For each place on a hair: the corner of the skin nearest to it, whose light it has, and how much hair lies over it, 0 to 255: how far in it is from the outermost hair that way."""
    from scipy.spatial import cKDTree
    near = np.flatnonzero(rest[:, 1] > m[:, 1].min() - 3000); r, j = cKDTree(rest[near]).query(m[k]); mid = m.mean(0); v = m - mid; far = np.linalg.norm(v, axis=1); key = np.floor(v / np.maximum(far, 1)[:, None] * 8).astype(int) + 8; key = key @ np.array([289, 17, 1]); top = np.zeros(5000); np.maximum.at(top, key, far); deep = np.clip((top[key] - far)[k] / (10 * 32), 0, 1); return (near[j] | np.round(deep * 255).astype(int) << 16).astype(np.uint32)
def scalped(skin, colour, hair, hairs):
    """Skin with hair thick over it takes the hair's own dark, so that where hairs are left out it isn't a bald head that is seen. How much, by the hairs near each place."""
    from scipy.spatial import cKDTree
    t = cKDTree(hair[::3]); near = np.flatnonzero(t.query(skin, distance_upper_bound=12 * 32)[0] < 12 * 32); many = np.array([len(x) for x in t.query_ball_point(skin[near], 12 * 32)]); u = np.clip(many / max(np.percentile(many, 70), 1) * 1.5 - .35, 0, 1)[:, None] * .9; colour[near] = colour[near] * (1 - u) + hairs.mean(0) * .45 * u; return colour
def short_hairs(t, pairs):
    """Brows and lashes: each hair a ribbon of five pairs of corners that ends in a point. Thinned as skin is they would vanish, being narrower than what may be wrong, so every one is kept, by fewer pairs."""
    p = t['pos'] = t['pos'].copy(); n = len(p) // 10; assert len(p) == n * 10 and (t['tri'] // 10 == t['tri'][:, :1] // 10).all()
    if len(pairs) == 2: off = (p[6::10] - p[7::10]) // 2; p[8::10] += off; p[9::10] -= off                                      # drawn by its two ends alone it keeps its width to the last
    q = np.array(pairs) * 2; one = np.array([[a, a + 1, b, a + 1, b + 1, b] for a, b in zip(q, q[1:])]).reshape(-1); return (np.arange(n)[:, None] * 10 + one).reshape(-1).astype(np.uint32)
def filled(t, apart=4 * 32):
    """A garment's corners, and places on its faces between them where those are far apart, as a thick knit's are."""
    p, n, tri = t['pos'].astype(float), t['nor'].astype(float), t['tri']; q = p[tri]; far = np.linalg.norm(q - np.roll(q, 1, 1), axis=2).max(1); P, N = [p], [n]
    for k in range(2, 9):
        on = tri[(np.ceil(far / apart) == k) | ((k == 8) & (far > 8 * apart))]; w = np.array([(a, b, k - a - b) for a in range(k + 1) for b in range(k + 1 - a) if max(a, b, k - a - b) < k]) / k; P.append((w @ p[on]).reshape(-1, 3)); N.append((w @ n[on]).reshape(-1, 3))
    return dict(pos=np.concatenate(P), nor=np.concatenate(N))
def tucked(d, deep=6 * 32):
    """Where one garment is worn under another, the one beneath is drawn in, or its fewer and larger faces would show through. It begins only under the other's edge, and gently, or a pucker is seen beside it."""
    from scipy.spatial import cKDTree
    of = {m: [t for t in d['items'] if t['parts'][0, 0] in l] for m, l in ((JERSEY, (JERSEY, STRETCH)), (HOSE, (HOSE,)))}
    if not of[JERSEY] or not of[HOSE]: return
    def against(ts, us):
        p, n = (np.concatenate([u[k] for u in map(filled, us)]) for k in ('pos', 'nor')); tree = cKDTree(p); o = []
        for t in ts: r, j = tree.query(t['pos'], distance_upper_bound=20 * 32); near = np.isfinite(r); v = np.full(len(r), np.nan); m = np.zeros((len(r), 3)); m[near] = n[j[near]] / 16384; d_ = t['pos'][near] - p[j[near]]; v[near] = (d_ * m[near]).sum(1); aside = np.full(len(r), np.inf); aside[near] = np.linalg.norm(d_ - v[near][:, None] * m[near], axis=1); bare = aside > 5 * 32; u = np.clip((cKDTree(t['pos'][bare]).query(t['pos'])[0] / 32 - 2) / 12, 0, 1) if bare.any() else np.ones(len(r)); o.append((v, m, np.where(bare, 0, u * u * (3 - 2 * u))))
        return o
    off = against(of[JERSEY], of[HOSE]); inner, outer = (JERSEY, HOSE) if np.nanmedian(np.concatenate([o[0] for o in off])) < 0 else (HOSE, JERSEY); moved = 0
    for t, (v, m, part) in zip(of[inner], off if inner == JERSEY else against(of[HOSE], of[JERSEY])): k = (np.nan_to_num(v, nan=-1e9) > -deep) & (part > 0); t['pos'] = np.where(k[:, None], t['pos'] - m * ((np.nan_to_num(v) + deep) * part)[:, None], t['pos']); t['under'] = True; t['seen'] = ~(part >= 1)[t['tri']].all(1); moved += k.sum()                       # and what lies 14 mm and more inside the other's edges isn't drawn at all
    print('under:', inner, 'drawn in', moved)
def smoothed(pos, nor, keep):
    """Which way each corner that is kept faces: the middle of all those it stands for. One taken as it comes has a pore's or a tendon's own slope, and spread over a face ten times as wide that shows as a lump."""
    from scipy.spatial import cKDTree
    own = cKDTree(pos[keep]).query(pos)[1]; m = np.stack([np.bincount(own, nor[:, c], len(keep)) for c in range(3)], 1); has = np.linalg.norm(m, axis=1) > 1e-6; m = m[has][cKDTree(pos[keep][has]).query(pos[keep])[1]]; m /= np.linalg.norm(m, axis=1)[:, None]; ok = (m * nor[keep]).sum(1) > .77; return np.where(ok[:, None], m, nor[keep])
PIECE = 2000; BY_ROUGHNESS = {930: 62, 900: 64, 250: 65}          # a garment of keel-wardrobe's lib/stretch: its parts' `extra` from here on, and its four knits by how rough lib/stretch_look has them (63, nylon, by how far it is pulled)
def knitted(t, m, keep):
    """Where on its piece of cloth a corner is (across and down it, 1/16 mm); and which knit that is (8 bits), how much wider it is pulled than it was cut, thousandths (10), which piece (6), and 1 for a turned edge."""
    o = np.zeros((len(keep), 2), np.uint32); sewn = m not in (HOSE, JERSEY) and (t['parts'][:, 3] >= PIECE).any()
    if m in (HOSE, JERSEY): o[:, 1] = m
    elif sewn: of = np.zeros(len(t['pos']), int); of[t['tri'].reshape(-1)] = np.repeat(t['of'], 3); s = t['parts'][of[keep]]; knit = np.array([BY_ROUGHNESS.get(int(r), 63) for r in t['look'][keep, 3]]); o[:, 1] = (knit | np.clip(s[:, 2] - 1000, 0, 700) << 8 | (s[:, 3] - PIECE) % 100 << 18 | (s[:, 3] >= PIECE + 100) << 24) * (s[:, 3] >= PIECE)
    if o[:, 1].any(): o[:, 0] = two(*np.clip(t['grain'][keep][:, :2] >> 1, -32767, 32767).T)
    return o
def main(folder, who, out, coarser=1):
    d = F.person(folder, who); tucked(d); base = F.base_form(d); pairs, bg = giving(d); mv = F.moves(folder, who); eye = d['eye'].astype(float); R, S = F.with_toes(d, mv['turn'], mv['shift'], mv['toes'], mv['arch']); by = np.zeros((len(R), THINGS)); by[:, :mv['by'].shape[1]] = mv['by']
    if d['hip']: shapes, by[:, HIPS:] = F.filled(d, R, S, base, bg, pairs, by); bg = np.concatenate([bg, shapes], 1); pairs = np.r_[pairs, [[HIPS + k, 0] for k in range(THINGS - HIPS)]]; del shapes
    mv['by'] = by; print('ready', len(pairs))
    V, terms, count, gv, gcount, tris, wrong, turned = [], [], [], [], [], [[], [], []], [], []; at = 0; held = by[:, STRAPS:HIPS]; rest_all, nor_all, area_all, col_all = [], [], [], []
    for i, t in enumerate(d['items']):
        if i == 0: continue
        hairs = short_hairs(t, (0, 2, 4) if i == 1 else (0, 4)) if t['parts'][0, 0] == HAIR else None
        pos, nor, m = t['pos'].astype(float), t['nor'] / 16384, t['parts'][0, 0]; matter = np.zeros(len(pos), int)
        for c in range(3): matter[t['tri'][:, c]] = t['parts'][t['of'], 0]
        l = t['look'].astype(float); l = np.repeat(np.median(l, 0)[None], len(l), 0) if m in (HOSE, JERSEY) else l; kind = np.array([KIND.get(x, 0) for x in range(100)])[matter]; X = None
        w = F.shares(t, F.ALL) if m != HOSE and m != JERSEY else None
        marks = np.c_[nor, np.sqrt(np.maximum(l[:, :3], 0) / 4096), P.follows(t['bone'], t['share'])]; X = F.forms(d, i, base) if i != d['eyes'] else None; bent = poses(X, R, S) if X is not None else None; tri = t['tri'][t['seen']] if 'seen' in t else t['tri']; cuts = [hairs] * 3 if m == HAIR else [cut_of(pos, tri, marks, mm * (.7 if i == 3 else 1.25 if t.get('under') else 1) * (1 if m == SKIN else float(coarser)), bent) for mm in CUTS]; keep = np.unique(np.concatenate(cuts)); new = np.full(len(pos), -1); new[keep] = np.arange(len(keep)); n = len(keep)
        if m == SKIN: nor = nor.copy(); nor[keep] = smoothed(pos, nor, keep)
        X = X[keep] if X is not None else None; full = np.zeros((n, B, 4), np.float32)
        if X is None: side = (pos[keep][:, 0] < 0).astype(int); full[np.arange(n), EYES + side] = np.c_[pos[keep], np.ones(n)]
        else: full[:, :F.ALL] = X
        G = [np.zeros((n, 0, 3), np.float32)]; names = [np.zeros((0, 2), int)]
        if len(t['on'][0]):
            for k in range(0, len(pairs), 40): G.append(F.gives(d, i, bg[:, k:k + 40])[keep]); names.append(pairs[k:k + 40])
            if len(t['cling']['tie']):
                on = F.by_straps(t)[0]; bone, shapes, much = F.strapped(t, R, S, F.bare(d, i)[on], F.forms(d, i, base, True)[on], np.concatenate([F.gives(d, i, bg[:, k:k + 40], True)[on] for k in range(0, len(pairs), 40)], 1), pairs, mv['by']); held[:, :much.shape[1]] += much; G.append(shapes[keep]); names.append(np.array([[STRAPS + k, bone] for k in range(much.shape[1])]))
        if i in d['learnt']:
            who_, about, by = d['learnt'][i]; p = pos[who_]; z = np.zeros((len(pos), 2, 3), np.float32); z[who_] = np.stack([shut_to(p.copy(), by[0, :, :3], about, eye, s) - p for s in (.5, 1)], 1); G.append(z[keep]); names.append(np.array([[LIDS, HEAD], [LIDS + 1, HEAD]]))
        # The cloth's own folds (keel-athletes' lib/creases), after it has been laid and evened, turned by the bones that carry the corner.
        for k, f in enumerate(t['gives'][FOLDS:] if len(t['gives']) > FOLDS else []):
            if not len(f): continue
            z = np.zeros((len(pos), 3), np.float32); np.add.at(z, f[:, 0] // 3, f[:, 1:4] / 16); z = z[keep]; w = full[:, :, 3]
            for b in np.flatnonzero(w[np.abs(z).max(1) > 0].max(0, initial=0) > .02): G.append((z * w[:, b:b + 1])[:, None]); names.append(np.array([[FOLDS + k, b]]))
        G = np.concatenate(G, 1); names = np.concatenate(names); pp = pos[keep]
        # Small terms are left out, and what they came to is given to the greatest.
        heavy = np.abs(full[:, :, 3]) * 6000 + np.linalg.norm(full[:, :, :3] - full[:, :, 3:] * pp[:, None], axis=2); top = np.argsort(-heavy, 1)[:, :8]; ok = np.take_along_axis(heavy, top, 1) > 9; ok[:, 0] = True; r = np.arange(n)[:, None]; some = full[r, top] * ok[:, :, None]; some[:, 0] += full.sum(1) - some.sum(1)
        a, b = np.nonzero(ok); terms.append(np.c_[top[a, b], some[a, b]]); count.append(ok.sum(1)); q = np.linalg.norm(G, axis=2) > 9; a, b = np.nonzero(q); gv.append(np.c_[names[b], G[a, b]]); gcount.append(q.sum(1)); wrong.append(np.linalg.norm(G * ~q[:, :, None], axis=2).max() if G.size else 0)
        g = np.zeros(n, np.uint32); s = t['parts'][0]
        if m == HOSE: g[:] = (1000 if 0 < t['dye'] <= 1001 else int(np.clip(s[3], 0, 1023))) | int(np.clip(s[2], 0, 1023)) << 10; g |= np.clip(t['grain'][keep][:, 2], 0, 4000).astype(np.uint32) << 20
        if m == EYE: gr = t['grain'][keep]; g = two(gr[:, 0] + 1024, gr[:, 1] + 1024 + 32768 * (gr[:, 2] < 0))
        if m == JERSEY: g = np.clip(t['grain'][keep][:, 2], 0, 4000).astype(np.uint32)
        sewn = knitted(t, m, keep); turned.append(np.full(n, not len(t['on'][0]) and not len(d['give'][i + 2]['who'])) & (gcount[-1] == 0))
        if m not in (HOSE, JERSEY): g = np.where(sewn[:, 1] > 0, np.clip(t['grain'][keep][:, 2], 0, 8000), g).astype(np.uint32)
        o = np.zeros((n, 8), np.uint32); o[:, 0] = octa(nor[keep]); o[:, 1] = kind[keep].astype(np.uint32) | i << 8; o[:, 2] = coloured(l[keep]); o[:, 3] = looked(l[keep]); o[:, 4] = g; o[:, 6:] = sewn; V.append(o); rest_all.append(pp); nor_all.append(nor[keep]); col_all.append(l[keep, :3])
        for k in range(3): tris[k].append(new[cuts[k]].astype(np.int64) + at)
        print(i, m, len(pos), '->', n, [len(c) // 3 for c in cuts], 'terms', round(ok.sum() / n, 1), 'gives', round(q.sum() / n, 1), flush=True); at += n
    V = np.concatenate(V); terms = np.concatenate(terms); gv = np.concatenate(gv); rest = np.concatenate(rest_all); nor = np.concatenate(nor_all); assert at < 65536, at
    # Slopes: from the faces round a corner as it is drawn, and how the finer sheet's slope stands to theirs at rest.
    fine = np.concatenate(tris[0]).reshape(-1, 3); lost = np.setdiff1d(np.arange(at), fine); mid = np.concatenate(tris[1]).reshape(-1, 3); fine_ = np.r_[fine, mid[np.isin(mid, lost).any(1)]]
    # Bare skin that only follows bones has its slope turned by them, as Capstan does: a few long faces over a knuckle would show as lumps.
    turned = np.concatenate(turned); e = np.concatenate([np.stack([fine_[:, k], fine_[:, (k + 1) % 3], fine_[:, (k + 2) % 3]], 1) for k in range(3)]); e = e[~turned[e[:, 0]]]; e = e[np.argsort(e[:, 0], kind='stable')]; ring = np.bincount(e[:, 0], minlength=at); start = np.r_[0, np.cumsum(ring)]; f = np.cross(rest[e[:, 1]] - rest[e[:, 0]], rest[e[:, 2]] - rest[e[:, 0]]); m = np.stack([np.bincount(e[:, 0], f[:, c], at) for c in range(3)], 1); m /= np.maximum(np.linalg.norm(m, axis=1), 1e-9)[:, None]
    side = np.zeros((at, 3)); has = ring > 0; side[has] = rest[e[start[:-1][has], 1]] - rest[has]; u = side - m * (side * m).sum(1)[:, None]; u /= np.maximum(np.linalg.norm(u, axis=1), 1e-9)[:, None]; v = np.cross(m, u); V[:, 5] = octa(np.stack([(nor * x).sum(1) for x in (u, v, m)], 1)); V[turned, 5] = octa(nor[turned])
    # Each bone's terms are told from the middle of what it carries.
    bone = terms[:, 0].astype(int); w = np.abs(terms[:, 4]); own = np.repeat(np.arange(at), np.concatenate(count)); s = np.maximum(np.bincount(bone, w, B), 1e-9); pivot = np.stack([np.bincount(bone, w * rest[own, c], B) for c in range(3)], 1) / s[:, None]
    for k in (0, 1): pivot[F.TOES + k * 4 + 3] = d['foot'][k][0] + (d['foot'][k][1:] / 1048576).T @ (np.array([0, -.3, .6]) * d['long'])   # under the toes, where the page darkens the floor
    c = terms[:, 1:4] - terms[:, 4:] * pivot[bone]; print('furthest from its bone, mm', np.abs(c).max() / 32)
    T = np.stack([(bone | (np.round(terms[:, 4] * 16384).astype(np.int64) & 65535) << 16).astype(np.uint32), two(np.round(c[:, 0]), np.round(c[:, 1])), two(np.round(c[:, 2]), np.zeros(len(c)))], 1); G = np.stack([two(np.round(gv[:, 2] * 16), np.round(gv[:, 3] * 16)), two(np.round(gv[:, 4] * 16), gv[:, 0].astype(int) | gv[:, 1].astype(int) << 8)], 1)
    tr = np.concatenate(tris[0]).reshape(-1, 3); ar = np.linalg.norm(np.cross(rest[tr[:, 1]] - rest[tr[:, 0]], rest[tr[:, 2]] - rest[tr[:, 0]]), axis=1) / 6; area = sum(np.bincount(tr[:, k], ar, at) for k in range(3)); sp, near = spots(rest, nor, area, np.concatenate(col_all))
    # Movement: the bones at every line of the class, as turns (four numbers) and places of their pivots from the hips.
    n = len(mv['turn']); eR, eS = F.looking(d, R[:, HEAD], S[:, HEAD], eye, mv['gaze']); R, S = np.concatenate([R, eR], 1), np.concatenate([S, eS], 1); pl = np.einsum('nbij,bj->nbi', R, pivot) + S
    from scipy.spatial.transform import Rotation
    U, _, Vt = np.linalg.svd(R.reshape(-1, 3, 3)); q = Rotation.from_matrix(U @ Vt).as_quat().reshape(n, B, 4)
    for k in range(1, n): q[k] *= np.where((q[k] * q[k - 1]).sum(1) < 0, -1, 1)[:, None]
    hips = mv['hips'].astype(float); go = np.round((pl - hips[:, None]) * .5); print('furthest from the hips', np.abs(go).max() / 16); assert np.abs(go).max() < 32768; s = mv['shut'] / 1024; by = np.round(np.clip(mv['by'], -32767, 32767)).astype(np.int16); by[:, LIDS], by[:, LIDS + 1] = 4096 * s * (1 - s), 1024 * s * (2 * s - 1)
    # Hair: every strand a row of places along its middle, the strands in no order, so that any first part of them is thinner hair of the same shape.
    t = d['items'][0]; p = t['pos']; m = (p[0::2] + p[1::2]) / 2; wide = np.linalg.norm(p[0::2] - p[1::2], axis=1); a, b = t['tri'].min(1) // 2, t['tri'].max(1) // 2; link = np.zeros(len(m), bool); link[a[b == a + 1]] = True; ends = np.flatnonzero(~link); begins = np.r_[0, ends[:-1] + 1]; ok = ends - begins >= 2; all_ = ok.sum(); pick = np.random.default_rng(3).permutation(np.flatnonzero(ok))[:STRANDS]; rows = [np.arange(begins[s], ends[s] + 1) for s in pick]; many = np.array([len(r) for r in rows]); k = np.concatenate(rows); z = np.cumsum(many) - many; stay = P.thinned(m[k] / 32, z, z + many - 1, 1.5); many = np.add.reduceat(stay.astype(int), z); k = k[stay]; mid = np.round(d['head'][0]).astype(int); x = np.round((m[k] - mid) * 4); hair = np.stack([two(x[:, 0], x[:, 1]), two(x[:, 2], np.round(wide[k] * 16)), coloured(t['look'][0::2][k].astype(float)), under_hair(m, k, rest)], 1)
    on = np.flatnonzero((V[:, 1] & 255) == KIND[SKIN]); V[on, 2] = coloured(scalped(rest[on], np.concatenate(col_all)[on].astype(float), m[k], t['look'][0::2][k][:, :3].astype(float)))
    meta = dict(who=int(who), corners=at, bones=B, things=THINGS, every=40, pivot=(pivot / 32000).tolist(), eye=(eye / 32000).tolist(), head=HEAD, mid=(mid / 32000).tolist(), strands=[int(len(many)), int(all_)], moments=n, eyes=EYES, frame=(d['head'][1:] / 1048576).tolist())
    boxed(f'{out}/dancer-{who}.bin', meta, dict(V=V, first=np.r_[0, np.cumsum(np.concatenate(count))].astype(np.uint32), terms=T, gfirst=np.r_[0, np.cumsum(np.concatenate(gcount))].astype(np.uint32), gives=G, ring_first=start.astype(np.uint32), ring=(e[:, 1] | e[:, 2] << 16).astype(np.uint32), cut0=np.concatenate(tris[0]).astype(np.uint32), cut1=np.concatenate(tris[1]).astype(np.uint32), cut2=np.concatenate(tris[2]).astype(np.uint32), spots=sp, near=near, hair=hair, long=many.astype(np.uint16), turns=np.round(q * 32767).astype(np.int16), places=go.astype(np.int16), hips=(hips / 32000).astype(np.float32), by=by))
    np.save(f'{folder}/rest-{who}.npy', rest); print('corners', at, 'spots', len(sp), 'hair points', len(k), 'of', all_, 'strands')
if __name__ == '__main__': main(*sys.argv[1:5])
