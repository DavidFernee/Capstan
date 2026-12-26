#!/usr/bin/env python3
"""Small pictures of Keel's crowd (crowd_N.kfn, by keel-athletes/crowd/lib/flock.cap, twenty-four people in the fashion library's clothes), for the page to fill its stands with.

  crowd.py FIGURES OUT        writes OUT/crowd.png (what is seen; clear where nobody is) and OUT/tops.png (red: plain cloth and hats, which every seat colours;
                              green: anything else worn above the waist, which a supporter's seat turns to their side's colour)

Twenty-four people across and five things they do down: sitting two ways, clapping at two moments, and arms up. Lit from above and in front. After netball/web/crowd.py, whose twelve wore one plain top each.
"""
import sys, numpy as np
from multiprocessing import Pool
from PIL import Image
FIG, OUT = sys.argv[1:3]
MOMENTS = 6; KEEP = {4, 8, 10, 11, 12}          # clapping, arms up, getting up, cheering and a fist up have six moments, the rest one
PEOPLE, ACROSS, DOWN, SS, HIGH, WIDE = 24, 80, 128, 3, 2000, 1250          # the last two: what one picture takes in, mm
POSES = ((1, 0, 0), (0, 0, 1), (4, 0, 2), (4, 3, 2), (11, 2, 4))          # what they do, at which moment, with which face
ABOVE = set(range(1, 9)) | set(range(10, 16)) | set(range(37, 43))          # bones of the trunk over the pelvis, and of the arms
def figure(path):
    b = np.fromfile(path, dtype=np.uint8); assert bytes(b[:4]) == b'KFN1'; poses = int(b[5]) | int(b[6]) << 8; o = 7
    m = b[o:o + poses * 64 * 48].view('<u4').astype(np.int64).reshape(poses, 64, 12) - 2**31; o += poses * 64 * 48 + 27 + 16; parts = []
    for rung in range(5):
        for k in range(1 + (7 if rung < 3 else 1)):
            n, t = (int(x) for x in b[o:o + 8].view('<u4')); o += 8; c = b[o:o + n * 28].reshape(n, 28); o += n * 28; tri = b[o:o + t * 9].reshape(t, 3, 3).astype(np.int64); o += t * 9
            parts.append((rung, k, c, tri[:, :, 0] | tri[:, :, 1] << 8 | tri[:, :, 2] << 16))
    assert o == len(b); return m, parts
def place(c, a): c = c.astype(np.int64); return (c[:, a] | c[:, a + 1] << 8 | c[:, a + 2] << 16) - 2**23
def person(f):
    m, parts = figure(f'{FIG}/crowd_{f}.kfn'); begins, at = {}, 0; seen = Image.new('RGBA', (ACROSS, 5 * DOWN)); tops = Image.new('RGB', seen.size)
    for how in range(16): begins[how] = at; at += MOMENTS if how in KEEP else 1
    assert at * 5 == len(m)
    for row, (how, step, want) in enumerate(POSES):
        mm = m[(begins[how] + step) * 5 + 2].astype(np.float64); h, w = DOWN * SS, ACROSS * SS; big = np.zeros((h, w, 4), np.float32); depth = np.full((h, w), -1e9, np.float32); mask = np.zeros((h, w, 3), np.float32)
        for rung, k, c, tri in parts:
            if rung != 2 or (k and k - 1 != want): continue
            p = np.stack([place(c, a) for a in (0, 3, 6)], 1) / 32.0; nor = c[:, 9:15].copy().view('<u2').astype(np.float64) - 32768; ink = c[:, 15:19].copy().view('<u4')[:, 0]; kind = c[:, 19]; bones = c[:, 20:24]; share = c[:, 24:28] / 255.0
            q = np.zeros_like(p); d = np.zeros_like(p)
            for e in range(4):
                M = mm[bones[:, e]]; R = M[:, :9].reshape(-1, 3, 3) / 2**20; T = M[:, 9:] / 256 / 32; q += share[:, e:e + 1] * (np.einsum('nij,nj->ni', R, p) + T); d += share[:, e:e + 1] * np.einsum('nij,nj->ni', R, nor)
            d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6); rgb = np.stack([(ink >> s) & 1023 for s in (0, 10, 20)], 1) / 1023.0
            rgb = np.where(np.isin(kind, (1, 3))[:, None], .55, rgb) * (.30 + .16 * d[:, 1:2] + .75 * np.maximum(d @ np.array([.25, .72, .65]), 0)[:, None])
            y = (1 - (q[:, 1] + 20) / HIGH) * h; x = (q[:, 0] / WIDE + .5) * w
            for t in tri[np.abs((y[tri[:, 1]] - y[tri[:, 2]]) * (x[tri[:, 0]] - x[tri[:, 2]]) + (x[tri[:, 2]] - x[tri[:, 1]]) * (y[tri[:, 0]] - y[tri[:, 2]])) > 1e-6]:
                X, Y, Z = x[t], y[t], q[t, 2]; x0, x1, y0, y1 = int(max(X.min(), 0)), int(min(X.max() + 1, w - 1)), int(max(Y.min(), 0)), int(min(Y.max() + 1, h - 1))
                if x1 < x0 or y1 < y0: continue
                den = (Y[1] - Y[2]) * (X[0] - X[2]) + (X[2] - X[1]) * (Y[0] - Y[2]); gy, gx = np.mgrid[y0:y1 + 1, x0:x1 + 1]
                u = ((Y[1] - Y[2]) * (gx - X[2]) + (X[2] - X[1]) * (gy - Y[2])) / den; v = ((Y[2] - Y[0]) * (gx - X[2]) + (X[0] - X[2]) * (gy - Y[2])) / den; r = 1 - u - v; z = u * Z[0] + v * Z[1] + r * Z[2]; s = depth[y0:y1 + 1, x0:x1 + 1]
                ok = (u >= -.01) & (v >= -.01) & (r >= -.01) & (z > s)
                if ok.any(): s[ok] = z[ok]; big[y0:y1 + 1, x0:x1 + 1][ok] = np.concatenate([u[ok][:, None] * rgb[t[0]] + v[ok][:, None] * rgb[t[1]] + r[ok][:, None] * rgb[t[2]], np.ones((ok.sum(), 1))], 1); mask[y0:y1 + 1, x0:x1 + 1][ok] = (kind[t[0]] in (1, 3), kind[t[0]] == 5 and int(bones[t[0], np.argmax(share[t[0]])]) in ABOVE, 0)
        a = big.reshape(DOWN, SS, ACROSS, SS, 4).mean((1, 3)); al = a[..., 3:]; rgb = np.clip(a[..., :3] / np.maximum(al, 1e-3), 0, 1) ** (1 / 2.2)
        seen.paste(Image.fromarray((np.concatenate([rgb, al], 2) * 255).astype(np.uint8), 'RGBA'), (0, row * DOWN)); tops.paste(Image.fromarray((mask.reshape(DOWN, SS, ACROSS, SS, 3).mean((1, 3)) * 255).astype(np.uint8)), (0, row * DOWN))
    return seen, tops
if __name__ == '__main__':
    colour = Image.new('RGBA', (PEOPLE * ACROSS, 5 * DOWN)); tops = Image.new('RGB', colour.size)
    with Pool(4) as pool:
        for f, (a, b) in enumerate(pool.imap(person, range(PEOPLE))): colour.paste(a, (f * ACROSS, 0)); tops.paste(b, (f * ACROSS, 0))
    colour.save(f'{OUT}/crowd.png'); tops.save(f'{OUT}/tops.png')
