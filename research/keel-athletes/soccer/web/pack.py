#!/usr/bin/env python3
"""Packs the players Capstan made (programs/skin) into the files the page beside this loads. After netball/web/pack.py, whose kind of corner this is; the page reads both with netball/web/figures.js.

  pack.py SKINS OUT           SKINS holds fTP.kns for side T, 3 or 4, and player P, 0 to 10

  nearT-P.bin     as made, about 34,000 corners                    far.bin      all twenty-two with corners that lie within 15 mm of each other joined, for whoever is a long way off, and for shadows
Nothing is worked out here but that joining: numbers are rounded, put in an order that packs well, and compressed.
"""
import sys, os, gzip, numpy as np
SK, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True)
def u24(b): return b[..., 0].astype(np.int64) | b[..., 1].astype(np.int64) << 8 | b[..., 2].astype(np.int64) << 16
def write(name, data): open(f'{OUT}/{name}', 'wb').write(gzip.compress(data, 9, mtime=0)); print(name, len(data), os.path.getsize(f'{OUT}/{name}'), flush=True)
def skin(path):
    b = np.fromfile(path, np.uint8); assert bytes(b[:4]) == b'KNS1'; n, t = (int(x) for x in b[4:12].view('<u4')); rest = u24(b[12:12 + 576].reshape(64, 3, 3)) - 2**23
    c = b[588:588 + n * 35].reshape(n, 35); tri = u24(b[588 + n * 35:588 + n * 35 + t * 9].reshape(t, 3, 3)).astype(np.uint32); p = u24(c[:, :9].reshape(n, 3, 3)) - 2**23
    v = np.zeros((n, 32), np.uint8); v[:, 0:6] = np.clip(np.round(p / 2), -32768, 32767).astype('<i2').view(np.uint8).reshape(n, 6); v[:, 6] = c[:, 19]; v[:, 7] = c[:, 26]
    s = c[:, 9:15].copy().view('<u2').astype(float) - 32768; s /= np.maximum(np.linalg.norm(s, axis=1, keepdims=True), 1); v[:, 8:11] = np.round(s * 127).astype(np.int8).view(np.uint8)
    ink = c[:, 15:19].copy().view('<u4')[:, 0]; rgb = np.stack([(ink >> k) & 1023 for k in (0, 10, 20)], 1) / 1023; v[:, 12:15] = np.round(np.clip(rgb, 0, 1) ** (1 / 2.2) * 255)
    v[:, 16:22] = (c[:, 20:26].copy().view('<u2').astype(int) - 32768).astype('<i2').view(np.uint8).reshape(n, 6); v[:, 24:32] = c[:, 27:35]; return rest, v, tri, p, s
# One corner for all that share a cell, a material, the bone that carries them most and the side they face; the one nearest their middle, with their mean slope and colour.
def fewer(rest, v, tri, p, s, cell=15 * 32):
    key = np.stack([p[:, 0] // cell, p[:, 1] // cell, p[:, 2] // cell, v[:, 6], v[:, 24], (s[:, 2] > 0)], 1); _, g = np.unique(key, axis=0, return_inverse=True); g = g.ravel(); m = g.max() + 1; many = np.bincount(g, minlength=m)
    mid = np.stack([np.bincount(g, p[:, k], m) / many for k in range(3)], 1); far = ((p - mid[g])**2).sum(1); order = np.lexsort((far, g)); first = order[np.r_[0, np.cumsum(many)[:-1]]]; w = v[first].copy()
    w[:, 0:6] = np.round(mid / 2).astype('<i2').view(np.uint8).reshape(m, 6); q = np.stack([np.bincount(g, s[:, k], m) for k in range(3)], 1); q /= np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-6); w[:, 8:11] = np.round(q * 127).astype(np.int8).view(np.uint8)
    for k in (12, 13, 14): w[:, k] = np.round(np.bincount(g, v[:, k], m) / many)
    t = g[tri]; t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]; _, i = np.unique(np.sort(t, 1), axis=0, return_index=True); return rest, w, t[np.sort(i)]
def body(rest, v, tri): return np.array([len(v), len(tri)], '<u4').tobytes() + rest.astype('<i4').tobytes() + v.T.tobytes() + tri.astype('<u4').tobytes()
far = b''
for side in (3, 4):
    for who in range(11): k = skin(f'{SK}/f{side}{who}.kns'); far += body(*fewer(*k)); write(f'near{side - 3}-{who}.bin', body(*k[:3]))
write('far.bin', far)
