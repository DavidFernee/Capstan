#!/usr/bin/env python3
"""The page's world: ground, river bank, boathouses, bridge, city and boats in one file.   pack.py SITE.json HOUSES.txt BOATS.txt BRIDGE.txt LANDMARKS.npz OUT.bin
SITE from site.py; HOUSES and BOATS from programs/houses_down and boats_down; BRIDGE from keel-twin's Princes Bridge, a triangle to a line; LANDMARKS from landmarks.py. Needs numpy, scipy, shapely.
OUT is a line of JSON, spaces to a multiple of four, then the numbers: for each mesh its corners (three floats, a slope of four signed bytes, a colour of three bytes and what it is made of) and its triangles."""
import json, sys
import numpy as np, shapely
from scipy.spatial import Delaunay
from shapely.geometry import Polygon, LineString, box
SITE, HOUSES, BOATS, BRIDGE, MARKS, OUT = sys.argv[1:7]; site = json.load(open(SITE)); river = Polygon(site['river'])
GRASS, WALL, PATH, CITY, STONE, IRON = 20, 21, 22, 23, 24, 25                             # what the shader is told, after lib/timbers' own
HIGH = 2.5                                                                                 # supposed: metres from the water to the boathouses' floors
def up(p): d = shapely.distance(shapely.points(p), river); t = np.clip((d - 1.5) / 13, 0, 1); return .55 + (HIGH - .55) * t * t * (3 - 2 * t)
rgb = lambda c: [(c >> 16) & 255, (c >> 8) & 255, c & 255]
class Mesh:
    def __init__(s): s.p, s.n, s.c, s.f, s.k = [], [], [], [], 0
    def add(s, p, n, c, f): p = np.asarray(p, float).reshape(-1, 3); s.p.append(p); s.n.append(np.broadcast_to(n, p.shape)); s.c.append(np.broadcast_to(np.asarray(c, np.uint8), (len(p), 4))); s.f.append(np.asarray(f, int).reshape(-1, 3) + s.k); s.k += len(p)
    def faces(s, q, c):                                                                    # q: faces of four corners, c: a colour and a stuff for each
        q = np.asarray(q, float); a = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); b = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 0]); n = a + b; l = np.linalg.norm(n, axis=1); ok = l > 1e-9; q, n, c = q[ok], n[ok] / l[ok, None], np.asarray(c, np.uint8)[ok]; m = len(q); i = np.arange(m)[:, None] * 4
        s.add(q.reshape(-1, 3), np.repeat(n, 4, 0), np.repeat(c, 4, 0), np.concatenate([i + [0, 1, 2], i + [0, 2, 3]]))
    def smooth(s, stuff):                                                                  # hulls and blades are round: corners in one place share a slope, unless it turns sharply there
        s.join(); m = s.c[0][:, 3] == stuff
        if not m.any(): return
        p = np.round(s.p[0][m] * 2000).astype(int); _, i = np.unique(p, axis=0, return_inverse=True); i = i.ravel(); n = s.n[0][m]; t = np.zeros((i.max() + 1, 3)); np.add.at(t, i, n); a = t[i]; a /= np.maximum(np.linalg.norm(a, axis=1), 1e-9)[:, None]; s.n[0][m] = np.where(((a * n).sum(1) > .72)[:, None], a, n)
    def join(s): s.p, s.n, s.c, s.f = [np.concatenate(x)] if (x := s.p) else [np.zeros((0, 3))], [np.concatenate(s.n).copy()], [np.concatenate(s.c)], [np.concatenate(s.f)]
def rows(path):                                                                            # name -> faces, colours; and lines that begin with other words
    o, extra, name = {}, [], None
    for l in open(path):
        w = l.split()
        if w[0] == 'house': name = w[1]; o[name] = []
        elif w[0] == 'boat': extra.append([int(x) for x in w[1:]])
        else: o[name].append(w)
    return {k: (np.array([r[2:] for r in v], float).reshape(-1, 4, 3) / 1000, np.array([rgb(int(r[1])) + [int(r[0])] for r in v], np.uint8)) for k, v in o.items()}, extra
ground = Mesh(); B = (-640, -330, 480, 330)
ring = lambda d, step: np.array([g.interpolate(x).coords[0] for g in [river.buffer(d).exterior] for x in np.arange(0, g.length, step)])
pts = [ring(0, 1.), ring(1.5, 2.), ring(4, 3.), ring(8, 4.), ring(12, 5.), ring(16, 7.)]; gx, gz = np.meshgrid(np.arange(-900, 760, 22.), np.arange(-640, 640, 22.)); g = np.column_stack([gx.ravel(), gz.ravel()]); pts.append(g[shapely.distance(shapely.points(g), river) > 22]); pts = np.concatenate(pts)
pts = pts[(np.abs(pts[:, 0] + 70) < 832) & (np.abs(pts[:, 1]) < 642)]; f = Delaunay(pts).simplices; f = f[~shapely.contains(river.buffer(-.02), shapely.points(pts[f].mean(1)))]
a, b, c = pts[f[:, 0]], pts[f[:, 1]], pts[f[:, 2]]; w = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]) > 0; f[w] = f[w][:, [0, 2, 1]]; h = up(pts)
e = .5; n = np.column_stack([up(pts - [e, 0]) - up(pts + [e, 0]), np.full(len(pts), 2 * e), up(pts - [0, e]) - up(pts + [0, e])]); n /= np.linalg.norm(n, axis=1)[:, None]; ground.add(np.column_stack([pts[:, 0], h, pts[:, 1]]), n, [92, 116, 58, GRASS], f)
edge = np.array(river.exterior.coords)[::(1 if river.exterior.is_ccw else -1)]; p, q = edge[:-1], edge[1:]; z = np.zeros(len(p)); W = [98, 96, 90, WALL]
lift = lambda p, y: np.column_stack([p[:, 0], np.broadcast_to(y, len(p)), p[:, 1]])
for x in (np.stack([lift(p, -1.), lift(q, -1.), lift(q, .57), lift(p, .57)], 1),): ground.faces(x, [W] * len(x)); ground.faces(x[:, ::-1], [W] * len(x))
def ribbon(line, w, y, colour):
    l = LineString(line); s = np.linspace(0, l.length, max(2, int(l.length / 2.5) + 1)); c = np.array([l.interpolate(t).coords[0] for t in s]); d = np.gradient(c, axis=0); d /= np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]; o = np.column_stack([d[:, 1], -d[:, 0]]) * w / 2; a, b = c + o, c - o; a, b = [lift(v, up(v) + y) for v in (a, b)]
    ground.faces(np.stack([a[:-1], a[1:], b[1:], b[:-1]], 1), [colour] * (len(a) - 1))
for k, r in enumerate(site['paths']): ribbon(r['p'], r['w'], .03 + (k % 7) * .004, [126, 122, 114, PATH] if r['w'] < 6 else [84, 84, 86, PATH])
def slab(x0, x1, z0, z1, y, c): ground.faces([[(x0, y, z1), (x1, y, z1), (x1, y, z0), (x0, y, z0)]], [c])
slab(-250, -58, -7, 46, HIGH + .02, [104, 103, 101, PATH])
site_ = Mesh(); bank = lambda x: max(v[1] for v in shapely.get_coordinates(river.intersection(LineString([(x, -200), (x, 60)]))) )
# Landings: decks of narrow boards along the bank, a hand above the water, each with a ramp up to the lawn. Supposed, from photographs of the river there.
for x0, x1 in ((-240, -194), (-188, -124), (-116, -72)):
    n = int((x1 - x0) / 4)
    for i in range(n):
        a = x0 + (x1 - x0) * i / n; b = x0 + (x1 - x0) * (i + 1) / n; za, zb = bank(a), bank(b); D = [138, 126, 106, 11]; o = [(b, .3, zb - 4.2), (a, .3, za - 4.2), (a, .3, za + .3), (b, .3, zb + .3)]; site_.faces([o[::-1] if False else o, [(b, -.1, zb - 4.2), (a, -.1, za - 4.2), (a, .3, za - 4.2), (b, .3, zb - 4.2)]], [D, [70, 62, 52, 11]])
    m = (x0 + x1) / 2; zb = bank(m); site_.faces([[(m + 5, .31, zb - .2), (m - 5, .31, zb - .2), (m - 5, up(np.array([[m, zb + 5.]]))[0] + .06, zb + 5), (m + 5, up(np.array([[m, zb + 5.]]))[0] + .06, zb + 5)]], [[150, 138, 118, 11]])
# The boathouses: the front corner to the west of each, and the one to the east, from the maps.
FRONTS = [((-92.6, .7), (-65.4, 1.5), 27), ((-117.1, -1.3), (-97.6, -2.3), 19.5), ((-141.2, .2), (-118.8, -1.5), 22.4), ((-162.1, 1.8), (-144., .5), 18.2), ((-189.2, 2.9), (-166.5, .9), 22.8), ((-214.9, 4.8), (-193.6, 2.9), 21.4), ((-241.3, 7.2), (-216.7, 5.2), 24.7)]
houses, _ = rows(HOUSES)
for i, (a, b, w) in enumerate(FRONTS):
    q, c = houses[str(i)]; d = np.subtract(b, a); d = d / np.linalg.norm(d); mid = (np.add(a, b) - d * w) / 2; o = np.stack([mid[0] + q[..., 0] * d[0] - q[..., 2] * d[1], q[..., 1] + HIGH, mid[1] + q[..., 0] * d[1] + q[..., 2] * d[0]], -1); site_.faces(o[:, ::-1], c)
# Princes Bridge, turned to lie over the road it carries; small pieces nobody would see from the water are left out.
t = np.loadtxt(BRIDGE); p = t[:, 2:].reshape(-1, 3, 3) / 1000; big = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1) > .05; long_ = np.linalg.norm(p - np.roll(p, 1, 1), axis=2).max(1) > .8; keep = big | long_; keep &= np.abs(p[..., 2]).max(1) < 75; p, t = p[keep], t[keep]
o = np.stack([-371 - p[..., 0], p[..., 1] - .3, -48 - p[..., 2]], -1); far = Mesh(); far.faces(np.concatenate([o, o[:, 2:]], 1), np.array([rgb(int(c)) + [IRON if m in (6,) else STONE] for m, c in t[:, :2]]))
marks = np.load(MARKS); far.add(marks['p'].reshape(-1, 3), np.repeat((lambda n: n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None])(np.cross(marks['p'][:, 1] - marks['p'][:, 0], marks['p'][:, 2] - marks['p'][:, 0])), 3, 0), np.repeat(np.column_stack([marks['c'], marks['k'].astype('u1')]), 3, 0), np.arange(len(marks['p']) * 3))
HALL = Polygon([(-400, 45), (-395, 45), (-395, 51), (-400, 51)]).centroid; rng = np.random.default_rng(4); TONES = [0xA8A29A, 0x8E9296, 0xB9B2A4, 0x7C8489, 0x9C8F80, 0xC2BDB2, 0x6E7C86]
GLASSY = [0x5F7486, 0x6E8494, 0x7F919C, 0x4F6172, 0x8A969C, 0xA7A59E, 0x9A9082, 0xB4B0A6]
for b in site['built'] + site['towers']:
    p = np.array(b['p']); s = Polygon(p)
    if not s.is_valid: continue
    if b['h'] == 162 or s.contains(HALL): continue                                         # the spire and Hamer Hall are drawn properly, by landmarks.py
    if not s.exterior.is_ccw: p = p[::-1]
    y = up(np.array([[s.centroid.x, s.centroid.y]]))[0]; h = y + b['h']; of = GLASSY if b['h'] > 45 else TONES; c = rgb(of[rng.integers(len(of))]) + [CITY]; q = np.roll(p, -1, 0); far.faces(np.stack([lift(q, y - .5), lift(p, y - .5), lift(p, h), lift(q, h)], 1)[:, ::-1], [c] * len(p))
    tri = [np.array(g.exterior.coords)[:3] for g in shapely.constrained_delaunay_triangles(s).geoms] if hasattr(shapely, 'constrained_delaunay_triangles') else [np.array(g.exterior.coords)[:3] for g in shapely.delaunay_triangles(s).geoms if s.contains(g.centroid)]
    for g in tri:
        g = g if (g[1, 0] - g[0, 0]) * (g[2, 1] - g[0, 1]) - (g[1, 1] - g[0, 1]) * (g[2, 0] - g[0, 0]) < 0 else g[::-1]; far.faces([np.concatenate([lift(g, h), lift(g[2:], h)])], [[120, 120, 118, 4]])
meshes = {'ground': ground, 'site': site_, 'far': far}; boats, info = rows(BOATS)
for k, (q, c) in boats.items(): m = Mesh(); m.faces(q, c); m.smooth(12); meshes[k] = m
head = dict(river=site['river'], trees=[t + [round(float(up(np.array([t]))[0]), 2)] for t in site['trees']], boats=info, meshes={}); blob = b''
for k, m in meshes.items():
    m.join(); v = np.zeros(len(m.p[0]), np.dtype([('p', '<f4', 3), ('n', 'i1', 4), ('c', 'u1', 4)])); v['p'] = m.p[0]; v['n'][:, :3] = np.round(np.nan_to_num(m.n[0]) * 127); v['c'] = m.c[0]; v, same = np.unique(v, return_inverse=True); f = same.ravel()[m.f[0]].astype('<u4'); head['meshes'][k] = [len(blob), len(v), len(blob) + v.nbytes, f.size]; blob += v.tobytes() + f.tobytes(); print(k, len(v), len(f))
j = json.dumps(head, separators=(',', ':')).encode(); j += b' ' * (-(len(j) + 1) % 4) + b'\n'; open(OUT, 'wb').write(j + blob); print(len(j) + len(blob))
