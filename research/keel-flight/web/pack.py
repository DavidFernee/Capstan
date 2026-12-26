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
lines = [l for f in ('solid', 'crew0', 'crew1') for l in open(f'{src}/{f}.txt').read().split('\n') if not l.startswith('#')]; i = 0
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
# Her sounds, one .wav each. What lies under 20 a second is taken out: no ear hears it, and it would use up the loudness. One that goes round is done whole, so that its end still runs into
# its beginning; one heard once goes through a filter that never looks ahead (two poles, Butterworth's), is brought back to full loudness, and is led down to nothing at its end.
import math, wave
lines = open(f'{src}/noises.txt').read().split('\n'); i = 0
while lines[i]:
    name, rate, n = lines[i].split(); rate, n = int(rate), int(n); a = np.array(lines[i + 1:i + 1 + n], dtype=float); i += n + 1
    if name in ('landing', 'ring', 'ring2'):
        w = math.tan(math.pi * 20 / rate); k = 1 / (1 + math.sqrt(2) * w + w * w); b1, b2 = 2 * (w * w - 1) * k, (1 - math.sqrt(2) * w + w * w) * k; x1 = x2 = y1 = y2 = 0.
        for j, x in enumerate(a.tolist()): y = k * (x - 2 * x1 + x2) - b1 * y1 - b2 * y2; x2, x1, y2, y1 = x1, x, y1, y; a[j] = y
        a *= 31000 / np.abs(a).max(); a[-1600:] *= np.linspace(1, 0, 1600)
    else: f = np.fft.rfft(a); f[np.fft.rfftfreq(n, 1 / rate) < 20] = 0; a = np.fft.irfft(f, n)
    with wave.open(f'{out}/{name}.wav', 'wb') as o: o.setparams((1, 2, rate, 0, 'NONE', '')); o.writeframes(np.clip(np.round(a), -32767, 32767).astype('<i2').tobytes())
    print(name, 'loudness', round(float(np.sqrt((a * a).mean())) / 32768, 4))
