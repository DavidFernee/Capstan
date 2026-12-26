#!/usr/bin/env python3
"""Packs what the bake programs wrote for the page: numbers side by side with their like, as differences, then deflated.
Usage: pack.py OUTPUT.json BAKED.txt...   It changes no number: web/field.js puts them back as they were."""
import base64, gzip, json, sys
import numpy as np
index, blob, at = [], [], 0
for name in sys.argv[2:]:
    for line in open(name):
        if line.startswith('//') or not line.strip(): continue
        n, nv, nt, unit, data = json.loads(line.rstrip().rstrip(','))
        if n == '@fall':  # Places and turns, one thing after another through the whole fall, as differences.
            a = np.frombuffer(base64.b64decode(data), '<i2')[:nv * nt * 6].reshape(nv, nt * 6); d = np.diff(a, axis=0, prepend=np.zeros((1, nt * 6), '<i2')).astype('<i2').astype(np.int32)
            z = ((d << 1) ^ (d >> 31)).astype(np.uint16).T; c = (z & 255).astype(np.uint8).tobytes() + (z >> 8).astype(np.uint8).tobytes(); blob.append(c); index.append([n, nv, nt, unit, at]); at += len(c); continue
        if n.startswith('@'): index.append([n, 0, 0, 0, data]); continue
        b = np.frombuffer(base64.b64decode(data), np.uint8); v = b[:nv * 12].reshape(nv, 12)
        w = v[:, :6].copy().view('<i2'); d = np.diff(w, axis=0, prepend=np.zeros((1, 3), w.dtype)).astype('<i2')
        z = ((d.astype(np.int32) << 1) ^ (d.astype(np.int32) >> 31)).astype(np.uint16)
        rest = np.diff(v[:, 6:], axis=0, prepend=np.zeros((1, 6), np.uint8))
        i = b[nv * 12:nv * 12 + nt * 6].copy().view('<u2'); e = np.diff(i, prepend=np.uint16(0)).astype('<i2').astype(np.int32); y = ((e << 1) ^ (e >> 31)).astype(np.uint16)
        parts = [(z & 255).astype(np.uint8).T.tobytes(), (z >> 8).astype(np.uint8).T.tobytes(), rest.astype(np.uint8).T.tobytes(), (y & 255).astype(np.uint8).tobytes(), (y >> 8).astype(np.uint8).tobytes()]
        c = b''.join(parts); assert len(c) == nv * 12 + nt * 6; blob.append(c); index.append([n, nv, nt, unit, at]); at += len(c)
z = gzip.compress(b''.join(blob), 9, mtime=0)
json.dump({'index': index, 'gz': base64.b64encode(z).decode()}, open(sys.argv[1], 'w'), separators=(',', ':'))
print(sys.argv[1], len(blob), 'models,', at, 'bytes in', len(z))
