#!/usr/bin/env python3
"""Small pictures of Keel's crowd (keel-sport/build/figures/crowd_N.kfn, by keel-athletes/crowd/lib/flock.cap), for a page to fill its stands with.

  crowd.py FIGURES OUT        writes OUT/crowd.png (what is seen; clear where nobody is) and OUT/tops.png (where a top is, for a seat to colour)

Twelve people across and five things they do down: sitting two ways, clapping at two moments, and arms up. Lit from above and in front, as an arena's lamps light its stands.
"""
import sys, numpy as np
from PIL import Image
FIG, OUT = sys.argv[1:3]; BONES = 66      # lib/carriers
MOMENTS = 6; KEEP = {4, 8, 10, 11, 12}          # clapping, arms up, getting up, cheering and a fist up have six moments, the rest one
ACROSS, DOWN, SS = 80, 112, 4
def figure(path):
    b = np.fromfile(path, dtype=np.uint8); poses = int(b[5]) | int(b[6]) << 8; o = 7
    m = b[o:o + poses * BONES * 48].view('<u4').astype(np.int64).reshape(poses, BONES, 12) - 2**31; o += poses * BONES * 48 + 27 + 16; parts = []
    for rung in range(5):
        for k in range(1 + (7 if rung < 3 else 1)):
            n, t = b[o:o + 8].view('<u4'); o += 8; n, t = int(n), int(t); c = b[o:o + n * 28].reshape(n, 28); o += n * 28; tri = b[o:o + t * 9].reshape(t, 3, 3).astype(np.int64); o += t * 9
            parts.append((rung, k, c, tri[:, :, 0] | tri[:, :, 1] << 8 | tri[:, :, 2] << 16))
    return m, parts
def place(c, a): c = c.astype(np.int64); return (c[:, a] | c[:, a + 1] << 8 | c[:, a + 2] << 16) - 2**23
colour = Image.new('RGBA', (12 * ACROSS, 5 * DOWN)); tops = Image.new('L', colour.size)
for f in range(12):
    m, parts = figure(f'{FIG}/crowd_{f}.kfn'); poses = len(m) // 5
    # which row of poses each manner begins at: those that move have six moments
    begins, at = {}, 0
    for how in range(16): begins[how] = at; at += MOMENTS if how in KEEP else 1
    assert at == poses, (at, poses)
    for row, (how, step) in enumerate(((1, 0), (0, 0), (4, 0), (4, 3), (11, 2))):
        mm = m[(begins[how] + step) * 5 + 2].astype(np.float64); want = {0: 0, 1: 1, 2: 2, 3: 2, 4: 4}[row]
        big = np.zeros((DOWN * SS, ACROSS * SS, 4), np.float32); depth = np.full(big.shape[:2], -1e9, np.float32); mask = np.zeros(big.shape[:2], np.float32)
        for rung, k, c, tri in parts:
            if rung != 1 or (k and k - 1 != want): continue
            p = np.stack([place(c, a) for a in (0, 3, 6)], 1) / 32.0; nor = c[:, 9:15].copy().view('<u2').astype(np.float64) - 32768; ink = c[:, 15:19].copy().view('<u4')[:, 0]; kind = c[:, 19]; bones = c[:, 20:24]; share = c[:, 24:28] / 255.0
            q = np.zeros_like(p); d = np.zeros_like(p)
            for e in range(4):
                M = mm[bones[:, e]]; R = M[:, :9].reshape(-1, 3, 3) / 2**20; T = M[:, 9:] / 256 / 32; q += share[:, e:e + 1] * (np.einsum('nij,nj->ni', R, p) + T); d += share[:, e:e + 1] * np.einsum('nij,nj->ni', R, nor)
            d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6); rgb = np.stack([(ink >> s) & 1023 for s in (0, 10, 20)], 1) / 1023.0
            lit = .30 + .16 * d[:, 1:2] + .75 * np.maximum(d @ np.array([.25, .72, .65]), 0)[:, None]; rgb = np.where((kind == 1)[:, None], .55, rgb) * lit
            y = (1 - (q[:, 1] + 20) / 1750) * DOWN * SS; x = (q[:, 0] / 1250 + .5) * ACROSS * SS
            for t in tri:
                X, Y, Z = x[t], y[t], q[t, 2]; x0, x1, y0, y1 = int(max(X.min(), 0)), int(min(X.max() + 1, ACROSS * SS - 1)), int(max(Y.min(), 0)), int(min(Y.max() + 1, DOWN * SS - 1))
                den = (Y[1] - Y[2]) * (X[0] - X[2]) + (X[2] - X[1]) * (Y[0] - Y[2])
                if x1 < x0 or y1 < y0 or abs(den) < 1e-9: continue
                gy, gx = np.mgrid[y0:y1 + 1, x0:x1 + 1]; u = ((Y[1] - Y[2]) * (gx - X[2]) + (X[2] - X[1]) * (gy - Y[2])) / den; v = ((Y[2] - Y[0]) * (gx - X[2]) + (X[0] - X[2]) * (gy - Y[2])) / den; w = 1 - u - v
                z = u * Z[0] + v * Z[1] + w * Z[2]; s = depth[y0:y1 + 1, x0:x1 + 1]; ok = (u >= -.01) & (v >= -.01) & (w >= -.01) & (z > s); s[ok] = z[ok]
                big[y0:y1 + 1, x0:x1 + 1][ok] = np.concatenate([u[ok][:, None] * rgb[t[0]] + v[ok][:, None] * rgb[t[1]] + w[ok][:, None] * rgb[t[2]], np.ones((ok.sum(), 1))], 1); mask[y0:y1 + 1, x0:x1 + 1][ok] = kind[t[0]] == 1
        a = big.reshape(DOWN, SS, ACROSS, SS, 4).mean((1, 3)); t_ = mask.reshape(DOWN, SS, ACROSS, SS).mean((1, 3)); al = a[..., 3:]; rgb = np.clip(a[..., :3] / np.maximum(al, 1e-3), 0, 1) ** (1 / 2.2)
        colour.paste(Image.fromarray((np.concatenate([rgb, al], 2) * 255).astype(np.uint8), 'RGBA'), (f * ACROSS, row * DOWN)); tops.paste(Image.fromarray((t_ * 255).astype(np.uint8)), (f * ACROSS, row * DOWN))
    print(f, flush=True)
colour.save(f'{OUT}/crowd.png'); tops.save(f'{OUT}/tops.png')
