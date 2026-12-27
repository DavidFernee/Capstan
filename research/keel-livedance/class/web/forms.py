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
    assert h.one() == 2; d['foot'] = h.take(24).reshape(2, 4, 3); d['long'] = h.one(); d['head'] = h.take(12).reshape(4, 3); assert h.done(); return d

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

def forms(d, i, base):
    """The field of thing i, all its corners."""
    t = d['items'][i]; w = toed(d, i, t); X = field(w, t['pos']); X = eased(X, d['give'][i + 2], w, t['pos'])
    if len(t['on'][0]): X += together(laid(X, base, t) + field(w, t['on'][2] / 16., 0) - X, t['tri'], np.ones(len(X)), 1, 5)
    if t['parts'][0, 0] == 71 and len(d['even']): X = together(X, d['even'][0][0], d['even'][0][1] / 1024, 0, 30)
    return X
def base_form(d): t = d['base']; w = arched(d, 1, arched(d, 0, shares(t, ALL), t['pos'], True), t['pos'], True); X = field(w, t['pos']); return eased(eased(X, d['give'][0], w, t['pos']), d['give'][1], w, t['pos'])
def base_gives(d):
    """[corner, thing, 3]: how far each thing that gives moves the base's skin at 1024, at rest."""
    t = d['base']; X = np.zeros((len(t['pos']), len(t['gives']), 3), np.float32)
    for k, g in enumerate(t['gives']): np.add.at(X.reshape(-1, len(t['gives']), 3), (g[:, 0] // 3, k), g[:, 1:4] / 16)
    return eased(eased(X, d['give'][0]), d['give'][1])
def gives(d, i, base):
    """The same for thing i that lies on the base. It is carried by the same bones as the corner itself, blended."""
    t = d['items'][i]; X = np.zeros((len(t['pos']), base.shape[1], 3), np.float32)
    if len(t['on'][0]): X = eased(X, d['give'][i + 2]); X += together(laid(X, base, t) - X, t['tri'], np.ones(len(X)), 1, 5)
    if t['parts'][0, 0] == 71 and len(d['even']): X = together(X, d['even'][0][0], d['even'][0][1] / 1024, 0, 30)
    return X
def placed(X, turn, shift): return np.einsum('nbk,bck->nc', X[:, :, :3], turn) + X[:, :, 3] @ shift
