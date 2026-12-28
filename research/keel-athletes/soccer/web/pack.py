#!/usr/bin/env python3
"""Packs the players Capstan made (programs/skin) into the files the page beside this loads. After netball/web/pack.py, whose kind of corner this is; the page reads both with netball/web/figures.js.

  pack.py SKINS OUT           SKINS holds fTP.kns for side T, 3 or 4, and player P, 0 to 10

  nearT-P.bin     as made, about 34,000 corners                    far.bin      all twenty-two with corners that lie within 15 mm of each other joined, for whoever is a long way off, and for shadows
Nothing is worked out here but that joining, how open to the sky a face is, and the colour of skin that hair grows from: numbers are rounded, put in an order that packs well, and compressed.
"""
import sys, os, gzip, multiprocessing, numpy as np
SK, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True)
def u24(b): return b[..., 0].astype(np.int64) | b[..., 1].astype(np.int64) << 8 | b[..., 2].astype(np.int64) << 16
def write(name, data): open(f'{OUT}/{name}', 'wb').write(gzip.compress(data, 9, mtime=0)); print(name, len(data), os.path.getsize(f'{OUT}/{name}'), flush=True)
WAYS, MM = 72, 32
def open_to_the_sky(p, slope, tri):
    """How much of what is round a place on a head can be seen from it, 0 to 255: little inside a nostril, between lips, under a brow or behind an ear. The head is looked at from 72 sides, 1 mm to a step, and a
    corner is in the open from a side when nothing lies more than 2 mm nearer to that side. Everywhere else is 255."""
    out = np.full(len(p), 255, np.uint8); top = p[:, 1].max(); mine = (p[:, 1] > top - 330 * MM) & (np.hypot(p[:, 0], p[:, 2] - p[p[:, 1] > top - 200 * MM][:, 2].mean()) < 190 * MM); keep = mine[tri].all(1); q = p[tri[keep]] / MM
    size = np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1) / 2; long_ = np.sqrt(((q - np.roll(q, 1, 1))**2).sum(-1)).max(1); many = np.clip(np.ceil(np.maximum(size * 2.5, long_ * 1.2)), 1, 4000).astype(int); which = np.repeat(np.arange(len(q)), many); dice = np.random.default_rng(7); a, b = dice.random((2, len(which))); f = a + b > 1; a[f], b[f] = 1 - a[f], 1 - b[f]
    dots = q[which, 0] + (q[which, 1] - q[which, 0]) * a[:, None] + (q[which, 2] - q[which, 0]) * b[:, None]; mid = dots.mean(0); dots = dots - mid; at = p[mine] / MM - mid; n = slope[mine]; seen = np.zeros(len(at)); all_ = np.full(len(at), 1e-6); R = 330
    for k in range(WAYS):
        y = 1 - (k + .5) * 2 / WAYS; r = np.sqrt(1 - y * y); w = k * 2.39996; d = np.array([r * np.cos(w), y, r * np.sin(w)]); u = np.cross(d, [0, 1, 0] if abs(y) < .9 else [1, 0, 0]); u /= np.linalg.norm(u); v = np.cross(d, u)
        def cell(x): return np.clip((x @ u + R).astype(int), 0, 2 * R - 1) * 2 * R + np.clip((x @ v + R).astype(int), 0, 2 * R - 1)
        deep = dots @ d; order = np.argsort(deep, kind='stable'); near = np.full(4 * R * R, -1e9); near[cell(dots)[order]] = deep[order]; c = np.maximum(n @ d, 0); all_ += c; seen += c * np.clip(1 - (near[cell(at)] - at @ d - 2) / 2, 0, 1)
    out[mine] = np.round(np.clip(seen / all_, 0, 1) * 255); return out
def under_hair(p, rgb, kind):
    """A page draws many hairs as one, with square ends. Skin that hair grows from is given the hair's colour, less and less over 7 mm, so that a hairline fades out as short hairs make it do. Brows and lashes are fine enough to be left alone."""
    top = p[:, 1].max(); mid = p[p[:, 1] > top - 200 * MM][:, 2].mean(); hair = np.flatnonzero((kind == 3) & (p[:, 1] > top - 260 * MM) & ~((p[:, 1] < top - 75 * MM) & (p[:, 2] > mid + 50 * MM))); bare = np.flatnonzero((kind == 0) & (p[:, 1] > top - 230 * MM)); rgb = np.clip(rgb, 0, 1).copy()
    if len(hair) == 0 or len(bare) == 0: return rgb
    lo = p[hair].min(0) / MM - 15; at = lambda i: tuple(np.clip((p[i] / MM - lo) / 2.5, 0, N - 1).astype(int).T); N = np.ceil((p[hair].max(0) / MM - lo) / 2.5 + 6).astype(int); g = np.zeros((*N, 4)); np.add.at(g, at(hair), np.c_[rgb[hair], np.ones(len(hair))]); g /= np.maximum(g[..., 3:], 1)
    for axis in range(3): c = np.cumsum(np.concatenate([np.zeros_like(np.take(g, range(4), axis)), g, np.zeros_like(np.take(g, range(3), axis))], axis), axis); n = N[axis]; g = np.take(c, range(6, n + 6), axis) - np.take(c, range(0, n), axis)      # a sum over 15 mm each way
    thin = 0; skin_ = np.median(rgb[bare], axis=0)
    if len(hair) < 5000:      # a head shaved close: seen from any way off its few short hairs, drawn for a great many, are one even colour, so they are spread three times over 30 mm, and `shaved` leaves the hairs themselves out
        g[..., :3] /= np.maximum(g[..., 3:], 1e-6); g[..., 3] = np.minimum(g[..., 3], 6); g[..., :3] *= g[..., 3:]
        for axis in (0, 1, 2) * 3: c = np.cumsum(np.concatenate([np.zeros_like(np.take(g, range(7), axis)), g, np.zeros_like(np.take(g, range(6), axis))], axis), axis); n = N[axis]; g = np.take(c, range(12, n + 12), axis) - np.take(c, range(0, n), axis)
        g *= 36 / np.median(g[at(hair)][:, 3]); thin = .2
    q = g[at(bare)]; w = np.clip(q[:, 3] / 36 * 1.5 - .25, 0, 1); w = w * w * (3 - 2 * w); rgb[bare] += (q[:, :3] / np.maximum(q[:, 3:], 1e-6) * .3 * (1 - thin) + skin_ * thin - rgb[bare]) * (w * (.85 + thin / 4))[:, None]; return rgb
def skin(path):
    b = np.fromfile(path, np.uint8); assert bytes(b[:4]) == b'KNS1'; n, t = (int(x) for x in b[4:12].view('<u4')); rest = u24(b[12:12 + 594].reshape(66, 3, 3)) - 2**23
    c = b[606:606 + n * 35].reshape(n, 35); tri = u24(b[606 + n * 35:606 + n * 35 + t * 9].reshape(t, 3, 3)).astype(np.uint32); p = u24(c[:, :9].reshape(n, 3, 3)) - 2**23
    v = np.zeros((n, 32), np.uint8); v[:, 0:6] = np.clip(np.round(p / 2), -32768, 32767).astype('<i2').view(np.uint8).reshape(n, 6); v[:, 6] = c[:, 19]; v[:, 7] = c[:, 26]
    s = c[:, 9:15].copy().view('<u2').astype(float) - 32768; s /= np.maximum(np.linalg.norm(s, axis=1, keepdims=True), 1); v[:, 8:11] = np.round(s * 127).astype(np.int8).view(np.uint8)
    ink = c[:, 15:19].copy().view('<u4')[:, 0]; rgb = np.stack([(ink >> k) & 1023 for k in (0, 10, 20)], 1) / 1023; v[:, 12:15] = np.round(np.clip(rgb, 0, 1) ** (1 / 2.2) * 255)
    v[:, 16:22] = (c[:, 20:26].copy().view('<u2').astype(int) - 32768).astype('<i2').view(np.uint8).reshape(n, 6); v[:, 24:32] = c[:, 27:35]
    plain = ~np.isin(c[:, 19], (1, 6)); v[plain, 16:18] = open_to_the_sky(p, s, tri)[plain].astype('<i2').view(np.uint8).reshape(-1, 2)      # cloth says where on a top it is there
    hair = c[:, 19] == 3; seen = v[hair, 16].astype(int); v[hair, 16] = 128 + seen * 127 // 255      # light goes through hair and round it: the inside of a ponytail is a little darker than its outside, not black
    v[:, 12:15] = np.round(under_hair(p, rgb, c[:, 19]) ** (1 / 2.2) * 255); return rest, v, shaved(p, c[:, 19], tri), p, s
def shaved(p, kind, tri):
    """The triangles that are left when a head shaved close loses its hairs, which under_hair has painted on; anybody else keeps all of theirs."""
    top = p[:, 1].max(); mid = p[p[:, 1] > top - 200 * MM][:, 2].mean(); hair = (kind == 3) & (p[:, 1] > top - 260 * MM) & ~((p[:, 1] < top - 75 * MM) & (p[:, 2] > mid + 50 * MM)); return tri[~hair[tri].all(1)] if hair.sum() < 5000 else tri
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
    with multiprocessing.Pool(min(4, os.cpu_count())) as pool: all_ = pool.map(skin, [f'{SK}/f{side}{who}.kns' for who in range(11)], 1)
    for who, k in enumerate(all_): far += body(*fewer(*k)); write(f'near{side - 3}-{who}.bin', body(*k[:3]))
# the referee, after them all
k = skin(f'{SK}/f56.kns'); far += body(*fewer(*k)); write('near2-0.bin', body(*k[:3]))
write('far.bin', far)
