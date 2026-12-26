"""Where things are: open maps of Melbourne laid in the game's metres. x east, z south, y up from the sea; nought is by the Tennis Centre.
fetch(folder) downloads once. No key and no account."""
import pathlib, numpy as np, shapely
from pyproj import Transformer

LAT, LON = -37.8205, 144.985
RELEASE = 'overturemaps-us-west-2/release/2026-12-16.0/'
EDGE = (144.940, -37.850, 145.045, -37.795)
DEM = 'https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_S38_00_E%s_00_DEM/Copernicus_DSM_COG_10_S38_00_E%s_00_DEM.tif'
TALL = 'https://dataforgood-fb-data.s3.amazonaws.com/forests/v1/alsgedi_global_v6_float/chm/%s.tif'
X0, Z0, X1, Z1 = -2300, -1300, 4300, 1900            # the country that is cut

_t = Transformer.from_crs(4326, 32755, always_xy=True)
E0, N0 = _t.transform(LON, LAT)
_e, _n = _t.transform(LON, LAT + .01)
_a = np.arctan2(_e - E0, _n - N0); S, C = np.sin(_a), np.cos(_a)


def to(a):
    e, n = _t.transform(a[:, 0], a[:, 1]); e, n = np.asarray(e) - E0, np.asarray(n) - N0
    return np.column_stack([e * C - n * S, -(e * S + n * C)])


def back(x, z):
    x, z = np.asarray(x, float), np.asarray(z, float); return _t.transform(x * C - z * S + E0, -x * S - z * C + N0, direction='INVERSE')


def fetch(d):
    import pyarrow.compute as pc, pyarrow.dataset as ds, pyarrow.fs as fs, pyarrow.parquet as pq
    d = pathlib.Path(d); d.mkdir(parents=True, exist_ok=True); s3 = fs.S3FileSystem(anonymous=True, region='us-west-2'); f = lambda *k: pc.field('bbox', *k); e = EDGE
    has = (f('xmin') < e[2]) & (f('xmax') > e[0]) & (f('ymin') < e[3]) & (f('ymax') > e[1])
    for theme, kind in (('transportation', 'segment'), ('buildings', 'building'), ('buildings', 'building_part'), ('base', 'infrastructure'), ('base', 'water'), ('base', 'land_use'), ('base', 'land')):
        if not (d / f'{kind}.parquet').exists(): pq.write_table(ds.dataset(f'{RELEASE}theme={theme}/type={kind}/', filesystem=s3, format='parquet').to_table(filter=has), d / f'{kind}.parquet'); print(kind, flush=True)
    if not (d / 'high.npy').exists(): np.save(d / 'high.npy', heights())
    if not (d / 'tall.npy').exists(): np.save(d / 'tall.npy', crowns())


def heights(cell=10):
    """The satellite's heights, tops of houses and trees included, every ten metres."""
    import rasterio; from scipy import ndimage as nd
    gx, gz = np.meshgrid(np.arange(X0, X1 + 1, cell), np.arange(Z0, Z1 + 1, cell)); lon, lat = back(gx.ravel(), gz.ravel()); out = np.full(gx.shape, np.nan)
    for q in ('144', '145'):
        with rasterio.open(DEM % (q, q)) as r:
            c, w = (lon - r.transform.c) / r.transform.a - .5, (lat - r.transform.f) / r.transform.e - .5; lo, hi, a, b = max(0, int(c.min()) - 2), min(r.width, int(c.max()) + 3), int(w.min()) - 2, int(w.max()) + 3
            if hi > lo: v = nd.map_coordinates(r.read(1, window=((a, b), (lo, hi))).astype('f8'), [w - a, c - lo], order=1, mode='constant', cval=np.nan).reshape(gx.shape); out = np.where(np.isnan(out), v, out)
    return np.where(np.isnan(out), np.nanmedian(out), out)


def crowns():
    """How high the trees stand, a metre to a dot."""
    import mercantile, rasterio; from rasterio.transform import Affine; from rasterio.warp import reproject, Resampling, transform_bounds; from rasterio.windows import from_bounds, Window
    shape = (Z1 - Z0, X1 - X0); out = np.zeros(shape, 'u1'); lon, lat = back([X0, X0, X1, X1], [Z0, Z1, Z0, Z1]); e = lon.min(), lat.min(), lon.max(), lat.max(); at = Affine(C, -S, X0 * C - Z0 * S + E0, -S, -C, -X0 * S - Z0 * C + N0)
    for t in mercantile.tiles(*e, 9):
        with rasterio.open(TALL % mercantile.quadkey(t)) as r:
            w = from_bounds(*transform_bounds(4326, r.crs, *e), r.transform).round_offsets().round_lengths().intersection(Window(0, 0, r.width, r.height)); a = np.zeros(shape, 'f4')
            reproject(r.read(1, window=w).astype('f4'), a, src_transform=r.window_transform(w), src_crs=r.crs, dst_transform=at, dst_crs=32755, resampling=Resampling.bilinear); out = np.maximum(out, np.clip(a, 0, 60).astype('u1'))
    return out


def read(d, kind, cols):
    import pyarrow.parquet as pq
    t = pq.read_table(pathlib.Path(d) / f'{kind}.parquet', columns=['geometry'] + cols); g = shapely.transform(shapely.from_wkb(t['geometry'].to_numpy(zero_copy_only=False)), to)
    return list(zip(t.drop(['geometry']).to_pylist(), g))


def name(q): return (q.get('names') or {}).get('primary') or ''


def at(rules, f, key, nought):
    """What a rule given for part of a line says at the fraction f along it."""
    for r in rules or []:
        if r['between'] is None or r['between'][0] <= f <= r['between'][1]: return r[key]
    return nought
