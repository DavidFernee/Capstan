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
HEDGE, ROSES, PANEL = 8, 9, 23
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
    quads.append((*a, *b, *c, *d, kind, *colour, *(0,) * (4 - len(colour))))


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

# the tracks inside: the steeple and training rings have a light rail of their own
for g in M['rings']:
    for r in g:
        line = shapely.segmentize(LineString(np.vstack([r, r[:1]])), 6.)
        c = np.array(line.coords)
        if Point(c[0]).distance(inside) > 0:
            continue
        d = np.gradient(c, axis=0)
        d /= np.maximum(np.hypot(*d.T), 1e-6)[:, None]
        rail_along(c, np.column_stack([-d[:, 1], d[:, 0]]) * .6)

stands, gates, people, fittings = [], [], [], {}
for line in open(sys.argv[2]):
    w = line.split()
    if w[0] == 'w':
        people.append([int(x) for x in w[1:]])
        continue
    many = fittings.setdefault(w[1], []) if w[0] == 'f' else stands if w[0] == 'q' else gates
    n = [int(x) for x in w[2 if w[0] == 'f' else 1:]]
    c = [x / 1000 for x in n[4:]]
    many.append((*c, n[0], *n[1:4], 0))
near = quads + stands

quads = []
own = [solid(p) for p in M['named'].values()] + [Point(-307, 15).buffer(62), Polygon([flat(225, 70), flat(410, 70), flat(410, 110), flat(225, 110)])]
own = shapely.union_all(own).buffer(1).union(course)
HOUSES = [(196, 178, 160), (164, 106, 82), (226, 221, 210), (188, 186, 180), (142, 92, 72), (212, 200, 176), (176, 190, 196), (204, 206, 194), (120, 124, 126), (178, 128, 98)]
ROOFS = [(146, 80, 60), (112, 104, 100), (92, 98, 104), (128, 88, 70), (168, 168, 164), (84, 82, 82), (150, 154, 156)]


def crate(x, y, wide, deep, y0, y1, kind, colour, u=(1., 0.)):
    """A box standing on the map, turned the way u runs."""
    u = np.array(u)
    v = np.array([-u[1], u[0]])
    c = [np.array([x, y]) + u * i * wide / 2 + v * j * deep / 2 for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for a, b in zip(c, c[1:] + c[:1]):
        four((a[0], y0, -a[1]), (b[0], y0, -b[1]), (b[0], y1, -b[1]), (a[0], y1, -a[1]), kind, colour)
    four(*[(p[0], y1, -p[1]) for p in c], kind, colour)


def house(s, h, paint, tile, style, close):
    """A house: walls, a hipped or gabled roof with eaves along its longer way, and close by a chimney, a verandah and a hedge. All but where it is and how big is supposed."""
    c = np.array(s.minimum_rotated_rectangle.exterior.coords[:-1])
    if np.hypot(*(c[1] - c[0])) < np.hypot(*(c[2] - c[1])):
        c = np.roll(c, -1, 0)
    if Polygon(c).exterior.is_ccw is False:
        c = c[::-1]
        if np.hypot(*(c[1] - c[0])) < np.hypot(*(c[2] - c[1])):
            c = np.roll(c, -1, 0)
    long_, deep = np.hypot(*(c[1] - c[0])), np.hypot(*(c[2] - c[1]))
    u, v, m = (c[1] - c[0]) / long_, (c[2] - c[1]) / deep, c.mean(0)
    walls = min(h, 3.1 if h < 6 else 6.0)
    at = lambda a, o, y: (m[0] + u[0] * a + v[0] * o, y, -(m[1] + u[1] * a + v[1] * o))
    A, O, up = long_ / 2, deep / 2, min(deep * .30, 3.4)
    for (a0, o0), (a1, o1) in (((-A, -O), (A, -O)), ((A, -O), (A, O)), ((A, O), (-A, O)), ((-A, O), (-A, -O))):
        four(at(a0, o0, 0), at(a1, o1, 0), at(a1, o1, walls), at(a0, o0, walls), HOUSE, (*paint, style))
    gable = style % 3 == 0
    e, k = .5, 0 if gable else min(O, A * .8)                 # eaves, and how far in the ridge stops
    r, y0 = walls + up, walls - .12
    E = A + e if not gable else A + .3
    for q in (-1, 1):
        four(at(-E * q, -(O + e) * q, y0), at(E * q, -(O + e) * q, y0), at((A - k + (.3 if gable else 0)) * q, 0, r), at(-(A - k + (.3 if gable else 0)) * q, 0, r), TILES, tile)
        if gable:
            four(at(A * q, -O * q, walls), at(A * q, O * q, walls), at(A * q, 0, r - .1), at(A * q, 0, r - .1), HOUSE, (*paint, 1))
        else:
            four(at(E * q, -(O + e) * q, y0), at(E * q, (O + e) * q, y0), at((A - k) * q, 0, r), at((A - k) * q, 0, r), TILES, tile)
        four(at(-E, (O + e) * q, y0 - .2), at(E, (O + e) * q, y0 - .2), at(E, (O + e) * q, y0), at(-E, (O + e) * q, y0), PAINT, (236, 234, 228))
        if not gable:
            four(at(E * q, -O - e, y0 - .2), at(E * q, O + e, y0 - .2), at(E * q, O + e, y0), at(E * q, -O - e, y0), PAINT, (236, 234, 228))
    if not close:
        return
    x = at(A * .45, O * .3, 0)
    crate(x[0], -x[2], .9, .6, walls, r + .9, PANEL, (150, 96, 74), u)
    if style % 2:                                              # a verandah: a low roof on posts along one side
        w = 2.2
        four(at(-A, -O - w, 2.45), at(A, -O - w, 2.45), at(A, -O, 2.95), at(-A, -O, 2.95), TILES, (180, 184, 184))
        for a in np.linspace(-A + .1, A - .1, max(3, int(long_ / 3) + 1)):
            p = at(a, -O - w + .1, 0)
            crate(p[0], -p[2], .1, .1, 0, 2.45, PAINT, (240, 238, 232), u)
    for q in (-1, 1):
        if rng.random() < .6:
            p = at(0, (O + rng.uniform(4, 6)) * q, 0)
            crate(p[0], -p[2], long_ * .8, .7, 0, rng.uniform(.8, 1.6), HEDGE, (60, 90, 45), u)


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
    paint, tile = HOUSES[rng.integers(len(HOUSES))], ROOFS[rng.integers(len(ROOFS))]
    style = int(rng.integers(256))                             # which windows, bricks or boards it has: the page's shader reads this
    kind = HOUSE if h < 25 else TOWER
    small = s.area < 420 and h < 9
    if small and s.minimum_rotated_rectangle.area < s.area * 1.5:
        house(s, h, paint, tile, style, off < 900)
        continue
    top = h + (.9 if off < 1400 else 0)                        # a low wall round a flat roof
    for a, b in zip(c, np.roll(c, -1, 0)):
        four((a[0], 0, -a[1]), (b[0], 0, -b[1]), (b[0], top, -b[1]), (a[0], top, -a[1]), kind, (*paint, style))
    for t in shapely.constrained_delaunay_triangles(Polygon(c)).geoms:
        a, b, d = t.exterior.coords[:3]
        four((a[0], h, -a[1]), (b[0], h, -b[1]), (d[0], h, -d[1]), (d[0], h, -d[1]), CONCRETE, (150, 149, 144))
    if s.area > 350 and off < 1700:                            # what stands on a big roof: plant, ducts, a lift's house
        for _ in range(int(min(8, 2 + s.area / 500))):
            x0, y0, x1, y1 = s.bounds
            at = Point(rng.uniform(x0, x1), rng.uniform(y0, y1))
            w = rng.uniform(1, 3.2)
            if s.buffer(-w * 1.5).contains(at):
                crate(at.x, at.y, w, w * rng.uniform(.6, 1.4), h, h + rng.uniform(1.2, 3.), STEEL, (176, 178, 176))
for h, p in M['towers']:
    s = solid(p)
    if s.is_empty:
        continue
    c = np.array(s.minimum_rotated_rectangle.exterior.coords[:-1])
    style = int(rng.integers(256))
    paint = [(150, 164, 176), (186, 188, 186), (120, 136, 150), (200, 196, 188), (98, 116, 134)][rng.integers(5)]
    for a, b in zip(c, np.roll(c, -1, 0)):
        four((a[0], 0, -a[1]), (b[0], 0, -b[1]), (b[0], h, -b[1]), (a[0], h, -a[1]), TOWER, (*paint, style))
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
    o['c'][:, :, 3] = q[:, None, 16]
    o['u'][:, 1, 0] = o['u'][:, 2, 0] = np.minimum(long_ * 50, 32000)
    o['u'][:, 2, 1] = o['u'][:, 3, 1] = np.minimum(high * 50, 32000)
    i = np.arange(len(q))[:, None] * 4 + np.array([0, 1, 2, 0, 2, 3])
    flat_ = np.all(np.isclose(p[:, 2], p[:, 3]), axis=1)
    i = np.concatenate([i[~flat_], i[flat_]])
    return o.tobytes(), i.astype('<u4').tobytes()


# ---- what grows ----
# Where trees are is from the map, and along streets, gardens and the river it is supposed, as is what kind each is.
PLANE, GUM, CYPRESS, SHRUB = range(4)
trees, stood = [], {k: [] for k in ('car', 'umbrella', 'lamp', 'kiosk', 'carriage')}
clear = shapely.union_all([own, solid([flat(-230, 28), flat(470, 28), flat(470, 72), flat(-230, 72)]), course]).buffer(3)
centre = Point(-20, -230)
built = shapely.union_all([solid(p).buffer(1.5) for _, p in M['buildings'] if len(p) > 3])
wet = shapely.union_all([solid(w) for w in M['water']]).buffer(1)
streets = shapely.union_all([LineString(line).buffer(w / 2 + .3) for kind, w, line in M['roads'] if len(line) > 1 and kind not in ('footway', 'path', 'steps', 'cycleway')])
for g in (clear, built, wet, streets, inside):
    shapely.prepare(g)


def plant(x, y, high, kind, streets_too=False):
    p = Point(x, y)
    if clear.contains(p) or built.contains(p) or wet.contains(p) or inside.contains(p) or (not streets_too and streets.contains(p)):
        return
    trees.append((x, -y, high, kind))


for x, y in M['trees']:
    plant(x, y, rng.uniform(7, 15), GUM if rng.random() < .45 else PLANE, True)
for w in M['woods']:
    s = solid(w)
    if s.is_empty or s.distance(centre) > 1900:
        continue
    x0, y0, x1, y1 = s.bounds
    for _ in range(int((x1 - x0) * (y1 - y0) / 80)):
        p = Point(rng.uniform(x0, x1), rng.uniform(y0, y1))
        if s.contains(p):
            plant(p.x, p.y, rng.uniform(6, 15), GUM if rng.random() < .8 else SHRUB)
for w in M['water']:                                           # river red gums and scrub along the banks
    s = solid(w)
    if s.area < 20000 or s.distance(centre) > 1500:
        continue
    bank = s.buffer(6).exterior
    for d in np.arange(0, bank.length, 7.):
        p = bank.interpolate(d + rng.uniform(-3, 3))
        if p.distance(centre) < 1700 and rng.random() < .62:
            kind = GUM if rng.random() < .55 else SHRUB
            plant(p.x + rng.uniform(-4, 4), p.y + rng.uniform(-4, 4), rng.uniform(8, 17) if kind == GUM else rng.uniform(2, 4), kind)
PAINTS = [(.80, .80, .79)] * 5 + [(.42, .43, .45)] * 3 + [(.035, .036, .04)] * 3 + [(.16, .17, .18)] * 3 + [(.30, .02, .02), (.03, .07, .22), (.05, .12, .20), (.45, .42, .34), (.02, .10, .06), (.50, .10, .02)]

# which of cars.bin's vehicles, in its order: hatch, sedan, three sizes of SUV, wagon, dual-cab, van, tray ute, truck, two buses, ambulance, police van and police car
PARKS, GOES = ([.18, .21, .15, .17, .05, .08, .12, .03, .01, 0, 0, 0, 0, 0, 0], [.15, .17, .12, .15, .05, .08, .12, .05, .02, .03, .025, .015, .005, .005, .01])
parked = {}


def park(p, way, chance, going=False):
    if rng.random() > chance or course.contains(Point(p)) or own.contains(Point(p)):
        return
    here = int(p[0] // 3), int(p[1] // 3)
    if built.contains(Point(p)) or any(np.hypot(*(p - q)) < 2.55 for i in (-1, 0, 1) for j in (-1, 0, 1) for q in parked.get((here[0] + i, here[1] + j), ())):
        return                                                 # two do not stand in one place
    parked.setdefault(here, []).append(p)
    if rng.random() < .5:
        way = way + np.pi
    which = int(rng.choice(15, p=GOES if going else PARKS))
    paint = PAINTS[rng.integers(len(PAINTS))]
    if which in (7, 9, 10, 11) and rng.random() < .8:
        paint = PAINTS[0]
    stood['car'].append((p[0], 0, -p[1], way, *paint, which))


for kind, w, line in M['roads']:
    if len(line) < 2 or kind in ('rail', 'footway', 'path', 'steps', 'cycleway', 'pedestrian', 'bridleway'):
        continue
    line = LineString(line)
    if line.distance(centre) > 1150:
        continue
    aisle = kind == 'service' and line.length > 45
    for d in np.arange(3, line.length - 3, 2.7 if aisle else 6.5):
        a, b = np.array(line.interpolate(d).coords[0]), np.array(line.interpolate(d + .5).coords[0])
        t = (b - a) / max(np.hypot(*(b - a)), 1e-6)
        n = np.array([-t[1], t[0]])
        way = np.arctan2(-t[1], t[0])
        for q in (-1, 1):
            if aisle:
                park(a + n * q * 5.4, way + np.pi / 2, .42)
            elif kind in ('residential', 'living_street', 'unclassified', 'tertiary'):
                park(a + n * q * (w / 2 - 1.1), way, .36)
            elif rng.random() < .12:                           # going along
                park(a + n * q * w / 5, way, 1., True)
        if not aisle and int(d / 6.5) % 2 == 0:
            for q in (-1, 1):
                if rng.random() < .62:
                    p = a + n * q * (w / 2 + rng.uniform(1.6, 2.4))
                    plant(*p, rng.uniform(5, 11), rng.choice([PLANE, GUM, CYPRESS, SHRUB], p=[.55, .27, .06, .12]))
        if not aisle and int(d / 6.5) % 6 == 0:
            p = a + n * (w / 2 + 1.)
            stood['lamp'].append((p[0], 0, -p[1], way + np.pi / 2, 0, 0, 0, 0))
for h, p in M['buildings']:                                    # gardens
    s = solid(p)
    if not s.is_empty and h < 9 and 40 < s.area < 420 and rng.random() < .62:
        q = s.buffer(4).exterior
        p = q.interpolate(rng.uniform(0, q.length))
        kind = rng.choice([PLANE, GUM, CYPRESS, SHRUB], p=[.30, .2, .14, .36])
        plant(p.x, p.y, rng.uniform(1.6, 3.4) if kind == SHRUB else rng.uniform(5, 10), kind)
# elms and planes behind the lawn and about the mounting yard, where the map has the lawn but not its trees: supposed
for a in np.arange(232, 440, 14):
    trees.append((*(np.array(flat(a, 68)) * (1, -1)), rng.uniform(9, 13), PLANE))
for a in np.arange(-20, 470, 11):                              # a second row behind the tents, and low shrubs between
    trees.append((*(np.array(flat(a, 108 + rng.uniform(-3, 3))) * (1, -1)), rng.uniform(9, 15), PLANE)) if a > 215 else None
for a in np.arange(-280, 430, 24):                             # trees in the middle of the course, back from the rail, low enough to see over
    for o in (-78, -96):
        p = flat(a + rng.uniform(-6, 6), o + rng.uniform(-4, 4))
        if inside.buffer(-20).contains(Point(p)):
            trees.append((p[0], -p[1], rng.uniform(1.4, 3.), SHRUB))

# ---- what is set about on the lawns ----
SHADES = [(.42, .05, .20), (.05, .16, .36), (.72, .42, .08), (.04, .22, .12), (.62, .24, .36), (.30, .10, .38)]
taken = []
flat_way = np.arctan2(-u[1], u[0])
for a0, a1, o0, o1, shade in ((-140, 10, 46, 52, 0), (22, 58, 62, 78, 1), (62, 186, 66, 79, 2), (222, 425, 55, 65, 4)):
    for a in np.arange(a0, a1, 5.2):
        for o in np.arange(o0, o1, 5.):
            p = flat(a + rng.uniform(-.9, .9), o + rng.uniform(-.9, .9))
            if rng.random() < .74 and not own.contains(Point(p)):
                c = SHADES[(shade + int(a // 40)) % len(SHADES)]
                stood['umbrella'].append((p[0], 0, -p[1], rng.uniform(0, 6.28), *c, 0))
                taken.append(p)
for i, a in enumerate((-120, -84, 36, 196, 212, 244, 296, 348, 400)):
    p = flat(a, 60 if a < 0 else 84 if a < 60 else 66)
    if not own.contains(Point(p)):
        stood['kiosk'].append((p[0], 0, -p[1], np.arctan2(u[1], -u[0]), *SHADES[i % 6], 0))
        taken.append(p)
# a train standing behind the grandstand, seven carriages of it
line = min((LineString(r[2]) for r in M['roads'] if r[0] == 'rail' and LineString(r[2]).length > 200), key=lambda g: g.distance(Point(-420, 60)))
for i in range(7):
    a, b = (np.array(line.interpolate(12 + i * 24.4 + d).coords[0]) for d in (0, 1))
    if 24 + i * 24.4 < line.length:
        stood['carriage'].append((a[0], .15, -a[1], np.arctan2(-(b - a)[1], (b - a)[0]), .05, .16, .34, 0))
print({k: len(v) for k, v in stood.items()}, np.bincount([int(t[3]) for t in trees]))
if taken:                                                      # nobody stands in a table
    from scipy.spatial import cKDTree
    n = np.array(people, float)
    d, _ = cKDTree(np.array(taken) * (1, -1)).query(n[:, [0, 2]] / 1000)
    people = n[(d > 1.35) | (n[:, 1] > 500)].tolist()
    for x, y in taken:                                         # and somebody sits at most of them
        for k in range(4):
            if rng.random() < .5:
                t = rng.uniform(0, 6.28)
                people.append([(x + 1.25 * np.cos(t)) * 1000, 0, (-y + 1.25 * np.sin(t)) * 1000, (np.degrees(t) + 180) % 360, 1])
people = np.array(people, float)
who = np.column_stack([people[:, 0] / 1000, people[:, 1] / 1000, people[:, 2] / 1000, people[:, 3] + 1000 * people[:, 4]]).astype('<f4')
index, blob = dict(M_=0), b''
for name, data in (('ground', ground.tobytes()), *zip(('near', 'near_i'), mesh(near)), *zip(('far', 'far_i'), mesh(far)), *zip(('gates', 'gates_i'), mesh(gates)),
                   *[(f'{k}{i}', d) for k in fittings for i, d in zip(('', '_i'), mesh(fittings[k]))], *[(f'at_{k}', np.array(v, '<f4').tobytes()) for k, v in stood.items()],
                   ('trees', np.array(trees, '<f4').tobytes()), ('crowd', who.tobytes()), ('path', np.column_stack([path[:, 0], -path[:, 1]]).astype('<f4').tobytes())):
    index[name] = [len(blob), len(data)]
    blob += data
del index['M_']
index.update(before=M['before'], lap=M['lap'], behind=M['behind'], step=M['step'], distance=M['distance'], post=[post[0], -post[1]], run=[u[0], -u[1]], out=[side[0], -side[1]])
top = json.dumps(index, separators=(',', ':')).encode()
top += b' ' * (-(len(top) + 1) % 4) + b'\n'
open(sys.argv[3], 'wb').write(top + blob)
print(len(top) + len(blob), {k: v[1] for k, v in index.items() if isinstance(v, list) and len(v) == 2 and k not in ('post', 'run', 'out')}, len(trees), 'trees', len(people), 'people')
