"""Rows of numbers in one gzip file: how long the heading is, the heading (json: what the caller says, and where each row lies), and the rows, each at a multiple of four bytes. class.js `unboxed` reads it."""
import json, gzip, numpy as np
def boxed(path, meta, parts):
    where = {}; at = 0; blobs = []
    for k, a in parts.items(): a = np.ascontiguousarray(a); b = a.tobytes(); b += b'\0' * (-len(b) % 4); where[k] = [at, a.size, a.dtype.str]; blobs.append(b); at += len(b)
    h = json.dumps(dict(meta, parts=where)).encode(); h += b' ' * (-len(h) % 4); z = gzip.compress(np.array([len(h)], np.uint32).tobytes() + h + b''.join(blobs), 6); open(path, 'wb').write(z); print(path, {k: round(a.nbytes / 1e6, 2) for k, a in parts.items()}, f'{at / 1e6:.1f} MB, {len(z) / 1e6:.1f} packed'); return at
def two(a, b): return (np.asarray(a).astype(np.int64) & 65535 | (np.asarray(b).astype(np.int64) & 65535) << 16).astype(np.uint32)
def octa(n):
    n = np.asarray(n, float); n = n / np.maximum(np.abs(n).sum(1), 1e-9)[:, None]; x, y = n[:, 0], n[:, 1]; low = n[:, 2] < 0; sx, sy = np.where(x >= 0, 1, -1), np.where(y >= 0, 1, -1)
    return two(np.round(np.where(low, (1 - np.abs(y)) * sx, x) * 32767), np.round(np.where(low, (1 - np.abs(x)) * sy, y) * 32767))
def root(c, most, bits): return np.round(np.sqrt(np.clip(np.asarray(c) / most, 0, 1)) * ((1 << bits) - 1)).astype(np.uint32)
def coloured(l, most=4096): return root(l[:, 0], most, 11) | root(l[:, 1], most, 11) << 11 | root(l[:, 2], most, 10) << 22
def looked(l): q = lambda v, most: np.clip(np.round(np.maximum(v, 0) * 255 / most), 0, 255).astype(np.uint32); return q(l[:, 3], 1000) | root(l[:, 4], 16384, 8) << 8 | q(l[:, 5], 5200) << 16 | q(l[:, 6], 1024) << 24
