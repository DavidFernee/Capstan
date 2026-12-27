#!/usr/bin/env python3
"""The mountain, from open data, as one file that lib/relief.cap reads.
  cut.py fetch FOLDER          downloads once what is needed; no key and no account
  cut.py cut FOLDER OUT        makes OUT: heights and colours from half a metre near the bends to the peaks 32 km off, the road, and every tree
x runs east, y up, z south, metres here and millimetres in OUT, from 268000 E 4996000 N of UTM 32N and 1600 m over the sea.
Needs: pip install numpy scipy opencv-python-headless pillow pyproj pyarrow shapely rasterio. Credits: SOURCES.md."""
import heapq, json, pathlib, struct, sys, time
from concurrent.futures import ThreadPoolExecutor
import cv2
import numpy as np
from PIL import Image
from ign import colours, heights

OX, OY, LEVEL = 268000, 4996000, 1600
MNT = 'IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93'; MNH = MNT.replace('MNT', 'MNH'); PLAIN = 'ELEVATION.ELEVATIONGRIDCOVERAGE.HIGHRES'; PHOTO = 'HR.ORTHOIMAGERY.ORTHOPHOTOS'
NEAR, CLIMB, ROUND, WIDE = (100, -1500, 900, -700), (-1800, -2300, 2200, 2700), (-6144, -6144, 6144, 6144), (-32768, -32768, 32768, 32768)
S2 = 'https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/'          # 24 July 2026: no cloud, and the day the race was here
SCENES = ['31/T/GL/2026/7/S2A_31TGL_20260724_0_L2A', '31/T/GK/2026/7/S2A_31TGK_20260724_0_L2A', '32/T/LR/2026/7/S2A_32TLR_20260724_1_L2A', '32/T/LQ/2026/7/S2A_32TLQ_20260724_1_L2A']
DEM = 'https://copernicus-dem-30m.s3.amazonaws.com/'
OVERTURE = 'overturemaps-us-west-2/release/2026-12-16.0/'
START, BEND_1, FINISH = (45.0607, 6.0370), (45.0916, 6.0556), (45.0952, 6.0708)       # by the last of the 21 bends, not by the newer road round the resort
WIDTH = 7.4                                  # of the tarmac, measured on the photograph


def grid(ask, layer, box, cell, size):
    x0, z0, x1, z1 = box; jobs = [(x, z) for z in range(z0, z1, size) for x in range(x0, x1, size)]; w = round(size / cell)
    with ThreadPoolExecutor(6) as pool: r = list(pool.map(lambda q: ask(layer, (OX + q[0], OY - q[1] - size, OX + q[0] + size, OY - q[1]), w, w), jobs))
    n = (x1 - x0) // size; return np.concatenate([np.concatenate(r[i:i + n], 1) for i in range(0, len(r), n)], 0)


def laid(urls, box, cell, how, kind='f4'):
    """Pictures from the open archives, laid on this ground's own grid."""
    import rasterio
    from rasterio.warp import Resampling, reproject
    from rasterio.vrt import WarpedVRT
    x0, z0, x1, z1 = box; w, h = round((x1 - x0) / cell), round((z1 - z0) / cell); to = rasterio.transform.from_origin(OX + x0, OY - z0, cell, cell); out = np.zeros((h, w), kind)
    def one(u):
        with rasterio.open(u) as d, WarpedVRT(d, crs='EPSG:32632', transform=to, width=w, height=h, resampling=Resampling[how], nodata=0) as v: return v.read(1).astype(kind)
    with ThreadPoolExecutor(4) as pool:
        for a in pool.map(one, urls): hole = out == 0; out[hole] = a[hole]
    return out


def fetch(d):
    d.mkdir(parents=True, exist_ok=True)
    def keep(name, make):
        if not (d / f'{name}.npy').exists(): t = time.time(); a = make(); np.save(d / f'{name}.npy', a); print(name, a.shape, f'{time.time() - t:.0f} s', flush=True)
    keep('near_h', lambda: grid(heights, MNT, NEAR, .5, 400)); keep('near_t', lambda: grid(heights, MNH, NEAR, .5, 400)); keep('near_c', lambda: grid(colours, PHOTO, NEAR, .2, 400))
    keep('climb_h', lambda: grid(heights, MNT, CLIMB, 2, 1000)); keep('climb_t', lambda: grid(heights, MNH, CLIMB, 1, 1000)); keep('climb_c', lambda: grid(colours, PHOTO, CLIMB, 1, 1000))
    keep('round_h', lambda: grid(heights, PLAIN, ROUND, 12, 3072)); keep('round_c', lambda: grid(colours, PHOTO, ROUND, 4, 3072))
    keep('wide_h', lambda: laid([DEM + (n := f'Copernicus_DSM_COG_10_N{y}_00_E{x:03d}_00_DEM') + f'/{n}.tif' for y in (44, 45) for x in (5, 6)], WIDE, 64, 'average'))
    for b in ('B04', 'B03', 'B02'): keep(f'wide_{b}', lambda: laid([f'{S2}{s}/{b}.tif' for s in SCENES], WIDE, 32, 'average')); keep(f'climb_{b}', lambda: laid([f'{S2}{s}/{b}.tif' for s in SCENES], CLIMB, 10, 'average'))
    import pyarrow.compute as pc, pyarrow.dataset as ds, pyarrow.fs as fs, pyarrow.parquet as pq
    from pyproj import Transformer
    back = Transformer.from_crs(32632, 4326, always_xy=True); (l, b), (r, t) = back.transform(OX + CLIMB[0], OY - CLIMB[3]), back.transform(OX + CLIMB[2], OY - CLIMB[1])
    for theme, kind, cols in (('transportation', 'segment', ['class', 'names']), ('buildings', 'building', ['height', 'num_floors', 'class'])):
        if (d / f'{kind}.parquet').exists(): continue
        has = (pc.field('bbox', 'xmin') < r) & (pc.field('bbox', 'xmax') > l) & (pc.field('bbox', 'ymin') < t) & (pc.field('bbox', 'ymax') > b)
        pq.write_table(ds.dataset(f'{OVERTURE}theme={theme}/type={kind}/', filesystem=fs.S3FileSystem(anonymous=True, region='us-west-2'), format='parquet').to_table(columns=['geometry'] + cols, filter=has), d / f'{kind}.parquet'); print(kind, flush=True)


def blur(a, metres, cell): return cv2.GaussianBlur(a.astype('f4'), (0, 0), max(metres / cell, .3), borderType=cv2.BORDER_REFLECT)
def linear(a): a = a.astype('f4') / 255; return np.where(a < .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
def at(a, box, cell, x, z): return cv2.remap(a.astype('f4'), ((np.asarray(x) - box[0]) / cell - .5).astype('f4'), ((np.asarray(z) - box[1]) / cell - .5).astype('f4'), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def map_road(d):
    """The way up, by the shortest road that the map calls the main one."""
    import pyarrow.parquet as pq, shapely
    from pyproj import Transformer
    to = Transformer.from_crs(4326, 32632, always_xy=True); links = {}
    for r in pq.read_table(d / 'segment.parquet').to_pylist():
        if r['class'] not in ('secondary', 'tertiary', 'primary', 'residential', 'unclassified'): continue
        q = np.array(shapely.from_wkb(r['geometry']).coords); e, n = to.transform(q[:, 0], q[:, 1]); k = [tuple(a) for a in np.round(np.column_stack([e - OX, OY - n]), 1)]
        for a, b in zip(k[:-1], k[1:]): w = np.hypot(a[0] - b[0], a[1] - b[1]) * (.4 if r['class'] == 'secondary' else 1); links.setdefault(a, []).append((b, w)); links.setdefault(b, []).append((a, w))
    all_ = np.array(list(links))
    def near(lat, lon): e, n = to.transform(lon, lat); return tuple(all_[np.argmin(np.hypot(all_[:, 0] - (e - OX), all_[:, 1] - (OY - n)))])
    def between(a, b):
        far, came, todo = {a: 0}, {}, [(0, a)]
        while todo:
            w, u = heapq.heappop(todo)
            if u == b: break
            if w > far[u]: continue
            for v, more in links[u]:
                if w + more < far.get(v, 1e18): far[v] = w + more; came[v] = u; heapq.heappush(todo, (w + more, v))
        way = [b]
        while way[-1] != a: way.append(came[way[-1]])
        return way[::-1]
    a, b, c = near(*START), near(*BEND_1), near(*FINISH); return np.array(between(a, b) + between(b, c)[1:])


def even(p, step):
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; keep = np.r_[True, np.diff(s) > 1e-6]; t = np.arange(0, s[-1], step); return np.column_stack([np.interp(t, s[keep], p[keep, 0]), np.interp(t, s[keep], p[keep, 1])])


def sides(p):
    t = np.gradient(p, axis=0); t /= np.hypot(*t.T)[:, None]; return np.column_stack([-t[:, 1], t[:, 0]])           # to the right hand of whoever rides up


def smoothest(worth, stiff):
    """The best way through a table, one step sideways at a time and each step paid for."""
    best = worth[0].copy(); back = []
    for i in range(1, len(worth)): c = np.stack([np.r_[-1e9, best[:-1]] - stiff, best, np.r_[best[1:], -1e9] - stiff]); k = c.argmax(0); back.append(k - 1); best = c.max(0) + worth[i]
    k = int(best.argmax()); o = [k]
    for f in back[::-1]: k = k + f[k]; o.append(k)
    return np.array(o[::-1])


def centred(p, photo, box, cell, half):
    """The map's line is a metre or two off, and says nothing of width. Find both edges of the grey and go up the middle."""
    from scipy.ndimage import gaussian_filter1d
    a = photo.astype('f4'); grey = np.clip(1 - (a.max(2) - a.min(2) - 8) / 26, 0, 1) * np.clip((a.mean(2) - 70) / 40, 0, 1); n = sides(p); inside = np.clip(np.minimum.reduce([p[:, 0] - box[0], box[2] - p[:, 0], p[:, 1] - box[1], box[3] - p[:, 1]]) / 10 - 1, 0, 1); o = np.arange(0, 9.01, .1); edge = []
    for side in (-1, 1):
        g = at(grey, box, cell, p[:, :1] + n[:, :1] * o * side, p[:, 1:] + n[:, 1:] * o * side); worth = np.cumsum(g - .62, 1) * .1 - .12 * np.maximum(np.abs(o - WIDTH / 2) - .4, 0) ** 1.5; worth[:, o < .8] = -9; e = gaussian_filter1d(o[smoothest(worth, .25)], 3); edge.append(half * (1 - inside) + e * inside)
    mid = (edge[1] - edge[0]) / 2; half = np.clip((edge[0] + edge[1]) / 2, 2.7, 5.2); q = p + n * mid[:, None]
    for c in (0, 1): q[:, c] = gaussian_filter1d(q[:, c], 2.5)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; t = np.arange(0, s[-1], 1.); return np.column_stack([np.interp(t, s, q[:, 0]), np.interp(t, s, q[:, 1])]), gaussian_filter1d(np.interp(t, s, half), 3)


def put_down(p, high, box, cell, reach=11.):
    """How far each spot is across the road and along it; and the ground, with the road's own surface laid smooth as a paver leaves it."""
    h, w = high.shape; along = np.full((h, w), -1., 'f4'); across = np.full((h, w), 99., 'f4'); n = sides(p); fine = np.arange(-reach, reach + .01, cell * .45); s = np.arange(0, len(p) - 1, cell * .45); i = s.astype(int); f = s - i
    q = p[i] * (1 - f)[:, None] + p[i + 1] * f[:, None]; m = n[i] * (1 - f)[:, None] + n[i + 1] * f[:, None]; m /= np.hypot(*m.T)[:, None]
    for o in fine[np.argsort(-np.abs(fine))]:
        a = np.floor((q[:, 0] + m[:, 0] * o - box[0]) / cell).astype(int); b = np.floor((q[:, 1] + m[:, 1] * o - box[1]) / cell).astype(int); ok = (a >= 0) & (a < w) & (b >= 0) & (b < h); a, b, t = a[ok], b[ok], s[ok]; nearer = np.abs(across[b, a]) >= abs(o); across[b[nearer], a[nearer]] = o; along[b[nearer], a[nearer]] = t[nearer]
    return across, along


def surface(p, high, box, cell):
    """Level across at each metre of the way: a middle height and a slope to the side, both eased along it."""
    from scipy.ndimage import gaussian_filter1d
    n = sides(p); o = np.arange(-WIDTH / 2 + .3, WIDTH / 2 - .29, .25); y = at(high, box, cell, p[:, :1] + n[:, :1] * o, p[:, 1:] + n[:, 1:] * o); mid = np.median(y, 1); tilt = ((y - y.mean(1)[:, None]) * o).sum(1) / (o ** 2).sum()
    return gaussian_filter1d(mid, 4), np.clip(gaussian_filter1d(tilt, 4), -.12, .12)


def pave(high, across, along, mid, tilt, half, soft=.9):
    on = along >= 0; i = np.clip(along, 0, len(mid) - 1.001); k = i.astype(int); f = i - k; y = mid[k] * (1 - f) + mid[k + 1] * f + (tilt[k] * (1 - f) + tilt[k + 1] * f) * across; w = np.where(on, np.clip((half[k] + .3 + soft - np.abs(across)) / soft, 0, 1), 0); w = w * w * (3 - 2 * w); return high * (1 - w) + np.where(on, y, 0) * w


def bare(a, tall, hard, cell):
    """The ground as it is under and between the trees: what they cover, and their shadows, filled from round about, but never from roads and roofs (hard)."""
    lum = a.mean(2); ring = lambda m, metres: cv2.dilate(m.astype('u1'), np.ones((3, 3), 'u1'), iterations=max(1, round(metres / cell))) > 0; size = (lum.shape[1], lum.shape[0])
    def wide(v, metres): small = max(1, round(metres / cell / 4)); q = cv2.resize(v.astype('f4'), None, fx=1 / small, fy=1 / small, interpolation=cv2.INTER_AREA); return cv2.resize(blur(q, metres, cell * small), size, interpolation=cv2.INTER_LINEAR)
    grass = ~hard & (lum > .02) & (lum < .13); mid = wide(lum * grass, 30) / np.maximum(wide(grass, 30), .02); hide = ring((tall > .8) & ~hard, 1.2) | ((lum < .55 * mid) & ~hard); hide = ring(hide, .5) & ~hard
    keep = (~hide & ~ring(hard, 1.5) & (lum < 2.2 * np.maximum(mid, .03))).astype('f4'); out = np.zeros_like(a); had = np.zeros(lum.shape, 'f4')
    for metres in (3, 9, 30, 120, 500): w = wide(keep, metres); v = np.stack([wide(a[..., c] * keep, metres) for c in range(3)], 2); ok = np.clip(w * 5, 0, 1) * (1 - had); out += v / np.maximum(w, 1e-4)[..., None] * ok[..., None]; had += ok
    out /= np.maximum(had, 1e-3)[..., None]; whole = cv2.erode(keep, np.ones((3, 3), 'u1'), iterations=max(1, round(1 / cell))) > 0; detail = np.clip(lum / np.maximum(wide(lum, 2.5), 1e-3), .65, 1.4); grain = np.ones_like(lum); need = hide.copy()
    for dx, dz in ((37, -23), (-51, 40), (80, 66), (-90, -31), (15, 120), (140, 9)): j = (round(dz / cell), round(dx / cell)); take = need & np.roll(whole, j, (0, 1)); grain[take] = np.roll(detail, j, (0, 1))[take]; need &= ~take
    edge = blur(hide.astype('f4'), .5, cell)[..., None]; return a * (1 - edge) + out * blur(grain, .15, cell)[..., None] * edge


def trees(tall, box, cell, houses, across, least=2.2):
    """Every top, how high and how wide, and whether it stands in a plantation of spruce or by itself."""
    a = np.where((tall > 45) | (tall < 0), 0, tall); a = np.where(houses, 0, a); s = blur(a, .8, cell); r = max(1, round(1.4 / cell)); top = (s >= cv2.dilate(s, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2))) & (s > least)
    if across is not None: top &= np.abs(across) > WIDTH / 2 + .6
    j, i = np.nonzero(top); high = a[np.clip(j, 0, a.shape[0] - 1), np.clip(i, 0, a.shape[1] - 1)]; high = np.maximum(high, s[j, i]); order = np.argsort(-high); done = np.zeros(a.shape, bool); rows = []; dense = blur((a > 2.5).astype('f4'), 16, cell)
    for k in order:
        y, x, h = j[k], i[k], high[k]
        if done[y, x]: continue
        # As wide as the canopy holds up on eight sides
        w = []
        for g in range(8):
            c, t = np.cos(g * np.pi / 4), np.sin(g * np.pi / 4); n = 0
            while n < 7 / cell:
                n += 1; v, u = int(y + t * n), int(x + c * n)
                if not (0 <= v < a.shape[0] and 0 <= u < a.shape[1]) or a[v, u] < h * .38: break
            w.append(n * cell)
        wide = float(np.clip(np.median(w), .7, 6.5)); wood = dense[y, x] > .5; wide = min(wide, h * (.24 if wood else .55)); n = int(wide * .75 / cell)
        done[max(y - n, 0):y + n + 1, max(x - n, 0):x + n + 1] = True; rows.append((box[0] + (x + .5) * cell, box[1] + (y + .5) * cell, h, wide, 0 if wood or h > wide * 3.4 else 1))
    return np.array(rows, 'f4').reshape(-1, 5)


def houses(d, high):
    """Each building as an oblong of the same ground and way round, how high it is to the eaves, and what sort: 0 a chalet, 1 a block with a flat roof."""
    import pyarrow.parquet as pq, shapely
    from pyproj import Transformer
    to = Transformer.from_crs(4326, 32632, always_xy=True); rows = []
    for r in pq.read_table(d / 'building.parquet').to_pylist():
        g = shapely.from_wkb(r['geometry'])
        for q in (g.geoms if g.geom_type == 'MultiPolygon' else [g]):
            a = np.array(q.exterior.coords); e, n = to.transform(a[:, 0], a[:, 1]); p = np.column_stack([e - OX, OY - n]); area = shapely.Polygon(p).area
            if area < 12 or not (CLIMB[0] + 5 < p[:, 0].min() and p[:, 0].max() < CLIMB[2] - 5 and CLIMB[1] + 5 < p[:, 1].min() and p[:, 1].max() < CLIMB[3] - 5): continue
            (x, z), (w, l), turn = cv2.minAreaRect((p - p.mean(0)).astype('f4')); x += p[:, 0].mean(); z += p[:, 1].mean()
            if w > l: w, l, turn = l, w, turn - 90
            k = np.sqrt(np.clip(area / max(w * l, 1), .3, 1)); y = at(high, CLIMB, 2, p[:, :1], p[:, 1:]).ravel(); tall = r['height'] or (r['num_floors'] or 0) * 2.9 or (3. if area < 60 else 6. if area < 250 else 11.)
            rows.append((x, y.min() - LEVEL, z, l * k, w * k, np.radians(turn + 90), tall + y.max() - y.min(), 1 if area > 500 else 0))
    return np.array(rows, 'f4').reshape(-1, 8)


def cut(d, out):
    load = lambda n: np.load(d / f'{n}.npy'); near_h, climb_h, round_h, wide_h = load('near_h'), load('climb_h'), load('round_h'), load('wide_h'); cv2.setNumThreads(4)
    # The finer never disagrees with the coarser at its edge.
    def join(fine, box, cell, coarse, cbox, ccell, ease):
        h, w = fine.shape; x, z = np.meshgrid(box[0] + (np.arange(w) + .5) * cell, box[1] + (np.arange(h) + .5) * cell); e = np.minimum.reduce([x - box[0], box[2] - x, z - box[1], box[3] - z]); k = np.clip(e / ease, 0, 1)
        low = cv2.remap(coarse.astype('f4'), ((x - cbox[0]) / ccell - .5).astype('f4'), ((z - cbox[1]) / ccell - .5).astype('f4'), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); return np.where(np.isfinite(fine) & (fine > 200), fine, low) * k + low * (1 - k)
    wide_h = cv2.GaussianBlur(wide_h, (0, 0), .6); round_h = join(round_h, ROUND, 12, wide_h, WIDE, 64, 400); climb_h = join(climb_h, CLIMB, 2, round_h, ROUND, 12, 60); near_h = join(near_h, NEAR, .5, climb_h, CLIMB, 2, 10)
    way = even(map_road(d), 1.); half = np.full(len(way), WIDTH / 2)
    for _ in range(2): way, half = centred(way, load('climb_c'), CLIMB, 1, half); way, half = centred(way, load('near_c'), NEAR, .2, half)
    mid, tilt = surface(way, climb_h, CLIMB, 2); m2, t2 = surface(way, near_h, NEAR, .5); i = np.minimum.reduce([way[:, 0] - NEAR[0], NEAR[2] - way[:, 0], way[:, 1] - NEAR[1], NEAR[3] - way[:, 1]]); k = np.clip((i - 5) / 20, 0, 1); mid = mid * (1 - k) + m2 * k; tilt = tilt * (1 - k) + t2 * k
    print('road', len(way), 'm, from', mid[0].round(), 'to', mid[-1].round(), 'steepest over 100 m', ((mid[100:] - mid[:-100]) / 100).max().round(3))
    ac, al = put_down(way, near_h, NEAR, .5); near_h = pave(near_h, ac, al, mid, tilt, half); cc, cl = put_down(way, climb_h, CLIMB, 2); climb_h = pave(climb_h, cc, cl, mid, tilt, half, soft=2.)
    # Colour: the satellite measures how much light the ground sends back; the photographs are brought to that.
    seen = np.stack([np.load(d / f'climb_{b}.npy') for b in ('B04', 'B03', 'B02')], 2) / 10000; photo = linear(load('climb_c')); small = cv2.resize(photo, (seen.shape[1], seen.shape[0]), interpolation=cv2.INTER_AREA); ok = (seen.min(2) > .005) & (seen.max(2) < .4) & (small.max(2) < .7); soft = lambda v: cv2.GaussianBlur(v.astype('f4'), (0, 0), 2); near_, far_ = soft(small)[ok], soft(seen)[ok]; gain = far_.std(0) / near_.std(0); lift = far_.mean(0) - gain * near_.mean(0); print('light', gain.round(3), lift.round(4)); lit = lambda a: np.clip(linear(a) * gain + lift, .004, 1)
    near_c = lit(load('near_c')); climb_c = lit(load('climb_c')); round_c = lit(load('round_c')); wide_c = np.stack([np.load(d / f'wide_{b}.npy') for b in ('B04', 'B03', 'B02')], 2) / 10000
    import pyarrow.parquet as pq, shapely
    from pyproj import Transformer
    to = Transformer.from_crs(4326, 32632, always_xy=True); homes = []
    for r in pq.read_table(d / 'building.parquet').to_pylist():
        g = shapely.from_wkb(r['geometry'])
        for q in (g.geoms if g.geom_type == 'MultiPolygon' else [g]): a = np.array(q.exterior.coords); e, n = to.transform(a[:, 0], a[:, 1]); homes.append(np.column_stack([e - OX, OY - n]))
    def built(box, cell, shape):
        m = np.zeros(shape, 'u1')
        for q in homes: cv2.fillPoly(m, [np.round((q - box[:2]) / cell).astype('i4')], 1)
        return cv2.dilate(m, np.ones((3, 3), 'u1'), iterations=max(1, round(1. / cell))) > 0
    tn, tc = np.nan_to_num(load('near_t')), np.nan_to_num(load('climb_t')); hn, hc = built(NEAR, .5, tn.shape), built(CLIMB, 1, tc.shape); T = trees(tn, NEAR, .5, hn, ac); far = trees(tc, CLIMB, 1, hc, cv2.resize(cc, (tc.shape[1], tc.shape[0]), interpolation=cv2.INTER_NEAREST), 3.); far = far[~((far[:, 0] > NEAR[0]) & (far[:, 0] < NEAR[2]) & (far[:, 1] > NEAR[1]) & (far[:, 1] < NEAR[3]))]; print(len(T), 'trees near,', len(far), 'along the climb')
    big = lambda m, like, how=cv2.INTER_NEAREST: cv2.resize(m.astype('f4'), (like.shape[1], like.shape[0]), interpolation=how)
    def paved(a, houses, cross): lum = a.mean(2); return houses | (((a.max(2) - a.min(2)) < .16 * a.max(2)) & (lum > .085)) | (np.abs(cross) < WIDTH / 2 + .4)
    firm = lambda m, cell: cv2.morphologyEx(m.astype('u1'), cv2.MORPH_OPEN, np.ones((3, 3), 'u1'), iterations=max(1, round(.8 / cell))) > 0
    near_c = bare(near_c, big(np.where(hn, 0, tn), near_c, cv2.INTER_LINEAR), firm(paved(near_c, big(hn, near_c) > 0, big(ac, near_c)), .2), .2); climb_b = bare(climb_c, np.where(hc, 0, tc), firm(paved(climb_c, hc, big(cc, climb_c)), 1.), 1.)
    T = np.concatenate([T, far]); spots = lambda a, box, cell: np.concatenate([at(a, box, cell, *q.T[:, None])[0] for q in np.array_split(T[:, :2], len(T) // 20000 + 1)]); inside = (T[:, 0] > NEAR[0]) & (T[:, 0] < NEAR[2]) & (T[:, 1] > NEAR[1]) & (T[:, 1] < NEAR[3]); ty = np.where(inside, spots(near_h, NEAR, .5), spots(climb_h, CLIMB, 2))
    with open(out, 'wb') as f:
        f.write(b'KLT1')
        def level(a, box, cell): f.write(struct.pack('<5i', box[0] * 1000, box[1] * 1000, round(cell * 1000), a.shape[1], a.shape[0])); f.write(np.round((a - LEVEL) * 1000).astype('<i4').tobytes())
        f.write(struct.pack('<i', 4)); level(near_h, NEAR, .5); level(climb_h[::2, ::2] * .25 + climb_h[1::2, ::2] * .25 + climb_h[::2, 1::2] * .25 + climb_h[1::2, 1::2] * .25, CLIMB, 4); level(round_h, ROUND, 12); level(wide_h, WIDE, 64)
        def paint(a, box, cell): v = np.round(np.sqrt(np.clip(a, 0, 1)) * 255).astype('<u4'); f.write(struct.pack('<5i', box[0] * 1000, box[1] * 1000, round(cell * 1000), a.shape[1], a.shape[0])); f.write((v[..., 0] | v[..., 1] << 8 | v[..., 2] << 16).tobytes())
        f.write(struct.pack('<i', 4)); paint(near_c, NEAR, .2); paint(climb_b, CLIMB, 1); paint(round_c, ROUND, 4); paint(wide_c, WIDE, 32)
        # Across the road in millimetres and along it in centimetres, half a metre to a square; and the way itself, metre by metre
        f.write(struct.pack('<5i', NEAR[0] * 1000, NEAR[1] * 1000, 500, ac.shape[1], ac.shape[0])); f.write((np.clip(np.round(ac * 1000), -32000, 32000).astype('i8') + 32768 | np.maximum(np.round(al * 100), 0).astype('i8') << 16).astype('<i8').tobytes())
        f.write(struct.pack('<i', len(way))); f.write(np.round(np.column_stack([way[:, 0], mid - LEVEL, way[:, 1], tilt, half]) * 1000).astype('<i4').tobytes())
        f.write(struct.pack('<i', len(T))); f.write(np.round(np.column_stack([T[:, 0], ty - LEVEL, T[:, 1], T[:, 2], T[:, 3], T[:, 4] / 1000]) * 1000).astype('<i4').tobytes())
        f.write(struct.pack('<i', len(H := houses(d, climb_h)))); f.write(np.round(H * np.array([1000, 1000, 1000, 1000, 1000, 4096 / (2 * np.pi), 1000, 1])).astype('<i4').tobytes()); print(len(H), 'buildings')
    np.savez(d / 'made.npz', way=way, mid=mid, tilt=tilt, half=half, trees=T); s = pathlib.Path(out).stat().st_size; print(out, s // 1048576, 'MB')
    Image.fromarray((np.sqrt(np.clip(near_c / .35, 0, 1)) * 255).astype('u1')).save(d / 'near.jpg', quality=88)


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) == 2 and a[0] == 'fetch': fetch(pathlib.Path(a[1]))
    elif len(a) == 3 and a[0] == 'cut': cut(pathlib.Path(a[1]), a[2])
    else: sys.exit(__doc__)
