#!/usr/bin/env python3
"""Keel-eating's fairy floss (research/keel-eating/programs/cloud.cap) for the page.   pack_floss.py CLOUD.json LIGHT.json PAGE     floss.bin and floss.webp

floss.bin: both clouds, near and far. floss.webp: what lies on them, all round from the middle of the cloud, which web/shaders.js lays on by direction: how light each thread is, combed the way the
threads run; how far each stands out; and how open each place is to the sky."""
import gzip, json, sys
from pathlib import Path
import numpy as np, trimesh
from PIL import Image
from scipy import ndimage
from trimesh.ray.ray_pyembree import RayMeshIntersector

W, H = 1024, 512
def main(full, light, out):
    clouds = [json.loads(Path(p).read_text()) for p in (full, light)]; mid = np.array(clouds[0]['middle'], float); at, blobs, index = 0, [], dict(middle=[round(v / 1000, 4) for v in mid], sizes=[])
    for c in clouds:
        e = dict(v=len(c['positions']), n=len(c['triangles']) * 3, at=[])
        for a in (np.column_stack([np.array(c['positions']) * 16, np.zeros(e['v'])]).round().astype('<i2'), np.column_stack([np.array(c['normals']) * 127, np.zeros(e['v'])]).round().astype('i1'), np.array(c['triangles']).astype('<u2')): b = a.tobytes(); b += b'\0' * (-len(b) % 4); e['at'].append(at); blobs.append(b); at += len(b)
        index['sizes'].append(e)
    head = json.dumps(index, separators=(',', ':')).encode(); head += b' ' * (-(len(head) + 1) % 4) + b'\n'; (out / 'floss.bin').write_bytes(gzip.compress(head + b''.join(blobs), 9, mtime=0))
    p, n, t, f = (np.array(clouds[0][k]) for k in ('positions', 'normals', 'threads', 'triangles')); mesh = trimesh.Trimesh(p, f, process=False); ray = RayMeshIntersector(mesh); u = (np.arange(W) + .5) / W * 2 * np.pi - np.pi; v = (np.arange(H) + .5) / H * np.pi; A, B = np.meshgrid(u, v); d = np.stack([-np.cos(A) * np.sin(B), np.cos(B), np.sin(A) * np.sin(B)], -1).reshape(-1, 3)
    hit = ray.intersects_first(mid + d * 200, -d); lost = hit < 0; hit = np.where(lost, 0, hit); tri = p[f[hit]]; m = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); far = ((tri[:, 0] - mid) * m).sum(1) / np.where(np.abs((d * m).sum(1)) < 1e-6, 1e-6, (d * m).sum(1)); q = mid + d * far[:, None]; w = trimesh.triangles.points_to_barycentric(tri, q).clip(0, 1); w /= np.maximum(w.sum(1), 1e-9)[:, None]
    side = lambda a: (a[f[hit]] * w[:, :, None]).sum(1); run, way = side(t), side(n); way = np.where(np.linalg.norm(way, axis=1)[:, None] < 1e-3, d, way); way /= np.linalg.norm(way, axis=1)[:, None]; r = np.maximum(np.linalg.norm(q - mid, axis=1), 1.)
    # Which way the threads run on the picture, a point at a time.
    east = np.stack([np.sin(A), 0 * A, np.cos(A)], -1).reshape(-1, 3); south = np.stack([-np.cos(A) * np.cos(B), -np.sin(B), np.sin(A) * np.cos(B)], -1).reshape(-1, 3); du = (run * east).sum(1) / r / np.maximum(np.sin(B).ravel(), .06) * W / (2 * np.pi); dv = (run * south).sum(1) / r * H / np.pi; size = np.maximum(np.hypot(du * np.sin(B).ravel(), dv), 1e-6); du, dv = (du / size).reshape(H, W), (dv / size).reshape(H, W); du = du.clip(-6, 6)
    rng = np.random.default_rng(11); grain = lambda s: (lambda x: (x - x.mean()) / x.std())(ndimage.gaussian_filter(rng.random((H, W)), (s, s), mode=('nearest', 'wrap'))); X, Y = np.meshgrid(np.arange(W, dtype=float), np.arange(H, dtype=float)); wave = ndimage.gaussian_filter(rng.random((H, W)) - .5, 14, mode=('nearest', 'wrap')); wave = wave / wave.std() * .22; du, dv = du * np.cos(wave) - dv * np.sin(wave), du * np.sin(wave) + dv * np.cos(wave)
    def combed(noise, steps):
        total = noise.copy()
        for s in (1, -1):
            x, y = X.copy(), Y.copy(); a, b = du * s, dv * s
            for _ in range(steps):
                x, y = x + a, y + b; look = [y.clip(0, H - 1), x]; g, h = (ndimage.map_coordinates(k, look, order=1, mode='grid-wrap') for k in (du, dv)); turn = np.where(g * a + h * b < 0, -1, 1); a, b = g * turn, h * turn; total += ndimage.map_coordinates(noise, look, order=1, mode='grid-wrap')
        return (total - total.mean()) / total.std()
    fine, lock, high = combed(grain(.6), 26), combed(grain(2.1), 34), combed(grain(1.0), 9); tone = np.clip(.5 + .21 * fine + .14 * lock, 0, 1); stand = np.clip(.36 + .20 * high + .12 * lock, 0, 1)
    k = 48; i = np.arange(k) + .5; up = 1 - i / k; turn = np.pi * (1 + 5 ** .5) * i; flat = np.sqrt(1 - up * up); a = np.cross(way, np.where(np.abs(way[:, 1:2]) < .9, [[0., 1, 0]], [[1., 0, 0]])); a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(way, a); pick = np.arange(0, W * H, 1).reshape(H, W)[::4, ::4].ravel(); free = np.zeros(len(pick))
    for j in range(k): o = way[pick] * up[j] + a[pick] * flat[j] * np.cos(turn[j]) + b[pick] * flat[j] * np.sin(turn[j]); free += up[j] * ~ray.intersects_any(q[pick] + way[pick] * .4, o)
    free = ndimage.zoom((free / up.sum()).reshape(H // 4, W // 4), 4, order=1); free = ndimage.gaussian_filter(free, 3, mode=('nearest', 'wrap')); Image.fromarray((np.stack([tone, stand, free], -1) * 255).round().astype(np.uint8)).save(out / 'floss.webp', quality=86, method=6); print('lost', int(lost.sum()), 'open', free.min().round(2), free.mean().round(2), 'wide', (p.max(0) - p.min(0)).round())
if __name__ == '__main__': main(sys.argv[1], sys.argv[2], Path(sys.argv[3]))
