#!/usr/bin/env python3
"""Real country for a game, from open data: any place, any size.
  land.py scenes LAT LON YEAR/MONTH          the clearest satellite passes, to choose from
  land.py fetch PLACE.json FOLDER            downloads, once, and lays everything on the game's own grid
  land.py cut PLACE.json FOLDER PAGE         writes what the page loads: see README.md here
PLACE: lat, lon (where nought is), ahead (degrees from true north that -x points), level (nought's height over the sea, m), scenes (Sentinel-2
passes, square/year/month/name), and boxes x0 z0 x1 z1 in metres. The game's axes: x behind, y up, z to the left of whoever looks ahead.
Needs: pip install rasterio pyproj pyarrow shapely scipy opencv-python-headless mercantile mgrs. No key and no account."""
import json, pathlib, sys, time, warnings
from concurrent.futures import ThreadPoolExecutor
import numpy as np
warnings.filterwarnings('ignore')
S2 = 'https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/'
DEM = 'https://copernicus-dem-30m.s3.amazonaws.com/'
TALL = 'https://dataforgood-fb-data.s3.amazonaws.com/forests/v1/alsgedi_global_v6_float/chm/%s.tif'
COVER = 'https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_%s_Map.tif'
OVERTURE = 'overturemaps-us-west-2/release/2026-12-16.0/'
WATER = 80


class Place:
    def __init__(self, path):
        from pyproj import Transformer
        self.__dict__.update(json.loads(pathlib.Path(path).read_text()))
        self.crs = (32700 if self.lat < 0 else 32600) + int((self.lon + 180) // 6) + 1
        self.there = Transformer.from_crs(4326, self.crs, always_xy=True)
        self.back = Transformer.from_crs(self.crs, 4326, always_xy=True)
        self.e, self.n = self.there.transform(self.lon, self.lat)
        # the bearing is from true north; the grid's own north is a little off it
        e, n = self.there.transform(self.lon, self.lat + .01); grid = np.arctan2(e - self.e, n - self.n)
        a = np.radians(self.ahead) + grid; self.s, self.c = np.sin(a), np.cos(a)

    def utm(self, x, z): return self.e - x * self.s - z * self.c, self.n - x * self.c + z * self.s
    def game(self, e, n): e, n = np.asarray(e) - self.e, np.asarray(n) - self.n; return -(e * self.s + n * self.c), n * self.s - e * self.c
    def of_earth(self, lon, lat): return self.game(*self.there.transform(lon, lat))

    def grid(self, box, cell):
        """A picture whose columns run along x and whose rows run along z, and where its corner pixels lie on the earth."""
        from rasterio.transform import Affine
        x0, z0, x1, z1 = box; e, n = self.utm(x0, z0)
        return (round((z1 - z0) / cell), round((x1 - x0) / cell)), Affine(-self.s * cell, -self.c * cell, e, -self.c * cell, self.s * cell, n)

    def edge(self, box, margin=.004):
        x0, z0, x1, z1 = box; p = [self.back.transform(*self.utm(x, z)) for x in np.linspace(x0, x1, 5) for z in np.linspace(z0, z1, 5)]
        lon, lat = zip(*p); return min(lon) - margin, min(lat) - margin, max(lon) + margin, max(lat) + margin

    def laid(self, urls, box, cell, kind='u2', how='cubic', nothing=0):
        """Every picture that covers some of the box, laid on the game's grid; earlier ones win."""
        import rasterio
        from rasterio.warp import reproject, Resampling, transform_bounds
        from rasterio.windows import from_bounds, Window
        shape, to = self.grid(box, cell); out = np.full(shape, nothing, kind); edge = self.edge(box)
        def one(u):
            with rasterio.open(u) as d:
                w = from_bounds(*transform_bounds(4326, d.crs, *edge), d.transform).round_offsets().round_lengths()
                try: w = w.intersection(Window(0, 0, d.width, d.height))
                except rasterio.errors.WindowError: return None
                ground = abs(d.transform.a) * (111000 if d.crs.is_geographic else 1); less = max(1, int(cell / ground / 1.5)); size = (max(1, int(w.height // less)), max(1, int(w.width // less)))
                a = d.read(1, window=w, out_shape=size, resampling=Resampling.average if less > 1 else Resampling.nearest)
                t = d.window_transform(w) * rasterio.Affine.scale(w.width / size[1], w.height / size[0]); r = np.full(shape, nothing, kind)
                reproject(a, r, src_transform=t, src_crs=d.crs, dst_transform=to, dst_crs=self.crs, resampling=Resampling[how], src_nodata=nothing, dst_nodata=nothing, num_threads=2); return r
        with ThreadPoolExecutor(4) as pool:
            for r in pool.map(one, urls):
                if r is not None: hole = out == nothing; out[hole] = r[hole]
        return out


def scenes(lat, lon, month):
    import mgrs, urllib.request, re
    q = mgrs.MGRS().toMGRS(lat, lon, MGRSPrecision=0); q = q if len(q) == 5 else '0' + q; year, month = month.split('/'); way = f'{int(q[:2])}/{q[2]}/{q[3:]}/{year}/{int(month)}/'
    get = lambda u: urllib.request.urlopen(u, timeout=60).read().decode()
    names = sorted(set(re.findall(r'(S2[A-Z]_\w+)/</Prefix>', get(S2.split('sentinel-s2')[0] + '?list-type=2&delimiter=/&prefix=sentinel-s2-l2a-cogs/' + way))))
    def one(n): p = json.loads(get(f'{S2}{way}{n}/{n}.json'))['properties']; return p['eo:cloud_cover'], p.get('s2:nodata_pixel_percentage', 0), way + n
    with ThreadPoolExecutor(8) as pool:
        for cloud, gone, n in sorted(pool.map(one, names)): print(f'{cloud:6.2f}% cloud  {gone:6.2f}% missing  {n}')


def fetch(p, out):
    """Everything, on the game's grid, as .npy; what is there already is kept."""
    import mercantile
    def keep(name, make):
        f = out / f'{name}.npy'
        if not f.exists(): t = time.time(); a = make(); np.save(f, a); print(name, a.shape, f'{time.time() - t:.0f} s', flush=True)
    l, b, r, t = p.edge(p.far); squares = [(y, x) for y in range(int(np.floor(b)), int(np.floor(t)) + 1) for x in range(int(np.floor(l)), int(np.floor(r)) + 1)]
    deg = lambda y, x, w: f"{'S' if y < 0 else 'N'}{abs(y):02d}{w}{'W' if x < 0 else 'E'}{abs(x):03d}"
    dem = [DEM + (n := f"Copernicus_DSM_COG_10_{deg(y, x, '_00_')}_00_DEM") + f'/{n}.tif' for y, x in squares]
    cover = sorted({COVER % deg(y // 3 * 3, x // 3 * 3, '') for y, x in squares}); near = near_box(p); tall = [TALL % mercantile.quadkey(q) for q in mercantile.tiles(*p.edge(near), 9)]
    for i, b_ in enumerate(('B04', 'B03', 'B02')):
        keep(f'far_{b_}', lambda: p.laid([f'{S2}{s}/{b_}.tif' for s in p.scenes], p.far, (p.far[2] - p.far[0]) / 4096)); keep(f'wide_{b_}', lambda: p.laid([f'{S2}{s}/{b_}.tif' for s in p.scenes + p.wide_scenes], p.wide, (p.wide[2] - p.wide[0]) / 2048, how='average'))
    keep('far_B08', lambda: p.laid([f'{S2}{s}/B08.tif' for s in p.scenes], p.far, (p.far[2] - p.far[0]) / 4096))
    grown = [p.far[0] - 20, p.far[1] - 20, p.far[2] + 20, p.far[3] + 20]; keep('high', lambda: p.laid(dem, grown, 40, 'f4', 'bilinear', -9999)); keep('cover', lambda: p.laid(cover, p.far, (p.far[2] - p.far[0]) / 4096, 'u1', 'nearest'))
    keep('tall', lambda: p.laid(tall, near, 1, 'u1', 'bilinear', 255))
    import pyarrow.compute as pc, pyarrow.dataset as ds, pyarrow.fs as fs, pyarrow.parquet as pq
    s3 = fs.S3FileSystem(anonymous=True, region='us-west-2'); e = p.edge(p.far)
    def table(theme, kind, cols):
        f = out / f'{kind}.parquet'
        if f.exists(): return
        has = (pc.field('bbox', 'xmin') < e[2]) & (pc.field('bbox', 'xmax') > e[0]) & (pc.field('bbox', 'ymin') < e[3]) & (pc.field('bbox', 'ymax') > e[1])
        a = ds.dataset(f'{OVERTURE}theme={theme}/type={kind}/', filesystem=s3, format='parquet').to_table(columns=['geometry'] + cols, filter=has); pq.write_table(a, f); print(kind, a.num_rows, flush=True)
    table('buildings', 'building', ['height', 'num_floors', 'class']); table('transportation', 'segment', ['subtype', 'class']); table('base', 'infrastructure', ['subtype', 'class']); table('base', 'water', ['subtype', 'class'])


def near_box(p):
    x, z = zip(*p.route); m = p.reach + 600; f = lambda v: int(np.floor(v / 2048) * 2048); return [f(min(x) - m), f(min(z) - m), f(max(x) + m) + 2048, f(max(z) + m) + 2048]


if __name__ == '__main__':
    w = sys.argv[1:]
    if len(w) == 4 and w[0] == 'scenes': scenes(float(w[1]), float(w[2]), w[3])
    elif len(w) == 3 and w[0] == 'fetch': d = pathlib.Path(w[2]); d.mkdir(parents=True, exist_ok=True); fetch(Place(w[1]), d)
    elif len(w) == 4 and w[0] == 'cut':      # apart, so that each gives back its memory when it is done
        import subprocess; jobs = [subprocess.Popen([sys.executable, __file__, 'part', *w[1:], str(k)]) for k in range(4)]; sys.exit(max(j.wait() for j in jobs))
    elif len(w) == 5 and w[0] == 'part': import cut; a = Place(w[1]), pathlib.Path(w[2]), pathlib.Path(w[3]); cut.cut(*a) if w[4] == '3' else cut.ground(*a, int(w[4]), 3)
    else: sys.exit(__doc__)
