"""The way a bus takes from station to station when the trains don't run: real streets from the map, the way they may be driven, none narrower than a bus is given.
REAL: the streets, which of them are one way, their speed limits where the map says. SUPPOSED: which streets the replacement buses use, and where they stop: the nearest place to each platform on the left kerb of a street
wide enough. A bus's stop is on its way, so nobody walks across the railway; how far the walk is stands beside each stop."""
import heapq, pathlib
import numpy as np, shapely, shapely.ops
import pyarrow.parquet as pq
from ground import LEG, name, to

COST = dict(motorway=9, trunk=1, primary=1, secondary=1, tertiary=1.1, unclassified=1.4, residential=3.)      # how much further a bus goes to keep off small streets
FAST = dict(motorway=80, trunk=70, primary=60, secondary=60, tertiary=50, unclassified=50, residential=50)
WIDE = dict(motorway=14, trunk=14, primary=13, secondary=12, tertiary=10, residential=8.5, service=4.5, unclassified=8)       # as cut.py draws them
SERVICE = 3.5                                                                                                  # a station's own bus loop, if there is nothing else


class Roads:
    def __init__(self, d, line):
        cols = ['geometry', 'id', 'subtype', 'class', 'names', 'connectors', 'access_restrictions', 'speed_limits', 'road_flags', 'prohibited_transitions']; t = pq.read_table(pathlib.Path(d) / 'segment.parquet', columns=cols); g = shapely.transform(shapely.from_wkb(t['geometry'].to_numpy(zero_copy_only=False)), to)
        self.arcs, self.out, self.line, self.stopped = [], {}, line, set(); near = shapely.dwithin(g, line, 1100)
        for i in np.flatnonzero(near):
            q = {k: t[k][int(i)].as_py() for k in cols[1:]}
            if q['subtype'] != 'road' or (q['class'] not in COST and q['class'] != 'service'): continue
            shut = {None: False, 'forward': False, 'backward': False}
            for r in q['access_restrictions'] or []:
                w = r.get('when') or {}
                if r['access_type'] == 'denied' and not any(w.get(k) for k in ('using', 'recognized', 'vehicle', 'during')) and (not w.get('mode') or set(w['mode']) & {'motor_vehicle', 'vehicle', 'bus'}): shut[w.get('heading')] = True
            if shut[None]: continue
            fast = next((r['max_speed']['value'] for r in q['speed_limits'] or [] if r.get('max_speed')), None) or FAST.get(q['class'], 20); cost = COST.get(q['class'], SERVICE)
            for p in q['prohibited_transitions'] or []: self.stopped.add((q['id'], p['sequence'][-1]['segment_id']))
            ends = sorted(q['connectors'] or [], key=lambda c: c['at'])
            one = shut['forward'] or shut['backward']; wide = WIDE.get(q['class'], 8); lane = max(wide / 2 - 5.2, .4) if one else min(wide / 4, 3.1)      # the way down the middle of the left lane, inside any parked cars
            for a, b in zip(ends, ends[1:]):
                l = shapely.ops.substring(g[i], a['at'], b['at'], normalized=True)
                if l.length < .1: continue
                for way, u, v, c in (('forward', a, b, shapely.get_coordinates(l)), ('backward', b, a, shapely.get_coordinates(l)[::-1])):
                    if shut[way]: continue
                    k = len(self.arcs); self.arcs.append(dict(id=q['id'], c=c, long=l.length, cost=l.length * cost, fast=min(fast, 60), kind=q['class'], name=name(q), wide=WIDE.get(q['class'], 8), lane=lane, to=v['connector_id'], back=u['connector_id'], g=l)); self.out.setdefault(u['connector_id'], []).append(k)
        self.tree = shapely.STRtree([a['g'] for a in self.arcs])

    def stands(self, p, far=330):
        """Places by a platform where a bus may stop, as (arc, how far along it, how dear)."""
        l = []
        for k in self.tree.query(shapely.Point(p), 'dwithin', far):
            a = self.arcs[k]
            if a['long'] < 16 or a['kind'] == 'motorway': continue
            s = shapely.LineString(a['c']).project(shapely.Point(p)); s = min(max(s, min(14, a['long'] / 2)), a['long'] - min(4, a['long'] / 2)); m = shapely.LineString(a['c']).interpolate(s); l.append((int(k), s, 1.3 * np.hypot(m.x - p[0], m.y - p[1]) + dict(service=120, residential=170).get(a['kind'], 0)))
        return sorted(l, key=lambda v: v[2])[:24]

    def turn(self, a, b):
        a, b = self.arcs[a], self.arcs[b]
        if b['id'] == a['id'] and b['to'] == a['back'] or (a['id'], b['id']) in self.stopped: return None
        u, v = a['c'][-1] - a['c'][-2], b['c'][1] - b['c'][0]; w = np.degrees(np.arctan2(u[0] * v[1] - u[1] * v[0], u @ v))      # to the right is positive: z is south
        if abs(w) > 128: return None
        return (0 if abs(w) < 30 else 90 if w < 0 else 150)

    def between(self, starts, goals):
        """The cheapest ways from places already reached at a cost to each of the next places."""
        best, heap, came = {}, [], {}; goals_at = {}
        for i, (k, s, c) in enumerate(goals): goals_at.setdefault(k, []).append(i)
        done = {}
        for i, (k, s, c) in enumerate(starts):
            for j in goals_at.get(k, []):
                if goals[j][1] > s + 60 and (j not in done or done[j][0] > c + (goals[j][1] - s)): done[j] = (c + goals[j][1] - s, i, [k])
            w = c + (self.arcs[k]['long'] - s) * self.arcs[k]['cost'] / self.arcs[k]['long']
            if w < best.get(k, 1e18): best[k] = w; came[k] = ('from', i); heapq.heappush(heap, (w, k))
        out = {}
        while heap:
            w, k = heapq.heappop(heap)
            if w > best.get(k, 1e18): continue
            for n in self.out.get(self.arcs[k]['to'], []):
                t = self.turn(k, n)
                if t is None: continue
                a = self.arcs[n]
                for j in goals_at.get(n, []):
                    v = w + t + a['cost'] * goals[j][1] / a['long']
                    if j not in out or v < out[j][0]: out[j] = (v, k, n)
                v = w + t + a['cost']
                if v < best.get(n, 1e18) and n not in came or v < best.get(n, 1e18): best[n] = v; came[n] = k; heapq.heappush(heap, (v, n))
        for j, (v, k, n) in out.items():
            path = [n]; q = k
            while True:
                path.append(q); f = came[q]
                if isinstance(f, tuple): i = f[1]; break
                q = f
            if j not in done or v < done[j][0]: done[j] = (v, i, path[::-1])
        return done

    def route(self, places):
        """From the first place to the last by way of all of them: arcs with where on the first and the last, one list from stop to stop."""
        at = [(k, s, c) for k, s, c in self.stands(places[0])]; steps = []
        for p in places[1:]:
            goals = self.stands(p); r = self.between(at, goals); assert r, 'no way to a stop'; steps.append((at, goals, r)); at = [(goals[j][0], goals[j][1], r[j][0] + goals[j][2]) if j in r else (goals[j][0], goals[j][1], 1e12) for j in range(len(goals))]
        j = min(range(len(at)), key=lambda q: at[q][2]); legs = []
        for old, goals, r in steps[::-1]: v, i, path = r[j]; legs.append((path, old[i][1], goals[j][1])); j = i
        return legs[::-1]


def corner(c, r=11.):
    """Corners rounded as a bus takes them: each replaced by a curve that leaves and joins the kerb line up to r metres away."""
    out = [c[0]]
    for a, b, d in zip(c, c[1:], c[2:]):
        u, v = a - b, d - b; lu, lv = np.hypot(*u), np.hypot(*v); w = np.degrees(np.arccos(np.clip(u @ v / max(lu * lv, 1e-9), -1, 1)))
        if w > 172: out.append(b); continue
        q = min(r / max(np.tan(np.radians(w / 2)), .35), lu * .49, lv * .49); p0, p1 = b + u / lu * q, b + v / lv * q; out += [(1 - t) ** 2 * p0 + 2 * t * (1 - t) * b + t * t * p1 for t in np.linspace(0, 1, 9)]
    return np.array(out + [c[-1]])


def bus(d):
    """A leg's way by bus: places two metres apart in the left lane, the limit at each in km/h, how far along it each stop is, how far a platform is from its stop, and the streets by name."""
    from scipy.ndimage import gaussian_filter1d
    p = to(np.array([[s[2], s[1]] for s in LEG['stops']])); r = Roads(d, shapely.LineString(p)); legs = r.route(p); c, off, fast, names, marks = [], [], [], [], []; walk = []
    for i, (path, a, b) in enumerate(legs):
        for j, k in enumerate(path):
            q = r.arcs[k]; l = shapely.LineString(q['c']); m = shapely.ops.substring(l, a if j == 0 else 0, b if j == len(path) - 1 else l.length); m = shapely.get_coordinates(m)
            if len(m) < 2: continue
            if j == 0: marks.append((len(c), q['wide']))
            c += [*m]; off += [q['lane']] * len(m); fast += [q['fast']] * len(m); names += [q['name']] * len(m)
        end = shapely.LineString(r.arcs[path[-1]]['c']).interpolate(b); walk.append(float(np.hypot(end.x - p[i + 1][0], end.y - p[i + 1][1])))
    first = shapely.LineString(r.arcs[legs[0][0][0]]['c']).interpolate(legs[0][1]); walk = [float(np.hypot(first.x - p[0][0], first.y - p[0][1]))] + walk; marks.append((len(c) - 1, r.arcs[legs[-1][0][-1]]['wide'])); c = np.array(c); keep = np.r_[True, np.hypot(*np.diff(c, axis=0).T) > .3]
    at_ = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; stops = np.array([at_[k] for k, _ in marks]); line = shapely.LineString(c[keep]).simplify(.25); n = int(line.length // 2); f = np.arange(n) * 2.; q = shapely.get_coordinates(shapely.line_interpolate_point(line, f)); g = np.searchsorted(at_, f / line.length * at_[-1], 'right') - 1
    lane = np.array(off)[g].astype(float); stops = stops / at_[-1] * line.length
    for s, (_, w) in zip(stops, marks): lane = np.maximum(lane, np.interp(np.abs(f - s), [0, 16, 45], [w / 2 - 1.55, w / 2 - 1.55, 0]))      # to the kerb at each stop
    lane = gaussian_filter1d(lane, 5, mode='nearest'); v = np.gradient(q, axis=0); v /= np.hypot(*v.T)[:, None] + 1e-9; v = gaussian_filter1d(v, 1.5, axis=0, mode='nearest'); left = np.column_stack([v[:, 1], -v[:, 0]]); q = q + left * lane[:, None]
    q = corner(shapely.get_coordinates(shapely.LineString(q).simplify(.3)), 13.); q = shapely.LineString(q); n = int(q.length // 2); u = np.arange(n) * 2.; e = shapely.get_coordinates(shapely.line_interpolate_point(q, u)); e = gaussian_filter1d(e, 1.6, axis=0, mode='nearest'); old = u / q.length * line.length; g = np.clip((old / 2).astype(int), 0, len(f) - 1)
    for _ in range(400):                                   # a long bus turns within about ten metres: tighter corners are eased, cutting them a little
        v = np.gradient(e, axis=0); t = np.unwrap(np.arctan2(v[:, 1], v[:, 0])); hard = np.abs(np.gradient(t)) / np.hypot(*v.T) > 1 / 10.5
        if not hard.any(): break
        soft = np.convolve(hard, np.ones(9), 'same')[:, None] > 0; e = np.where(soft, gaussian_filter1d(e, 1.2, axis=0, mode='nearest'), e)
    d_ = np.r_[0, np.cumsum(np.hypot(*np.diff(e, axis=0).T))]; m = int(d_[-1] // 2) + 1; w = np.arange(m) * 2.; old, stops = np.interp(w, d_, old), np.interp(stops / line.length * q.length, u, d_); e = np.column_stack([np.interp(w, d_, e[:, i]) for i in (0, 1)])
    k = np.clip(np.searchsorted(at_, old / line.length * at_[-1], 'right') - 1, 0, len(fast) - 1); return e, np.array(fast)[k], stops, walk, [names[i] for i in k]


if __name__ == '__main__':
    import sys
    p = to(np.array([[s[2], s[1]] for s in LEG['stops']])); r = Roads(sys.argv[1], shapely.LineString(p)); n = 0
    for (path, a, b), (x, y) in zip(r.route(p), zip(LEG['stops'], LEG['stops'][1:])):
        l = sum(r.arcs[k]['long'] for k in path[1:-1]) + (r.arcs[path[0]]['long'] - a + b if len(path) > 1 else b - a); names = []; [names.append((r.arcs[k]['name'] or r.arcs[k]['kind'])) for k in path if not names or names[-1] != (r.arcs[k]['name'] or r.arcs[k]['kind'])]
        m = [shapely.LineString(r.arcs[k]['c']).interpolate(s) for k, s in ((path[0], a), (path[-1], b))]; far = max(r.line.distance(r.arcs[k]['g']) for k in path); print(f'{x[0]} to {y[0]}: {l:.0f} m, off the line {far:.0f}, walk {np.hypot(m[1].x - to(np.array([[y[2], y[1]]]))[0][0], m[1].y - to(np.array([[y[2], y[1]]]))[0][1]):.0f}:', ', '.join(names))
    e, fast, stops, walk, names = bus(sys.argv[1]); v = np.gradient(e, axis=0) / 2; t = np.unwrap(np.arctan2(v[:, 1], v[:, 0])); k = np.abs(np.gradient(t)) / 2; print(len(e) * 2, 'm', 'stops at', np.round(stops), 'walks', np.round(walk), 'tightest', [f'{1 / k[i]:.0f} m at {2 * i} {names[i]}' for i in np.argsort(-k)[:40:6]])
