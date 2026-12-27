#!/usr/bin/env python3
"""One jockey as the page reads it, from what programs/jockey_down prints.   riders.py OUT PERSON.txt
Keel gives a whole person in a close suit, and silks sewn and worn through the stride. Here the lower half of the suit, let out a little, becomes the breeches, with the silks tucked into them;
the boots are drawn round the shins and shoes; and a skull cap with a coloured cover, goggles and a strap are put on.
OUT: a line of JSON, then what each corner is (a kind and three bytes), three lists of triangles, and the corners in every pose: places in 1/8 mm in the horse's axes (x behind, y up, z to its left), and a slope in two bytes.
Kinds: 1 skin (its colour), 2 eye, 3 hair, 4 silks (how open it lies, 200 where it is flat and less in a crease, from hips to neck, from side to side with the arms held out), 5 breeches, 6 boot, 7 cap (across, along, 0), 8 goggles, 9 strap, 10 boot top, 11 cuff.
Needs numpy, scipy and meshoptimizer."""
import json
import os
import subprocess
import sys
import tempfile

import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.spatial import cKDTree

from horses import fewer, folded

SKIN_M, EYE_M, HAIR_M, SUIT_M, STUD_M, SHOE_M, SOCK_M, SILK_M = 1, 2, 3, 4, 5, 9, 11, 30     # what programs/jockey_down calls things
SKIN, EYE, HAIR, SILK, BREECH, BOOT, CAP, GOGGLE, STRAP, TOP, CUFF = range(1, 12)
HEAD, FIRST, EACH = 9, 10, 27
WANT = {EYE: 200, HAIR: 260, 'face': 3000, 'hands': 1700, 'scalp': 1000, SILK: 6800, BREECH: 2300, CUFF: 240, BOOT: 1960, TOP: 200}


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


def rigid(a, b):
    """The turn and the step that take the corners a to b: how one bone went."""
    m, n = a.mean(0), b.mean(0)
    u, _, w = np.linalg.svd((a - m).T @ (b - n))
    u[:, 2] *= np.sign(np.linalg.det(u @ w))
    r = u @ w
    return r, n - m @ r


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def around(c, across, out, p, many):
    """How far the outside of what p is part of lies from c, in each of so many ways round. across, out: the two ways of the slice."""
    d = p - c
    x, y = d @ across, d @ out
    k = np.floor((np.arctan2(x, y) / (2 * np.pi) + .5) * many).astype(int) % many
    r = np.zeros(many)
    np.maximum.at(r, k, np.hypot(x, y))
    have = np.nonzero(r > 1)[0]
    if len(have) < 4:
        return None
    return np.interp(np.arange(many), np.r_[have - many, have, have + many], np.tile(r[have], 3))


def boot(sock, shoe):
    """A riding boot over a leg and the shoe on its foot, one skin from below the knee to the toes: rings of corners, how much each goes with the foot rather than the shin, and triangles."""
    many = 24
    s = np.linalg.svd(sock[::3] - sock.mean(0), full_matrices=False)[2][0]
    s *= -np.sign(s[1])                                                     # down the shin
    f = np.linalg.svd(shoe[::3] - shoe.mean(0), full_matrices=False)[2][0]
    f *= np.sign(f[2])                                                      # to the toes
    side = np.cross(s, f)
    side /= np.linalg.norm(side)
    q = sock @ s
    top, whole = np.percentile(q, 1), np.concatenate([sock, shoe])
    heel, toe = np.percentile(shoe @ f, [.5, 99.8])
    # the front of the ankle: slices turn about a place a little before it
    ankle = shoe[shoe @ f < heel + .45 * (toe - heel)].mean(0)
    up = np.cross(f, side)
    up *= -np.sign(up @ s)
    hinge = ankle + f * 62 + up * 40
    rows, goes = [], []
    ends = hinge @ s
    slices = [(None, s, x) for x in np.linspace(top, ends - 8, 9)]
    slices += [(hinge, np.cos(a) * s + np.sin(a) * f, 0) for a in np.linspace(.16, np.pi / 2 - .1, 7)]
    slices += [(None, f, x) for x in np.linspace(hinge @ f + 6, toe - 14, 7)]
    for at, n, x in slices:
        n = n / np.linalg.norm(n)
        d = (whole - at) @ n if at is not None else whole @ n - x
        near = whole[np.abs(d) < 7]
        if at is None:                                                      # only the shin round the shin, and only the shoe along the foot
            l = sock if n @ s > .9 else shoe
            near = l[np.abs(l @ n - x) < 7]
        else:
            back = np.cross(side, n)
            back *= np.sign(back @ (ankle - hinge))
            far = (near - hinge) @ back
            near = near[(far > 0) & (far < 190)]
        if len(near) < 12:
            continue
        c = (near.max(0) + near.min(0)) / 2
        c = c - n * ((c - at) @ n if at is not None else c @ n - x)
        out = np.cross(side, n)
        r = around(c, side, out, near, many)
        if r is None:
            continue
        for _ in range(2):
            r = r * .5 + (np.roll(r, 1) + np.roll(r, -1)) * .25
        a = (np.arange(many) + .5) / many * 2 * np.pi - np.pi
        rows.append(c + (np.outer(np.sin(a), side) + np.outer(np.cos(a), out)) * (r + 3.5)[:, None])
        goes.append(1. if n @ f > .93 else 0. if at is None else float(smooth(np.arccos(np.clip(n @ s, -1, 1)) / (np.pi / 2))))
    rows = np.array(rows)
    # evened from slice to slice, so that laces and the shoe's own edges do not show; the sole stays flat
    for _ in range(3):
        rows[1:-1] = rows[1:-1] * .5 + (rows[2:] + rows[:-2]) * .25
    rows[0] += (rows[0] - rows[0].mean(0)) * .05
    # the toe is closed by two smaller rings and a point
    last = rows[-1]
    c = last.mean(0)
    rows = np.concatenate([rows, [c + (last - c) * .84 + f * 8, c + (last - c) * .5 + f * 13]])
    p = np.concatenate([rows.reshape(-1, 3), [c + f * 14.5]])
    goes = np.repeat(goes + [1., 1.], many)
    g, h = np.mgrid[0:len(rows) - 1, 0:many]
    a, b = g * many + h, g * many + (h + 1) % many
    t = np.concatenate([np.stack([a, b, b + many], -1).reshape(-1, 3), np.stack([a, b + many, a + many], -1).reshape(-1, 3)])
    e = (len(rows) - 1) * many
    t = np.concatenate([t, np.stack([e + np.arange(many), e + (np.arange(many) + 1) % many, np.full(many, len(p) - 1)], 1)])
    n = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
    if (n * (p[t].mean(1) - rows[g.ravel()[0]].mean(0)))[:many].sum() < 0:
        t = t[:, ::-1]
    row = np.r_[np.repeat(np.arange(len(rows)), many), len(rows)]
    goes = np.r_[goes, 1.]
    # a low heel, round behind and straight in front, and a thin sole
    sole = np.percentile(shoe @ up, 2)
    back, wide = heel + 10, np.percentile(np.abs((shoe - ankle) @ side), 90)
    a = np.linspace(-np.pi / 2, np.pi / 2, 9)
    ring = np.concatenate([np.outer(wide * .92 * np.sin(a), side) + np.outer(back + 34 - 34 * np.cos(a), f), [side * wide * .9 + f * (back + 62), -side * wide * .9 + f * (back + 62)]])
    ring = ring + side * (ankle @ side)
    k = len(ring)
    b = np.concatenate([ring + up * (sole + 34), ring + up * (sole - 5), [ring.mean(0) + up * (sole - 5)]])
    i, j = np.arange(k), (np.arange(k) + 1) % k
    h = np.concatenate([np.stack([i, j, j + k], 1), np.stack([i, j + k, i + k], 1), np.stack([i + k, j + k, np.full(k, 2 * k)], 1)])
    n = np.cross(b[h[:, 1]] - b[h[:, 0]], b[h[:, 2]] - b[h[:, 0]])
    if (n * (b[h].mean(1) - b.mean(0))).sum() < 0:
        h = h[:, ::-1]
    t = np.concatenate([t, h + len(p)])
    return np.concatenate([p, b]), np.r_[goes, np.ones(len(b))], t, np.r_[row, np.full(len(b), 99)]


def band(body, c, along, rows_at=(-26, -8, 8)):
    """A waistband or a collar: three rings round the body, square to `along`, over the edge of a garment."""
    many = 36
    side = np.array([1., 0, 0]) - along[0] * along
    side /= np.linalg.norm(side)
    out, rows = np.cross(side, along), []
    a = (np.arange(many) + .5) / many * 2 * np.pi - np.pi
    for x in rows_at:
        near = body[np.abs((body - c) @ along - x) < 9]
        o = (near.max(0) + near.min(0)) / 2
        o = o - along * ((o - c) @ along - x)
        r = around(o, side, out, near, many)
        for _ in range(3):
            r = r * .5 + (np.roll(r, 1) + np.roll(r, -1)) * .25
        rows.append(o + (np.outer(np.sin(a), side) + np.outer(np.cos(a), out)) * (r + (4. if x == rows_at[-1] else 5.))[:, None])
    p = np.concatenate(rows)
    g, h = np.mgrid[0:2, 0:many]
    i, j = (g * many + h).ravel(), (g * many + (h + 1) % many).ravel()
    t = np.concatenate([np.stack([i, j, j + many], 1), np.stack([i, j + many, i + many], 1)])
    n = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
    return p, t[:, ::-1] if (n * (p[t].mean(1) - p.mean(0))).sum() < 0 else t


def dressed(path):
    v, t, poses = read(path)
    places = [p for _, _, p in poses]
    first, far = places[0], places[8 + 3]
    matter, bone = v[:, 9], v[:, 10]
    # one corner where there are several within about a millimetre, in two very different poses
    own = np.select([matter == HAIR_M, matter == EYE_M, matter == SKIN_M, matter == SUIT_M, matter == SOCK_M, matter == SHOE_M, matter == SILK_M], [3, 2, 1, 4, 5, 6, 7], 9)
    key = np.column_stack([np.round(first * .9), np.round(far * .9), own]).astype(np.int64)
    _, lead, back = np.unique(key, axis=0, return_index=True, return_inverse=True)
    t = lead[back.ravel()][t]
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
    used, t = np.unique(t, return_inverse=True)
    t = t.reshape(-1, 3)
    matter, bone, paint = matter[used], bone[used], v[used, 6:9]
    places = [p[used] for p in places]
    limb = np.where(bone >= FIRST, (bone - FIRST) % EACH, -1)
    limb[bone >= FIRST + 2 * EACH] = 99                                     # toes
    left = np.where(bone >= FIRST + 2 * EACH, bone == FIRST + 2 * EACH, (bone - FIRST) // EACH == 0)
    p0 = places[0]
    turn = lambda h: (h[:3] / 32., h[3:].reshape(3, 3) / 2**20)
    o, axes = turn(poses[0][1])
    in_head = (p0 - o) @ axes.T
    suit, silk, sock, shoe = matter == SUIT_M, matter == SILK_M, matter == SOCK_M, matter == SHOE_M
    trunk, arm = bone <= 2, (limb >= 0) & (limb <= 4)
    neck = (bone >= 3) & (bone < HEAD)
    leg = (limb >= 6)
    a_, b_ = (p0[(bone == k) & suit].mean(0) for k in (0, 2))
    rise = (p0 - a_) @ (b_ - a_) / np.linalg.norm(b_ - a_)
    waist = (np.percentile(rise[suit & (bone == 0)], 80) + np.percentile(rise[suit & (bone == 1)], 20)) / 2
    kind = np.zeros(len(p0), int)
    kind[matter == SKIN_M] = SKIN
    kind[matter == EYE_M] = EYE
    kind[matter == HAIR_M] = HAIR
    # nails, and what is inside the mouth and the lids, keep their colour
    kind[~np.isin(matter, (SKIN_M, EYE_M, HAIR_M, SUIT_M, SILK_M, SOCK_M, SHOE_M, STUD_M))] = SKIN
    kind[silk] = SILK
    # of the close suit under it all there shows the lower half, which is the breeches, with what the socks hide; the neck; and the wrists
    kind[suit & leg | sock] = BREECH
    kind[suit & trunk & (rise < waist)] = BREECH
    # the neck shows above the collar: there the suit is taken for the skin it lies on
    bare = suit & (neck | (bone == 2) & (rise > np.percentile(rise[suit & (bone == 2)], 74)))
    kind[bare] = SKIN
    reach = np.zeros(len(p0))
    for s in (True, False):
        m = suit & arm & (left == s)
        hand = p0[(matter == SKIN_M) & (left == s) & (limb >= 0)]
        reach[m] = cKDTree(hand).query(p0[m])[0]
        kind[m & (reach < 45)] = CUFF
    # the hems of the silks are read off smoothly, or a fold that hangs over the waist would be cut to rags
    sheet = smoother(len(p0), t[silk[t].all(1)])
    level = rise.copy()
    for _ in range(25):
        level[silk] = (sheet @ level)[silk]
    rise = np.where(silk, level, rise)
    # the silks are tucked in: they come down inside the band of the breeches, and what is further down is not seen
    kind[silk & (rise < waist - 14)] = 0
    # nor is what has worked out over a thigh, where the hip folds: it is pushed back in
    thigh = np.zeros(len(p0))
    sat = np.nonzero(suit)[0]
    thigh[silk] = leg[sat[cKDTree(p0[sat]).query(p0[silk])[1]]]
    for _ in range(12):
        thigh[silk] = (sheet @ thigh)[silk]
    kind[silk & (thigh > .35) & (rise < waist + 110)] = 0
    # and end at the foot of the neck, where a collar stands
    root, nape = p0[suit & (bone == 3)].mean(0), p0[suit & np.isin(bone, (4, 5))].mean(0)
    to_head = o + np.array([0, -40, 0]) @ axes - (root + nape) / 2
    to_head /= np.linalg.norm(to_head)
    root = (root + nape) / 2
    # (only round the neck: with the arms forward the top of a shoulder comes as high)
    along = (p0 - root) @ to_head
    kind[silk & (along > 4) & (np.linalg.norm(p0 - root - along[:, None] * to_head, axis=1) < 88) & (along < 200)] = 0
    tuck = np.where(silk, 1 - smooth((rise - waist - 4) / 60), 0)
    # where they are drawn aside, at the fold of a hip or beside the collar, what shows is more of them, close to the body
    away = np.linalg.norm(p0 - root - along[:, None] * to_head, axis=1)
    facing = slopes(p0, t[suit[t].all(1)]) @ np.array([0, -1., 0])
    lining = suit & trunk & (rise >= waist) & (rise < waist + 130) & (facing > -.55) | bare & ((away > 60) | (along < 2))
    kind[lining] = SILK
    # what a boot hides goes
    boots = []
    for s in (True, False):
        g, bind, f, row = boot(p0[sock & (left == s)], p0[shoe & (left == s)])
        ring = g[row == 0]
        down = np.linalg.svd(ring - ring.mean(0))[2][2]
        down *= -np.sign(down[1])
        kind[(suit | sock) & (limb >= 8) & (left == s) & ((p0 - ring.mean(0)) @ down > 12)] = 0
        boots.append((s, g, bind, f, row))
    body = t[suit[t].all(1)]
    keep = (kind[t] != 0).all(1)
    t = t[keep]
    of = np.sort(kind[t], axis=1)[:, 1]
    # what each corner is painted: on the silks, where on the garment it is, laid out flat
    lies = np.zeros((len(p0), 3))
    lies[:] = np.clip(np.sqrt(np.clip(paint, 0, 4096) / 4096.) * 255, 0, 255)
    flat = paint[silk] / 32.
    low, high = np.percentile(flat[rise[silk] > waist][np.abs(flat[rise[silk] > waist][:, 0]) < 120, 1], [.5, 99.5])
    known = np.nonzero((matter == SKIN_M) & (bone < HEAD) & (bone >= 3))[0]
    lies[bare] = np.median(lies[known], axis=0) if len(known) else np.median(lies[matter == SKIN_M], axis=0)
    lies[silk] = np.column_stack([np.full(silk.sum(), 255), 255 * (flat[:, 1] - low) / (high - low), 127.5 + flat[:, 0] * 255 / 1300])
    lies[lining] = lies[silk][cKDTree(p0[silk]).query(p0[lining])[1]]
    out = np.select([lining, kind == BREECH, bare & ~neck, bare], [np.where(bare, 2., 0.), 2.5, -4., -1.], 0.)
    out[kind == CUFF] = -4 * smooth((reach[kind == CUFF] - 16) / 14)            # and goes up inside the sleeve
    out[(kind == BREECH) & trunk] += 3 * smooth((rise - waist + 45) / 40)[(kind == BREECH) & trunk]     # over the tail of the silks
    out[sock] = -3
    m, rim = smoother(len(p0), t), edge_of(len(p0), t)
    # where the seat meets the thighs the skin folds deepest; stretched cloth goes straight across
    seat = trunk.astype(float)
    for _ in range(14):
        seat = m @ seat
    seat = (kind == BREECH) & (seat > .04) & (seat < .96)
    # the collar lies against the neck, and skin that the silks cover is not wanted
    ends = np.nonzero(silk & edge_of(len(p0), t))[0]
    ends = ends[np.linalg.norm(p0[ends] - root, axis=1) < 170]
    from_neck = np.full(len(p0), 1e9)
    from_neck[silk] = cKDTree(p0[ends]).query(p0[silk])[0]
    tuck = np.maximum(tuck, np.where(silk, 1 - smooth(from_neck / 60), 0))
    near, what = cKDTree(p0[silk]).query(p0[bare])
    covered = np.zeros(len(p0), bool)
    covered[bare] = (near < 26) & (from_neck[silk][what] > 22)
    t = t[~covered[t].any(1)]
    of = np.sort(kind[t], axis=1)[:, 1]
    m = smoother(len(p0), t)
    under = np.nonzero(suit & (trunk | neck))[0]
    loose = np.nonzero(silk & (tuck > 0) & (kind != 0))[0]
    wide = np.nonzero(silk & (kind != 0) & (np.abs(paint[:, 0]) < 250 * 32) & (rise > waist))[0]
    kept = []
    for p in places:
        n = slopes(p, t)
        q = p + n * out[:, None]
        # the silks are drawn in where the band holds them, against the body there
        near = cKDTree(p[under]).query(p[loose], k=6)
        w = 1 / (near[0] + 2)
        w /= w.sum(1)[:, None]
        at, up = (p[under][near[1]] * w[..., None]).sum(1), (slopes(p, body)[under][near[1]] * w[..., None]).sum(1)
        up /= np.maximum(np.linalg.norm(up, axis=1), 1e-9)[:, None]
        off = ((p[loose] - at) * up).sum(1)
        q[loose] -= up * ((off - 2.) * tuck[loose])[:, None]
        # a race's wind lays them against the back: spare cloth stands up there in one fold, because it cannot go through itself, and is pressed down to about 14 mm
        near = cKDTree(p[under]).query(p[wide], k=6)
        w = 1 / (near[0] + 2)
        w /= w.sum(1)[:, None]
        at, up = (p[under][near[1]] * w[..., None]).sum(1), (slopes(p, body)[under][near[1]] * w[..., None]).sum(1)
        up /= np.maximum(np.linalg.norm(up, axis=1), 1e-9)[:, None]
        over = np.maximum(((q[wide] - at) * up).sum(1) - 7, 0)
        q[wide] -= up * (over - over / (1 + over / 7))[:, None] * smooth((up[:, 1:2] - .2) / .4)
        for i in range(30):
            r = m @ q
            who = ~rim & (seat | (kind == BREECH) & (i < 6) | (kind == SILK) & (i < 1) | (bare | (kind == CUFF)) & (i < 8))
            q[who] += .5 * (r[who] - q[who])
        kept.append(q)
    # how deep in a crease each corner of the silks lies, over the whole stride: it is darker there
    deep = np.mean([((m @ q - q) * slopes(q, t)).sum(1) for q in kept], axis=0)
    for _ in range(2):
        deep = m @ deep
    lies[silk, 0] = np.clip(200 - 160 * deep[silk], 60, 255)
    # the boots go where the shin and the shoe go
    base = len(p0)
    shod = [[] for _ in places]
    faces, kinds, count = [], [], base
    for s, g, bind, f, row in boots:
        faces.append(f + count)
        kinds.append(np.where(row[f].max(1) <= 1, TOP, BOOT))
        count += len(g)
        a, b = sock & (left == s), shoe & (left == s)
        for l, p in zip(shod, places):
            (ra, da), (rb, db) = rigid(p0[a], p[a]), rigid(p0[b], p[b])
            l.append((g @ ra + da) * (1 - bind[:, None]) + (g @ rb + db) * bind[:, None])
    hips = suit & (bone == 0)
    spine = (b_ - a_) / np.linalg.norm(b_ - a_)
    g, f = band(p0[suit & trunk], a_ + spine * waist, spine)
    faces.append(f + count)
    kinds.append(np.full(len(f), BREECH))
    count += len(g)
    for l, p in zip(shod, places):
        r, d = rigid(p0[hips], p[hips])
        l.append(g @ r + d)
    g, f = band(p0[suit & (neck | (bone == 2) & (np.linalg.norm(p0 - root, axis=1) < 150))], root, to_head, (-46, -20, 6))
    faces.append(f + count)
    kinds.append(np.full(len(f), SILK))
    collar = (count, count + len(g))
    count += len(g)
    held = suit & neck
    for l, p in zip(shod, places):
        r, d = rigid(p0[held], p[held])
        l.append(g @ r + d)
    boot_f, boot_k = np.concatenate(faces), np.concatenate(kinds)
    whole = (bone == HEAD) & (matter == SKIN_M)
    hv, hk, ht = headgear(in_head[whole])
    hat = count
    every = [np.concatenate([q, *l]) for q, l in zip(kept, shod)]
    lies = np.concatenate([lies, np.zeros((hat - base, 3))])
    lies[collar[0]:collar[1]] = 200, 250, 127.5
    extra = np.column_stack([slopes(every[0], np.concatenate([t, boot_f])), lies / 255.])
    lists, whose = [[], [], []], [[], [], []]
    face = in_head[t].mean(1)
    face = (of == SKIN) & (face[:, 2] > 10) & (np.linalg.norm(face, axis=1) < 260)
    hand = (of == SKIN) & ~face & (limb[t] >= 0).any(1)
    brow = in_head[t].mean(1)[:, 2] > 60
    parts = [(SKIN, t[face], WANT['face']), (SKIN, t[hand], WANT['hands']), (SKIN, t[(of == SKIN) & ~face & ~hand], WANT['scalp']), (EYE, t[of == EYE], WANT[EYE]), (HAIR, t[(of == HAIR) & brow], 160), (HAIR, t[(of == HAIR) & ~brow], 260)]
    parts += [(k, t[of == k], WANT[k]) for k in (SILK, BREECH, CUFF)] + [(k, boot_f[boot_k == k], WANT[k]) for k in (BOOT, TOP, BREECH, SILK)]
    for k, g, want in parts:
        if not len(g):
            continue
        cloth = k in (SILK, BREECH)
        shape = every[15] if k == BREECH else every[0]                      # the seat is most stretched when the hips are folded most
        a = fewer(shape, extra, [.4, .4, .4, .05, .05, .05] if cloth else [.4, .4, .4, .5, .5, .5], g, want)
        if len(a) > want * 1.5:
            a = fewer(shape, extra, [], g, want, True)
        b = fewer(shape, extra, [.2] * 6, a, want // 5)
        if len(b) > want // 5 * 1.5 + 8:
            b = fewer(shape, extra, [], a, max(want // 5, 8), True)
        c = fewer(shape, extra, [], b, max(want // 20, 4), True)
        for w, l, x in zip(whose, lists, (a, b, c)):
            l.append(x)
            w.append(np.full(len(x), k))
    # headgear goes with the head
    paints = np.concatenate([lies, hk[:, 1:]])
    small = [np.concatenate([np.concatenate(l) * 16 + np.concatenate(w)[:, None], (ht + hat) * 16 + hk[ht[:, 0], 0][:, None]]) for l, w in zip(lists, whose)]
    u, i = np.unique(np.concatenate(small), return_inverse=True)
    i = i.reshape(-1, 3)
    cut = np.cumsum([0] + [len(l) for l in small])
    u, of_ = u // 16, u % 16
    blob = np.clip(np.round(np.column_stack([of_, paints[u]])), 0, 255).astype(np.uint8).tobytes()
    e = dict(v=len(u), c=0, f=[], poses=[])
    for a, b in zip(cut, cut[1:]):
        e['f'].append([len(blob), int((b - a) * 3)])
        blob += i[a:b].astype('<u2').tobytes() + b'\0' * ((b - a) * 3 % 2 * 2)
    fine = np.concatenate([t, boot_f, ht + hat])                            # slopes are those of the cloth as it was made, so that its folds still show
    for (what, h, _), p in zip(poses, every):
        o, axes = turn(h)
        q = np.concatenate([p, o + hv @ axes])
        n = slopes(q, fine)
        for _ in range(3):                                                  # but not creases finer than its corners here are apart
            n[:base][silk] = (m @ n[:base])[silk]
        n = n[u] / np.maximum(np.linalg.norm(n[u], axis=1), 1e-9)[:, None]
        q = q[u]
        lost = np.linalg.norm(n, axis=1) < .5
        n[lost] = [0, 1, 0]
        r = np.column_stack([-q[:, 2], q[:, 1], q[:, 0]])
        n = np.column_stack([-n[:, 2], n[:, 1], n[:, 0]])
        z = np.zeros(len(u), np.dtype([('p', '<i2', 3), ('n', 'i1', 2)]))
        z['p'] = np.round(r * 8)
        z['n'] = folded(n)
        e['poses'].append([*what, len(blob)])
        blob += z.tobytes()
    had = np.concatenate(whose[0])
    return e, blob, {int(k): int((had == k).sum()) for k in np.unique(had)}


if __name__ == '__main__':
    e, blob, had = dressed(sys.argv[2])
    top = json.dumps(e, separators=(',', ':')).encode()
    top += b' ' * (-(len(top) + 1) % 4) + b'\n'
    open(sys.argv[1], 'wb').write(top + blob)
    print(sys.argv[2].split('/')[-1], len(top) + len(blob), e['v'], [x[1] // 3 for x in e['f']], had)
