"""Holds the places the graphics chip carried her to against Capstan's own, corner by corner.     python3 -I web/check.py FOLDER posed.bin      FOLDER: what programs/bake wrote"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, kept
folder, posed = sys.argv[1:3]; m = kept.moment(folder); order = np.load(os.path.join(folder, 'order.npy')); q = np.fromfile(posed, np.float32).reshape(-1, 4)
def slope(w): v = w.view(np.uint32); x = (v & 65535).astype(np.uint16).view(np.int16) / 32767; y = (v >> 16).astype(np.uint16).view(np.int16) / 32767; z = 1 - abs(x) - abs(y); t = np.maximum(-z, 0); n = np.stack([x - np.sign(x + 1e-9) * t, y - np.sign(y + 1e-9) * t, z], 1); return n / np.linalg.norm(n, axis=1)[:, None]
def told(name, got, n, pos, nor, bad=[]):
    far = np.linalg.norm(got * 1000 - pos / 32, axis=1); nor = nor / np.maximum(np.linalg.norm(nor, axis=1), 1)[:, None]; turn = np.degrees(np.arccos(np.clip((n * nor).sum(1), -1, 1))); print(f'{name:9} {len(pos):7} corners   off by {np.median(far):.3f} mm at the middle, {np.percentile(far, 99):.3f} for 99 of 100, {far.max():.3f} at most; slope {np.median(turn):.2f} and {np.percentile(turn, 99):.1f} degrees'); return far.max()
at = 0; n = slope(q[:, 3].copy())
for i in np.unique(order[:, 0]): k = np.flatnonzero(order[:, 0] == i); told(f'piece {i}', q[k, :3], n[k], m['on'][i][0][order[k, 1]], m['on'][i][1][order[k, 1]])
at = len(order)
for k in ('nets', 'feathers'): p, r = m[k][0], m[k][1]; told(k, q[at:at + len(p), :3], n[at:at + len(p)], p, r); at += len(p)
