#!/usr/bin/env python3
"""One jockey as the page reads it, from what programs/jockey_down prints.   riders.py OUT PERSON.txt
Keel gives a whole person in light kit. Here that body is dressed to race: silks over the trunk and arms, breeches, boots, a skull cap with a coloured cover, and goggles.
The silks and breeches are the body's own skin let out and smoothed, so they go where the body goes in every pose.
OUT: a line of JSON, then what each corner is (a kind and three bytes), three lists of triangles, and the corners in every pose: places in 1/8 mm in the horse's axes (x behind, y up, z to its left), and a slope in two bytes.
Kinds: 1 skin (its colour), 2 eye, 3 hair, 4 silks (how much of it is sleeve, along the body, along the arm), 5 breeches, 6 boot, 7 cap (across, along, 0), 8 goggles, 9 strap, 10 boot top, 11 collar.
Needs numpy, scipy and meshoptimizer."""
import json
import os
import subprocess
import sys
import tempfile

import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.spatial import cKDTree

from hems import evened, ways
from horses import fewer, folded

SKIN_M, EYE_M, HAIR_M, CLOTH_M = 1, 2, 3, 4
SKIN, EYE, HAIR, SILK, BREECH, BOOT, CAP, GOGGLE, STRAP, TOP, COLLAR = range(1, 12)
HEAD, FIRST, EACH = 9, 10, 27
WANT = {EYE: 200, HAIR: 260, 'face': 3000, 'hands': 1700, 'dress': 7600}


def read(path):
    """Corners, triangles, and for every pose its head and places. A person with long hair is gigabytes of text, so it is sorted into numbers first, and hair is left
    out as soon as it can be: all but the brows is under the cap, or tucked up in it."""
    with tempfile.TemporaryDirectory(dir=os.path.dirname(os.path.abspath(path))) as d:
        subprocess.run(['awk', '-v', f'd={d}', '/^v/{print substr($0,3)>(d "/v");next} /^t/{print substr($0,3)>(d "/t");next} /^pose/{f=d "/p" n++;print>(d "/names");next} /^head/{print>(d "/names");next} /^#/{next} NF{print>f}', path], check=True)
        num = lambda n, w, kind: np.fromstring(open(f'{d}/{n}', 'rb').read(), dtype=kind, sep=' ').reshape(-1, w)
        names = [l.split() for l in open(f'{d}/names')]
        v, t = num('v', 11, np.int64), num('t', 3, np.int64)
        poses, keep = [], None
        for i in range(len(names) // 2):
            head, p = np.array(names[2 * i + 1][1:], float), num(f'p{i}', 3, np.float32) / 32.
            if keep is None:
                at = (p - head[:3] / 32.) @ (head[3:].reshape(3, 3) / 2**20).T
                hair = v[:, 9] == HAIR_M
                top = np.percentile(at[(v[:, 10] == HEAD) & (v[:, 9] == SKIN_M)][:, 1], 62)
                keep = ~(hair & ((at[:, 2] < 60) | (at[:, 1] > top + 12) | (at[:, 1] < top - 60)))
                t = t[keep[t].all(1)]
                t = (np.cumsum(keep) - 1)[t]
                v = v[keep]
            poses.append(([int(x) for x in names[2 * i][1:]], head, p[keep].astype(float)))
    return v, t, poses


def smoother(n, f):
    """What moves each corner to the middle of those it is joined to."""
    a = np.r_[f[:, 0], f[:, 1], f[:, 2], f[:, 1], f[:, 2], f[:, 0]]
    b = np.r_[f[:, 1], f[:, 2], f[:, 0], f[:, 0], f[:, 1], f[:, 2]]
    m = coo_matrix((np.ones(len(a)), (a, b)), shape=(n, n)).tocsr()
    m.data[:] = 1
    s = np.asarray(m.sum(1)).ravel()
    return diags(1 / np.maximum(s, 1)) @ m


def edge_of(n, f):
    """Which corners are on an open edge: smoothing would draw those in."""
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)
    one, many = np.unique(e[:, 0] * n + e[:, 1], return_counts=True)
    one = one[many == 1]
    r = np.zeros(n, bool)
    r[one // n] = r[one % n] = True
    return r


def slopes(p, f, same=None):
    n = np.zeros_like(p)
    a = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
    for k in range(3):
        np.add.at(n, f[:, k], a)
    return n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]


def headgear(skull):
    """A skull cap under a coloured cover, with a peak, goggles and a chin strap, to fit a head: skull is its skin in its own axes (x to its left, y up, z forward), mm."""
    up = skull[skull[:, 1] > np.percentile(skull[:, 1], 62)]
    mid = np.array([0, np.percentile(skull[:, 1], 62), (up[:, 2].min() + up[:, 2].max()) / 2])
    rx, ry, rz = (up[:, 0].max() - up[:, 0].min()) / 2 + 15, skull[:, 1].max() - mid[1] + 19, (up[:, 2].max() - up[:, 2].min()) / 2 + 16
    v, k, t = [], [], []

    def grid(rows, cols, at, kind, wrap=True):
        b = len(v)
        for r in range(rows):
            for c in range(cols):
                p, paint = at(r / (rows - 1), c / (cols if wrap else cols - 1))
                v.append(p)
                k.append((kind, *paint))
        for r in range(rows - 1):
            for c in range(cols if wrap else cols - 1):
                d = (c + 1) % cols
                a, e, f, g = b + r * cols + c, b + r * cols + d, b + (r + 1) * cols + d, b + (r + 1) * cols + c
                t.extend([(a, e, f), (a, f, g)])

    def dome(r, c):
        a, h = c * 2 * np.pi, r * np.pi / 2
        drop = -14 - 22 * max(-np.cos(a), 0) - 10 * abs(np.sin(a))              # lower at the back and over the ears
        y = mid[1] + (ry * np.sin(h) if r > 0 else drop)
        w = np.cos(h) ** .82
        return (rx * np.sin(a) * w, y, mid[2] + rz * np.cos(a) * w), (int(c * 255), int(r * 255), 0)
    grid(7, 20, dome, CAP)

    def peak(r, c):
        a = (c - .5) * 1.9
        o = 1.0 + r * .36 * np.cos(a * .82) ** 2
        return (rx * 1.0 * np.sin(a) * (1 + r * .02), mid[1] - 2 - 16 * r + 7 * np.cos(a) - 7, mid[2] + rz * np.cos(a) * o), (0, 0, 1)
    grid(3, 11, peak, CAP, False)
    eyes = np.percentile(skull[:, 1], 62) - 26
    front = skull[np.abs(skull[:, 1] - eyes) < 16]

    def visor(r, c):
        a = (c - .5) * 2.5
        z = front[:, 2].max()
        w = (front[:, 0].max() - front[:, 0].min()) / 2 + 4
        s = abs(np.sin(a))
        return (w * np.sin(a), eyes + 23 - 44 * r * (1 - .28 * s) - 5 * s, z - 82 + (82 + 7) * np.cos(a) ** .75), (0, 0, 0)
    grid(5, 13, visor, GOGGLE, False)

    def strap(r, c):
        s = -1 if c < .5 else 1
        q = abs(c - .5) * 2
        chin = skull[skull[:, 1] < skull[:, 1].min() + 60]
        x = s * (6 + (rx - 9) * q ** .6)
        y = skull[:, 1].min() + 2 + (mid[1] - 30 - skull[:, 1].min()) * q ** 1.5
        return (x, y, chin[:, 2].mean() + 22 - 42 * q + (r - .5) * 13), (0, 0, 0)
    grid(2, 17, strap, STRAP, False)
    return np.array(v, float), np.array(k), np.array(t)


def dressed(path):
    v, t, poses = read(path)
    places = [p for _, _, p in poses]
    first, far = places[0], places[8 + 3]
    matter, bone = v[:, 9], v[:, 10]
    # one corner where there are several within about a millimetre, in two very different poses
    key = np.column_stack([np.round(first * .9), np.round(far * .9), np.where(matter == HAIR_M, 3, np.where(matter == EYE_M, 2, np.where(matter == SKIN_M, 1, np.where(matter == CLOTH_M, 4, 9))))]).astype(np.int64)
    _, lead, back = np.unique(key, axis=0, return_index=True, return_inverse=True)
    t = lead[back.ravel()][t]
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
    used, t = np.unique(t, return_inverse=True)
    t = t.reshape(-1, 3)
    matter, bone, paint = matter[used], bone[used], v[used, 6:9]
    places = [p[used] for p in places]
    limb = np.where(bone >= FIRST, (bone - FIRST) % EACH, -1)
    limb[bone >= FIRST + 2 * EACH] = 99                                     # toes
    arm, leg, foot = (limb >= 0) & (limb <= 4), (limb >= 6) & (limb <= 9), ((limb >= 10) & (limb <= 11)) | (limb == 99)
    p0 = places[0]
    turn = lambda h: (h[:3] / 32., h[3:].reshape(3, 3) / 2**20)
    o, axes = turn(poses[0][1])
    in_head = (p0 - o) @ axes.T
    # how far down a shin somebody is: from the knee, by where the shin's own skin lies
    down = np.zeros(len(p0))
    for s in (0, 1):
        m = (bone >= FIRST + s * EACH) & (bone < FIRST + (s + 1) * EACH) & (limb >= 8) & (limb <= 10) & (matter == SKIN_M)
        if m.any():
            axis = np.linalg.svd(p0[m][::7] - p0[m].mean(0), full_matrices=False)[2][0]
            axis *= -np.sign(axis[1])
            q = (p0 - p0[m].mean(0)) @ axis
            lo, hi = np.percentile(q[m], [2, 98])
            side = (bone >= FIRST + s * EACH) & (bone < FIRST + (s + 1) * EACH) & ((limb == 8) | (limb == 9) | (limb == 10))
            down[side] = np.clip((q[side] - lo) / (hi - lo), 0, 1)
    kind = np.full(len(p0), SKIN)
    kind[matter == EYE_M] = EYE
    kind[matter == HAIR_M] = HAIR
    # Keel leaves out the skin that light kit hides, so the kit is kept: with the skin round it, it is what silks and breeches are made from
    kit = matter == CLOTH_M
    skin = (matter == SKIN_M) | kit
    trunk = bone <= 2
    a, b = (p0[(bone == k) & skin].mean(0) for k in (0, 2))
    rise = (p0 - a) @ (b - a) / np.linalg.norm(b - a)
    waist = (np.percentile(rise[skin & (bone == 0)], 80) + np.percentile(rise[skin & (bone == 1)], 20)) / 2
    neck = (bone >= 3) & (bone < HEAD)
    low = neck & (in_head[:, 1] < np.percentile(in_head[bone == HEAD][:, 1], 3) - 34)
    kind[skin & arm] = SILK
    kind[skin & trunk] = np.where(rise > waist, SILK, BREECH)[skin & trunk]
    kind[skin & neck & low] = COLLAR
    kind[skin & leg] = BREECH
    kind[skin & leg & (down > .30)] = TOP
    kind[skin & leg & (down > .38)] = BOOT
    kind[skin & foot] = BOOT
    shoe = ~np.isin(matter, (SKIN_M, EYE_M, HAIR_M, CLOTH_M)) & (foot | leg)
    kind[shoe] = BOOT
    other = ~np.isin(matter, (SKIN_M, EYE_M, HAIR_M, CLOTH_M)) & ~shoe
    # a face is all one: what is inside the mouth and the lids keeps its colour
    kind[other] = np.where(bone[other] >= 3, SKIN, 0)
    # where one garment ends and the next begins is made an even line: each piece of skin goes the way of what is round it
    even = np.isin(kind, (SILK, BREECH, TOP, BOOT, COLLAR, SKIN)) & skin & ~(bone == HEAD)
    share = np.stack([(kind == k) * w for k, w in ((SILK, 1.), (BREECH, 1.), (TOP, 1.8), (BOOT, 1.), (COLLAR, 3.), (SKIN, 1.))], 1)
    blur, held = smoother(len(p0), t), share.copy()
    for _ in range(50):
        share = blur @ share
        share[~even] = held[~even]
    kind[even] = np.array([SILK, BREECH, TOP, BOOT, COLLAR, SKIN])[share.argmax(1)][even]
    kind[kit & ((kind == SKIN) | (kind == COLLAR))] = SILK
    keep = ~(kind[t] == 0).any(1)
    # skin inside a shoe
    if shoe.any():
        tree = cKDTree(p0[shoe])
        near = tree.query(p0, distance_upper_bound=26)[0] < 26
        hidden = skin & foot & near
        keep &= ~hidden[t].all(1)
    t = t[keep]
    # which list each triangle goes in: that of most of its corners
    of = np.sort(kind[t], axis=1)[:, 1]
    # across and along the body and the sleeves
    lies = np.zeros((len(p0), 3))
    lies[:] = np.clip(np.sqrt(np.clip(paint, 0, 4096) / 4096.) * 255, 0, 255)
    body = (kind == SILK) & (bone <= 2)
    if body.any():
        c = p0[body]
        axis = np.linalg.svd(c[::11] - c.mean(0), full_matrices=False)[2][0]
        axis *= np.sign(axis[2]) or 1                                       # towards the head, which is forward
        q = (c - c.mean(0)) @ axis
        lies[body] = np.column_stack([np.zeros(body.sum()), np.clip(127 + c[:, 0] * .62, 0, 255), np.clip(255 * (q - q.min()) / np.ptp(q), 0, 255)])
    for s in (0, 1):
        m = (kind == SILK) & arm & (bone < FIRST + EACH if s == 0 else bone >= FIRST + EACH)
        if m.any():
            c = p0[m]
            a, b = c[limb[m] <= 1].mean(0), c[limb[m] >= 3].mean(0)
            lies[m] = np.column_stack([np.ones(m.sum()), np.full(m.sum(), 127), np.clip(60 + 120 * ((c - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 255)])
    # let out and smoothed: silks most, breeches less, boots a little
    out = np.select([kind == SILK, kind == BREECH, kind == BOOT, kind == TOP, kind == COLLAR], [11., 5., 4., 4., 7.], 0.)
    out[kit] -= 2.5
    cloth = out > 0
    rim = edge_of(len(p0), t)
    m = smoother(len(p0), t)
    cloth &= ~shoe & ~rim
    out[shoe] = 0
    kept = []
    for p in places:
        n = slopes(p, t)
        q = p + n * out[:, None]
        for i in range(26):
            r = m @ q
            who = cloth & ((kind == SILK) | (i < 7))
            q[who] += .6 * (r[who] - q[who])
        kept.append(q)
    places = kept
    extra = np.column_stack([slopes(places[0], t), lies / 255.])
    both = np.column_stack([places[0], places[11]])
    lists, whose = [[], [], []], [[], [], []]
    # what he or she wears is thinned as one, so that no garment comes away from the next; the face, the hands and the brows each by themselves
    face = in_head[t].mean(1)
    face = (of == SKIN) & (face[:, 2] > 10) & (np.linalg.norm(face, axis=1) < 260)
    hand = (of == SKIN) & ~face & (arm[t].any(1) | (limb[t] > 11).any(1))
    brow = in_head[t].mean(1)[:, 2] > 60
    dress = ~np.isin(of, (EYE, HAIR)) & ~face & ~hand
    stuff = np.stack([(kind == k) * 1. for k in (SILK, BREECH, TOP, BOOT, COLLAR, SKIN)], 1)
    for k, parts in ((SKIN, [(t[face], WANT['face']), (t[hand], WANT['hands'])]), (EYE, [(t[of == EYE], WANT[EYE])]), (HAIR, [(t[(of == HAIR) & brow], 160), (t[(of == HAIR) & ~brow], 260)]), (0, [(t[dress], WANT['dress'])])):
        more = np.column_stack([extra, stuff]) if k == 0 else extra
        heed = [.5] * 6 if k == 0 else []
        for g, want in parts:
            if not len(g):
                continue
            a = fewer(places[0], more, [.4, .4, .4, .5, .5, .5] + heed, g, want)
            if len(a) > want * 1.5:
                a = fewer(places[0], extra, [], g, want, True)
            lists[0].append(a)
            b = fewer(places[0], more, [.2, .2, .2, .2, .2, .2] + heed, a, want // 5)
            if len(b) > want // 5 * 1.5 + 8:
                b = fewer(places[0], extra, [], a, max(want // 5, 8), True)
            lists[1].append(b)
            c = fewer(places[0], extra, [], b, max(want // 20, 4), True)
            lists[2].append(c)
            for w, l in zip(whose, (a, b, c)):
                w.append(np.sort(kind[l], axis=1)[:, 1] if k == 0 else np.full(len(l), k))
    lists = [np.concatenate(l) for l in lists]
    # headgear goes with the head
    whole = (bone == HEAD) & skin
    hv, hk, ht = headgear(in_head[whole])
    base = len(p0)
    # a corner that two garments share is made twice, once for each, so that each keeps its own colour to its edge
    kinds = np.concatenate([lies, hk[:, 1:]])
    silk = kind == SILK
    lends = np.arange(len(p0))
    lends[~silk] = np.nonzero(silk)[0][cKDTree(places[0][silk]).query(places[0][~silk])[1]]
    small = []
    for l, w in zip(lists, whose):
        w = np.concatenate(w)
        small.append(np.concatenate([l * 16 + w[:, None], (ht + base) * 16 + hk[ht[:, 0], 0][:, None]]))
    u, i = np.unique(np.concatenate(small), return_inverse=True)
    i = i.reshape(-1, 3)
    cut = np.cumsum([0] + [len(l) for l in small])
    u, of_ = u // 16, u % 16
    own = np.where((of_ == SILK) & (u < base), lends[np.minimum(u, base - 1)], u)
    kinds = np.column_stack([of_, kinds[own]])
    blob = np.clip(kinds, 0, 255).astype(np.uint8).tobytes()
    e = dict(v=len(u), c=0, f=[], poses=[])
    for a, b in zip(cut, cut[1:]):
        e['f'].append([len(blob), int((b - a) * 3)])
        blob += i[a:b].astype('<u2').tobytes() + b'\0' * ((b - a) * 3 % 2 * 2)
    mesh = i[cut[0]:cut[1]]
    for (what, h, _), p in zip(poses, places):
        o, axes = turn(h)
        q = np.concatenate([p, o + hv @ axes])[u]
        n = slopes(q, mesh)
        lost = np.linalg.norm(n, axis=1) < .5
        n[lost] = [0, 1, 0]
        r = np.column_stack([-q[:, 2], q[:, 1], q[:, 0]])
        n = np.column_stack([-n[:, 2], n[:, 1], n[:, 0]])
        z = np.zeros(len(u), np.dtype([('p', '<i2', 3), ('n', 'i1', 2)]))
        z['p'] = np.round(r * 8)
        z['n'] = folded(n)
        e['poses'].append([*what, len(blob)])
        blob += z.tobytes()
    return e, blob, {int(k): int((of == k).sum()) for k in np.unique(of)}


if __name__ == '__main__':
    e, blob, had = dressed(sys.argv[2])
    e, blob = ways(*evened(e, blob))
    top = json.dumps(e, separators=(',', ':')).encode()
    top += b' ' * (-(len(top) + 1) % 4) + b'\n'
    open(sys.argv[1], 'wb').write(top + blob)
    print(sys.argv[2].split('/')[-1], len(top) + len(blob), e['v'], [x[1] // 3 for x in e['f']], had)
