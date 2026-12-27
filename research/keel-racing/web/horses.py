#!/usr/bin/env python3
"""The page's horses, from what programs/horse_down prints.   horses.py OUT WHICH FOLDER_OF_TEXT
OUT gets a line of JSON and then, for each moment of a gait, corners and three lists of triangles, fine to coarse, that share them.
A corner is twenty bytes: place, and how far it moves by the next moment, in 1/8 mm; a slope folded into two bytes; what it is; three bytes of coat, or for tack what stuff and where on it; two bytes of where it lies on a ribbon of hair.
Needs numpy and meshoptimizer."""
import ctypes
import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from meshoptimizer._loader import lib

EARS, HEAD, FINE, MIDDLE, COARSE = 700, 1900, 4900, 1700, 480
HAIR = 48                                   # manes and tails are ribbons of twelve rows, two corners to a row
ROWS = 12


def hair(v, every, wide, rows):
    """One ribbon in so many, that much wider, with those of its rows: corners as they were printed, where each lies across and along, and triangles."""
    at = np.flatnonzero(v[:, 6] >> 24 == HAIR)
    n = len(at) // (2 * ROWS)
    which = np.arange(every // 2, n - every // 2, every)        # not one in so many exactly, or they would stand in a row like a comb; the same ones at every moment
    which = which + np.random.default_rng(5).integers(-(every // 2), every // 2 + 1, len(which))
    r = v[at[:n * 2 * ROWS]].reshape(n, ROWS, 2, 10)[which][:, rows].astype(float)
    # a lock runs the way the hairs about it do between them, not the way of one stray hair
    all_ = v[at[:n * 2 * ROWS]].reshape(n, ROWS, 2, 10)[:, rows, :, :3].mean(2)
    middle = r[:, :, :, :3].mean(2, keepdims=True)
    side = r[:, :, :, :3] - middle
    near = np.clip(which[:, None] + np.arange(-12, 13)[None], 0, n - 1)
    lock = all_[near]
    close = np.linalg.norm(lock[:, :, 0] - lock[:, 12:13, 0], axis=2) < 25
    for row in (len(rows) // 2, -1):        # and only of those that fall to the same side
        close &= np.linalg.norm(lock[:, :, row] - lock[:, 12:13, row], axis=2) < 70
    middle = (.25 * middle[:, :, 0] + .75 * (lock * close[:, :, None, None]).sum(1) / close.sum(1)[:, None, None])[:, :, None]
    side *= wide / np.maximum(np.linalg.norm(side, axis=3, keepdims=True), .3)
    side[:, -1] *= .25
    r[:, :, :, :3] = middle + side
    k, m = len(r), len(rows)
    lies = np.stack(np.broadcast_arrays(np.array([0, 255])[None, None], np.linspace(0, 255, m)[None, :, None], np.arange(k)[:, None, None] * 37 % 256), -1).reshape(-1, 3)
    b = np.arange(k * m * 2).reshape(k, m, 2)
    a, c, d, e = b[:, :-1, 0], b[:, :-1, 1], b[:, 1:, 0], b[:, 1:, 1]
    return r.reshape(-1, 10), lies, np.concatenate([np.stack([a, c, d], -1).reshape(-1, 3), np.stack([c, e, d], -1).reshape(-1, 3)])


def fewer(place, extra, weight, faces, want, sloppy=False, how=0, off=1.):
    """Some of the corners, chosen so that shape, slope and coat change least."""
    if len(faces) <= want:
        return faces
    a = np.ascontiguousarray(extra, np.float32)
    p = np.ascontiguousarray(place, np.float32)
    w = np.array(weight, np.float32)
    src = np.ascontiguousarray(faces.ravel(), np.uint32)
    out = np.zeros(src.size, np.uint32)
    V, Z = ctypes.c_void_p, ctypes.c_size_t
    if sloppy:
        go = lib.meshopt_simplifySloppy
        go.argtypes = [V, V, Z, V, Z, Z, Z, ctypes.c_float, V]
        go.restype = Z
        n = go(out.ctypes.data, src.ctypes.data, src.size, p.ctypes.data, len(p), 12, want * 3, 1., None)
    else:
        go = lib.meshopt_simplifyWithAttributes
        go.argtypes = [V, V, Z, V, Z, Z, V, Z, V, Z, V, Z, ctypes.c_float, ctypes.c_uint, V]
        go.restype = Z
        n = go(out.ctypes.data, src.ctypes.data, src.size, p.ctypes.data, len(p), 12, a.ctypes.data, a.shape[1] * 4, w.ctypes.data, a.shape[1], None, want * 3, off, how, None)
    return out[:n].reshape(-1, 3).astype(np.int64)


def folded(n):
    """A direction in two signed bytes."""
    n = n / np.maximum(np.abs(n).sum(1), 1e-9)[:, None]
    w = n[:, :2].copy()
    low = n[:, 2] < 0
    w[low] = (1 - np.abs(n[low][:, 1::-1])) * np.where(n[low][:, :2] < 0, -1, 1)
    return np.round(w * 127).astype(np.int8)


def read(path):
    text = open(path, 'rb').read()
    head = {}
    for name in (b'stride', b'seat'):
        m = re.search(rb'^' + name + rb' ([-\d ]+)$', text, re.M)
        head[name.decode()] = [int(x) for x in m.group(1).split()] if m else []
    first, last = text.index(b'\nv ') + 1, text.index(b'\nt ') + 1
    v = np.fromstring(text[first:last].replace(b'v', b''), dtype=np.int64, sep=' ').reshape(-1, 10)
    t = np.fromstring(text[last:].replace(b't', b''), dtype=np.int64, sep=' ').reshape(-1, 3)
    return head, v, t


def moment(path):
    head, whole, t = read(path)
    # the skirts of the saddle are laid a shade under the cloth they lie on, and would come and go through it: they are lifted off it, more the lower they hang
    saddle = whole[:, 6] & 0xff0000ff == 4
    out = whole[saddle][:, 1:3] - [whole[saddle, 1].max() - 330, 0]
    lift = 16 * np.clip((whole[saddle, 1].max() - whole[saddle, 1]) / 90., 0, 1)
    whole[saddle, 1:3] += np.round(out / np.linalg.norm(out, axis=1, keepdims=True) * lift[:, None]).astype(int)
    # corners in the same place, of the same stuff, are one, and its slope is what they share
    t = t[whole[t[:, 0], 6] >> 24 != HAIR]
    stuff = np.where(whole[:, 6] >> 24 == 0, whole[:, 6] & 255, whole[:, 6] >> 24)
    used, t = np.unique(t, return_inverse=True)
    v, t = whole[used], t.reshape(-1, 3)
    _, first, back = np.unique(np.column_stack([v[:, :3], stuff[used]]), axis=0, return_index=True, return_inverse=True)
    back = back.ravel()
    total = np.zeros((len(first), 3))
    np.add.at(total, back, v[:, 3:6] / 16384.)
    v = v[first]
    v[:, 3:6] = np.round(16384 * total / np.maximum(np.linalg.norm(total, axis=1), 1e-6)[:, None])
    t = back[t]
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
    place, slope, paint, move = v[:, :3] / 1000., v[:, 3:6] / 16384., v[:, 6], v[:, 7:10] / 1000.
    rgb = np.column_stack([paint & 255, paint >> 8 & 255, paint >> 16 & 255])
    kind = paint >> 24
    tack = kind == 0
    extra = np.column_stack([slope, np.where(tack[:, None], rgb * [8, .3, .3], rgb) / 255., move])
    # the saddle, the bridle and the cloth with its number have few corners to begin with, and an edge anyone can see, so but for far off they keep them all
    worn = tack[t[:, 0]]
    keep = t[worn]
    # the head and the ears are small and somebody rides behind them, so each has triangles of their own; the edge between is left as it is, or it would open
    skin = t[~worn]
    head_ = place[skin].mean(1)[:, 0] < place[skin[:, 0], 0].min() + .72
    ears = head_ & (place[skin].mean(1)[:, 1] > place[skin[head_]][:, :, 1].max() - .125)
    lists = [np.concatenate([fewer(place, extra, [.12, .12, .12, .25, .25, .25, 1, 1, 1], f, n, how=1) for f, n in ((skin[ears], EARS), (skin[head_ & ~ears], HEAD), (skin[~head_], FINE))] + [keep])]
    body = lists[0][:len(lists[0]) - len(keep)]
    for want, tack_ in ((MIDDLE, keep), (COARSE, None)):
        from_ = body if tack_ is not None else lists[-1]
        f = fewer(place, extra, [.05, .05, .05, .1, .1, .1, .4, .4, .4], from_, want)
        if len(f) > want * 1.7:
            f = fewer(place, extra, [], from_, want, True)
        lists.append(f if tack_ is None else np.concatenate([f, tack_]))
    used, i = np.unique(np.concatenate(lists), return_inverse=True)
    i = i.reshape(-1, 3)
    cut = np.cumsum([0] + [len(f) for f in lists])
    lists = [i[a:b] for a, b in zip(cut, cut[1:])]
    corners = [np.column_stack([v[used], rgb[used], np.zeros((len(used), 2))])]
    base = len(used)
    for n, (every, wide, rows) in enumerate([(17, 11, [0, 2, 4, 6, 8, 11]), (150, 28, [0, 3, 7, 11]), (520, 50, [0, 5, 11])]):
        w, lies, f = hair(whole, every, wide, rows)
        c = w[:, 6].astype(np.int64)
        corners.append(np.column_stack([w, c & 255, c >> 8 & 255, c >> 16 & 255, lies[:, :2]]))
        lists[n] = np.concatenate([lists[n], f + base])
        base += len(w)
    v = np.concatenate(corners)
    o = np.zeros(len(v), np.dtype([('p', '<i2', 3), ('m', '<i2', 3), ('n', 'i1', 2), ('k', 'u1'), ('c', 'u1', 3), ('x', 'u1', 2)]))
    o['p'] = np.round(v[:, :3] * 8)
    o['m'] = np.clip(np.round(v[:, 7:10] * 8), -32767, 32767)
    o['n'] = folded(v[:, 3:6])
    o['k'] = v[:, 6].astype(np.int64) >> 24
    o['c'] = v[:, 10:13]
    o['x'] = v[:, 13:15]
    return head, o.tobytes(), len(v), lists


if __name__ == '__main__':
    out, which, folder = sys.argv[1:4]
    wanted = [('race', f'2_{k}') for k in range(24)] + [('stand', '0_0')]
    if which == '0':                        # off the mark, and pulling up: one build does for all, in each horse's own coat
        wanted += [('off', f'1_{k}') for k in range(16)]
    with ProcessPoolExecutor(3) as pool:
        got = list(pool.map(moment, [f'{folder}/{which}_{n}.txt' for _, n in wanted]))
    index, blob = {}, b''
    for (gait, _), (head, corners, n, lists) in zip(wanted, got):
        e = dict(seat=head['seat'], v=n, at=len(blob), f=[])
        blob += corners
        for f in lists:
            e['f'].append([len(blob), f.size])
            blob += f.astype('<u2').tobytes() + b'\0' * (f.size % 2 * 2)
        index.setdefault(gait, dict(stride=head['stride'][0] if head['stride'] else 0, m=[]))['m'].append(e)
    top = json.dumps(index, separators=(',', ':')).encode()
    top += b' ' * (-(len(top) + 1) % 4) + b'\n'
    open(out, 'wb').write(top + blob)
    print(out, len(top) + len(blob), [[x[1] // 3 for x in m['f']] + [m['v']] for m in index['race']['m'][:3]], {k: v['stride'] for k, v in index.items()})
