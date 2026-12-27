"""A leg of railway found without help from hand: through the real tracks from platform to platform, its bridges and level crossings read off the map, and its heights fitted to the ground.
REAL: where every track, platform, bridge and level crossing is. SUPPOSED: how high the rails lie. They follow the ground as nearly as a railway may, high enough to clear the streets the map says they pass
over and low enough to pass under the bridges the map says cross them."""
import numpy as np, shapely
from scipy import sparse
from scipy.ndimage import gaussian_filter1d
from scipy.sparse.linalg import spsolve
from ground import LEG, at, name, read, to
from line import HIGH, Line

ROOM_UNDER, ROOM_OVER, STEEP = 6.3, 6.7, .022        # from a street up to the rails over it, from the rails up to a deck over them, and the steepest climb
CITY = [(s, y) for s, y in HIGH if s < 700]           # Flinders Street's rails lie below the street, which no satellite sees


class Leg(Line):
    def __init__(self, d):
        near, go, on = self.net(d); G = self.G; self.plats = [g for q, g in read(d, 'infrastructure', ['class']) if q['class'] == 'platform' and g.geom_type == 'Polygon' and g.area > 300]; self.city = LEG.get('city', False); self.hall = None
        where = [(s[0], *to(np.array([[s[2], s[1]]]))[0]) for s in LEG['stops']]; edges = list(G.edges); near_by = shapely.STRtree([shapely.LineString([(a[0] / 20, a[1] / 20), (b[0] / 20, b[1] / 20)]) for a, b in edges]); xy = np.array([w[1:] for w in where]); ends = []; plats = []
        for i, (n, x, z) in enumerate(where):          # of the tracks along the platform, the one on the left, as trains keep left
            g = min(self.plats, key=lambda p: p.centroid.distance(shapely.Point(x, z))); v = xy[min(i + 1, len(xy) - 1)] - xy[max(i - 1, 0)]; long = np.array(g.minimum_rotated_rectangle.exterior.coords)[:3]; a, b = np.diff(long, axis=0); u = a if np.hypot(*a) > np.hypot(*b) else b; u = u * np.sign(u @ v) / np.hypot(*u); left = np.array([u[1], -u[0]]); m = np.array(g.centroid.coords[0]); best = None
            for k in near_by.query(g, 'dwithin', 3.):
                a, b = edges[k]; p, w = np.array(a) / 20 - m, np.subtract(b, a) / 20
                if abs(w @ u) < 1e-6 or not 0 <= -(p @ u) / (w @ u) <= 1: continue
                o = float((p - (p @ u) / (w @ u) * w) @ left)
                if best is None or o > best[0]: best = o, *((a, b) if w @ u > 0 else (b, a))
            assert best, f'no track by {n}'; ends.append(best[1:]); plats.append((n, g))
        steps = [ends[0]]
        for a, b in ends[1:]: steps = steps + go([steps[-1]], a, 'bent')[1:]; steps = steps + [(steps[-1][1], b)] if steps[-1] != (a, b) else steps
        way = [steps[0][0]] + [s[1] for s in steps]; self.lay(on(on(way, 520)[::-1], 260 if self.city else 420)[::-1]); self.stops = [(n.upper(), *self.stands(g)) for n, g in plats]; self.meets(d)

    def meets(self, d):
        """What the way crosses: self.up_there where it is carried, self.under the streets beneath it, self.over the bridges above it, self.level the streets it meets on the flat; self.roofed where it runs below ground."""
        self.up_there, self.roofed = np.zeros((2, len(self.s)), bool)
        for q, g in self.rails:
            if g.distance(self.l) > .7: continue
            for r in q['rail_flags'] or []:
                if 'is_bridge' in r['values'] or 'is_tunnel' in r['values']:
                    a, b = r['between'] or (0, 1); c = shapely.get_coordinates(shapely.line_interpolate_point(g, np.linspace(a, b, max(3, int(g.length * (b - a) / 2))), normalized=True)); i, u = self.along(c); i = i[u < 1.]
                    if len(i) > 1: m = self.up_there if 'is_bridge' in r['values'] else self.roofed; m |= (self.s >= i.min()) & (self.s <= i.max())
        runs = np.split(np.arange(len(self.s)), np.flatnonzero(np.diff(self.roofed.astype(int))) + 1); self.lids = [[float(self.s[k[0]]), float(self.s[k[-1]])] for k in runs if self.roofed[k[0]] and self.s[k[-1]] - self.s[k[0]] > 12]
        if self.city:                                 # SUPPOSED: a crossing by which trains for the city reach platform 2's road without crossing ours
            self.cross = np.array([self.beside(960 - 125 * v, 3.9 + 9.7 * v * v * (3 - 2 * v)) for v in np.linspace(0, 1, 12)]); self.rails.append(({}, shapely.LineString(self.cross)))
        if self.city: self.hall = self.lids.pop(0); self.hall = [self.stops[0][1] + 164, self.hall[1] - 8]          # the first is what Federation Square stands on
        self.under, self.over, self.level = [], [], []
        for q, g in read(d, 'segment', ['names', 'subtype', 'class', 'road_flags', 'level_rules']):
            if q['subtype'] != 'road' or not g.intersects(self.l): continue
            for m in shapely.get_parts(shapely.intersection(g, self.l)):
                p = m.centroid; f = g.project(p, normalized=True); s = self.l.project(p); flags = at(q['road_flags'], f, 'values', []) or []; lev = at(q['level_rules'], f, 'value', 0) or 0; a, b = g.interpolate(max(g.project(p) - 4, 0)), g.interpolate(g.project(p) + 4); i = min(int(s / 2), len(self.s) - 1); row = (s, q['class'], name(q), (p.x, p.y), float(np.arctan2(b.y - a.y, b.x - a.x)))
                (self.over if 'is_bridge' in flags or (lev > 0 or self.roofed[i]) and not self.up_there[i] else self.under if self.up_there[max(i - 6, 0):i + 7].any() or 'is_tunnel' in flags or lev < 0 else self.level).append(row)

    def rise(self, natural):
        """How high the rails lie: the nearest to the ground, smoothly, that keeps to the limits. Found by a spring to the ground, a stiff beam, and stops that push only when they are touched."""
        n = len(self.s); h = self.s[1] - self.s[0]; g = gaussian_filter1d(natural(self.c) + .5, 12, mode='nearest'); long = np.convolve(self.up_there, np.ones(61) / 61, 'same') > .7; g = g + np.where(self.up_there & long, 7.6, 0); w = np.where(self.up_there, .02, np.where(self.roofed, .001, 1.)); low, top = np.full(n, -1e9), np.full(n, 1e9); steep = lambda s, half, y, into, f: into.__setitem__(slice(max(0, int((s - half) / 2)), int((s + half) / 2) + 1), f(into[max(0, int((s - half) / 2)):int((s + half) / 2) + 1], y))
        for s, c, _, p, _ in self.under:
            if c not in ('footway', 'steps', 'path', 'cycleway'): steep(s, 9, float(natural(np.array([p]))[0]) + ROOM_UNDER, low, np.maximum)
        for s, c, _, p, _ in self.over:
            if c not in ('footway', 'steps', 'path', 'cycleway'): steep(s, 9, float(natural(np.array([p]))[0]) - ROOM_OVER + 1.6, top, np.minimum)        # a street that crosses is itself a little raised for it
        if self.city:
            for s, y in CITY: i = int((s + self.stops[0][1] - 188.3) / 2); g[i], w[i] = y, 1e3
            w[:330] = np.where(w[:330] > 10, w[:330], 0)
        D = sparse.diags([1., -2., 1.], [0, 1, 2], shape=(n - 2, n)) / h ** 2; E = sparse.diags([-1., 1.], [0, 1], shape=(n - 1, n)) / h; K = (D.T @ D) * 1.2e7; y = g.copy()
        for _ in range(60):
            a, b = 300. * (y < low), 300. * (y > top); e = E @ y; c = 3e6 * (np.abs(e) > STEEP); A = K + sparse.diags(w + a + b) + E.T @ sparse.diags(c) @ E; new = spsolve(A.tocsc(), w * g + a * np.where(a > 0, low, 0) + b * np.where(b > 0, top, 0) + E.T @ (c * STEEP * np.sign(e)))
            if np.abs(new - y).max() < .002: y = new; break
            y = new
        self.ground, self.y = g, y; self.bed_low, self.bed_top = low, top; self.up = self.low = (self.s, y); return y

    def tracks(self, natural):
        """Every track as points four metres apart, with their heights: beside ours as high as ours, and further off back to the ground."""
        self.rise(natural); out = []; from ground import X0, X1, Z0, Z1
        for q, g in self.rails:
            n = max(2, int(g.length // 4)); f = np.linspace(0, 1, n); c = shapely.get_coordinates(shapely.line_interpolate_point(g, f, normalized=True)); s, d = self.along(c); flags = [at(q.get('rail_flags'), v, 'values', []) or [] for v in f]; lev = [at(q.get('level_rules'), v, 'value', 0) or 0 for v in f]; wide = np.where(self.city & (s < 760), 125., 34.)
            k = np.clip((wide - d) / np.where(wide > 99, 60, 22), 0, 1) * (s > 1) * (s < self.s[-1] - 1); k = k * k * (3 - 2 * k); y = gaussian_filter1d(np.interp(s, self.s, self.y) * k + (natural(c) + .5) * (1 - k), 4, mode='nearest'); y = np.where(d < 1.2, np.interp(s, self.s, self.y), y)
            hall = np.array([self.city and v < self.hall[1] + 40 for v in s]) & (d < 70); ours = d < np.where(self.city & (s < 1000), 9, 20); bridge = np.array(['is_bridge' in a for a in flags]); show = np.array([not ('is_tunnel' in a and not (h or o)) and (b > -2 or o) for a, b, h, o in zip(flags, lev, hall, ours)]) & (c[:, 0] > X0 + 10) & (c[:, 0] < X1 - 10) & (c[:, 1] > Z0 + 10) & (c[:, 1] < Z1 - 10); i = 0
            while i < n:                                # in unbroken runs
                if not show[i]: i += 1; continue
                j = i
                while j < n and show[j]: j += 1
                if j - i > 2: out.append(dict(c=c[i:j], y=y[i:j], s=s[i:j], d=d[i:j], bridge=bridge[i:j], name=name(q)))
                i = j
        return out

    def back(self, y_of): return self.other_way(y_of, self.s[-1] - 220, 200 if self.city else 80, 7.6 if self.city else 4., *([[(960, 3.9), (835, 13.6)], self.cross[1:-1]] if self.city else []))
