#!/usr/bin/env python3
"""The page's road vehicles, from what roads/vehicle_down and rescue_down print.   cars.py OUT.bin FOLDER_OF_TEXT NAME...
What cannot be seen from outside with the doors shut and dark windows is left out, and the rest is thinned to four sizes. OUT: a line of JSON, then corners as course.py's
(24 bytes: place in metres, slope, what of, colour, nothing) and lists of triangles, fine to coarse. The nose is turned to +x. Needs numpy, meshoptimizer and trimesh with embreex, scipy and fast_simplification."""
import json
import sys
from concurrent.futures import ProcessPoolExecutor

import fast_simplification
import numpy as np
import trimesh
from scipy.spatial import cKDTree

from horses import fewer

SIZES = {'near': 15000, 'middle': 2400, 'far': 420, 'speck': 90}
OWN, PAINT, GLASS, RUBBER, GLOSS, PLASTIC, METAL = 16, 24, 25, 26, 27, 28, 6
KIND = {80: PAINT, 81: PAINT, 10: PAINT, 82: GLASS, 88: RUBBER, 46: RUBBER, 84: GLOSS, 87: GLOSS, 83: GLOSS, 86: METAL, 6: METAL}      # lib/render/coats' numbers to the page's


def vehicle(path):
    text = open(path, 'rb').read()
    _, _, paint = text[:text.index(b'\n')].split()
    first, last = text.index(b'\nv ') + 1, text.index(b'\nt ') + 1
    v = np.fromstring(text[first:last].replace(b'v', b''), dtype=np.int64, sep=' ').reshape(-1, 8)
    t = np.fromstring(text[last:].replace(b't', b''), dtype=np.int64, sep=' ').reshape(-1, 3)
    paint = int(paint)
    bgr = (paint & 255) << 16 | paint & 0xFF00 | paint >> 16 & 255
    kind = np.array([KIND.get(k, PLASTIC) for k in range(256)])[v[:, 7] & 255]
    kind[np.isin(v[:, 7], (80, 81)) & (v[:, 6] == bgr) & (paint >= 0)] = OWN
    place, slope = v[:, :3] * [-1, 1, -1] / 1000., v[:, 3:6] * [-1, 1, -1] / 16384.
    # what the light outside reaches: from just over each triangle, does any of these ways lead out?
    a, b, c = place[t].transpose(1, 0, 2)
    n = np.cross(b - a, c - a)
    big = np.linalg.norm(n, axis=1)
    t, n = t[big > 1e-9], (n / np.maximum(big, 1e-12)[:, None])[big > 1e-9]
    ray = trimesh.ray.ray_pyembree.RayMeshIntersector(trimesh.Trimesh(place, t, process=False)) if hasattr(trimesh.ray, 'ray_pyembree') else trimesh.Trimesh(place, t, process=False).ray
    k = np.arange(48) + .5
    y = 1 - 1.55 * k / 48                                  # hardly any from under it
    ways = np.column_stack([np.cos(k * 2.399963) * np.sqrt(1 - y * y), y, np.sin(k * 2.399963) * np.sqrt(1 - y * y)])
    open_ = np.zeros(len(t), int)
    for spot in ((1 / 3, 1 / 3, 1 / 3), (.8, .1, .1), (.1, .8, .1)):
        at = (place[t] * np.array(spot)[None, :, None]).sum(1)
        for w in ways:
            side = np.where(n @ w >= 0, 1., -1.)[:, None]
            left = open_ < 30
            if left.any():
                open_[np.flatnonzero(left)[~ray.intersects_any(at[left] + n[left] * side[left] * .0015, np.repeat(w[None], left.sum(), 0))]] += 1
    outside = open_[open_ > 8] > 29
    t = t[open_ > 8]                                        # in at least nine tries of a hundred and forty-four: not through a crack
    seen = len(t)
    used, t = np.unique(t, return_inverse=True)
    _, group = np.unique(np.column_stack([v[used, :3], v[used, 6], kind[used]]), axis=0, return_inverse=True)
    group, facing = group.ravel(), slope[used]
    # corners in one place are one, unless an edge as sharp as forty degrees goes through it
    back, left, count = np.full(len(used), -1), np.arange(len(used)), 0
    first, leans = [], []
    while len(left):
        g, lead, whose = np.unique(group[left], return_index=True, return_inverse=True)
        whose = whose.ravel()
        mine = (facing[left] * facing[left[lead]][whose]).sum(1) > .766
        mine[lead] = True
        back[left[mine]] = count + whose[mine]
        total = np.zeros((len(g), 3))
        np.add.at(total, whose[mine], facing[left[mine]])
        leans.append(total / np.maximum(np.linalg.norm(total, axis=1), 1e-9)[:, None])
        first.append(left[lead])
        count += len(g)
        left = left[~mine]
    first = np.concatenate(first)
    slope[used[first]] = np.concatenate(leans)
    t = back[t.reshape(-1, 3)]
    outer = t[outside]
    outer = outer[(outer[:, 0] != outer[:, 1]) & (outer[:, 1] != outer[:, 2]) & (outer[:, 0] != outer[:, 2])]
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
    i = used[first]
    place, slope, kind = place[i], slope[i], kind[i]
    rgb = np.column_stack([v[i, 6] & 255, v[i, 6] >> 8 & 255, v[i, 6] >> 16 & 255])
    extra = np.column_stack([slope, rgb / 255., (kind == OWN) * 1., (kind == GLASS) * 1.])
    got = fewer(place, extra, [.10, .10, .10, .25, .25, .25, .5, .5], t, SIZES['near'], how=40, off=.25)         # loose scraps may go, and seams may move
    if len(got) > SIZES['near'] * 2.2:
        got = fewer(place, extra, [], got, SIZES['near'], True)
    lists, places, slopes, kinds, colours, base = [got], [place], [slope], [kind], [rgb], len(place)
    # Further off only the outer shape matters: it is thinned as one skin, and each piece then takes the stuff and colour of whatever was nearest it.
    a, b, c = place[outer].transpose(1, 0, 2)
    middle = np.concatenate([(a + b + c) / 3, a * .8 + b * .1 + c * .1, a * .1 + b * .8 + c * .1, a * .1 + b * .1 + c * .8])
    whose = cKDTree(middle)
    for want, coarse in ((SIZES['middle'], .016), (SIZES['far'], .07), (SIZES['speck'], .17)):
        # corners closer than this are one, so that panels with a gap between them hang together
        _, first, w = np.unique(np.round(place[outer].reshape(-1, 3) / coarse).astype(int), axis=0, return_index=True, return_inverse=True)
        skin, w = place[outer].reshape(-1, 3)[first].astype(np.float32), w.reshape(-1, 3)
        w = w[(w[:, 0] != w[:, 1]) & (w[:, 1] != w[:, 2]) & (w[:, 0] != w[:, 2])]
        w = w[np.unique(np.sort(w, 1), axis=0, return_index=True)[1]]
        p, f = fast_simplification.simplify(skin, w.astype(np.int32), target_count=want, agg=7)[:2]
        at = p[f]
        _, m = whose.query(np.concatenate([at.mean(1), (at[:, 0] + at[:, 1]) / 2, (at[:, 1] + at[:, 2]) / 2, (at[:, 2] + at[:, 0]) / 2, at.mean(1)]))
        votes = kind[outer[m % len(outer), 0]].reshape(5, -1)
        same = (votes[:, None] == votes[None]).sum(0)
        best = m.reshape(5, -1)[same.argmax(0), np.arange(len(f))] % len(outer)
        n = np.cross(at[:, 1] - at[:, 0], at[:, 2] - at[:, 0])
        n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
        # a corner's slope is shared by the pieces about it that face nearly its way
        total = np.zeros((len(p), 3))
        for j in range(3):
            np.add.at(total, f[:, j], n)
        soft = total / np.maximum(np.linalg.norm(total, axis=1), 1e-9)[:, None]
        soft = np.where(((soft[f] * n[:, None]).sum(-1) > .75)[..., None], soft[f], n[:, None])
        q = outer[best, 0]
        lists.append(np.arange(len(f) * 3).reshape(-1, 3) + base)
        places.append(at.reshape(-1, 3)); slopes.append(soft.reshape(-1, 3)); kinds.append(np.repeat(kind[q], 3)); colours.append(np.repeat(rgb[q], 3, 0))
        base += len(f) * 3
    place, slope, kind, rgb = np.concatenate(places), np.concatenate(slopes), np.concatenate(kinds), np.concatenate(colours)
    used, i = np.unique(np.concatenate(lists), return_inverse=True)
    i, cut = i.reshape(-1, 3), np.cumsum([0] + [len(x) for x in lists])
    o = np.zeros(len(used), np.dtype([('p', '<f4', 3), ('n', 'i1', 3), ('k', 'u1'), ('c', 'u1', 4), ('u', '<i2', 2)]))
    o['p'], o['n'], o['k'], o['c'][:, :3] = place[used], np.round(slope[used] * 127), kind[used], rgb[used]
    print(path.split('/')[-1], seen, 'seen of', len(open_), [len(x) for x in lists], len(used), 'corners', flush=True)
    return o.tobytes(), [i[a:b].astype('<u2').tobytes() for a, b in zip(cut, cut[1:])]


if __name__ == '__main__':
    out, folder, *names = sys.argv[1:]
    index, blob = {}, b''
    with ProcessPoolExecutor(3) as pool:
        for name, (corners, lists) in zip(names, pool.map(vehicle, [f'{folder}/{n}.txt' for n in names])):
            e = index[name] = dict(at=len(blob), v=len(corners), f=[])
            blob += corners
            for x in lists:
                e['f'].append([len(blob), len(x) // 2])
                blob += x + b'\0' * (-len(x) % 4)
    top = json.dumps(index, separators=(',', ':')).encode()
    top += b' ' * (-(len(top) + 1) % 4) + b'\n'
    open(out, 'wb').write(top + blob)
    print(len(top) + len(blob))
