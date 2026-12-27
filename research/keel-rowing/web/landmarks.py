#!/usr/bin/env python3
"""What stands behind the river and was built by other Keel work, made light enough for a page and put in its true place.   landmarks.py MCG.txt HAMER.txt SPIRE_FOLDER OUT.npz
MCG and HAMER: a triangle to a line, material, colour and three corners in mm, from keel-sport's stadium `mcg()` and keel-twin's `hamer_front`; SPIRE_FOLDER holds spire-far.csv and spire-building.csv from keel-twin's theatres.
Places are the middle of each building's outline in Overture's maps, but for the ground, which the maps cut for this page leave out: 144.98343 E 37.81996 S, good to a few metres."""
import sys
import numpy as np
MCG, HAMER, SPIRE, OUT = sys.argv[1:5]; ROOF, PLAIN, METAL_, GLASS = 4, 1000, 12, 3; tri, col, stuff = [], [], []
def put(p, c, k, at, turn, up):                                                            # turn: degrees that the building's own x lies north of east
    s, t = np.sin(np.radians(turn)), np.cos(np.radians(turn)); q = np.stack([at[0] + p[..., 0] * t + p[..., 2] * s, p[..., 1] + up, at[1] - p[..., 0] * s + p[..., 2] * t], -1)
    tri.append(q); col.append(np.column_stack([(c >> 16) & 255, (c >> 8) & 255, c & 255])); stuff.append(np.broadcast_to(k, len(q)))
def load(path, skip): t = np.loadtxt(path, skiprows=skip); return t[:, 2:].reshape(-1, 3, 3) / 1000, t[:, 1].astype(int), t[:, 0].astype(int)
size = lambda p: np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1) / 2
# The cricket ground, a kilometre off: its outer shell, its roofs and its light towers. The seats, and whatever is smaller than a man, can't be seen.
p, c, k = load(MCG, 1); m = p.mean(1); r = np.hypot(m[:, 0], m[:, 2]); a = ((np.degrees(np.arctan2(m[:, 2], m[:, 0])) + 360) / 4).astype(int) % 90; low = (m[:, 1] > 8) & (m[:, 1] < 40); far = np.array([np.percentile(r[low & (a == i)], 99) for i in range(90)]); long_ = np.linalg.norm(p - np.roll(p, 1, 1), axis=2).max(1)
keep = ((r > far[a] - 3) & (size(p) > 2.5) | (m[:, 1] > 41) & (size(p) > 5) | (m[:, 1] > 52) & (long_ > 5) & (size(p) > .25)) & (m[:, 1] > 1); q = p[keep] * [-1, 1, -1]; put(q, c[keep], 10, (961., 29.), 0, 2.5); print('ground', keep.sum())
# Hamer Hall: her drum and foyers; bulbs and railings left out.
p, c, k = load(HAMER, 0); m = p.mean(1); keep = (size(p) > .25) & (np.hypot(m[:, 0], m[:, 2]) < 42); put(p[keep], c[keep], np.where(k[keep] == np.bincount(k[(m[:, 1] > .6) & (m[:, 1] < 3.8) & (np.hypot(m[:, 0], m[:, 2]) > 37)]).argmax(), GLASS, 10), (-397.6, 48.), 80, 2.2); print('hall', keep.sum())
# The spire: steel tubes and a gold net, each a stick of three sides, and the building it stands on.
s = np.loadtxt(SPIRE + '/spire-far.csv', delimiter=','); s = s[s[:, 0] < 2]; A, B, ra, rb = s[:, 1:4] / 1000, s[:, 4:7] / 1000, s[:, 7] / 1000, s[:, 8] / 1000; d = B - A; d /= np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]; e = np.cross(d, np.where(np.abs(d[:, 1:2]) > .9, [[1., 0, 0]], [[0, 1., 0]])); e /= np.linalg.norm(e, axis=1)[:, None]; f = np.cross(d, e); T = []
for i in range(3):
    u, v = [np.cos(w) * e + np.sin(w) * f for w in (i * 2.0944, (i + 1) * 2.0944)]; a0, a1, b0, b1 = A + u * ra[:, None], A + v * ra[:, None], B + u * rb[:, None], B + v * rb[:, None]; T += [np.stack([a0, a1, b1], 1), np.stack([a0, b1, b0], 1)]
put(np.concatenate(T), np.tile(np.where(s[:, 0] == 1, 0xA67C3C, 0xEEF0F0), 6), METAL_, (-358.7, 199.4), 80, 2.5)
b = np.loadtxt(SPIRE + '/spire-building.csv', delimiter=','); p = b[:, 3:].reshape(-1, 3, 3) / 1000; keep = size(p) > .8; put(p[keep], (b[keep, 0] * 65536 + b[keep, 1] * 256 + b[keep, 2]).astype(int), 10, (-358.7, 199.4), 80, 2.5); print('spire', len(s) * 6, keep.sum())
np.savez_compressed(OUT, p=np.concatenate(tri).astype('f4'), c=np.concatenate(col).astype('u1'), k=np.concatenate(stuff).astype('i4')); print(sum(map(len, tri)), 'triangles')
