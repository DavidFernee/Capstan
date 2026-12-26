#!/usr/bin/env python3
"""Packs the shapes that programs/bake.cap prints, for the page: corners shared, places in 16-bit parts, gzip.   pack_shapes.py OUTPUT.bin PRINTED.txt...
A line of JSON (name: corners, indexes, bytes to an index, size of a step in metres, middle, where each part starts), then the numbers."""
import gzip, json, sys
import numpy as np

def main(out, *files):
    index, blobs, at = {}, [], 0
    def put(a):
        nonlocal at
        b = a.tobytes(); b += b'\0' * (-len(b) % 4); blobs.append(b); at += len(b); return at - len(b)
    for f in files:
        lines = open(f).read().split('\n'); i = 0
        while i < len(lines):
            w = lines[i].split(); i += 1
            if not w or w[0] == '//': continue
            n = int(w[2]); t = np.array(' '.join(lines[i:i + n]).split(), dtype=np.int64).reshape(n, 16); i += n
            v, back = np.unique(np.column_stack([t[:, 1:].reshape(-1, 5), np.repeat(t[:, 0], 3)]), axis=0, return_inverse=True); idx = back.reshape(-1, 3)
            order = np.argsort(v[idx[:, 0], 0], kind='stable'); idx = idx[order]                          # near corners near in the file, which squeezes better
            first = np.full(len(v), len(idx) * 3); np.minimum.at(first, idx.ravel(), np.arange(idx.size)); o = np.argsort(first); rank = np.empty_like(o); rank[o] = np.arange(len(o)); v, idx = v[o], rank[idx].ravel()
            lo, hi = v[:, :3].min(0), v[:, :3].max(0); mid = (lo + hi) // 2; step = max(1, int(np.ceil((hi - lo).max() / 65000))); rgb = v[:, 4]
            pos = np.round((v[:, :3] - mid) / step).astype('<i2'); look = np.column_stack([v[:, 3] & 65535, v[:, 3] >> 16 & 65535]).astype('<u2'); paint = np.column_stack([rgb >> 16 & 255, rgb >> 8 & 255, rgb & 255, v[:, 5]]).astype('u1'); wide = 4 if len(v) > 65535 else 2
            index[w[1]] = dict(v=len(v), n=len(idx), wide=wide, step=step / 1000, mid=(mid / 1000).tolist(), at=[put(pos), put(look), put(paint), put(idx.astype(f'<u{wide}'))]); print(w[1], len(v), len(idx) // 3)
    head = json.dumps(index, separators=(',', ':')).encode(); head += b' ' * (-(len(head) + 1) % 4) + b'\n'; z = gzip.compress(head + b''.join(blobs), 9, mtime=0); open(out, 'wb').write(z); print(at, 'bytes in', len(z))


if __name__ == '__main__': main(*sys.argv[1:])
