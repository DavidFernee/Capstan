#!/usr/bin/env python3
"""Where one garment ends and the next begins, made an even line instead of the zigzag of whichever triangles fell on either side.   hems.py RIDER.bin...
riders.py does this as it packs somebody; run by itself, it does it to files already packed, and leaves one that has been done alone. Needs numpy and scipy."""
import json
import sys

import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.spatial import cKDTree

from horses import folded

GARMENTS = (1, 4, 5, 6, 10, 11)                         # skin, silks, breeches, boots, boot tops, collar: as riders.py numbers them
SILK = 4


def evened(e, blob):
    if e.get('hems'):
        return e, blob
    d, v = bytearray(blob), e['v']
    what = np.frombuffer(d, np.uint8, v * 4, e['c']).reshape(v, 4).copy()
    pose = np.dtype([('p', '<i2', 3), ('n', 'i1', 2)])
    all_ = [np.frombuffer(d, pose, v, p[2]).copy() for p in e['poses']]
    lists = [np.frombuffer(d, '<u2', n, at).reshape(-1, 3).astype(np.int64) for at, n in e['f']]
    # corners in one place in two very different poses are one corner of the body, whoever's garment each belongs to
    _, body = np.unique(np.column_stack([all_[0]['p'], all_[min(11, len(all_) - 1)]['p']]), axis=0, return_inverse=True)
    body = body.ravel()
    many, kind = body.max() + 1, what[:, 0].astype(np.int64)
    copy = np.full((many, 12), -1)
    copy[body, kind] = np.arange(v)

    def borders(t):
        """Every edge with a garment on one side and another on the other: the two triangles, and the edge."""
        k = kind[t[:, 0]]
        on = np.flatnonzero(np.isin(k, GARMENTS))
        w = body[t[on]]
        a = np.sort(np.concatenate([w[:, [0, 1]], w[:, [1, 2]], w[:, [2, 0]]]), axis=1)
        who = np.tile(on, 3)
        key = a[:, 0] * many + a[:, 1]
        o = np.argsort(key, kind='stable')
        same = np.flatnonzero(key[o][1:] == key[o][:-1])
        p, q = who[o[same]], who[o[same + 1]]
        differ = k[p] != k[q]
        return p[differ], q[differ], a[o[same]][differ]

    # a triangle with the next garment on two of its sides is a tooth, and goes over to it
    for t in lists[:2]:
        for _ in range(4):
            p, q, _e = borders(t)
            k = kind[t[:, 0]]
            for mine, other in ((p, q), (q, p)):
                turn = np.zeros((len(t), 12), int)
                np.add.at(turn, (mine, k[other]), 1)
                for i in np.flatnonzero(turn.max(1) >= 2):
                    to = turn[i].argmax()
                    c = copy[body[t[i]], to]
                    if (c >= 0).all() and k[i] == kind[t[i, 0]]:
                        t[i] = c
    # then the line itself is drawn straighter, along itself, the same way in every pose
    _p, _q, line = borders(lists[0])
    k = kind[lists[0][:, 0]]
    w = body[lists[0][np.isin(k, GARMENTS) & (k != 1)]]
    w, times = np.unique(np.sort(np.concatenate([w[:, [0, 1]], w[:, [1, 2]], w[:, [2, 0]]]), axis=1), axis=0, return_counts=True)
    line = np.unique(np.concatenate([line, w[times == 1]]), axis=0)               # and so are hems that hang free
    a, b = np.r_[line[:, 0], line[:, 1]], np.r_[line[:, 1], line[:, 0]]
    m = coo_matrix((np.ones(len(a)), (a, b)), shape=(many, many)).tocsr()
    ends = np.asarray(m.sum(1)).ravel()
    m, move = diags(1 / np.maximum(ends, 1)) @ m, ends == 2
    lead = np.zeros(many, int)
    lead[body] = np.arange(v)
    for x in all_:
        p = x['p'].astype(float)[lead]
        q = p.copy()
        for _ in range(8):
            q[move] = .5 * q[move] + .5 * (m @ q)[move]
        far = q - p
        far *= np.minimum(1, 160 / np.maximum(np.linalg.norm(far, axis=1, keepdims=True), 1e-6))          # by two centimetres at most
        x['p'][move[body]] = np.round(p + far)[body][move[body]]
    # thinning leaves cloth creased like paper: silks and breeches are eased, in and out again so that nobody gets thinner, and their slopes taken afresh
    t = lists[0][np.isin(kind[lists[0][:, 0]], GARMENTS)]
    w = body[t]
    w = w[(w[:, 0] != w[:, 1]) & (w[:, 1] != w[:, 2]) & (w[:, 0] != w[:, 2])]
    a, b = np.r_[w[:, 0], w[:, 1], w[:, 2], w[:, 1], w[:, 2], w[:, 0]], np.r_[w[:, 1], w[:, 2], w[:, 0], w[:, 0], w[:, 1], w[:, 2]]
    m = coo_matrix((np.ones(len(a)), (a, b)), shape=(many, many)).tocsr()
    open_ = np.zeros(many, bool)
    r, c = m.nonzero()
    rim = m.data == 1
    open_[r[rim]] = open_[c[rim]] = True
    m.data[:] = 1
    m = diags(1 / np.maximum(np.asarray(m.sum(1)).ravel(), 1)) @ m
    soft = np.zeros(many, bool)
    soft[body[np.isin(kind, (SILK, 5))]] = True
    soft &= ~open_ & (np.asarray(m.sum(1)).ravel() > 0)
    for k in (1, 6, 11):                                # where skin or leather begins, they stay
        soft[body[kind == k]] = False
    for x in all_:
        q = x['p'].astype(float)[lead]
        for i in range(8):
            q[soft] += (.55 if i % 2 == 0 else -.57) * ((m @ q)[soft] - q[soft])
        x['p'][soft[body]] = np.round(q)[body][soft[body]]
        f = np.cross(q[w[:, 1]] - q[w[:, 0]], q[w[:, 2]] - q[w[:, 0]])
        g = np.zeros((many, 3))
        for j in range(3):
            np.add.at(g, w[:, j], f)
        g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)
        x['n'][soft[body]] = folded(g)[body][soft[body]]
    # sleeve or body is no longer yes or no but how much of either, and the page changes colour half way
    s = kind == SILK
    t = lists[0][s[lists[0][:, 0]]]
    a, b = np.r_[t[:, 0], t[:, 1], t[:, 2], t[:, 1], t[:, 2], t[:, 0]], np.r_[t[:, 1], t[:, 2], t[:, 0], t[:, 0], t[:, 1], t[:, 2]]
    m = coo_matrix((np.ones(len(a)), (a, b)), shape=(v, v)).tocsr()
    n = np.asarray(m.sum(1)).ravel()
    m, sleeve = diags(1 / np.maximum(n, 1)) @ m, (what[:, 1] > 0).astype(float)
    for _ in range(6):
        sleeve = np.where(s & (n > 0), .4 * sleeve + .6 * (m @ sleeve), sleeve)
    what[s, 1] = np.round(255 * sleeve[s])
    d[e['c']:e['c'] + v * 4] = what.tobytes()
    for x, p in zip(all_, e['poses']):
        d[p[2]:p[2] + v * 8] = x.tobytes()
    for t, (at, n) in zip(lists, e['f']):
        d[at:at + n * 2] = t.astype('<u2').tobytes()
    return dict(e, hems=1), bytes(d)


def ways(e, blob):
    """How far along the body, and how far along the arm, every corner of the silks is: riders.py gives each corner one of the two, and a pattern would be garbled where sleeve meets body.
    Here every corner gets both, the one it lacks from its nearest neighbours that have it. Then a corner is: silks, how much of it is sleeve, along the body, along the arm."""
    if e.get('ways'):
        return e, blob
    d, v = bytearray(blob), e['v']
    what = np.frombuffer(d, np.uint8, v * 4, e['c']).reshape(v, 4).copy()
    p = np.frombuffer(d, np.dtype([('p', '<i2', 3), ('n', 'i1', 2)]), v, e['poses'][0][2])['p'].astype(float)
    silk, sleeve = what[:, 0] == SILK, what[:, 1] > 127
    along = what[:, 3].astype(float)
    for col, have in ((2, silk & ~sleeve), (3, silk & sleeve)):
        lack = silk & ~have
        if have.any() and lack.any():
            far, near = cKDTree(p[have]).query(p[lack], k=8)
            w = 1 / (far + 8)
            along_ = along.copy()
            along_[lack] = (along[have][near] * w).sum(1) / w.sum(1)
            what[silk, col] = np.round(along_[silk])
        elif have.any():
            what[silk, col] = along[silk]
    d[e['c']:e['c'] + v * 4] = what.tobytes()
    return dict(e, ways=1), bytes(d)


if __name__ == '__main__':
    for path in sys.argv[1:]:
        b = open(path, 'rb').read()
        i = b.index(b'\n')
        e, d = ways(*evened(json.loads(b[:i]), b[i + 1:]))
        top = json.dumps(e, separators=(',', ':')).encode()
        top += b' ' * (-(len(top) + 1) % 4) + b'\n'
        open(path, 'wb').write(top + d)
