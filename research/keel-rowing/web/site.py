#!/usr/bin/env python3
"""The river and what stands beside it, cut from Overture's open maps.   site.py FOLDER_OF_PARQUET OUT.json
Metres; x east, z south, from 144.9725 E 37.8197 S. The folder holds building, water, land and segment .parquet for the box round it, and skyline .parquet, buildings over 32 m from 144.940 to 145.000 E and 37.845 to 37.803 S. Needs pyarrow, shapely, pyproj, numpy."""
import json, sys
import numpy as np, pyarrow.parquet as pq, shapely
from pyproj import Transformer
from shapely.geometry import box
F, OUT = sys.argv[1:3]; T = Transformer.from_crs(4326, 32755, always_xy=True); LON, LAT = 144.9725, -37.8197
E0, N0 = T.transform(LON, LAT); a = T.transform(LON, LAT + .01); A = np.arctan2(a[0] - E0, a[1] - N0); S, C = np.sin(A), np.cos(A)
def to(p): e, n = T.transform(p[:, 0], p[:, 1]); e = np.asarray(e) - E0; n = np.asarray(n) - N0; return np.column_stack([e * C - n * S, -(e * S + n * C)])
def read(k): t = pq.read_table(f'{F}/{k}.parquet'); g = shapely.transform(shapely.from_wkb(t['geometry'].to_numpy(zero_copy_only=False)), to); return list(zip(t.drop(['geometry']).to_pylist(), g))
B = box(-640, -330, 480, 330); rnd = lambda c: [[round(float(x), 1), round(float(y), 1)] for x, y in c]
river = max((g.intersection(B) for q, g in read('water') if q.get('class') == 'river'), key=lambda g: g.area)
houses = box(-246, -1, -62, 40)
trees = [[round(g.x, 1), round(g.y, 1)] for q, g in read('land') if q.get('class') == 'tree' and g.geom_type == 'Point' and B.contains(g) and not houses.contains(g) and not river.contains(g)]
built = []
for q, g in read('building'):
    if houses.contains(g.centroid): continue
    for p in (g.geoms if g.geom_type == 'MultiPolygon' else [g]):
        if p.area < 25 or p.centroid.distance(river) > 420: continue
        h = q['height'] or (q['num_floors'] or 0) * 3.4 or (5 if p.area < 250 else 11); built.append(dict(h=round(float(h), 1), p=rnd(p.simplify(.6).exterior.coords[:-1])))
# the city's towers, from the same maps over a wider box: only their outlines, for the skyline
towers = []
for q, g in read('skyline'):
    p = max(g.geoms, key=lambda x: x.area) if g.geom_type == 'MultiPolygon' else g
    if p.area > 60 and p.centroid.distance(river) > 420 and q['height'] < 340: towers.append(dict(h=round(float(q['height']), 1), p=rnd(p.simplify(2.).exterior.coords[:-1])))
paths = []
for q, g in read('segment'):
    c = g.intersection(B)
    if q.get('subtype') == 'rail' or c.is_empty: continue
    w = {'footway': 2.4, 'steps': 2, 'cycleway': 3, 'pedestrian': 5, 'living_street': 7, 'unclassified': 7, 'service': 4.5}.get(q.get('class'), 11)
    for p in (c.geoms if hasattr(c, 'geoms') else [c]):
        if p.geom_type == 'LineString' and p.length > 4: s = p.simplify(.4).difference(river.buffer(.2)); paths += [dict(w=w, k=q.get('class'), p=rnd(l.coords)) for l in (s.geoms if hasattr(s, 'geoms') else [s]) if l.geom_type == 'LineString' and l.length > 3]
json.dump(dict(river=rnd(river.simplify(.4).exterior.coords[:-1]), trees=trees, built=built, towers=towers, paths=paths), open(OUT, 'w'), separators=(',', ':')); print(len(trees), 'trees', len(built), 'buildings', len(towers), 'towers', len(paths), 'paths')
