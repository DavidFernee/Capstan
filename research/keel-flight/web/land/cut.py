"""Second half of land.py: what was fetched, made fine enough to fly over and small enough to send.
Ten metres to a pixel is what the satellite gives. Finer than that is worked out: each tree, road, roof and fence is drawn where the maps say one
stands, in the colour that makes ten metres of it add up to what the satellite saw. So the place is real and the last few metres are a likeness."""
import gzip, json
import cv2
import numpy as np
from PIL import Image
from land import WATER, near_box

TOP = .45                                   # the brightest ground a picture holds; pictures keep the square root of what the ground gives back
SUN = np.array([-.42, .60, .68])            # as the page has it
SEALED = dict(motorway=11, trunk=10, primary=9, secondary=8, tertiary=7.5, residential=7, living_street=6, service=4.5, unclassified=6.5, motorway_link=6, trunk_link=6, primary_link=6, secondary_link=6)
EARTH = dict(track=3.4, path=1.4, footway=1.4, cycleway=2.2, bridleway=1.6)


def blur(a, metres, cell): return cv2.GaussianBlur(a, (0, 0), max(metres / cell, .3), borderType=cv2.BORDER_REFLECT)
def clear(a): return np.clip(a, 0, 1)


def noise(shape, cell, sizes, seed, x0, z0):
    """Lumps of several sizes in metres, about nought. They belong to the place, so the same spot is the same in every picture of it."""
    out = np.zeros(shape, 'f4')
    for n, (size, much) in enumerate(sizes):
        i0, j0 = int(np.floor(x0 / size)) - 1, int(np.floor(z0 / size)) - 1; s = (int(shape[0] * cell / size) + 5, int(shape[1] * cell / size) + 5)
        i, j = np.meshgrid(np.arange(i0, i0 + s[1]), np.arange(j0, j0 + s[0])); v = (i.astype('i8') * 73856093 ^ j.astype('i8') * 19349663 ^ (seed * 17 + n) * 83492791) & 0xffffffff
        for k in (0x45d9f3b, 0x119de1f3): v = ((v ^ v >> 16) * k) & 0xffffffff
        v = ((v ^ v >> 16) / 2 ** 32 * 3.46 - 1.73).astype('f4'); out += cv2.warpAffine(v, np.array([[cell / size, 0, (x0 + cell / 2) / size - i0], [0, cell / size, (z0 + cell / 2) / size - j0]]), (shape[1], shape[0]), flags=(cv2.INTER_CUBIC) | cv2.WARP_INVERSE_MAP) * much
    return out


def light(p, d, name):
    a = np.stack([np.load(d / f'{name}_{b}.npy') for b in ('B04', 'B03', 'B02')], 2).astype('f4') / 10000
    hole = a.min(2) <= 0
    if hole.any(): a[hole] = np.median(a[~hole][::97], axis=0)
    a = a - np.array([.004, .006, .010], 'f4')          # the last of the air between
    grey = a.mean(2, keepdims=True); return np.clip(grey + (a - grey) * 1.12, .002, 1)


def save(a, path, q): Image.fromarray((np.sqrt(np.clip(a / TOP, 0, 1)) * 255 + .5).astype('u1')).save(path, quality=q, subsampling=0 if q > 82 else 2, optimize=True)


class Maps:
    """Lines and shapes of the maps, in the game's metres."""
    def __init__(self, p, d):
        import pyarrow.parquet as pq, shapely
        def read(kind, want):
            t = pq.read_table(d / f'{kind}.parquet'); g = shapely.from_wkb(t['geometry'].to_numpy(zero_copy_only=False)); rows = t.drop(['geometry']).to_pylist(); keep = [i for i, r in enumerate(rows) if want(r)]
            def to(a): return np.column_stack(p.of_earth(a[:, 0], a[:, 1]))
            return [(rows[i], s) for i, s in zip(keep, shapely.transform(g[keep], to))]
        self.roads = read('segment', lambda r: r['class'] in SEALED or r['class'] in EARTH or r['subtype'] == 'rail'); self.things = read('infrastructure', lambda r: r['class'] in ('fence', 'apron', 'taxiway', 'runway', 'power_tower', 'power_pole', 'storage_tank', 'silo', 'pier', 'parking'))
        self.buildings = read('building', lambda r: True)


def rings(g):
    if g.geom_type == 'Polygon': return [np.array(g.exterior.coords)]
    if g.geom_type == 'MultiPolygon': return [np.array(q.exterior.coords) for q in g.geoms]
    return []


def lines(g):
    if g.geom_type == 'LineString': return [np.array(g.coords)]
    if g.geom_type == 'MultiLineString': return [np.array(q.coords) for q in g.geoms]
    return [r for r in rings(g)]


def boxed(ring):
    (x, z), (w, d), a = cv2.minAreaRect(ring.astype('f4'));
    if w < d: w, d, a = d, w, a + 90
    return x, z, w, d, a


def fine(p, d, maps, base, box, cell, seed=5):
    """The ground from above, linear light, cell metres to a pixel."""
    x0, z0, x1, z1 = box; h, w = round((z1 - z0) / cell), round((x1 - x0) / cell); fx, fz = p.far[:2]; k = (p.far[2] - fx) / base.shape[1]
    def pick(a, how=cv2.INTER_CUBIC): return cv2.warpAffine(a, np.array([[cell / k, 0, (x0 + cell / 2 - fx) / k - .5], [0, cell / k, (z0 + cell / 2 - fz) / k - .5]]), (w, h), flags=how | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
    ground = np.clip(pick(base), .002, 1); ground = np.clip(ground + (ground - blur(ground, 11, cell)) * .8, .002, 1); seen = ground.copy(); wet = blur((pick(np.load(d / 'cover.npy'), cv2.INTER_NEAREST) == WATER).astype('f4'), 6, cell)
    nx, nz = near_box(p)[:2]; whole = np.load(d / 'tall.npy', mmap_mode='r'); tall = np.zeros((int(z1 - z0), int(x1 - x0)), 'u1'); a, b, c_, e_ = max(int(z0 - nz), 0), max(int(x0 - nx), 0), min(int(z1 - nz), whole.shape[0]), min(int(x1 - nx), whole.shape[1]); tall[a - int(z0 - nz):c_ - int(z0 - nz), b - int(x0 - nx):e_ - int(x0 - nx)] = whole[a:c_, b:e_]; tall[tall > 60] = 0; tall = tall.astype('f4')
    crown = clear((blur(tall, .8, 1) - 1.8) / 1.6); high = cv2.resize(tall, (w, h), interpolation=cv2.INTER_AREA); crown = cv2.resize(crown, (w, h), interpolation=cv2.INTER_AREA)
    if not getattr(p, 'crowns', True): crown, high = crown * 0, high * 0      # a game seen from the ground stands its own trees there
    rough = noise((h, w), cell, [(2, .5), (4, .6), (9, .5)], seed, x0, z0); lumps = noise((h, w), cell, [(2, .035), (5, .035), (14, .04), (40, .035)], seed + 1, x0, z0)
    # The ground between trees, without the trees that the satellite could not part from it.
    bare = (1 - crown)[..., None] * .98 + .02; under = blur(ground * bare, 14, cell) / blur(np.repeat(bare, 3, 2), 14, cell); near_tree = clear(blur(crown, 7, cell) * 2.2)[..., None]; ground = ground * (1 - near_tree) + np.maximum(under, ground) * near_tree; ground *= (1 + lumps)[..., None]
    def mask(draw):
        m = np.zeros((h, w), 'u1'); draw(m); return m.astype('f4') / 255
    def at(a): return np.round((np.asarray(a) - (x0, z0)) / cell * 16 - 8).astype('i4')
    inside = lambda g: g.bounds[2] > x0 and g.bounds[0] < x1 and g.bounds[3] > z0 and g.bounds[1] < z1
    def stroke(rows, width, soft=1):
        def go(m):
            for r, g in rows:
                if inside(g):
                    wide = max(width(r) / cell, .1)
                    for l in lines(g): cv2.polylines(m, [at(l)], False, int(255 * min(wide, 1)), max(1, round(wide)), cv2.LINE_AA, 4)
        return mask(go)
    earth = stroke([q for q in maps.roads if q[0]['class'] in EARTH and q[0]['class'] in ('track',)], lambda r: EARTH[r['class']]) * .55
    fence = stroke([q for q in maps.things if q[0]['class'] == 'fence'], lambda r: .8)
    verge = stroke([q for q in maps.roads if q[0]['class'] in SEALED and q[0]['class'] != 'service'], lambda r: SEALED[r['class']] + 7); road = stroke([q for q in maps.roads if q[0]['class'] in SEALED], lambda r: SEALED[r['class']]); rail = stroke([q for q in maps.roads if q[0]['subtype'] == 'rail'], lambda r: 5)
    def lay(m, colour, much): nonlocal ground; m = (m * much)[..., None]; ground = ground * (1 - m) + np.asarray(colour, 'f4') * m
    lay(fence, (.10, .10, .06), .45); lay(earth, (.34, .28, .20), .8); lay(verge, (.30, .26, .18), .35); lay(road, (.125, .125, .125), .85); lay(rail, (.20, .17, .15), .7)
    if True:   # the airport's own hard ground
        for kind, colour, wide in (('apron', (.25, .245, .23), 0), ('taxiway', (.15, .148, .14), 23)):
            m = mask(lambda m: [cv2.fillPoly(m, [at(r)], 255, cv2.LINE_AA, 4) for q, g in maps.things if q['class'] == kind and inside(g) for r in rings(g)]) if not wide else stroke([q for q in maps.things if q[0]['class'] == kind], lambda r: wide)
            c = np.asarray(colour) * .5 + seen * .5; m = m[..., None] * .9; ground = ground * (1 - m) + c * (1 + lumps[..., None]) * m
    # Shadows, then roofs and crowns above them.
    run = SUN[[0, 2]] / SUN[1]; dark = np.zeros((h, w), 'f4')
    roofs = np.zeros((h, w, 3), 'f4'); roof = np.zeros((h, w), 'f4'); up = np.zeros((h, w), 'f4')
    for q, g in maps.buildings:
        if not inside(g): continue
        for ring in rings(g):
            c = ring.mean(0); i, j = int((c[1] - z0) / cell), int((c[0] - x0) / cell); size = g.area; tone = roof_of(seen[i, j] if 0 <= i < h and 0 <= j < w else (.2, .2, .2), size, c); pts = [at(ring)]; b = ((pts[0].min(0) >> 4) - 2).clip(0); e = ((pts[0].max(0) >> 4) + 3)
            sub = (slice(b[1], max(e[1], 0)), slice(b[0], max(e[0], 0)));
            if roof[sub].size == 0: continue
            m = np.zeros(roof[sub].shape, 'u1'); cv2.fillPoly(m, [pts[0] - (b * 16).astype('i4')], 255, cv2.LINE_AA, 4); m = m.astype('f4') / 255; roofs[sub] = roofs[sub] * (1 - m[..., None]) + tone * m[..., None]; roof[sub] = np.maximum(roof[sub], m); up[sub] = np.maximum(up[sub], m * (q['height'] or (4.5 if size < 500 else 8)))
    stand = np.maximum(high * (crown > .3), up)
    for s in (.25, .5, .75, 1.):
        reach = 9 * s; m = np.float32([[1, 0, -run[0] * reach / cell], [0, 1, -run[1] * reach / cell]]); dark = np.maximum(dark, clear((cv2.warpAffine(stand, m, (w, h)) - reach) / 1.5))
    ground *= (1 - .52 * dark * (1 - wet))[..., None]; ground = ground * (1 - roof[..., None]) + roofs * roof[..., None]
    soft = blur(high, 1.2, cell); slope = (cv2.Sobel(soft, cv2.CV_32F, 1, 0) * SUN[0] + cv2.Sobel(soft, cv2.CV_32F, 0, 1) * SUN[2]) / (8 * cell); leaf = np.array([.050, .062, .030], 'f4') * (1 + .30 * rough + np.clip(slope * 1.3, -.6, 1.2))[..., None].clip(.25, 3); c = (crown * .92 * (1 - roof))[..., None]; ground = ground * (1 - c) + leaf * c
    # Ten metres of it must add up to what was seen.
    ground = np.clip(ground, .002, 1); fix = np.clip(blur(seen, 12, cell) / blur(ground, 12, cell), .55, 1.7); ground = ground * (1 + (fix - 1) * (1 - .6 * roof[..., None])); smooth = blur(seen, 14, cell); return ground * (1 - wet[..., None]) + smooth * wet[..., None]


def roof_of(seen, size, c):
    """A roof's colour: a big one's was seen; a house's is a likely one, kept near the brightness of its street."""
    if size > 450: return np.clip(np.asarray(seen) * 1.12, .03, .7)
    n = (int(abs(c[0]) * 7) * 73856093 ^ int(abs(c[1]) * 7) * 19349663) % 1000 / 1000; k = .8 + .4 * (n * 37 % 1)
    return np.array((.36, .36, .35) if n < .34 else (.27, .15, .105) if n < .56 else (.13, .135, .14) if n < .80 else (.42, .39, .32) if n < .93 else (.17, .23, .20)) * k


def away_from(p):
    route = np.array(p.route, float)
    def seg(x, z, a, b): e = b - a; t = np.clip(((x - a[0]) * e[0] + (z - a[1]) * e[1]) / (e @ e), 0, 1); return np.hypot(x - a[0] - t * e[0], z - a[1] - t * e[1])
    def off(x, z):
        q = np.full(x.shape, 1e9)
        for a, b in zip(route[:-1], route[1:]): np.minimum(q, seg(x, z, a, b), out=q)
        return q
    return off


SIZE = 2048
def tiles_of(p, cover, off_route):
    near, k, tiles = near_box(p), (p.far[2] - p.far[0]) / cover.shape[1], []
    for tz in range(near[1], near[3], SIZE):
        for tx in range(near[0], near[2], SIZE):
            gx, gz = np.meshgrid(np.linspace(tx, tx + SIZE, 9), np.linspace(tz, tz + SIZE, 9)); i, j, n = int((tz - p.far[1]) / k), int((tx - p.far[0]) / k), int(SIZE / k)
            if off_route(gx.ravel(), gz.ravel()).min() < p.reach * .8 and not cover[i:i + n, j:j + n].min() == WATER: tiles.append((tx, tz))
    return tiles


def ground(p, d, out, part, of):
    """The close pictures: every of-th tile from part on, two metres to a pixel; the airport, one."""
    cv2.setNumThreads(1); out.mkdir(parents=True, exist_ok=True); base = light(p, d, 'far'); maps = Maps(p, d); pad = 128; total = 0
    if part == 0: save(fine(p, d, maps, base, p.field, 1), out / 'field.jpg', 80)
    for tx, tz in tiles_of(p, np.load(d / 'cover.npy'), away_from(p))[part::of]:
        a = fine(p, d, maps, base, [tx - pad, tz - pad, tx + SIZE + pad, tz + SIZE + pad], 2)[pad // 2:-pad // 2, pad // 2:-pad // 2]; f = out / f'g_{tx // SIZE}_{tz // SIZE}.jpg'; save(a, f, 72); total += f.stat().st_size
    print('ground', part, total // 1024, 'KB')


def cut(p, d, out):
    from scipy import ndimage as nd
    out.mkdir(parents=True, exist_ok=True); base = light(p, d, 'far'); cover = np.load(d / 'cover.npy'); maps = Maps(p, d); index, blobs, at = {}, [], 0
    def put(name, a, *more):
        nonlocal at
        b = a.tobytes(); b += b'\0' * (-len(b) % 4); index[name] = [str(a.dtype), a.size, at, *more]; blobs.append(b); at += len(b)
    save(np.clip(base + (base - blur(base, 1, 1)) * .5, .002, 1), out / 'far.jpg', 80); save(light(p, d, 'wide'), out / 'wide.jpg', 82)
    wet = cover == WATER; Image.fromarray((cv2.resize(wet.astype('f4'), (2048, 2048), interpolation=cv2.INTER_AREA) * 255).astype('u1')).save(out / 'water.png', optimize=True)
    # Heights, from nought; the sea is level and so is the field.
    high = np.load(d / 'high.npy'); n = high.shape[0]; cell = 40; x0, z0 = p.far[:2]; xs = x0 + np.arange(n) * cell; zs = z0 + np.arange(n) * cell; g = nd.median_filter(high, 3); g = nd.gaussian_filter(g, .8)
    some = cv2.resize(wet.astype('f4'), (n, n), interpolation=cv2.INTER_AREA); lab, many = nd.label((some > .5) & (g < 3)); sea = np.zeros(g.shape, bool)
    if many: sizes = np.bincount(lab.ravel()); sizes[0] = 0; sea = lab == sizes.argmax()
    edge = nd.distance_transform_edt(~sea) if many else np.full(g.shape, 1e9); f = getattr(p, 'level_ground', None); level = p.level; X, Z = np.meshgrid(xs, zs)
    if f: on = (np.abs(X) < 1500) & (np.abs(Z) < 60); level = float(np.median(g[on])); print('runway is', level, 'm over the sea; it runs', np.round(g[on].min(), 1), np.round(g[on].max(), 1))
    y = np.where(sea, 0, np.maximum(g, .5 * np.minimum(edge, 3))) - level
    if f: away = np.hypot(np.maximum(np.maximum(f[0] - X, X - f[2]), 0), np.maximum(np.maximum(f[1] - Z, Z - f[3]), 0)); k = np.clip(away / 900, 0, 1); y = y * (k * k * (3 - 2 * k))
    print('sea at', -level, 'lowest', y.min(), 'highest', y.max()); y10 = np.round(y * 10).astype('i2'); put('heights', np.diff(y10, axis=1, prepend=0).astype('<i2'), int(x0), int(z0), cell, n, n, round(-level * 10))
    # Trees: every top within reach of the way flown.
    near = near_box(p); tall = np.load(d / 'tall.npy'); tall[tall > 45] = 0; off_route = away_from(p)
    s = cv2.GaussianBlur(tall.astype('f4'), (0, 0), 1.3); wide = cv2.dilate(s, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))); j, i = np.nonzero((s >= wide) & (s > 2.7)); x, z, h = near[0] + i + .5, near[1] + j + .5, s[j, i]; q = off_route(x, z); r = np.random.default_rng(3); dense = blur((s > 2.7).astype('f4'), 25, 1)[j, i]; keep = (q < p.reach) & (r.random(len(x)) < np.clip(1.15 - q / p.reach * .75, 0, 1) * np.where(dense > .45, .55, 1)) & ~((np.abs(z) < 90) & (np.abs(x) < 1900) & bool(f)); print(len(x), 'trees seen,', keep.sum(), 'kept')
    x, z, h = x[keep], z[keep], h[keep]; order = np.lexsort((x, np.floor(z / 512), np.floor(x / 512))); put('trees', np.column_stack([x[order] * 2, z[order] * 2]).astype('<i2')); put('tree_high', np.clip(h[order] * 1.18 * 8, 16, 255).astype('u1'))
    rows = []
    k = (p.far[2] - p.far[0]) / base.shape[1]
    for b, g in maps.buildings:
        area = g.area; c = g.centroid; q = float(off_route(np.array([c.x]), np.array([c.y]))[0])
        if area < 25 or q > (p.reach if area < 400 else 4500): continue
        for ring in rings(g):
            X_, Z_, w, dp, a = boxed(ring); i, j = int((Z_ - p.far[1]) / k), int((X_ - p.far[0]) / k); tone = roof_of(base[min(max(i, 0), 4095), min(max(j, 0), 4095)], area, ring.mean(0)); v = (np.sqrt(np.clip(tone, 0, 1)) * 255).astype(int); fill = area / max(w * dp, 1); tall_ = b['height'] or (3 * b['num_floors'] if b['num_floors'] else 0) or (4.6 if area < 450 else 7.5 if area < 3000 else 10); rows.append([X_ * 2, Z_ * 2, w * 10 * min(1, fill ** .5 * 1.05), dp * 10 * min(1, fill ** .5 * 1.05), a * 100, tall_ * 10, v[0] | v[1] << 8, v[2] | (1 if area < 450 else 0) << 8])
    rows = np.array(rows).reshape(-1, 8); rows = rows[np.lexsort((rows[:, 0], np.floor(rows[:, 1] / 1024), np.floor(rows[:, 0] / 1024)))]; put('buildings', rows.astype('i8').astype('<u2')); print(len(rows), 'buildings')
    pyl = [(g.centroid.x, g.centroid.y) for q, g in maps.things if q['class'] == 'power_tower']; pyl = np.array([v for v in pyl if off_route(np.array([v[0]]), np.array([v[1]]))[0] < 6000]).reshape(-1, 2); put('pylons', (pyl * 2).astype('<i2'))
    tiles = tiles_of(p, cover, off_route)
    index['tiles'] = [[tx // SIZE, tz // SIZE] for tx, tz in tiles]; index['far'] = p.far; index['wide'] = p.wide; index['field'] = p.field
    head = json.dumps(index, separators=(',', ':')).encode(); head += b' ' * (-(len(head) + 1) % 4) + b'\n'; z_ = gzip.compress(head + b''.join(blobs), 9, mtime=0); (out / 'land.bin').write_bytes(z_); print('land.bin', len(z_))
