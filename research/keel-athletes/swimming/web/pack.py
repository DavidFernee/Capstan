#!/usr/bin/env python3
"""Packs what Capstan wrote (programs/page_skin and programs/page_clips) into the files the page beside this loads.      pack.py FROM OUT WHO [WHO ...] sea WHO [WHO ...]

  sWHO.bin    one swimmer: corners a column at a time and triangles as steps from the last corner, which pack well
  cWHO-C.bin  one clip: the numbers of the body and the water as steps from the moment before
  mWHO.bin    how hard the muscles under each place of the skin work through a stroke, 40 moments of 54 numbers (programs/page_muscles)
  wWHO.bin    the sea's waves for clip 3, as programs/page_sea writes them;  land.bin  the beach, from programs/page_land: heights, colours and how much grows, as steps from the cell before

Nothing is worked out here: numbers are put in an order that packs well, and compressed. (A corner's place is kept to 1/8 mm and its slope to 1/127.)
"""
import sys, os, gzip, numpy as np
FROM, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True); BONES = 66
def sent(name, wide):
    """The bytes of a file that lib/sender wrote, which sends numbers as text. wide(numbers) says how many bytes each number holds."""
    v = np.array(open(f'{FROM}/{name}').read().split(), np.int64); return v.astype('<i8').view(np.uint8).reshape(-1, 8)[np.arange(8) < wide(v)[:, None]]
def skin_wide(v):
    n, t = int(v[1]), int(v[2]); w = np.concatenate([np.full(3, 4), np.full(BONES * 3, 3), np.tile([3] * 3 + [2] * 3 + [4, 1, 2, 2, 2, 1] + [1] * 8, n), np.full(t * 3, 3), np.ones(n * 2, int)]); assert len(w) == len(v), (len(w), len(v)); return w
def clip_wide(v):
    wet = int(v[3] * v[5] * v[6]) * 2; w = np.concatenate([np.full(21, 4), np.tile([4] * 3 + [2] * (BONES * 12), int(v[1])), np.full(wet, 1)]); return np.concatenate([w, np.full(len(v) - len(w), 2)])
def write(name, *parts):
    d = b''.join(p if isinstance(p, bytes) else p.tobytes() for p in parts); z = gzip.compress(d, 9, mtime=0); open(f'{OUT}/{name}', 'wb').write(z); print(name, len(d), len(z))
def u24(b): return b[..., 0].astype(np.int64) | b[..., 1].astype(np.int64) << 8 | b[..., 2].astype(np.int64) << 16
def planes(a): return np.ascontiguousarray(a).view(np.uint8).reshape(-1, a.itemsize).T
def steps(a): d = np.diff(a.astype(np.int64), axis=0, prepend=0); return ((d << 1) ^ (d >> 63))
def skin(who):
    b = sent(f's{who}.kns', skin_wide); assert bytes(b[:4]) == b'KNS1'; n, t = (int(x) for x in b[4:12].view('<u4')); at = 12 + BONES * 9; rest = u24(b[12:at].reshape(BONES, 3, 3)) - 2**23
    c = b[at:at + n * 35].reshape(n, 35); tri = u24(b[at + n * 35:at + n * 35 + t * 9].reshape(t, 3, 3)); under = b[at + n * 35 + t * 9:].reshape(n, 2); p = u24(c[:, :9].reshape(n, 3, 3)) - 2**23
    s = c[:, 9:15].copy().view('<u2').astype(float) - 32768; s /= np.maximum(np.linalg.norm(s, axis=1, keepdims=True), 1); ink = c[:, 15:19].copy().view('<u4')[:, 0]
    rgb = np.round((np.stack([(ink >> k) & 1023 for k in (0, 10, 20)], 1) / 1023) ** (1 / 2.2) * 255).astype(np.uint8)
    # corners in the order the triangles meet them, so that the triangles are small steps
    order = np.full(n, -1); seen = tri.ravel(); _, first = np.unique(seen, return_index=True); go = seen[np.sort(first)]; order[go] = np.arange(len(go)); c, p, s, rgb, under = c[go], p[go], s[go], rgb[go], under[go]; tri = order[tri]; n = len(go)
    # how far a place on a suit is from its nearest seam, from its zip and from its edge, up to 25 mm (lib/skins)
    u = c[:, 20:26].copy().view('<u2').astype(int) - 32768; suit = np.clip(np.stack([128 + u[:, 0] * 127 / 800, u[:, 1] * 255 / 800, u[:, 2] * 255 / 800], 1), 0, 255).round().astype(np.uint8)
    write(f's{who}.bin', np.array([n, t], '<u4'), rest.astype('<i4'), planes(np.stack([steps(np.round(p[:, k] / 4)) for k in range(3)]).ravel().astype('<u2')), np.round(s * 127).astype(np.int8).T.copy(), rgb.T.copy(), c[:, 19].copy(), c[:, 26].copy(), c[:, 27:35].T.copy(), suit.T.copy(), under.T.copy(), planes(steps(tri.ravel()).astype('<u4'))[:3].copy())
def clip(who, k):
    b = sent(f'c{who}-{k}.ksw', clip_wide); assert bytes(b[:4]) == b'KSW1'; h = b[4:84].view('<i4'); f, wets, nx, nz, drops, bubs = (int(h[i]) for i in (0, 2, 4, 5, 10, 11)); o = 84; one = 12 + BONES * 24
    q = b[o:o + f * one].reshape(f, one); o += f * one; hips = q[:, :12].copy().view('<i4'); turns = q[:, 12:].copy().view('<i2'); w = b[o:o + wets * nx * nz * 2].reshape(wets, nz * nx, 2); o += wets * nx * nz * 2; bits = b[o:].copy().view('<i2').reshape(-1, 9)
    assert len(bits) == drops + bubs, (len(bits), drops, bubs)
    write(f'c{who}-{k}.bin', h, hips, planes(steps(turns).T.astype('<u2').copy()), np.diff(w, axis=0, prepend=np.uint8(0)).astype(np.uint8).transpose(2, 1, 0).copy(), planes(bits.T.copy()))
def muscles(who): a = np.array(open(f'{FROM}/m{who}.txt').read().split(), int); assert a.shape == (40 * 54,); write(f'm{who}.bin', a.astype(np.uint8))
pool, sea = sys.argv[3:], []
if 'sea' in pool: i = pool.index('sea'); pool, sea = pool[:i], pool[i + 1:]
for who in sea:
    skin(who); muscles(who); clip(who, 3); write(f'w{who}.bin', sent(f'w{who}.bin', lambda v: np.full(len(v), 4)))
if sea:
    from PIL import Image
    a = np.asarray(Image.open(f'{FROM}/land.png').convert('RGB')).astype(int); high = a[:256, :, 0] * 256 + a[:256, :, 1] - 20000
    write('land.bin', planes(np.diff(high.ravel(), prepend=0).astype('<i2')).copy(), *[np.diff(c.ravel(), prepend=0).astype(np.uint8) for c in (a[256:512, :, 0], a[256:512, :, 1], a[256:512, :, 2], a[512:, :, 0])])
for who in pool:
    skin(who); muscles(who)
    for k in range(3): clip(who, k)
