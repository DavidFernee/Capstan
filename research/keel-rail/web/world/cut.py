#!/usr/bin/env python3
"""Cuts the world of the train simulator out of open maps.   cut.py FOLDER_OF_MAPS PAGE_FOLDER
What is REAL here is where things are: every track, road, building's outline, platform, bridge, river and tree that the maps hold. What is SUPPOSED: how high the
rails and bridges lie (line.py), the height of a building where the map gives none, and everything a map does not say, such as walls, roofs, fences and masts.
Writes world.bin: a line of JSON, then the numbers, gzip."""
import gzip, json, sys, pathlib
import cv2, numpy as np, shapely
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from ground import X0, X1, Z0, Z1, at, fetch, name, read
from line import Line

GRASS, DRY, BALLAST, ROAD, PATH, PAVED, STONE, WATER, EARTH, TURF, YARD = range(11)
WIDE = dict(motorway=14, trunk=14, primary=13, secondary=12, tertiary=10, residential=8.5, living_street=6, service=4.5, unclassified=8, pedestrian=6, footway=2.4, cycleway=3, path=2, steps=2.4, track=3)
CELL = 2                                             # metres between heights


def main(d, out):
    d, out = pathlib.Path(d), pathlib.Path(out); fetch(d); out.mkdir(parents=True, exist_ok=True); L = Line(d); index, blobs, size = {}, [], 0
    def put(key, a, kind, **more):
        nonlocal size
        b = np.asarray(a).astype(kind).tobytes(); b += b'\0' * (-len(b) % 4); index[key] = dict(t=kind, n=int(np.asarray(a).size), at=size, **more); blobs.append(b); size += len(b)
    tall = np.load(d / 'tall.npy'); buildings = [(q, g) for q, g in read(d, 'building', ['names', 'class', 'subtype', 'height', 'num_floors', 'level', 'min_height', 'roof_shape', 'is_underground', 'has_parts', 'facade_material']) if not q['is_underground']]
    # The bare ground: the satellite saw roofs and tree tops, so only what lies clear of both is believed, and the rest is filled in from about it.
    high = np.load(d / 'high.npy'); h10 = np.zeros(high.shape, 'u1')
    for q, g in buildings:
        for p in getattr(g, 'geoms', [g]): cv2.fillPoly(h10, [np.round((np.array(p.exterior.coords) - (X0, Z0)) / 10 * 16).astype('i4')], 1, 8, 4)
    leafy = cv2.resize((tall > 3).astype('f4'), (high.shape[1], high.shape[0]), interpolation=cv2.INTER_AREA); clear = np.exp(-6 * cv2.GaussianBlur(h10.astype('f4'), (0, 0), 1.2) - 5 * cv2.GaussianBlur(leafy, (0, 0), 1)) ; low = nd.percentile_filter(high, 25, 9)
    w = clear * np.exp(-np.maximum(high - low, 0) / 1.5) + 1e-6; blur = lambda a, s: cv2.GaussianBlur(a.astype('f4'), (0, 0), s); bare = blur(low * w, 5) / blur(w, 5)
    nx, nz = (X1 - X0) // CELL + 1, (Z1 - Z0) // CELL + 1; gx, gz = np.meshgrid(np.arange(nx) * CELL + X0, np.arange(nz) * CELL + Z0); nat = cv2.resize(bare, None, fx=5, fy=5, interpolation=cv2.INTER_CUBIC); nat = cv2.warpAffine(bare, np.float32([[.2, 0, 0], [0, .2, 0]]), (nx, nz), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP).astype('f4')
    grid = lambda a: np.round((np.asarray(a) - (X0, Z0)) / CELL * 16).astype('i4')
    natural = lambda c: nd.map_coordinates(nat, [(c[:, 1] - Z0) / CELL, (c[:, 0] - X0) / CELL], order=1, mode='nearest')
    # The river lies low, with banks.
    wet = np.zeros((nz, nx), 'u1'); water = [(q, g) for q, g in read(d, 'water', ['class']) if q['class'] in ('river', 'water', 'lake', 'pond') and g.geom_type in ('Polygon', 'MultiPolygon')]
    for q, g in water:
        for p in getattr(g, 'geoms', [g]):
            cv2.fillPoly(wet, [grid(p.exterior.coords)], 1, 8, 4)
            for r in p.interiors: cv2.fillPoly(wet, [grid(r.coords)], 0, 8, 4)
    lab, n_ = nd.label(wet); big = np.r_[False, np.bincount(lab.ravel())[1:] * CELL ** 2 > 60000]; river = big[lab]
    for i, box in enumerate(nd.find_objects(lab), 1):                         # a pond lies as high as the park about it
        if not big[i]: pond = lab[box] == i; nat[box] = np.where(pond, np.percentile(nat[box][pond], 10) - .4, nat[box])
    off = nd.distance_transform_edt(~river) * CELL; nat = np.where(river, -1.2, np.minimum(nat, .9 + off * .42)); nat = np.where(river, nat, np.maximum(nat, .9 + np.minimum(off, 6) * .15))
    tracks = L.tracks(natural); pts = np.concatenate([t['c'][~t['bridge']] for t in tracks]); ys = np.concatenate([t['y'][~t['bridge']] for t in tracks]); tree = cKDTree(pts)
    P = np.column_stack([gx.ravel(), gz.ravel()]); dist, who = tree.query(P, k=4, distance_upper_bound=60); ok = np.isfinite(dist[:, 0]); y = nat.ravel().copy(); ww = 1 / (dist[ok] + .3) ** 2 * np.isfinite(dist[ok]); yf = (ys[np.minimum(who[ok], len(ys) - 1)] * ww).sum(1) / ww.sum(1) - .60; e = np.maximum(dist[ok, 0] - 3.4, 0); y[ok] = np.clip(y[ok], yf - e / 1.7, yf + e / 1.5)
    near_track = np.where(np.isfinite(dist[:, 0]), dist[:, 0], 99).reshape(nz, nx)
    # Roads that go over: a deck, and a ramp down to the street on either side. Roads that go under: room for a truck.
    y = y.reshape(nz, nx); decks = []; segments = read(d, 'segment', ['names', 'subtype', 'class', 'road_flags', 'level_rules']); over = {}
    spans = [(q, g) for q, g in read(d, 'infrastructure', ['names', 'class', 'level']) if q['class'] == 'bridge' and g.geom_type == 'Polygon']
    for q, g in spans:
        if not g.intersects(L.l): continue
        m = g.intersection(L.l); s = L.l.project(m.centroid); lev = q['level'] or 0
        if 2008 < s < 2366 and m.length > 60 or 2478 < s < 2515 or 2840 < s < 2883 or 5100 < s < 5200 or m.length > 120: continue            # these carry the railway
        rail = float(np.interp(s, L.s, L.y)); foot = g.area < 900 or lev > 1; decks.append(dict(g=g, y=rail + (6.9 if foot else 6.5), s=s, foot=foot, thick=.7 if foot else 1.1))
    for q, g in segments:                                                    # ramps
        if q['subtype'] != 'road' or q['class'] in ('footway', 'steps', 'path', 'cycleway'): continue
        for k in decks:
            if not k['foot'] and g.intersects(k['g']):
                half = WIDE.get(q['class'], 6) / 2 + 2.6; c = shapely.get_coordinates(shapely.line_interpolate_point(g, np.arange(0, g.length, 3.))); a = shapely.distance(k['g'], shapely.points(c)); c, a = c[a < 130], a[a < 130]
                if len(c) < 2: continue
                t = cKDTree(c); box = (slice(max(0, int((c[:, 1].min() - 20 - Z0) / CELL)), int((c[:, 1].max() + 20 - Z0) / CELL)), slice(max(0, int((c[:, 0].min() - 20 - X0) / CELL)), int((c[:, 0].max() + 20 - X0) / CELL))); u, i = t.query(np.column_stack([gx[box].ravel(), gz[box].ravel()])); want = k['y'] - .02 - a[i] * .055 - np.maximum(u - half, 0) / 1.4
                free = (near_track[box].ravel() > 6.2) & (u < 16); b = y[box].ravel(); b = np.where(free, np.maximum(b, want), b); y[box] = b.reshape(y[box].shape)
    for q, g in segments:
        if q['subtype'] == 'road' and g.intersects(L.l):
            for m in getattr(g.intersection(L.l), 'geoms', [g.intersection(L.l)]):
                m = m.centroid; s = L.l.project(m)
                if 2478 < s < 2515 or 2840 < s < 2883:                       # dug along the street alone, and up again to where it was
                    top = float(np.interp(s, L.s, L.y)) - 1.1 - 4.9; half = WIDE.get(q['class'], 8) / 2 + 3; near_ = P[np.hypot(P[:, 0] - m.x, P[:, 1] - m.y) < 150]; row = np.nonzero(np.hypot(P[:, 0] - m.x, P[:, 1] - m.y) < 150)[0]; dug = y.ravel(); u = shapely.distance(g, shapely.points(near_)); r_ = np.hypot(near_[:, 0] - m.x, near_[:, 1] - m.y)
                    dug[row] = np.minimum(dug[row], top + np.maximum(r_ - 34, 0) * .05 + np.maximum(u - half, 0) * .9); y = dug.reshape(nz, nx)
    index['decks'] = []
    def flat(g):                                                              # an outline and the triangles that fill it
        g = shapely.geometry.polygon.orient(shapely.remove_repeated_points(g.simplify(.08), .05), 1); ring = [np.array(g.exterior.coords)[:-1]] + [np.array(r.coords)[:-1] for r in g.interiors]; v = np.concatenate(ring); t = shapely.constrained_delaunay_triangles(g); look = cKDTree(v); tri = []
        for f in t.geoms:
            i = look.query(np.array(shapely.geometry.polygon.orient(f, 1).exterior.coords)[:3])[1]
            if len(set(i)) == 3: tri += [int(k) for k in i]
        return v, [len(r) for r in ring], tri
    def shape(g, **more): v, rings, tri = flat(g); return dict(v=np.round(v, 2).ravel().tolist(), r=rings, t=tri, **more)
    for k in decks: index['decks'].append(shape(k['g'], y=round(k['y'], 2), s=round(k['s'], 1), foot=k['foot'], thick=k['thick']))
    # What the ground is made of, half a metre to a dot near the line and two metres everywhere.
    k = 2; W, H = (X1 - X0) * k, (Z1 - Z0) * k; m = np.full((H, W), YARD, 'u1'); pt = lambda a: np.round((np.asarray(a) - (X0, Z0)) * k * 16).astype('i4')
    def fill(g, v):
        for p in getattr(g, 'geoms', [g]):
            if p.geom_type == 'Polygon': cv2.fillPoly(m, [pt(p.exterior.coords)] + [pt(r.coords) for r in p.interiors], int(v), 8, 4)
    m[(gx.max() * 0 + 0):(-260 - Z0) * k, :(-880 - X0) * k] = PAVED; m[:(-30 - Z0) * k, :(-1650 - X0) * k] = PAVED; m[(60 - Z0) * k:(900 - Z0) * k, :(-1330 - X0) * k] = PAVED
    uses = read(d, 'land_use', ['subtype', 'class', 'names']); green = dict(park=GRASS, garden=GRASS, grass=GRASS, recreation_ground=GRASS, golf_course=GRASS, pitch=TURF, playground=EARTH, railway=DRY, nature_reserve=GRASS, meadow=DRY, flowerbed=EARTH, pedestrian=PAVED, plaza=PAVED, brownfield=EARTH, construction=EARTH, retail=PAVED, commercial=PAVED, industrial=PATH, track=EARTH)
    for q, g in sorted(uses, key=lambda v: -v[1].area):
        if q['class'] in green: fill(g, green[q['class']])
    for q, g in read(d, 'land', ['class']):
        if q['class'] in ('wood', 'forest', 'scrub', 'shrub'): fill(g, EARTH)
        elif q['class'] in ('grass', 'grassland'): fill(g, GRASS)
    def stroke(classes, v, more=0):
        for q, g in segments:
            if q['subtype'] == 'road' and q['class'] in classes:
                c = np.array(g.coords); f = g.project(shapely.Point(c[len(c) // 2])) / max(g.length, 1e-6)
                if at(q['level_rules'], f, 'value', 0) < 0 and 'is_tunnel' in (at(q['road_flags'], f, 'values', []) or []): continue
                cv2.polylines(m, [pt(c)], False, int(v), max(1, round((WIDE[q['class']] + more) * k)), 8, 4)
    streets = [c for c in WIDE if c not in ('footway', 'cycleway', 'path', 'steps', 'pedestrian', 'track')]; stroke([c for c in streets if c != 'service'], PAVED, 5); stroke(('pedestrian',), PAVED); stroke(('footway', 'path', 'cycleway', 'steps'), PATH); stroke(streets, ROAD)
    for q, g in water: fill(g, WATER)
    for t in tracks:
        if (~t['bridge']).any(): cv2.polylines(m, [pt(t['c'][~t['bridge']])], False, BALLAST, round(5.6 * k), 8, 4)
    put('far', m[::4, ::4], 'u1', w=W // 4, h=H // 4)
    # Heights and stuffs in squares, fine near the line and coarse away from it.
    side = 128; near, seats, sorts, rough = [], [], [], y[::8, ::8]; put('rough', np.diff(np.round(rough * 50), axis=1, prepend=0), '<i2', w=rough.shape[1], h=rough.shape[0], cell=16)
    for j in range((Z1 - Z0) // side):
        for i in range((X1 - X0) // side):
            x, z = X0 + i * side, Z0 + j * side
            if L.l.distance(shapely.box(x, z, x + side, z + side)) < 105: near.append(np.diff(np.round(y[j * 64:j * 64 + 65, i * 64:i * 64 + 65] * 100), axis=1, prepend=0)); seats.append((i, j)); sorts.append(m[j * side * k:(j + 1) * side * k, i * side * k:(i + 1) * side * k])
    put('near', np.stack(near), '<i2'); put('seats', seats, 'u1'); put('sorts', np.stack(sorts), 'u1')
    Y = lambda x, z: float(y[min(max(int((z - Z0) / CELL), 0), nz - 1), min(max(int((x - X0) / CELL), 0), nx - 1)])
    # The way, and every track.
    put('way', np.column_stack([L.c[:, 0], L.y, L.c[:, 1]]), '<f4'); index['stops'] = [[n, round(float(a), 1), round(float(b), 1), s] for n, a, b, s in L.stops]; index['long'] = float(L.s[-1]); index['box'] = [X0, Z0, X1, Z1]
    put('tracks', np.concatenate([np.column_stack([t['c'][:, 0], t['y'], t['c'][:, 1], t['bridge']]) for t in tracks]), '<f4'); index['runs'] = [len(t['c']) for t in tracks]
    back = L.back(lambda c: ys[tree.query(c)[1]]); put('back', back, '<f4'); index['grand'] = [-1565, -314, float(np.arctan2(-107, 291))]                         # where Flinders Street's building has its corner on that street, and how the street runs
    # Platforms, a metre above the rails.
    index['platforms'] = []
    room = shapely.union_all([L.l.buffer(1.46), shapely.LineString(back[:, [0, 2]]).buffer(1.46)])                           # what a train needs: the map's platforms reach into it here and there
    for g in L.plats:
        g = g.difference(room); g = max(getattr(g, 'geoms', [g]), key=lambda p: p.area)
        s, u = L.along(np.array([[g.centroid.x, g.centroid.y]])); m_ = g.centroid
        if u[0] < 70 and s[0] > 150 and tree.query([m_.x, m_.y])[0] < 14: index['platforms'].append(shape(g, s=round(float(s[0]), 1)))
    for q in index['platforms']: v = np.array(q['v']).reshape(-1, 2); u, i = tree.query(v); q['y'] = np.round(ys[i] + 1.03, 2).tolist(); q['edge'] = np.round(u, 1).tolist()
    # Buildings.
    hall = shapely.MultiPolygon([g for g in L.plats if g.centroid.x < -1500 and g.centroid.y > -300]).buffer(0); GRAND = shapely.LineString([(-1840, -198), (-1575, -296)]); B, V, T = [], [], []; skip = ('Flinders Street Station',); rng = np.random.default_rng(4)
    for q, g in buildings:
        if g.geom_type != 'Polygon': g = max(getattr(g, 'geoms', [g]), key=lambda p: p.area)
        c = g.centroid; u = L.l.distance(g); tall_ = q['height'] or (q['num_floors'] or 0) * 3.3; kind = q['class'] or q['subtype'] or ''
        if not (X0 + 10 < c.x < X1 - 10 and Z0 + 10 < c.y < Z1 - 10) or g.area < 14 or name(q) in skip or kind == 'train_station': continue
        s = L.l.project(c)
        if u < 1 or u < 25 and 300 < s < 640 or u < 90 and 90 < s < 640 and (g.distance(hall) < 1 or c.distance(GRAND) < 40): continue                      # over the tracks: the deck is drawn by itself
        house = kind in ('house', 'terrace', 'semidetached_house', 'detached', 'bungalow') or (kind in ('', 'residential') and g.area < 330 and tall_ < 9.5 and not (c.x < -800 and c.y < 0))
        if not tall_: tall_ = 5.0 if house else 4 if g.area < 90 else 9 if g.area < 900 else 11
        if not tall_ > 0 or not (u < 240 or u < 700 and (g.area > 180 or tall_ > 9) or tall_ > 22 or g.area > 3000): continue
        g = g.simplify(.35 if u < 300 else 1.); r = np.array(g.minimum_rotated_rectangle.exterior.coords); a, b = r[1] - r[0], r[2] - r[1]; la, lb = np.hypot(*a), np.hypot(*b)
        if lb > la: a, la, lb = b, lb, la
        full = g.area / max(la * lb, 1); sort = 0 if house else 1 if kind in ('industrial', 'warehouse', 'garage', 'shed', 'garages', 'parking') else 2 if tall_ > 38 else 3
        if kind in ('roof', 'shelter', 'carport'): sort = 4
        if kind in ('stadium', 'grandstand'): sort = 5
        if kind in ('church', 'chapel', 'cathedral', 'religious'): sort = 6
        v, rings, tri = flat(g)
        if len(v) > 400: continue
        base = min(Y(*p) for p in v); m_ = g.minimum_rotated_rectangle.centroid
        B.append([len(v), len(tri), len(rings), base, tall_, sort, int(rng.integers(1 << 16)), m_.x, m_.y, la, lb, float(np.arctan2(a[1], a[0])), full, u]); V += [*v]; T += tri; index.setdefault('rings', []).extend(rings) if len(rings) > 1 else None
        index.setdefault('names', {}).update({str(len(B) - 1): name(q)} if name(q) in ('Rod Laver Arena', 'John Cain Arena', 'Margaret Court Arena', "Saint Paul's Cathedral") else {})
    put('buildings', B, '<f4', wide=14); put('corners', np.round(np.array(V) * 20), '<i4'); put('faces', T, '<u2')
    # Trees: those on the map, then those the satellite saw where the map has none.
    T_ = [(g.x, g.y, dict(q['source_tags'] or [])) for q, g in read(d, 'land', ['class', 'source_tags']) if q['class'] == 'tree' and g.geom_type == 'Point' and X0 + 5 < g.x < X1 - 5 and Z0 + 5 < g.y < Z1 - 5]; soft = blur(tall, 1.5); wide = cv2.dilate(soft, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    roofs = np.zeros(tall.shape, 'u1')
    for q, g in buildings:
        for p in getattr(g, 'geoms', [g]): cv2.fillPoly(roofs, [np.round((np.array(p.exterior.coords) - (X0, Z0)) * 16).astype('i4')], 1, 8, 4)
    j, i = np.nonzero((soft >= wide) & (soft > 3) & (roofs == 0)); xy = np.column_stack([i + X0 + .5, j + Z0 + .5]); known = np.array([t[:2] for t in T_]); far = cKDTree(known).query(xy)[0] > 5; rows = []
    sort_of = lambda t: 3 if any(w in str(t) for w in ('Phoenix', 'palm', 'Arec', 'Jubaea', 'Washing')) else 1 if any(w in str(t) for w in ('Euc', 'Coryn', 'Corym', 'Angoph', 'Lophost')) else 0 if any(w in str(t) for w in ('Ulmus', 'Platanus', 'Quercus', 'broadleaved')) else -1
    for x, z, t in T_: rows.append((x, z, float(max(soft[min(int(z - Z0), soft.shape[0] - 1), min(int(x - X0), soft.shape[1] - 1)] * 1.1, 0)) or 0, sort_of(t)))
    rows += [(a, b, float(soft[q, p]) * 1.15, -1) for (a, b), q, p, f in zip(xy, j, i, far) if f]; rows = np.array(rows); u = shapely.distance(L.l, shapely.points(rows[:, :2])); u2 = tree.query(rows[:, :2])[0]; keep = (u < 420) | (rng.random(len(rows)) < .55) & (u < 1300); keep &= u2 > 4.6
    for n_, a, b, s_ in L.stops: keep &= ~((u < 9) & np.isin(np.arange(len(rows)), np.nonzero((L.along(rows[:, :2])[0] > a) & (L.along(rows[:, :2])[0] < b))[0]))
    keep &= ~((L.along(rows[:, :2])[0] > 250) & (L.along(rows[:, :2])[0] < 640) & (u < 60))
    rows, u = rows[keep], u[keep]; h = np.where(rows[:, 2] < 3, 4.5 + 4 * rng.random(len(rows)), rows[:, 2]); kind = np.where(rows[:, 3] < 0, rng.choice(3, len(rows), p=[.4, .42, .18]), rows[:, 3]); o = np.argsort(kind * 1e6 + np.floor((rows[:, 0] - X0) / 128) * 1000 + np.floor((rows[:, 1] - Z0) / 128)); put('trees', np.column_stack([rows[:, 0], [Y(a, b) for a, b in rows[:, :2]], rows[:, 1], h, kind])[o], '<f4')
    # Portals that hold the wire: across all the tracks that lie side by side, posts where there is room for one.
    masts, allc = [], np.concatenate([t['c'] for t in tracks]); ally = np.concatenate([t['y'] for t in tracks]); at_ = cKDTree(allc); s = 60.
    avoid = [(k_['s'] - 16, k_['s'] + 16) for k_ in decks] + [(300, 645)]
    while s < L.s[-1] - 20:
        s_ = s
        while any(a < s_ < b for a, b in avoid): s_ += 2
        i = int(s_ / 2); p, v = L.c[i], L.c[min(i + 1, len(L.c) - 1)] - L.c[i - 1]; v /= np.hypot(*v); n = np.array([-v[1], v[0]]); idx = at_.query_ball_point(p, 75); a = allc[idx] - p; on = np.abs(a @ v) < 2.3; o = np.sort((a @ n)[on]); o = o[np.r_[True, np.diff(o) > 1.5]] if len(o) else np.array([0.]); g = np.split(o, np.nonzero(np.diff(o) > 7.5)[0] + 1); mine = [q for q in g if q.min() - 1 < 0 < q.max() + 1] or [np.array([0.])]
        row = mine[0]
        for q in g:
            if abs(q.min() - row.max()) < 16 or abs(row.min() - q.max()) < 16: row = np.sort(np.r_[row, q])
        row = row[np.abs(row) < 48]; row = np.unique(row); a_, b_ = row.min() - 3.1, row.max() + 3.1; gap = np.diff(row); posts = [a_] + [row[q] + gap[q] / 2 for q in np.nonzero(gap > 6.4)[0]] + [b_]; masts.append([p[0], float(L.y[i]), p[1], v[0], v[1], a_, b_, len(row), *row[:14], *[99] * (14 - len(row[:14])), *posts[:6], *[99] * (6 - len(posts[:6]))]); s = s_ + 56
    put('masts', masts, '<f4', wide=28)
    # Fences along the edge of the railway's land.
    lines = []
    for q, g in uses:
        if q['class'] == 'railway' and g.distance(L.l) < 12:
            for p in getattr(g, 'geoms', [g]):
                c = shapely.get_coordinates(shapely.line_interpolate_point(p.exterior, np.arange(0, p.exterior.length, 3.))); u, w_ = L.l.distance(shapely.points(c)), tree.query(c)[0]; s_ = L.along(c)[0]; ok = (u < 90) & (w_ > 4) & ~((s_ > 150) & (s_ < 645)); 
                for k_ in decks: ok &= shapely.distance(k_['g'], shapely.points(c)) > 1
                for k_ in np.split(np.arange(len(c)), np.nonzero(np.diff(ok.astype(int)))[0] + 1):
                    if ok[k_[0]] and len(k_) > 2: lines.append([[round(float(a), 1), round(Y(a, b), 2), round(float(b), 1)] for a, b in c[k_]])
    index['fences'] = lines; index['lamps'] = [[round(g.x, 1), round(Y(g.x, g.y), 1), round(g.y, 1)] for q, g in read(d, 'infrastructure', ['class']) if q['class'] in ('street_lamp', 'lighting') and L.l.distance(g) < 400]
    # Streets near the line, for their traffic and their paint.
    index['streets'] = []
    for q, g in segments:
        if q['subtype'] == 'road' and q['class'] in streets and g.distance(L.l) < 160 and not ('is_tunnel' in (at(q['road_flags'], .5, 'values', []) or [])):
            for p in getattr(g.intersection(L.l.buffer(200)), 'geoms', [g.intersection(L.l.buffer(200))]):
                if p.geom_type != 'LineString' or p.length < 20: continue
                c = shapely.get_coordinates(shapely.line_interpolate_point(p, np.arange(0, p.length, 6.))); h = []
                for a, b in c:
                    k_ = [k_['y'] for k_ in decks if not k_['foot'] and k_['g'].distance(shapely.Point(a, b)) < 1]; h.append(k_[0] if k_ else Y(a, b))
                index['streets'].append(dict(w=WIDE[q['class']], c=[[round(float(a), 1), round(float(v), 2), round(float(b), 1)] for (a, b), v in zip(c, h)]))
    index['note'] = 'Overture Maps Foundation and OpenStreetMap contributors, ODbL; Copernicus DEM; Meta and WRI canopy height, CC BY 4.0'
    head = json.dumps(index, separators=(',', ':')).encode(); head += b' ' * (-(len(head) + 1) % 4) + b'\n'; z = gzip.compress(head + b''.join(blobs), 9, mtime=0); (out / 'world.bin').write_bytes(z); print({k: v['n'] for k, v in index.items() if isinstance(v, dict) and 'n' in v}, len(decks), 'decks', len(index['platforms']), 'platforms', len(z) // 1024, 'KB')
    np.save(d / 'ground_check.npy', y); cv2.imwrite(str(d / 'sorts_check.png'), m[::4, ::4] * 22)


if __name__ == '__main__': main(*sys.argv[1:])
