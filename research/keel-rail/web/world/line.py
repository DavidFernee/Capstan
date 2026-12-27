"""The way driven: found through the real tracks from platform to platform, and how high each track lies."""
import numpy as np, shapely
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree
from ground import read, name, at

# From, by way of (two places), to: Flinders Street's platform 3, East Richmond's platform 2, Hawthorn's platform 2.
# The first by-way is the left of the two local tracks, as trains keep left: the other is for those coming in, and would cross this one twice.
START, KEEP, VIA, END = ((-1640, -250), 'FSS Platform 3'), ((-1025, -435), None), ((1035, 650), None), ((3336, 173.4), None)
STOPS = [('FLINDERS STREET', -1629, -255, 170), ('RICHMOND', 375, 365, 60), ('EAST RICHMOND', 1035, 656, 60), ('BURNLEY', 2035, 790, 60), ('HAWTHORN', 3345, 165, 80)]
# How high the rails lie, metres over the sea, at metres along the way. SUPPOSED: read off the satellite's rough heights and off which road passes over and which under.
HIGH = [(0, 7.4), (110, 5.6), (300, 5.0), (650, 4.6), (900, 4.8), (1350, 6.0), (1700, 7.6), (1820, 8.6), (2090, 14.3), (2230, 14.3), (2366, 12.7), (2500, 12.2), (2860, 12.0), (3000, 11.0), (3160, 9.4), (3366, 8.8), (3647, 9.6), (4060, 12.4), (4182, 12.6), (4500, 12.3), (4807, 12.4), (5116, 14.6), (5300, 15), (5680, 15.4), (5932, 16.4), (6250, 18)]
LOW = [h for h in HIGH if not 1750 < h[0] < 2300]     # the tracks that do not climb over the others before Richmond

OUTLINES = ('Merri',)                              # a station's outline that the map holds as if it were track


def smooth(points):
    s = np.arange(0, points[-1][0] + 400, 2.); y = PchipInterpolator(*zip(*points), extrapolate=False)(np.clip(s, points[0][0], points[-1][0])); return s, gaussian_filter1d(y, 26, mode='nearest')


class Line:
    def __init__(self, d):
        near, go, on = self.net(d); a, k, v, e = (near(*p) for p in (START, KEEP, VIA, END)); steps = go([(a, n) for n in self.G[a]], k)
        for goal in (v, e): steps = steps + go([steps[-1]], goal)[1:]; way = [steps[0][0]] + [s[1] for s in steps]
        self.lay(on(on(way, 420)[::-1], 260)[::-1]); self.up, self.low = smooth(HIGH), smooth(LOW); self.y = np.interp(self.s, *self.up); self.stops = []
        plats = [g for q, g in read(d, 'infrastructure', ['class']) if q['class'] == 'platform' and g.geom_type == 'Polygon' and g.area > 300]; self.plats = plats
        for n_, x, z, r in STOPS:
            for g in plats:
                m = g.centroid
                if np.hypot(m.x - x, m.y - z) < r and self.l.distance(g) < 2.6: self.stops.append((n_, *self.stands(g))); break

    def stands(self, g):
        """From where to where a platform lies along the way, and on which side."""
        m = g.centroid; t = [self.l.project(shapely.Point(p)) for p in g.exterior.coords]; k = self.l.project(m); p, q = self.l.interpolate(k), self.l.interpolate(k + 5); return min(t), max(t), int(np.sign((q.x - p.x) * (m.y - p.y) - (q.y - p.y) * (m.x - p.x)))

    def lay(self, way):
        """The way itself from the map's corners: points two metres apart, eased as track is."""
        l = shapely.LineString(np.array(way) / 20); n = int(l.length // 2); c = shapely.get_coordinates(shapely.line_interpolate_point(l, np.arange(n) * 2.)); c = np.column_stack([gaussian_filter1d(c[:, k], 5, mode='nearest') for k in (0, 1)])
        self.c = c; self.l = shapely.LineString(c); self.s = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; self.tree = cKDTree(c)

    def net(self, d):
        """The map's tracks joined end to end, and three ways to go about on them."""
        import networkx as nx
        self.rails = [(q, g) for q, g in read(d, 'segment', ['names', 'subtype', 'class', 'rail_flags', 'level_rules']) if q['subtype'] == 'rail' and q['class'] != 'tram' and name(q) not in OUTLINES and not any(f['between'] is None and 'is_disused' in f['values'] for f in q['rail_flags'] or [])]
        G = nx.Graph(); key = lambda p: (round(p[0] * 20), round(p[1] * 20))
        for q, g in self.rails:
            c = np.array(g.coords)
            for a, b in zip(c[:-1], c[1:]):
                if key(a) != key(b): G.add_edge(key(a), key(b), w=float(np.hypot(*(b - a))), n=name(q))
        nodes = np.array(G.nodes) / 20
        def near(p, want):
            for i in np.argsort(np.hypot(*(nodes - p).T)):
                n = tuple(int(v) for v in np.round(nodes[i] * 20))
                if want is None or any(want in G.edges[n, m]['n'] for m in G[n]): return n
        L = nx.DiGraph()                               # each step knows the one before it, so that no train turns back on itself
        for u, v in G.edges:
            for p, q in ((u, v), (v, u)):
                for r in G[q]:
                    a, b = np.subtract(q, p), np.subtract(r, q)
                    if r != p and a @ b > .94 * np.hypot(*a) * np.hypot(*b): L.add_edge((p, q), (q, r), w=G.edges[q, r]['w'], bent=G.edges[q, r]['w'] + 20 * float(np.arccos(min(1, a @ b / np.hypot(*a) / np.hypot(*b)))))      # bent: turning counts too, so that no train changes tracks for nothing
        def go(firsts, goal, by='w'):
            best = None
            for e in firsts:
                if e in L:
                    d_, p = nx.single_source_dijkstra(L, e, weight=by)
                    for m in G[goal]:
                        if (m, goal) in d_ and (best is None or d_[m, goal] < best[0]): best = d_[m, goal], p[m, goal]
            return best[1]
        def other(a, b, ours, room=2.8):               # a way that keeps off ours: a step within `room` of it counts as twelve
            off = lambda n: ours.distance(shapely.Point(n[0] / 20, n[1] / 20)) >= room; free = [n for n in G if off(n)]; t = cKDTree(np.array(free) / 20); a, b = (free[t.query(p)[1]] for p in (a, b))
            for (p, q), (_, r), k in L.edges(data=True): k['off'] = k['w'] * (1 if off(((q[0] + r[0]) / 2, (q[1] + r[1]) / 2)) else 12)
            p = go([(a, n) for n in G[a]], b, 'off'); return [p[0][0]] + [e[1] for e in p]
        self.find = other
        def on(way, far):
            gone = 0
            while gone < far:
                p, q = way[-2:]; a = np.subtract(q, p); ways = [(a @ np.subtract(r, q) / np.hypot(*a) / np.hypot(*np.subtract(r, q)), r) for r in G[q] if r != p]; best = max(ways, default=(0, 0))
                if best[0] < .97: break
                gone += np.hypot(*np.subtract(best[1], q)) / 20; way.append(best[1])
            return way
        self.G = G; return near, go, on

    def back(self, y_of): return self.other_way(y_of, 5990, 80, 20.3)

    def beside(self, s, off): p, q = self.l.interpolate(s), self.l.interpolate(s + 2); return p.x - (q.y - p.y) / 2 * off, p.y + (q.x - p.x) / 2 * off

    def other_way(self, y_of, s0, s1, off, by=(), link=()):
        """The way the other trains come: from our last platform for the city by the tracks on the other side, `off` metres from ours at the end, and never nearer to ours than two trains need to pass. (At Flinders Street the way
        into platform 4 is no use: it shares 130 m of rail with platform 3's.) by: places in between, as pairs, joined across, by link if it is given. Points two metres apart with their heights."""
        at = [(s0, 4.), *by, (s1, off)]; ways = [np.array(self.find(self.beside(*a), self.beside(*b), self.l)) / 20 for a, b in zip(at[::2], at[1::2])]; l = shapely.LineString(np.concatenate([ways[0], *([link] if len(link) else []), *ways[1:]])); n = int(l.length // 2); c = shapely.get_coordinates(shapely.line_interpolate_point(l, np.arange(n) * 2.)); c = np.column_stack([gaussian_filter1d(c[:, k], 5, mode='nearest') for k in (0, 1)]); near = float(shapely.distance(shapely.points(c), self.l).min()); assert near > 3.12, f'the other trains come within {near:.2f} m of ours'; return np.column_stack([c[:, 0], gaussian_filter1d(y_of(c), 6, mode='nearest'), c[:, 1]])

    def along(self, p):
        """How far along the way the nearest place to p is, and how far off it p lies."""
        d, i = self.tree.query(p); return self.s[i], d

    def tracks(self, natural):
        """Every track as points four metres apart, with their heights; bridge: the ground does not follow it up there."""
        out = []; own = self.tree
        for q, g in self.rails:
            n = max(2, int(g.length // 4)); f = np.linspace(0, 1, n); c = shapely.get_coordinates(shapely.line_interpolate_point(g, f, normalized=True)); s, d = self.along(c); flags = [at(q['rail_flags'], v, 'values', []) or [] for v in f]; lev = [at(q['level_rules'], v, 'value', 0) for v in f]
            local = 'Burnley Local' in name(q); y = np.where(local | (d < 1.2), np.interp(s, *self.up), np.interp(s, *self.low)); k = np.clip((125 - d) / 60, 0, 1) * (s > 1) * (s < self.s[-1] - 1); k = k * k * (3 - 2 * k); far = natural(c) + .5; y = gaussian_filter1d(y * k + far * (1 - k), 4, mode='nearest')
            bridge_ = ['is_bridge' in a for a in flags]; hall = (s > 300) & (s < 640); over = [i for i in range(n) if bridge_[i] and d[i] < 1.5 and 4700 < s[i] < 4800] if 'Glen Waverley' in name(q) else []      # the one line that is carried over this one
            if over: a = np.abs(np.arange(n) - np.mean(over)) * g.length / (n - 1); y += 7.3 * np.interp(a, [0, 25, 330], [1, 1, 0])
            show = np.array([not ('is_tunnel' in a and not h) and b > -2 for a, b, h in zip(flags, lev, hall)]) & (c[:, 0] > -2290) & (c[:, 0] < 4290) & (c[:, 1] > -1290) & (c[:, 1] < 1890); bridge = np.array(['is_bridge' in a for a in flags])
            i = 0
            while i < n:                                # in unbroken runs
                if not show[i]: i += 1; continue
                j = i
                while j < n and show[j]: j += 1
                if j - i > 2: out.append(dict(c=c[i:j], y=y[i:j], s=s[i:j], d=d[i:j], bridge=bridge[i:j], name=name(q)))
                i = j
        return out
