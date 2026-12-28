#!/usr/bin/env python3
"""Small pictures of Keel's crowd (crowd_N.kfn, by keel-athletes/crowd/lib/flock.cap), for the page to fill its stands with.

  crowd.py FIGURES OUT        writes OUT/crowd.webp (what colour, in even light, and where nobody is) and OUT/slopes.webp (red, green: which way each bit faces, to the side and up;
                              blue: worn above the waist, which a supporter's seat turns to their side's colour)

A row for each person, as many as FIGURES has, up to twenty-four. Along it, twelve things they do, each from four sides: the front, 55 degrees round, 110 round, and behind. Nothing is lit here: the page lights them,
so that whoever sits in the shade of a roof is in shade, and the sun is on the side it is on. From a little above, as most of a crowd is seen.
"""
import sys, os, numpy as np
from multiprocessing import Pool
from PIL import Image
FIG, OUT = sys.argv[1:3]
MOMENTS = 6; KEEP = {4, 8, 10, 11, 12}          # clapping, arms up, getting up, cheering and a fist up have six moments, the rest one
CW, CH, SS, HIGH, WIDE, PAD = 80, 112, 3, 2400, 1360, 60          # a picture; how much finer it is worked out; what it takes in, mm; how far below the feet it starts
# what they do, at which moment, looking which way (0 to 4, 2 straight on), with which face
POSES = ((0, 0, 2, 1), (1, 0, 1, 0), (2, 0, 3, 0), (3, 0, 2, 1), (14, 0, 2, 6), (5, 0, 2, 2), (4, 0, 2, 2), (4, 3, 2, 2), (8, 2, 2, 4), (11, 2, 2, 4), (9, 0, 2, 2), (13, 0, 2, 5))
SIDES, DOWNWARD, RUNG = (0, 55, 110, 180), 12, 1
ABOVE = set(range(1, 9)) | set(range(10, 16)) | set(range(37, 43))          # bones of the trunk over the pelvis, and of the arms
def figure(path):          # all of it is numbers, as flock.cap says: how many of each comes before them
    v = np.fromstring(open(path).read(), dtype=np.int64, sep=' '); assert v[0] == int.from_bytes(b'KFN1', 'little'); poses, bones, o = int(v[2]), 66, 3; m = v[o:o + poses * bones * 12].reshape(poses, bones, 12) - 2**31; o += poses * bones * 12 + 9 + 16; parts = []
    for rung in range(1, 5):          # the finest is in the other file
        for k in range(1 + (7 if rung < 3 else 1)): n, t = int(v[o]), int(v[o + 1]); o += 2; c = v[o:o + n * 16].reshape(n, 16); o += n * 16; tri = v[o:o + t * 3].reshape(t, 3); o += t * 3; parts.append((rung, k, c, tri))
    assert o == len(v), f'{o} numbers read of {len(v)}'; return m, parts
def person(path):
    m, parts = figure(path); begins, at = {}, 0; W, H = CW * SS, CH * SS; row = np.zeros((CH, CW * 4 * len(POSES), 4), np.uint8); slopes = np.zeros((CH, row.shape[1], 3), np.uint8)
    for how in range(16): begins[how] = at; at += MOMENTS if how in KEEP else 1
    assert at * 5 == len(m)
    for col, (how, step, gaze, want) in enumerate(POSES):
        mm = m[(begins[how] + step) * 5 + gaze].astype(np.float64); P, N, C, K, T, base = [], [], [], [], [], 0
        for rung, k, c, tri in parts:
            if rung != RUNG or (k and k - 1 != want): continue
            p = (c[:, :3] - 2**23) / 32.0; nor = c[:, 3:6] - 32768.0; ink, kind, bones, share = c[:, 6], c[:, 7], c[:, 8:12], c[:, 12:16] / 255.0; q = np.zeros_like(p); d = np.zeros_like(p)
            for e in range(4): M = mm[bones[:, e]]; R = M[:, :9].reshape(-1, 3, 3) / 2**20; q += share[:, e:e + 1] * (np.einsum('nij,nj->ni', R, p) + M[:, 9:] / 256 / 32); d += share[:, e:e + 1] * np.einsum('nij,nj->ni', R, nor)
            rgb = np.stack([(ink >> s) & 1023 for s in (0, 10, 20)], 1) / 1023.0; most = bones[np.arange(len(c)), share.argmax(1)]
            P.append(q); N.append(d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)); C.append(np.where(np.isin(kind, (1, 3))[:, None], .3, rgb)); K.append(np.isin(kind, (1, 5)) & np.isin(most, list(ABOVE))); T.append(tri + base); base += len(c)
        P, N, C, K, T = np.concatenate(P), np.concatenate(N), np.concatenate(C), np.concatenate(K).astype(np.float64), np.concatenate(T)
        for v, deg in enumerate(SIDES):
            a, dn = np.radians(-deg), np.radians(DOWNWARD); turn = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]]); p = P @ turn.T; n = N @ turn.T
            x = (p[:, 0] / WIDE + .5) * W; y = (1 - (p[:, 1] * np.cos(dn) - p[:, 2] * np.sin(dn) + PAD) / HIGH) * H; z = p[:, 1] * np.sin(dn) + p[:, 2] * np.cos(dn)
            # Every triangle is dotted closely enough that no dot of the picture is missed, and the nearest dot is kept.
            X, Y = x[T], y[T]; side = np.maximum(np.ptp(X, axis=1), np.ptp(Y, axis=1)); level = np.clip(np.ceil(side * 1.25), 1, 40).astype(int); best = np.full(W * H, -1e9); val = np.zeros((W * H, 7))
            for L in np.unique(level):
                t = T[level == L]; u, w = np.meshgrid(np.arange(L + 1), np.arange(L + 1)); ok = u + w <= L; u, w = u[ok] / L, w[ok] / L; s = np.stack([1 - u - w, u, w], 1)
                px = np.rint(x[t] @ s.T).astype(int).ravel(); py = np.rint(y[t] @ s.T).astype(int).ravel(); pz = (z[t] @ s.T).ravel(); ok = (px >= 0) & (px < W) & (py >= 0) & (py < H); where = np.nonzero(ok)[0]; ix = py[where] * W + px[where]; pz = pz[where]; order = np.argsort(pz, kind='stable'); ix, where, pz = ix[order], where[order], pz[order]
                last = np.full(W * H, -1); last[ix] = np.arange(len(ix)); hit = np.nonzero(last >= 0)[0]; k = last[hit]; near = pz[k] > best[hit]; hit, k = hit[near], k[near]; best[hit] = pz[k]; f = where[k]; tt, ss = t[f // len(s)], s[f % len(s)][:, :, None]
                val[hit] = np.concatenate([(C[tt] * ss).sum(1), (n[tt] * ss).sum(1)[:, :2] * np.where(((n[tt] * ss).sum(1)[:, 2:]) < -.15, -1, 1), (K[tt][:, :, None] * ss).sum(1), np.ones((len(hit), 1))], 1)
            g = val.reshape(CH, SS, CW, SS, 7).mean((1, 3)); al = g[..., 6:]; f = g[..., :6] / np.maximum(al, 1e-3)
            # Colour is spread a little past the edges, so that nothing dark or white is mixed in from outside when the picture is made smaller.
            full = al[..., 0] > .05
            for _ in range(4):
                some = np.zeros_like(f); many = np.zeros(full.shape)
                for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)): sh = np.roll(full, (dy, dx), (0, 1)); some += np.roll(f, (dy, dx), (0, 1)) * sh[..., None]; many += sh
                new = ~full & (many > 0); f[new] = some[new] / many[new][:, None]; full |= new
            at_x = (col * 4 + v) * CW; row[:, at_x:at_x + CW, :3] = np.clip(f[..., :3], 0, 1) ** (1 / 2.2) * 255; row[:, at_x:at_x + CW, 3] = al[..., 0] * 255; slopes[:, at_x:at_x + CW, :2] = np.clip(f[..., 3:5] * .5 + .5, 0, 1) * 255; slopes[:, at_x:at_x + CW, 2] = np.clip(f[..., 5], 0, 1) * 255
    return row, slopes
if __name__ == '__main__':
    who = [f'{FIG}/crowd_{i}.kfn' for i in range(24)]; who = [f for f in who if os.path.exists(f)]
    with Pool(4) as pool: made = pool.map(person, who, 1)
    while len(made) < 24: made.append(made[len(made) - len(who)])          # fewer than twenty-four: they come again
    Image.fromarray(np.concatenate([a for a, _ in made]), 'RGBA').save(f'{OUT}/crowd.webp', quality=86, alpha_quality=90, method=4, exact=True); Image.fromarray(np.concatenate([b for _, b in made])).save(f'{OUT}/slopes.webp', quality=88, method=4)
