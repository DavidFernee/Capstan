#!/usr/bin/env python3
"""Pictures of what things are made of, two for each stuff: its colour, and how it leans (red, green) and how rough it is (blue).
  stuffs.py FOLDER_OF_DOWNLOADS PAGE_FOLDER     writes look.webp and feel.webp, one square under another in the order of LIST
Photographed surfaces are Poly Haven's (polyhaven.com, CC0), fetched here and never kept in the repository. The ballast is made here, stone by stone."""
import io, json, pathlib, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np
from PIL import Image

SIDE = 512
LIST = ['ballast', 'grass_ground', 'withered_grass', 'asphalt_02', 'concrete_wall_008', 'concrete_floor_02', 'concrete_pavement', 'red_brick', 'yellow_brick', 'painted_plaster_wall', 'clay_roof_tiles_02', 'corrugated_iron', 'stone_brick_wall_001', 'gravel_ground_01', 'grey_roof_tiles', 'brick_wall_10']


def fetch(d):
    def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'curl/8'}), timeout=90).read()
    def one(a):
        n, k = a; f = d / f'{n}_{k}.jpg'
        if not f.exists(): f.write_bytes(get(json.loads(get('https://api.polyhaven.com/files/' + n))[k]['1k']['jpg']['url']))
    list(ThreadPoolExecutor(8).map(one, [(n, k) for n in LIST[1:] for k in ('Diffuse', 'nor_gl', 'Rough')]))


def ballast(side=1024, wide=1.4, seed=5):
    """Broken basalt, 35 to 65 mm: each stone is the space under a few planes, and the highest at each dot is what is seen."""
    r = np.random.default_rng(seed); high = np.full((side, side), -1.); hue = np.zeros((side, side, 3)); mm = wide * 1000 / side; at = np.zeros((side, side, 2))
    for k in range(3900):
        size = r.uniform(17, 33); cx, cz = r.random(2) * side; reach = int(size * 1.5 / mm) + 2; g = np.arange(-reach, reach + 1); u, v = np.meshgrid((g + int(cx) - cx) * mm, (g + int(cz) - cz) * mm); n = r.normal(size=(15, 3)); n[:, 2] = abs(n[:, 2]) + .12; n /= np.linalg.norm(n, axis=1)[:, None]; d = size * r.uniform(.72, 1.05, 15)
        h = np.min([(d[i] - n[i, 0] * u - n[i, 1] * v) / n[i, 2] for i in range(15)], axis=0); base = 26 * k / 3900 + r.uniform(-7, 7); ok = h > -size * .3; h = h + base; j, i = np.ix_((g + int(cz)) % side, (g + int(cx)) % side); o = ok & (h > high[j, i])
        c = r.uniform(.62, 1.12) * np.array([1, .985, .95]) * (np.array([1.12, .98, .84]) if r.random() < .30 else 1); tmp = high[j, i]; tmp[o] = h[o]; high[j, i] = tmp; tmp = hue[j, i]; tmp[o] = c; hue[j, i] = tmp
    tile = lambda a, s: cv2.GaussianBlur(np.pad(a, 64, mode='wrap').astype('f4'), (0, 0), s)[64:-64, 64:-64]
    fine = tile(r.normal(size=(side, side)), .8) + 1.5 * tile(r.normal(size=(side, side)), 2.2); high += fine * 1.3
    dx = (np.roll(high, -1, 1) - np.roll(high, 1, 1)) / (2 * mm); dz = (np.roll(high, -1, 0) - np.roll(high, 1, 0)) / (2 * mm); deep = np.clip((tile(high, 14) - high) / 26, 0, 1); deep2 = np.clip((tile(high, 40) - high) / 40, 0, 1)
    look = np.clip(hue * (112 + fine[..., None] * 15) * (1 - .62 * deep[..., None]) * (1 - .4 * deep2[..., None]), 0, 255); n = np.dstack([-dx, dz, np.ones_like(dx)]) * (1, 1, 1.15); n /= np.linalg.norm(n, axis=2)[..., None]
    return look.astype('u1'), np.dstack([(n[..., :2] * .5 + .5) * 255, np.full(high.shape, 225)]).astype('u1')


def main(d, out):
    d, out = pathlib.Path(d), pathlib.Path(out); d.mkdir(parents=True, exist_ok=True); fetch(d); a, b = [], []; small = lambda i: cv2.resize(i, (SIDE, SIDE), interpolation=cv2.INTER_AREA)
    for n in LIST:
        if n == 'ballast': x, y = ballast()
        else:
            x, y, q = (np.array(Image.open(d / f'{n}_{k}.jpg').convert('RGB')) for k in ('Diffuse', 'nor_gl', 'Rough')); y = np.dstack([y[..., :2], q[..., 0]])
        a.append(small(x)); b.append(small(y))
    for n, l, q in (('look', a, 82), ('feel', b, 80)): Image.fromarray(np.concatenate(l)).save(out / f'{n}.webp', quality=q, method=6, use_sharp_yuv=True); print(n, (out / f'{n}.webp').stat().st_size)


if __name__ == '__main__': main(*sys.argv[1:])
