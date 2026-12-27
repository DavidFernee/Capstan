#!/usr/bin/env python3
"""Flemington and what stands round it, cut from Overture's open maps.   site.py FOLDER_OF_PARQUET OUT.json RAIL.csv
Metres; x east, y north, from 144.9120 E 37.7885 S.
The folder holds building, water, land, land_use and segment .parquet for 144.895 to 144.930 E and 37.800 to 37.775 S,
and skyline.parquet: buildings over 38 m from 144.932 to 144.985 E and 37.832 to 37.796 S.
RAIL.csv is for the race: how sharply the rail turns every ten metres from the barrier, in millionths of one over a metre."""
import json
import sys

import numpy as np
import pyarrow.parquet as pq
import shapely
from pyproj import Transformer
from shapely.geometry import Point, Polygon

FOLDER, OUT, RAIL = sys.argv[1:4]
DISTANCE = 3200
STEP = 4
MAP = Transformer.from_crs(4326, 32755, always_xy=True)
EAST, NORTH = MAP.transform(144.9120, -37.7885)
POST_X = -444.0          # the winning post, off the lawn's end of the grandstand: the 1,200 m chute then ends 1,200 m before it


def to_metres(p):
    e, n = MAP.transform(p[:, 0], p[:, 1])
    return np.column_stack([e - EAST, n - NORTH]) / .9996


def read(name):
    table = pq.read_table(f'{FOLDER}/{name}.parquet')
    shapes = shapely.transform(shapely.from_wkb(table['geometry'].to_numpy(zero_copy_only=False)), to_metres)
    return list(zip(table.drop(['geometry']).to_pylist(), shapes))


def rounded(line, places=1):
    return [[round(float(x), places), round(float(y), places)] for x, y in line]


def along(line, step):
    """The same line with a corner every `step` metres."""
    line = np.asarray(line, float)
    far = np.r_[0, np.cumsum(np.hypot(*np.diff(line, axis=0).T))]
    at = np.arange(0, far[-1], step)
    return np.column_stack([np.interp(at, far, line[:, 0]), np.interp(at, far, line[:, 1])])


def turned_smoothly(ring, reach):
    """A drawn ring has corners; a rail does not. Its headings are averaged over `reach` metres and it is walked again."""
    p = along(np.vstack([ring, ring[:1]]), 1.)
    n = len(p)
    heading = np.unwrap(np.arctan2(*(np.roll(p, -1, 0) - p).T[::-1]))
    whole = 2 * np.pi * np.sign(heading[-1] - heading[0])
    k = np.hanning(int(reach) | 1)
    k /= k.sum()
    heading = np.convolve(np.r_[heading[-reach:] - whole, heading, heading[:reach] + whole], k, 'same')[reach:-reach]
    turn = np.diff(np.r_[heading, heading[0] + whole])
    step = np.column_stack([np.cos(heading), np.sin(heading)])
    q = np.vstack([p[0], p[0] + np.cumsum(step, 0)[:-1]])
    gap = q[-1] + step[-1] - q[0]
    return q - gap * (np.arange(n) / n)[:, None], turn


ground = read('land_use')
rings = [g for q, g in ground if q['class'] == 'track' and g.geom_type == 'Polygon' and g.area > 2e4]
course = max(rings, key=lambda g: g.area)
rail = np.array(course.interiors[0].coords)[:-1]
if Polygon(rail).exterior.is_ccw is False:
    rail = rail[::-1]                                       # they race with the rail on their left
smooth, turn = turned_smoothly(rail, 45)
post = int(np.argmin(np.hypot(smooth[:, 0] - POST_X, smooth[:, 1] + 151.3)))
smooth, turn = np.roll(smooth, -post, 0), np.roll(turn, -post)
lap = len(smooth)
straight = (smooth[lap - 60] - smooth[lap - 260]) / 200.     # which way the straight runs
straight /= np.hypot(*straight)
before = DISTANCE - lap                                      # how far up the chute the barrier stands
path, bend = [], []
for s in range(-60, DISTANCE + 700, 1):
    if s < before:
        path.append(smooth[0] + straight * (s - before))
        bend.append(0.)
    else:
        path.append(smooth[(s - before) % lap])
        bend.append(turn[(s - before) % lap])
path, bend = np.array(path), np.array(bend)
open(RAIL, 'w').write('\n'.join(str(int(round(1e6 * bend[60 + s:70 + s].mean()))) for s in range(0, DISTANCE + 600, 10)) + '\n')

everything = Point(-20, -230).buffer(2200)
near = Point(-20, -230).buffer(1250)
own = {'stand': Point(-502, -53), 'club': Point(-307, 18), 'stalls': Point(-150, 50)}
buildings, named = [], {}
for q, g in read('building'):
    for p in getattr(g, 'geoms', [g]):
        if p.area < 40 or not everything.contains(p.centroid):
            continue
        mine = [k for k, at in own.items() if p.distance(at) < 25 and p.area > 2500]
        if mine:
            named[mine[0]] = rounded(p.simplify(.3).exterior.coords[:-1])
            continue
        h = q['height'] or (q['num_floors'] or 0) * 3.3 or (4.8 if p.area < 300 else 8.)
        if near.contains(p.centroid) or p.area > 250:
            buildings.append([round(float(h), 1), rounded(p.simplify(.8).exterior.coords[:-1])])
towers = []
for q, g in read('skyline'):
    p = max(getattr(g, 'geoms', [g]), key=lambda x: x.area)
    if p.area > 150 and q['height'] < 340:
        towers.append([round(float(q['height'])), rounded(p.simplify(4.).exterior.coords[:-1], 0)])
water = [rounded(p.simplify(1.).exterior.coords[:-1]) for q, g in read('water') for c in [g.intersection(everything.buffer(1000))] for p in getattr(c, 'geoms', [c]) if p.geom_type == 'Polygon' and p.area > 300]
trees = [[round(g.x), round(g.y)] for q, g in read('land') if q['class'] == 'tree' and g.geom_type == 'Point' and everything.contains(g)]
woods = [rounded(p.simplify(2.).exterior.coords[:-1]) for q, g in read('land') for p in getattr(g, 'geoms', [g]) if q['subtype'] == 'forest' and p.geom_type == 'Polygon' and p.area > 100]
grass = [rounded(p.simplify(1.).exterior.coords[:-1]) for q, g in ground for p in getattr(g, 'geoms', [g])
         if q['class'] in ('grass', 'park', 'garden', 'pitch', 'recreation_ground') and p.geom_type == 'Polygon' and p.area > 60 and near.contains(p.centroid)]
WIDE = {'footway': 2.5, 'path': 2, 'cycleway': 3, 'steps': 2, 'service': 5, 'residential': 8, 'tertiary': 11, 'secondary': 14, 'primary': 16, 'trunk': 16, 'bridleway': 4}
roads = []
for q, g in read('segment'):
    c = g.intersection(near)
    for p in getattr(c, 'geoms', [c]):
        if p.geom_type == 'LineString' and p.length > 5:
            kind = 'rail' if q['subtype'] == 'rail' else q['class']
            roads.append([kind, 3.2 if kind == 'rail' else WIDE.get(kind, 5), rounded(p.simplify(.8).coords)])
others = sorted((g for g in rings if g is not course), key=lambda g: -g.area)[:2]
out = dict(distance=DISTANCE, lap=lap, before=before, step=STEP, behind=60,
           path=rounded(path[::STEP], 2), rail=rounded(smooth[::STEP], 2),
           outside=rounded(course.exterior.coords[:-1]),
           rings=[[rounded(r.coords[:-1]) for r in (g.exterior, *g.interiors)] for g in others],
           named=named, buildings=buildings, towers=towers, water=water, trees=trees, woods=woods, grass=grass, roads=roads,
           parade=[rounded(g.exterior.coords[:-1]) for q, g in ground if (q.get('names') or {}).get('primary') in ('Parade Ring', 'Mounting Yard') for g in getattr(g, 'geoms', [g])])
json.dump(out, open(OUT, 'w'), separators=(',', ':'))
print('lap', lap, 'start', path[60], 'straight', straight, 'sharpest', 1 / bend.max())
print({k: len(v) for k, v in out.items() if hasattr(v, '__len__')})
