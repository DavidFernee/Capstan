"""Where each corner of somebody goes, as a sum over their bones whose terms never change.

keel-studio carries a hidden body by its bones, draws it smooth about the shoulders and the hips, lays skin and cloth on it, evens the cloth, and draws the tights smooth between the legs. Every one of those steps is a sum over
corners, and a corner is a sum over bones, so where anything ends up is a sum over bones too. The terms are worked out here once, and a graphics chip needs one step for all of it.

A field is an array [corner, bone, 4]: the place is the sum over bones of turn x the first three + shift x the fourth."""
import os, sys, ctypes, subprocess, tempfile; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'web'))
import numpy as np, kept
Row = kept.Row
_lib = None
def lib():
    global _lib
    if _lib is None: to = os.path.join(tempfile.mkdtemp(), 'smooth.so'); subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-shared', '-fPIC', '-o', to, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'smooth.c')], check=True); _lib = ctypes.CDLL(to)
    return _lib
_f = lambda a: a.ctypes.data_as(ctypes.POINTER(ctypes.c_float)); _i = lambda a: a.ctypes.data_as(ctypes.POINTER(ctypes.c_int)); _l = ctypes.c_long
def i32(a): return np.ascontiguousarray(a, np.int32)

def person(folder, who):
    """The kept person, with the shares, looks and smoothing that programs/class_told wrote down."""
    h = Row(f'{folder}/kept-{who}.txt', [f'{folder}/kept-{who}-more.txt']); tag = h.one(); h.one()
    for _ in range(h.one()): h.take(15); h.take(12 * h.one()); h.take(12 * h.one()); h.take(3 * h.one()); h.take(3 * h.one()); h.all(); h.all(); h.all()
    def borne():
        t = dict(parts=h.take(5 * h.one()).reshape(-1, 5))
        for k in ('pos', 'nor', 'grain', 'tri', 'of', 'bone', 'share'): t[k] = h.all()
        for k, w in (('pos', 3), ('nor', 3), ('grain', 3), ('tri', 3), ('bone', 4), ('share', 4)): t[k] = t[k].reshape(-1, w)
        t['gives'] = [h.all().reshape(-1, 7) for _ in range(h.one())]; return t
    items = [borne() for _ in range(h.one())]; base = borne(); shoes = h.all(); d = dict(items=items, base=base, shoes=shoes, eye=h.take(6).reshape(2, 3), per=h.one(), eyes=h.one(), learnt={})
    for _ in range(h.one()): i = h.one(); w, about, by = h.all(), h.all(), h.all(); d['learnt'][i] = (w, about, by.reshape(5, -1, 6))
    assert h.one() == tag and h.done(); h = Row(f'{folder}/told-{who}.txt'); all_ = [base] + items; assert h.one() == len(all_)
    for t in all_: t['bone'], t['share'] = h.all().reshape(-1, 4), h.all().reshape(-1, 4)
    for t in items: t['look'] = h.take(8 * h.one()).reshape(-1, 8)
    d['give'] = [dict(who=h.all(), part=h.all(), first=h.all(), next=h.all()) for _ in range(len(items) + 2)]
    for t in items: t['on'] = (h.all().reshape(-1, 3), h.all().reshape(-1, 3), h.all().reshape(-1, 3))
    d['even'] = [(h.all().reshape(-1, 3), h.all()) for _ in range(h.one())]; 
    for t in all_: t['pos'], t['nor'] = h.all().reshape(-1, 3), h.all().reshape(-1, 3)                             # their feet are brought to a dancer's shape as they are read (keel-studio's lib/sole)
    assert h.one() == 2; d['foot'] = h.take(24).reshape(2, 4, 3); d['long'] = h.one(); d['head'] = h.take(12).reshape(4, 3)
    for t in items: t['cling'] = dict(even=h.one(), like=h.all(), tie=h.all().reshape(-1, 2), long=h.all(), share=h.all())
    for t in all_:
        was = t['gives']; t['gives'] = []
        for k in range(h.one()):
            if k >= CREASES: t['gives'].append(h.all().reshape(-1, 7)); continue
            n = h.one() // 7; g = was[k] if k < len(was) else np.zeros((0, 7), int); assert n in (0, len(g)); t['gives'].append(g[:n])
    at_ease(d, h.all()); d['hip'] = [(h.all().reshape(-1, 3), h.all()) for _ in range(h.one())]
    for t in items: t['dye'] = h.one()
    d['top'] = next((i for i, t in enumerate(items) if t['parts'][0, 0] == 83 and t['pos'][:, 1].max() > d['foot'][0][0, 1] + 1100 * 32), -1) if len(d['hip']) > 3 else -1      # whose cloth is drawn straight between the legs
    assert h.done(); return d

CREASES = 92                                                                                                 # which of what gives is the first of the folds of close knit
def at_ease(d, does):
    """What a face does all through the class (keel-swan's lib/acting: a frown let go, lips closed) is put into it at rest."""
    for i, (who, about, by) in d['learnt'].items():
        t = d['items'][i]; p, n = t['pos'][who].astype(float), t['nor'][who].astype(float); u = does[:, None, None] / 1024; go = (by * u).sum(0); q = p + go[:, :3]; k = about > 0
        if k.any(): g = d['eye'][about[k] - 1].astype(float); far = lambda x: np.linalg.norm(x - g, axis=-1); r = far(p[k]) + ((far(p[k] + by[:, k, :3]) - far(p[k])) * u[:, :, 0]).sum(0); q[k] = g + (q[k] - g) * (r / np.maximum(far(q[k]), 1))[:, None]
        n += go[:, 3:]; t['pos'] = t['pos'].copy(); t['nor'] = t['nor'].copy(); t['pos'][who] = np.round(q); t['nor'][who] = np.round(n * 16384 / np.maximum(np.linalg.norm(n, axis=1), 1)[:, None])

def moves(folder, who):
    """Every line of the class: the bones (turns, then shifts), the things that give, how far the toes and the arches are bent, the lids, the gaze, and where the hips are."""
    h = Row(f'{folder}/moves-{who}.txt'); o = dict(m=[], by=[], rest=[])
    for _ in range(h.one()): o['m'].append(h.all().reshape(-1, 12)); o['by'].append(h.all()); o['rest'].append(h.take(10))
    assert h.done(); o = {k: np.array(v) for k, v in o.items()}; m = o['m'].astype(float) / 1048576; return dict(turn=m[:, :, :9].reshape(len(m), -1, 3, 3), shift=m[:, :, 9:], by=o['by'], toes=o['rest'][:, :2], arch=o['rest'][:, 2:4], shut=o['rest'][:, 4], gaze=o['rest'][:, 5:7], hips=o['rest'][:, 7:])

BONES = 74; TOES, ARCH, ALL = BONES, BONES + 8, BONES + 12; FOOT = (21, 48); BALL = (64, 65)  # a thigh is five bones here; then the bend of each foot's toes in four steps, and that of each arch in two
def shares(t, B): w = np.zeros((len(t['pos']), B), np.float32); r = np.arange(len(w)); [np.add.at(w, (r, t['bone'][:, k]), t['share'][:, k] / 1024) for k in range(4)]; return w
def field(w, v, one=1): v = np.c_[v, np.full(len(v), one)].astype(np.float32); return w[:, :, None] * v[:, None, :]
def eased(X, s, lost_w=None, rest=None):
    """X drawn smooth where s says, and what that would take away from the rest pose put back."""
    if not len(s['who']): return X
    n, k = len(X), int(np.prod(X.shape[1:])); flat = np.ascontiguousarray(X.reshape(n, k)); Y = flat.copy(); who, first, next_ = i32(s['who']), i32(s['first']), i32(s['next']); lib().one_by_one(_f(Y), _l(k), _i(who), _l(len(who)), _i(first), _i(next_), 70); go = Y[who] - flat[who]
    if rest is not None: p = np.ascontiguousarray(rest, np.float32); q = p.copy(); lib().one_by_one(_f(q), _l(3), _i(who), _l(len(who)), _i(first), _i(next_), 70); go += field(lost_w[who], (p - q)[who], 0).reshape(len(who), k)
    flat[who] += go * (s['part'] / 1024)[:, None].astype(np.float32); return flat.reshape(X.shape)
def together(X, tri, by, self_, times):
    n, k = len(X), int(np.prod(X.shape[1:])); Y = np.ascontiguousarray(X.reshape(n, k)); tri = i32(tri); by = np.ascontiguousarray(by, np.float32); lib().together(_f(Y), _l(n), _l(k), _i(tri), _l(len(tri)), _f(by), int(self_), times); return Y.reshape(X.shape)
def laid(X, base, t):
    """X laid on the base: each corner by the three of the base nearest to it."""
    to, by, _ = t['on']; Y = sum(base[to[:, k]] * (by[:, k] / 1024)[(slice(None),) + (None,) * (base.ndim - 1)].astype(np.float32) for k in range(3)); return Y

def clung(X, t, go, loose=False):
    """X with how far each corner has to go from where its bones alone would have it: evened out, sewn sheets as one and straps for longer, and as much of it as there is of a slipper's drawstring. loose: as it is before its straps are evened further."""
    c, tri, all_ = t['cling'], t['tri'], np.ones(len(X), np.float32); like = c['like']
    if len(like): go = go.copy(); many = np.bincount(like, minlength=len(X)); own = np.flatnonzero(like == np.arange(len(X))); extra = np.flatnonzero(like != np.arange(len(X))); np.add.at(go, like[extra], go[extra]); go[own] /= many[own].reshape((-1,) + (1,) * (X.ndim - 1)).astype(np.float32); tri = like[tri]
    go = together(go, tri, all_, 1, c['even'])
    if len(c['tie']) and not loose: on = np.zeros(len(X), np.float32); on[c['tie'].reshape(-1)] = 1; go = together(go, tri, on, 1, 43)                    # what a strap's threads hold back isn't a sum: see `strapped`
    if len(like): go = go[like]
    if len(c['share']): go *= (c['share'] / 1024).astype(np.float32).reshape((-1,) + (1,) * (X.ndim - 1))
    return X + go

def smooth(u): u = np.clip(u, 0, 1); return u * u * (3 - 2 * u)
def steps(u, n): return [np.maximum(1 - np.abs(u * n - k), 0) for k in range(1, n + 1)]                       # what each of n steps of a bend has where u of it is wanted
def arched(d, s, w, pos, near=False):
    """What a foot's own bone carries of the front of it goes to the two bones of its arch, half its bend and all of it, and then to the four of its toes (keel-studio's lib/sole). The body's own toe bones go flat with the foot."""
    o, F, L = d['foot'][s][0], (d['foot'][s][1:] / 1048576).T, d['long']; v = (pos - o) @ F; w[:, FOOT[s]] += w[:, BALL[s]]; w[:, BALL[s]] = 0; toe = smooth((v[:, 2] - L * .39) / (L * .16)); u = smooth((v[:, 2] - L * .08) / (L * .29)) * (1 - smooth((v[:, 1] - L * .02) / (L * .2)))
    if near: here = (np.abs(v[:, 0]) <= L * .35) & (v[:, 1] <= L * .25) & (v[:, 1] >= -L * .6) & (v[:, 2] <= L * 1.1); u, toe = u * here, toe * here
    a, b = steps(u, 2); mine = w[:, FOOT[s]].copy(); w[:, FOOT[s]] = mine * (1 - a - b); w[:, ARCH + s * 2] += mine * a; w[:, ARCH + s * 2 + 1] += mine * b
    part = steps(toe, 4); go = w.copy() if not near else np.where(np.isin(np.arange(ALL), (FOOT[s], ARCH + s * 2, ARCH + s * 2 + 1)), w, 0); much = go.sum(1); w -= go * sum(part)[:, None]; w[:, TOES + s * 4:TOES + s * 4 + 4] += np.stack(part, 1) * much[:, None]; return w
def toed(d, i, t):
    """A thing's shares; a slipper's have the bones of the arch and the toes."""
    w = shares(t, ALL); s = [k for k in (0, 1) if d['shoes'][k] == i]; return arched(d, s[0], w, t['pos']) if s else w
def looking(d, R, S, eye, gaze):
    """The two eyes at some moments: turned about their middles as far as they look aside and up, tenths of a degree, from where the head faces."""
    H = (d['head'][1:] / 1048576).T; a, b = np.radians(gaze / 10).T; N = np.zeros((len(R), 3, 3)); s1, c1, s2, c2 = np.sin(a), np.cos(a), np.sin(b), np.cos(b)
    N[:, 0, 0] = c1; N[:, 0, 1] = -s2 * s1; N[:, 0, 2] = c2 * s1; N[:, 1, 1] = c2; N[:, 1, 2] = s2; N[:, 2, 0] = -s1; N[:, 2, 1] = -s2 * c1; N[:, 2, 2] = c2 * c1; T = R @ (H @ N @ H.T)
    return np.repeat(T[:, None], 2, 1), np.stack([(R - T) @ g + S for g in eye], 1)
def with_toes(d, turn, shift, toes, arch):
    """The bones at some moments, with those of the arches and the toes added."""
    n = len(turn); T = np.zeros((n, ALL, 3, 3)); S = np.zeros((n, ALL, 3)); T[:, :BONES], S[:, :BONES] = turn, shift
    for s in (0, 1):
        o = d['foot'][s][0].astype(float); F = (d['foot'][s][1:] / 1048576).T; L = d['long']; foot = FOOT[s]
        def bent(angle, about, on):
            """A bone that turns with bone `on`, and by an angle more about a place in the foot at rest."""
            a = angle * 2 * np.pi / 65536; c, e = np.cos(a), np.sin(a); R = np.zeros((n, 3, 3)); R[:, 0, 0] = 1; R[:, 1, 1] = c; R[:, 1, 2] = e; R[:, 2, 1] = -e; R[:, 2, 2] = c
            Q = F @ R @ F.T; at = np.array(about, float); q = o + (F @ (at - (R @ at[None, :, None])[:, :, 0]).T).T - (Q @ o); return T[:, on] @ Q, S[:, on] + (T[:, on] @ q[:, :, None])[:, :, 0]
        for k, part in enumerate((.5, 1)): T[:, ARCH + s * 2 + k], S[:, ARCH + s * 2 + k] = bent(-arch[:, s] * part, [0, -(L * 13 // 100), L * 20 // 100], foot)
        for k, part in enumerate((.25, .5, .75, 1)): T[:, TOES + s * 4 + k], S[:, TOES + s * 4 + k] = bent(toes[:, s] * part, [0, -(L * 24 // 100), L * 47 // 100], ARCH + s * 2 + 1)
    return T, S

def bare(d, i): t = d['items'][i]; w = toed(d, i, t); return eased(field(w, t['pos']), d['give'][i + 2], w, t['pos'])                     # as its bones alone have it
def forms(d, i, base, loose=False):
    """The field of thing i, all its corners."""
    t = d['items'][i]; X = bare(d, i)
    if len(t['on'][0]): X = clung(X, t, laid(X, base, t) + field(shares(t, ALL), t['on'][2] / 16., 0) - X, loose)
    if t['parts'][0, 0] == 71 and len(d['even']): X = together(X, d['even'][0][0], d['even'][0][1] / 1024, 0, 30)
    if i == d['top']: X = together(X, d['hip'][3][0], d['hip'][3][1] / 1024, 0, 40)
    return X
def base_form(d): t = d['base']; w = arched(d, 1, arched(d, 0, shares(t, ALL), t['pos'], True), t['pos'], True); X = field(w, t['pos']); return eased(eased(X, d['give'][0], w, t['pos']), d['give'][1], w, t['pos'])
def base_gives(d):
    """[corner, thing, 3]: how far each thing that gives moves the base's skin at 1024, at rest."""
    t = d['base']; X = np.zeros((len(t['pos']), len(t['gives']), 3), np.float32)
    for k, g in enumerate(t['gives']): np.add.at(X.reshape(-1, len(t['gives']), 3), (g[:, 0] // 3, k), g[:, 1:4] / 16)
    return eased(eased(X, d['give'][0]), d['give'][1])
def gives(d, i, base, loose=False):
    """The same for thing i that lies on the base. It is carried by the same bones as the corner itself, blended."""
    t = d['items'][i]; X = np.zeros((len(t['pos']), base.shape[1], 3), np.float32)
    if len(t['on'][0]): X = eased(X, d['give'][i + 2]); X = clung(X, t, laid(X, base, t) - X, loose)
    if t['parts'][0, 0] == 71 and len(d['even']): X = together(X, d['even'][0][0], d['even'][0][1] / 1024, 0, 30)
    if i == d['top']: X = together(X, d['hip'][3][0], d['hip'][3][1] / 1024, 0, 40)
    return X
def filled(d, turn, shift, base, G, pairs, by, every=4, many=12):
    """What fills the hollow where a thigh leaves the hips (keel-studio's `filled_out`): only what lies too far in is moved, so it isn't a sum. Told from the hips, as `strapped` tells what straps do; G: what gives in the base."""
    use = [h for h in d['hip'][:3] if len(h[0])]; who = np.unique(np.concatenate([h[0].reshape(-1) for h in use])); new = np.full(len(base), -1); new[who] = np.arange(len(who)); X = base[who]; G = G[who]; skin = np.unique(new[np.concatenate([h[0] for h in use])], axis=0); f = np.cross(d['base']['pos'][who][skin[:, 1]] - d['base']['pos'][who][skin[:, 0]], d['base']['pos'][who][skin[:, 2]] - d['base']['pos'][who][skin[:, 0]]).astype(float); side = np.sign((f * d['base']['nor'][who][skin[:, 0]]).sum(1).mean()); bones = np.flatnonzero(np.abs(X).max((0, 2)) > 0); at = np.unique(np.r_[np.arange(0, len(turn), every), len(turn) - 1]); D = np.zeros((len(at), len(who), 3), np.float32); parts = [(i32(new[tri]), np.ascontiguousarray(b[who] / 1024, np.float32), 260 - k // 2 * 200) for k, (tri, b) in enumerate(d['hip'][:3]) if len(tri)]
    for n, k in enumerate(at):
        p = placed(X[:, bones], turn[k][bones], shift[k][bones]); u = by[k][pairs[:, 0]] / 1024; on = np.flatnonzero(np.abs(u) > .005)
        if len(on): p += np.einsum('nkc,kdc->nd', G[:, on], turn[k][pairs[on, 1]] * u[on][:, None, None])
        face = np.cross(p[skin[:, 1]] - p[skin[:, 0]], p[skin[:, 2]] - p[skin[:, 0]]); out = np.stack([np.bincount(skin.reshape(-1), np.repeat(face[:, c], 3), len(p)) for c in range(3)], 1) * side; out = np.ascontiguousarray(out / np.maximum(np.linalg.norm(out, axis=1), 1e-6)[:, None], np.float32)
        q = np.ascontiguousarray(p, np.float32).copy(); was = q.copy()
        for tri, much, times in parts: lib().outward(_f(q), _f(out), _l(len(q)), _i(tri), _l(len(tri)), _f(much), times); q = together(q, tri, much, 0, 5)
        D[n] = (q - was) @ turn[k][0]
    C = (D.reshape(len(at), -1) @ D.reshape(len(at), -1).T).astype(float); s, u = np.linalg.eigh(C); u = u[:, ::-1][:, :many]; left = D - np.einsum('nk,mk,mvc->nvc', u, u, D, optimize=True); print('hips', len(who), 'filled at most, mm', np.linalg.norm(D, axis=2).max() / 32, 'left out', np.linalg.norm(left, axis=2).max() / 32)
    size = np.abs(u).max(0); shapes = np.zeros((len(base), many, 3), np.float32); shapes[who] = np.einsum('mk,mvc->vkc', u * size, D, optimize=True); return shapes, np.stack([np.interp(np.arange(len(turn)), at, u[:, k] / size[k]) for k in range(many)], 1) * 1024
def by_straps(t): s = t['cling']; like = s['like']; on = np.zeros(len(like), bool); on[s['tie'].reshape(-1)] = True; tri = like[t['tri']]; tri = tri[on[tri].any(1)]; return np.unique(tri), on, tri
def strapped(t, turn, shift, bare_, X, G, pairs, by, every=4, many=8):
    """What a strap's threads hold back of it. bare_, X and G: the field its bones alone give it, the loose one, and what gives, of the corners `by_straps` names; pairs, by: what those are and how much of each there is at every moment.
    Gives the bone it is told from, `many` shapes [corner, shape, 3] at rest and how much there is of each at every moment, or nothing where there are no straps."""
    c = t['cling']; who, on, tri = by_straps(t); new = np.full(len(on), -1); new[who] = np.arange(len(who)); tri = i32(new[tri]); tie = i32(new[c['tie']]); most = np.ascontiguousarray(c['long'] / 16, np.float32); held = on[who].astype(np.float32); at = np.unique(np.r_[np.arange(0, len(turn), every), len(turn) - 1]); bone = int(X[held > 0][:, :, 3].sum(0).argmax()); D = []
    bones = np.flatnonzero((np.abs(X) + np.abs(bare_)).max((0, 2)) > 0)
    for k in at:
        p = placed(X[:, bones], turn[k][bones], shift[k][bones]); w = by[k][pairs[:, 0]] / 1024; use = np.flatnonzero(np.abs(w) > .005)
        if len(use): p += np.einsum('nkc,kdc->nd', G[:, use], turn[k][pairs[use, 1]] * w[use][:, None, None])
        go = np.ascontiguousarray(p, np.float32); b_ = np.ascontiguousarray(placed(bare_[:, bones], turn[k][bones], shift[k][bones]), np.float32); even = lambda q, n: np.ascontiguousarray(together(q - b_, tri, held, 1, n) + b_, np.float32); plain = even(go, 43); q = go.copy(); draw = lambda q, n: (lib().strapped(_f(q), _i(tie), _f(most), _l(len(tie)), n), q)[1]
        q = draw(even(draw(q, 60), 40), 40); q = even(q, 3); D.append((q - plain) @ turn[k][bone])
    D = np.array(D); u, s, v = np.linalg.svd(D.reshape(len(at), -1), full_matrices=False); u, s, v = u[:, :many], s[:many], v[:many]; left = D - (u * s @ v).reshape(D.shape); print('straps', len(who), 'held back at most, mm', np.linalg.norm(D, axis=2).max() / 32, 'left out', np.linalg.norm(left, axis=2).max() / 32)
    size = np.abs(u).max(0); much = np.stack([np.interp(np.arange(len(turn)), at, u[:, k] / size[k]) for k in range(len(s))], 1) * 1024; shapes = np.zeros((len(on), len(s), 3), np.float32); shapes[who] = (v * (s * size)[:, None]).reshape(len(s), -1, 3).transpose(1, 0, 2); return bone, shapes[c['like']], much
def placed(X, turn, shift): return np.einsum('nbk,bck->nc', X[:, :, :3], turn) + X[:, :, 3] @ shift
