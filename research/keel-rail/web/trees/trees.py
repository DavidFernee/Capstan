#!/usr/bin/env python3
"""Pictures of trees from eight sides, for a page to stand up where a tree is.   trees.py FOLDER_OF_DOWNLOADS PAGE_FOLDER
The trees are Poly Haven's models (polyhaven.com, CC0), of kinds that do not grow beside this line: what they stand for here is a tree of about that shape. They are fetched
here (about 400 MB) and never kept in the repository. Writes trees.webp: rows are trees, columns sides; the upper half colour, the lower half which way it faces."""
import json, pathlib, subprocess, sys, tempfile, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image

KINDS = ['tree_small_02', 'jacaranda_tree', 'island_tree_01', 'searsia_lucida']; SIDES, SIZE = 8, 288


def fetch(d):
    def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'curl/8'}), timeout=300).read()
    for n in KINDS:
        if (d / n / f'{n}.gltf').exists(): continue
        g = json.loads(get('https://api.polyhaven.com/files/' + n))['gltf']['1k']['gltf']
        def one(a):
            f = (d / n / a[0]).resolve(); assert f.is_relative_to((d / n).resolve()); f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(get(a[1]))
        list(ThreadPoolExecutor(6).map(one, [(k, v['url']) for k, v in g['include'].items()])); one((n + '.gltf', g['url']))


def main(d, out):
    d, out = pathlib.Path(d).resolve(), pathlib.Path(out); d.mkdir(parents=True, exist_ok=True); fetch(d); here = pathlib.Path(__file__).resolve().parent; rows = []
    with tempfile.TemporaryDirectory() as t:
        def one(n): subprocess.run(['node', str(here / 'stand.mjs'), str(d), n, t, str(SIDES), str(SIZE)], check=True)
        list(ThreadPoolExecutor(2).map(one, KINDS))
        for n in KINDS: rows.append([np.concatenate([np.fromfile(f'{t}/{n}_{k}{i}.raw', 'u1').reshape(SIZE, SIZE, 4) for i in range(SIDES)], axis=1) for k in ('look', 'way')])
    a = np.concatenate([r[0] for r in rows] + [r[1] for r in rows]); Image.fromarray(a, 'RGBA').save(out / 'trees.webp', quality=58, alpha_quality=60, method=6, exact=True); print((out / 'trees.webp').stat().st_size, a.shape)


if __name__ == '__main__': main(*sys.argv[1:])
