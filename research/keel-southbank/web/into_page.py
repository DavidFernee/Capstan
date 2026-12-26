#!/usr/bin/env python3
"""Puts Southbank into the rowing page's world, and takes out the plain blocks that stood there.

    into_page.py NEAR.txt LIGHT.txt SURVEY.cap WORLD.bin OUT.bin

NEAR and LIGHT are what programs/near_down and light_down print. WORLD is the page's (keel-rowing/web/pack.py): a line of JSON, spaces to
a multiple of four, then for each mesh its corners (three floats, four signed bytes of slope, three bytes of colour and one of kind) and
its triangles. A block (kinds 23 and 4 of the mesh `far`) goes when its middle is inside one of the survey's outlines. The new meshes are
`southbank` and `southbank_light`. Needs numpy, scipy, shapely.
"""
import json
import re
import sys

import numpy as np
import shapely
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

NEAR, LIGHT, SURVEY, WORLD, OUT = sys.argv[1:6]
CORNER = np.dtype([('p', '<f4', 3), ('n', 'i1', 4), ('c', 'u1', 4)])


def drawn(path):
    t = np.loadtxt(path, dtype=np.int64)
    p = t[:, 2:].reshape(-1, 3, 3) / 1000
    n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    l = np.linalg.norm(n, axis=1)
    t, p, n = t[l > 1e-6], p[l > 1e-6], (n / np.maximum(l, 1e-9)[:, None])[l > 1e-6]
    v = np.zeros(len(p) * 3, CORNER)
    v['p'] = p.reshape(-1, 3)
    v['n'][:, :3] = np.repeat(np.round(n * 127), 3, 0)
    v['c'] = np.repeat(np.column_stack([t[:, 1] >> 16, t[:, 1] >> 8 & 255, t[:, 1] & 255, t[:, 0]]), 3, 0)
    v, same = np.unique(v, return_inverse=True)
    return v, same.ravel().astype('<u4')


def outlines(path):
    for m in re.finditer(r'push\("([^"]*)"\)', open(path).read().split('survey_far()')[0]):
        c = np.array(m[1].split()[5:], float).reshape(-1, 2) / 10
        yield shapely.make_valid(shapely.Polygon(c))


b = open(WORLD, 'rb').read()
head = json.loads(b[:b.index(10)])
at = b.index(10) + 1
meshes = {}
for name, (v, nv, f, nf) in head['meshes'].items():
    meshes[name] = np.frombuffer(b, CORNER, nv, at + v), np.frombuffer(b, '<u4', nf, at + f)
v, f = meshes['far']
f = f.reshape(-1, 3)
block = np.isin(v['c'][f[:, 0], 3], (23, 4))
_, place = np.unique(np.round(v['p'] * 10).astype(int), axis=0, return_inverse=True)
g = place.ravel()[f[block]]                                  # triangles that share corners are one block
join = coo_matrix((np.ones(len(g) * 2), (np.r_[g[:, 0], g[:, 1]], np.r_[g[:, 1], g[:, 2]])), shape=(place.max() + 1,) * 2)
which = connected_components(join, directed=False)[1][g[:, 0]]
many = np.bincount(which)
middle = [np.bincount(which, v['p'][f[block]].mean(1)[:, k]) / np.maximum(many, 1) for k in (0, 2)]
ours = shapely.unary_union(list(outlines(SURVEY))).buffer(1.5)
gone = np.zeros(len(f), bool)
gone[block] = shapely.contains_xy(ours, *middle)[which]
f = f[~gone]
kept, f = np.unique(f, return_inverse=True)
meshes['far'] = v[kept], f.ravel().astype('<u4')
meshes['southbank'], meshes['southbank_light'] = drawn(NEAR), drawn(LIGHT)
blob = b''
for name, (v, f) in meshes.items():
    head['meshes'][name] = [len(blob), len(v), len(blob) + v.nbytes, len(f)]
    blob += v.tobytes() + f.tobytes()
j = json.dumps(head, separators=(',', ':')).encode()
j += b' ' * (-(len(j) + 1) % 4) + b'\n'
open(OUT, 'wb').write(j + blob)
for k in ('southbank', 'southbank_light'):
    print(k, len(meshes[k][1]) // 3, 'triangles', meshes[k][0].nbytes + meshes[k][1].nbytes, 'bytes')
print(int(gone.sum()), 'triangles of plain blocks taken out')
