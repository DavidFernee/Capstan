#!/usr/bin/env python3
"""Packs what programs/bake.cap made for the page: shapes with their corners shared, lists, and the runway's picture as JPEG.
Usage: pack.py BUILD_FOLDER OUTPUT_FOLDER     Writes shapes.bin (gzip: a line of JSON, then the numbers) and runway.jpg.
Aircraft shapes are 16-bit mm; the country's are 32-bit metres. Nothing is moved by more than half of that."""
import gzip, json, sys
import numpy as np
from PIL import Image
src, out = sys.argv[1], sys.argv[2]
index, blobs, at = {}, [], 0
def put(a):
    global at
    b = a.tobytes(); b += b'\0' * (-len(b) % 4); blobs.append(b); at += len(b); return at - len(b)
lines = open(f'{src}/solid.txt').read().split('\n'); i = 0
while i < len(lines):
    w = lines[i].split(); i += 1
    if not w: continue
    kind, name, n = w[0], w[1], int(w[2])
    if kind == 'list':
        v = []
        while len(v) < n: v += map(int, lines[i].split()); i += 1
        a = np.array(v); small = n and np.abs(a).max() < 32768; index[name] = [kind, n, 2 if small else 4, put(a.astype('<i2' if small else '<i4'))]; continue
    if not n: continue
    t = np.array([l.split() for l in lines[i:i + n]], dtype=np.int64); i += n
    c = t[:, 1:].reshape(n * 3, 5); mat = np.repeat(t[:, 0], 3)
    key, first, back = np.unique(np.column_stack([c, mat]), axis=0, return_index=True, return_inverse=True); back = back.reshape(-1)
    order = np.argsort(first); rank = np.empty_like(order); rank[order] = np.arange(len(order)); v = key[order]; idx = rank[back]
    land = np.abs(v[:, :3]).max() > 32767; rgb = v[:, 4]
    pos = (v[:, :3] / 1000).astype('<f4') if land else v[:, :3].astype('<i2')
    look = np.column_stack([v[:, 3] & 65535, v[:, 3] >> 16 & 65535]).astype('<u2'); paint = np.column_stack([rgb >> 16 & 255, rgb >> 8 & 255, rgb & 255, v[:, 5]]).astype('u1')
    wide = len(v) > 65535
    index[name] = [kind, len(v), n * 3, 4 if land else 2, 4 if wide else 2, put(pos), put(look), put(paint), put(idx.astype('<u4' if wide else '<u2'))]
head = json.dumps(index, separators=(',', ':')).encode(); head += b' ' * (-(len(head) + 1) % 4) + b'\n'
z = gzip.compress(head + b''.join(blobs), 9, mtime=0); open(f'{out}/shapes.bin', 'wb').write(z)
def picture(name, w, h, across, down, q):
    o = Image.new('RGB', (w * across, h * down))
    for k in range(across * down): o.paste(Image.open(f'{src}/{name}{k}.png').convert('RGB'), (k % across * w, k // across * h))
    o.save(f'{out}/{name}.jpg', quality=q, subsampling=0)
picture('runway', 2000, 250, 1, 4, 84)
print(len(index), 'shapes and lists,', at, 'bytes in', len(z))
# Small copies of the big pictures: what is drawn first, and all that a phone fetches. The land's own pictures are there after its first cutting.
import pathlib
for n, w in (('far', 2048), ('wide', 1024), ('field', 2048)):
    f = pathlib.Path(out) / f'{n}.jpg'
    if f.exists(): i = Image.open(f); i.resize((w, w * i.height // i.width), Image.LANCZOS).save(pathlib.Path(out) / f'{n}_s.jpg', quality=78)
