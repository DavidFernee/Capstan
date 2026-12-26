#!/usr/bin/env python3
"""Flemington as the page reads it: the ground, everything built, where the trees are and where the crowd is.   course.py flemington.json COURSE.txt OUT.bin
COURSE.txt is what programs/course_down prints; flemington.json is from site.py. Metres: x east, y up, z south.
OUT: a line of JSON, then the lists it names. Needs numpy and shapely."""
import json
import sys

import numpy as np
import shapely
from shapely.geometry import LineString, MultiPolygon, Point, Polygon

M = json.load(open(sys.argv[1]))
CITY, PARK, ROAD, WATER, INFIELD, SAND, TURF, LAWN, PAVED, BALLAST = range(10)
PAINT, CONCRETE, GLASS, SEATS, STEEL, RAIL, HOUSE, TILES, TOWER = 1, 2, 3, 4, 6, 13, 20, 21, 22
rng = np.random.default_rng(3200)

# ---- the ground, laid one sheet on another ----
sheets = []


def sheet(shape, kind, uv=None):
    for p in getattr(shape, 'geoms', [shape]):
        if p.geom_type != 'Polygon' or p.area < .5:
            continue
        t = shapely.constrained_delaunay_triangles(p)
        c = np.array([g.exterior.coords[:3] for g in t.geoms]).reshape(-1, 2)
        sheets.append(np.column_stack([c[:, 0], -c[:, 1], c[:, 0], -c[:, 1], np.full(len(c), kind)]))


def solid(p):
    return Polygon(p).buffer(0)


rail = np.array(M['rail'])
ring = np.vstack([rail, rail[:1]])
inside = solid(rail)
course = solid(M['outside'])
path = np.array(M['path'])
post = rail[0]
u = path[100] - path[60]
u /= np.hypot(*u)                                     # the way they run up the straight
side = np.array([u[1], -u[0]])                        # to their right: the crowd's side
flat = lambda a, o: tuple(post - u * a + side * o)    # so far back from the post, so far out from the rail

everywhere = Point(-20, -230).buffer(5200, 24)
sheet(everywhere, CITY)
sheet(solid([flat(-260, 28), flat(470, 28), flat(560, 330), flat(-60, 330), flat(-330, 180)]), PAVED)
for g in M['grass']:
    p = solid(g)
    if p.is_empty:
        continue
    c = np.array(p.centroid.coords[0]) - post
    a, o = -c @ u, c @ side
    sheet(p.difference(course), LAWN if -330 < a < 500 and 25 < o < 170 else PARK)
sheet(solid([flat(-215, 34.5), flat(430, 34.5), flat(430, 62), flat(215, 66), flat(190, 80), flat(60, 80), flat(20, 66), flat(-150, 44)]), LAWN)
for w in M['water']:
    sheet(solid(w), WATER)
wide = {}
for kind, w, line in M['roads']:
    if len(line) > 1:
        wide.setdefault(BALLAST if kind == 'rail' else SAND if kind in ('bridleway', 'path') else PAVED if kind in ('footway', 'pedestrian', 'steps', 'cycleway') else ROAD, []).append(LineString(line).buffer(w / 2, 2, cap_style='flat'))
keep_off = course.union(inside).buffer(1)
for kind in (PAVED, SAND, ROAD, BALLAST):
    sheet(shapely.union_all(wide.get(kind, [])).difference(keep_off), kind)
sheet(course.union(inside).buffer(2.5), PARK)
sheet(inside, INFIELD)
for i, r in enumerate(M['rings']):
    p = Polygon(r[0], r[1:]).buffer(0)
    sheet(p, SAND if i == 1 else LAWN)
sheet(course, TURF)


def ribbon(line, right, widths, begin):
    """The track itself, a strip with its own measure: along it, and out from the rail."""
    line, right = np.asarray(line), np.asarray(right)
    n = len(line)
    at = begin + np.arange(n) * M['step']
    a, b = line, line + right * widths[:, None]
    q = lambda k, p, d: np.column_stack([p[:, 0], -p[:, 1], at[k], d, np.full(len(p), TURF)])
    i = np.arange(n - 1)
    nil = np.zeros(n)
    A, B = q(slice(None), a, nil), q(slice(None), b, widths)
    sheets.append(np.stack([A[i], B[i], A[i + 1], B[i], B[i + 1], A[i + 1]], 1).reshape(-1, 5))


step = np.roll(ring[:-1], -1, 0) - np.roll(ring[:-1], 1, 0)
step /= np.hypot(*step.T)[:, None]
right = np.column_stack([step[:, 1], -step[:, 0]])
edge = shapely.union_all([course, inside]).exterior
reach = []
for p, r in zip(rail, right):
    hit = LineString([p + r * 5, p + r * 34]).intersection(edge)
    far = [np.hypot(*(np.array(g.coords[0]) - p)) for g in getattr(hit, 'geoms', [hit]) if not g.is_empty]
    reach.append(min(far) if far else 31.)
reach = np.array(reach)
again = np.r_[np.arange(len(rail)), 0]
ribbon(rail[again], right[again], reach[again], M['before'])
chute = np.arange(-60, M['before'] - 100, M['step'])
ribbon([flat(M['before'] - s, 0) for s in chute], [side] * len(chute), np.full(len(chute), 30.), -60)
ground = np.concatenate(sheets).astype('<f4')

# ---- what is built ----
quads = []                                            # each: four corners, then what of, and a colour


def four(a, b, c, d, kind, colour):
    quads.append((*a, *b, *c, *d, kind, *colour))


def rail_along(line, inward, every=1):
    """A running rail: a white tube carried on posts that lean out from under it."""
    n = len(line)
    for i in range(n - 1):
        a, b = line[i], line[i + 1]
        for (o0, y0), (o1, y1) in (((-.05, 1.16), (.05, 1.16)), ((.05, 1.16), (.05, 1.03)), ((-.05, 1.03), (-.05, 1.16))):
            four((a[0] + inward[i][0] * o0, y0, -a[1] - inward[i][1] * o0), (b[0] + inward[i + 1][0] * o0, y0, -b[1] - inward[i + 1][1] * o0),
                 (b[0] + inward[i + 1][0] * o1, y1, -b[1] - inward[i + 1][1] * o1), (a[0] + inward[i][0] * o1, y1, -a[1] - inward[i][1] * o1), RAIL, (240, 240, 236))
        w = inward[i]
        t = np.array([w[1], -w[0]]) * .035
        lean = [(.0, 1.08), (.42, .86), (.5, 0.)]
        for (o0, y0), (o1, y1) in zip(lean, lean[1:]):
            p, q = a + w * o0, a + w * o1
            four((p[0] - t[0], y0, -p[1] + t[1]), (p[0] + t[0], y0, -p[1] - t[1]), (q[0] + t[0], y1, -q[1] - t[1]), (q[0] - t[0], y1, -q[1] + t[1]), RAIL, (236, 236, 232))
            four((p[0] - w[0] * .035, y0, -p[1] + w[1] * .035), (p[0] + w[0] * .035, y0, -p[1] - w[1] * .035), (q[0] + w[0] * .035, y1, -q[1] - w[1] * .035), (q[0] - w[0] * .035, y1, -q[1] + w[1] * .035), RAIL, (236, 236, 232))


rail_along(rail[again], -right[again])
start = [flat(M['before'] - s, -.0) for s in np.arange(-60, M['before'] - 540, 4)]
rail_along(np.array(start), np.array([-side] * len(start)))
outer = [p + r * (w - .4) for p, r, w in zip(rail, right, reach)]
keep = [i for i in range(len(rail)) if reach[i] < 33]
run = []
for i in keep + [10**9]:
    if run and i != run[-1] + 1:
        if len(run) > 3:
            rail_along(np.array([outer[k] for k in run]), right[run])
        run = []
    run.append(i)
top = [flat(M['before'] - s, 30.) for s in np.arange(-60, M['before'] - 440, 4)]
rail_along(np.array(top), np.array([side] * len(top)))

stands, gates, people = [], [], []
for line in open(sys.argv[2]):
    w = line.split()
    if w[0] == 'w':
        people.append([int(x) for x in w[1:]])
        continue
    n = [int(x) for x in w[1:]]
    c = [x / 1000 for x in n[4:]]
    (stands if w[0] == 'q' else gates).append((*c, n[0], *n[1:4]))
near = quads + stands

quads = []
own = [solid(p) for p in M['named'].values()] + [Point(-307, 15).buffer(62), Polygon([flat(225, 70), flat(410, 70), flat(410, 110), flat(225, 110)])]
own = shapely.union_all(own).buffer(1).union(course)
HOUSES = [(196, 178, 160), (170, 120, 96), (222, 216, 204), (188, 186, 180), (150, 104, 84), (208, 196, 170)]
ROOFS = [(150, 78, 58), (112, 104, 100), (92, 98, 104), (134, 90, 70), (170, 166, 160)]
for h, p in M['buildings']:
    s = solid(p)
    if s.is_empty or s.geom_type != 'Polygon' or s.intersects(own):
        continue
    off = s.distance(Point(-20, -230))
    if off > 1000 and s.area < 140 and rng.random() < .35:
        continue
    if off > 700:
        s = s.simplify(2.5) if s.area > 500 else s.minimum_rotated_rectangle
    c = np.array(s.exterior.coords[:-1])
    if Polygon(c).exterior.is_ccw is False:
        c = c[::-1]
    paint, tile = HOUSES[rng.integers(6)], ROOFS[rng.integers(5)]
    for a, b in zip(c, np.roll(c, -1, 0)):
        four((a[0], 0, -a[1]), (b[0], 0, -b[1]), (b[0], h, -b[1]), (a[0], h, -a[1]), HOUSE if h < 25 else TOWER, paint)
    if s.area < 420 and h < 9:
        m = c.mean(0)
        e = (c - m) * 1.06 + m
        for a, b in zip(e, np.roll(e, -1, 0)):
            four((a[0], h, -a[1]), (b[0], h, -b[1]), (m[0], h + 2.4, -m[1]), (m[0], h + 2.4, -m[1]), TILES, tile)
    else:
        for t in shapely.constrained_delaunay_triangles(Polygon(c)).geoms:
            a, b, d = t.exterior.coords[:3]
            four((a[0], h, -a[1]), (b[0], h, -b[1]), (d[0], h, -d[1]), (d[0], h, -d[1]), CONCRETE, (176, 174, 168))
for h, p in M['towers']:
    s = solid(p)
    if s.is_empty:
        continue
    c = np.array(s.minimum_rotated_rectangle.exterior.coords[:-1])
    paint = [(150, 164, 176), (186, 188, 186), (120, 136, 150), (200, 196, 188), (98, 116, 134)][rng.integers(5)]
    for a, b in zip(c, np.roll(c, -1, 0)):
        four((a[0], 0, -a[1]), (b[0], 0, -b[1]), (b[0], h, -b[1]), (a[0], h, -a[1]), TOWER, paint)
    four(*[(x, h, -y) for x, y in c], CONCRETE, paint)
far = quads


def mesh(quads):
    """Two triangles to a piece, each corner 24 bytes: place, slope, what of, colour, and where on the piece it is in 1/50 metre."""
    q = np.array(quads, float)
    p = q[:, :12].reshape(-1, 4, 3)
    n = np.cross(p[:, 2] - p[:, 0], p[:, 3] - p[:, 1])
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
    long_ = np.linalg.norm(p[:, 1] - p[:, 0], axis=1)
    high = np.linalg.norm(p[:, 3] - p[:, 0], axis=1)
    o = np.zeros((len(q), 4), np.dtype([('p', '<f4', 3), ('n', 'i1', 3), ('k', 'u1'), ('c', 'u1', 4), ('u', '<i2', 2)]))
    o['p'] = p
    o['n'] = np.round(n * 127)[:, None]
    o['k'] = q[:, 12:13]
    o['c'][:, :, :3] = q[:, None, 13:16]
    o['u'][:, 1, 0] = o['u'][:, 2, 0] = np.minimum(long_ * 50, 32000)
    o['u'][:, 2, 1] = o['u'][:, 3, 1] = np.minimum(high * 50, 32000)
    i = np.arange(len(q))[:, None] * 4 + np.array([0, 1, 2, 0, 2, 3])
    flat_ = np.all(np.isclose(p[:, 2], p[:, 3]), axis=1)
    i = np.concatenate([i[~flat_], i[flat_]])
    return o.tobytes(), i.astype('<u4').tobytes()


# ---- what grows ----
trees = []
clear = shapely.union_all([own, solid([flat(-230, 28), flat(470, 28), flat(470, 72), flat(-230, 72)]), course]).buffer(3)
shapely.prepare(clear)
for x, y in M['trees']:
    if not clear.contains(Point(x, y)):
        trees.append((x, -y, rng.uniform(7, 15)))
for w in M['woods']:
    s = solid(w)
    if s.is_empty or s.distance(Point(-20, -230)) > 1900:
        continue
    x0, y0, x1, y1 = s.bounds
    for _ in range(int((x1 - x0) * (y1 - y0) / 90)):
        p = Point(rng.uniform(x0, x1), rng.uniform(y0, y1))
        if s.contains(p) and not clear.contains(p):
            trees.append((p.x, -p.y, rng.uniform(6, 13)))
# elms and planes behind the lawn and about the mounting yard, where the map has the lawn but not its trees: supposed
for a in np.arange(232, 440, 14):
    x, y = flat(a, 68)
    trees.append((x, -y, rng.uniform(9, 13)))
people = np.array(people, float)
who = np.column_stack([people[:, 0] / 1000, people[:, 1] / 1000, people[:, 2] / 1000, people[:, 3] + 1000 * people[:, 4]]).astype('<f4')
index, blob = dict(M_=0), b''
for name, data in (('ground', ground.tobytes()), *zip(('near', 'near_i'), mesh(near)), *zip(('far', 'far_i'), mesh(far)), *zip(('gates', 'gates_i'), mesh(gates)),
                   ('trees', np.array(trees, '<f4').tobytes()), ('crowd', who.tobytes()), ('path', np.column_stack([path[:, 0], -path[:, 1]]).astype('<f4').tobytes())):
    index[name] = [len(blob), len(data)]
    blob += data
del index['M_']
index.update(before=M['before'], lap=M['lap'], behind=M['behind'], step=M['step'], distance=M['distance'], post=[post[0], -post[1]], run=[u[0], -u[1]], out=[side[0], -side[1]])
top = json.dumps(index, separators=(',', ':')).encode()
top += b' ' * (-(len(top) + 1) % 4) + b'\n'
open(sys.argv[3], 'wb').write(top + blob)
print(len(top) + len(blob), {k: v[1] for k, v in index.items() if isinstance(v, list) and len(v) == 2 and k not in ('post', 'run', 'out')}, len(trees), 'trees', len(people), 'people')
