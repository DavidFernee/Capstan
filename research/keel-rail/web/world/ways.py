#!/usr/bin/env python3
"""Writes lib/ways/LEG.cap, one leg of the Mernda line as the rules need it.   LEG=clifton ways.py FOLDER_OF_MAPS ../../lib/ways/clifton.cap [TIMES.json]
TIMES holds, for each leg, the seconds at which the driver in lib/driving.cap reaches each stop if nothing is in the way (web/test/times.mjs); without it the times are a guess for that driver to run by.
SUPPOSED: limits, signals and times. A limit is about what a bend would bear; signals stand at the end of every platform and some 450 m apart between."""
import json, sys, cv2, numpy as np
from scipy import ndimage as nd
from ground import LEG, MINE, NAME, X0, Z0
from north import Leg

d, out = sys.argv[1:3]; L = Leg(d); high = np.load(f'{d}/{MINE}high.npy'); low = nd.gaussian_filter(nd.percentile_filter(high, 25, 9), 1.5)
import gzip, pathlib
way = pathlib.Path(sys.argv[3] if len(sys.argv) > 3 else 'page') / f'{NAME}.bin'; z = gzip.decompress(way.read_bytes()); end = z.index(b'\n'); i = json.loads(z[:end]); w = np.frombuffer(z, '<f4', i['way']['n'], end + 1 + i['way']['at']).reshape(-1, 3); y = w[:, 1]     # the heights that the page was cut with
times = json.loads(pathlib.Path(sys.argv[4]).read_text()).get(NAME) if len(sys.argv) > 4 else None; stops = L.stops
turn = np.unwrap(np.arctan2(*np.gradient(L.c, axis=0).T[::-1])); bend = np.abs(nd.gaussian_filter1d(np.gradient(turn, L.s), 8)); bear = 3.6 * np.sqrt(.85 / np.maximum(bend, 1e-6)); KINDS = [40, 50, 65, 80, 95]; most = 95 if NAME in ('epping', 'mernda') else 80
cap = np.minimum(nd.minimum_filter1d(bear, 60), most); k = np.array([max([v for v in KINDS if v <= c + 2], default=40) for c in cap])
if L.hall: k[:int((L.hall[1] + 40) / 2)] = 40
runs = np.split(np.arange(len(k)), np.flatnonzero(np.diff(k)) + 1); runs = [[int(L.s[r[0]]), int(L.s[r[-1]]) + 2, int(k[r[0]])] for r in runs]
while True:                                           # no board for a stretch shorter than 260 m: a lower limit beside it takes it in, or it takes in what is beside it
    short = min((r for r in runs if r[1] - r[0] < 260), key=lambda r: r[1] - r[0], default=None)
    if short is None or len(runs) == 1: break
    j = runs.index(short); near = [runs[q] for q in (j - 1, j + 1) if 0 <= q < len(runs)]; low_ = [q for q in near if q[2] <= short[2]]
    if low_: q = max(low_, key=lambda q: q[2]); q[0], q[1] = min(q[0], short[0]), max(q[1], short[1]); runs.remove(short)
    else: q = min(near, key=lambda q: q[2]); grow = 260 - (short[1] - short[0]); short[0], short[1] = (short[0] - grow, short[1]) if q[0] < short[0] else (short[0], short[1] + grow); q[0], q[1] = (q[0], short[0]) if q[0] < short[0] else (short[1], q[1])
    runs = [r for r in runs if r[1] > r[0]]; runs = [r for n, r in enumerate(runs)]; done = []
    for r in runs:
        if done and done[-1][2] == r[2]: done[-1][1] = r[1]
        else: done.append(r)
    runs = done
caps = sum(([a // 10 * 10, v] for a, _, v in runs), []); posts = []
for n, (_, a, b, _) in enumerate(stops): posts.append(round(b + 24)); far = (stops[n + 1][1] if n + 1 < len(stops) else L.s[-1] - 40) - 60; m = max(0, round((far - b) / 450) - 1); posts += [round(b + 24 + (far - b - 8) * (q + 1) / (m + 1)) for q in range(m)]
posts = [p for p in posts if p < L.s[-1] - 60]; shut = [k_['s'] for k_ in i['level']]
if times is None: due = [round((s[1] - stops[0][1]) / 9 + 60 * n) for n, s in enumerate(stops)]; go = [0] * len(stops); due = [0] * len(stops)
else: due = [0]; go = [25]; [(due.append(int(go[-1] + (b - a) * 1.06 + 6)), go.append(due[-1] + 25)) for a, b in zip(times['left'], times['came'][1:])]
name = lambda s: s.title()
o = ['// Written by web/world/ways.py from open maps (OpenStreetMap contributors by way of Overture Maps, ODbL): how long this leg of the Mernda line is, its platforms, and how high its rails lie.',
     '// REAL: where the platforms are. SUPPOSED: the heights, limits, signals and times. metres, mm, seconds', f'export Way to_{NAME}(){{List<Stop> l=new List<Stop>();']
for (n, a, b, side), t, g in zip(stops, due, go): o.append(f'    l.push(new Stop{{name:"{name(n)}",from:{round(a)},to:{round(b)},side:{side},due:{t},leave:{g}}});')
hs = np.interp(np.arange(0, L.s[-1], 10), L.s, y); nums = lambda a: ' '.join(str(int(v)) for v in a)
o += [f'    return new Way{{long_:{int(L.s[-1])},stops:l,high:numbers("{nums(np.round(hs * 1000))}"),', f'        caps:numbers("{nums(caps)}"),posts:numbers("{nums(posts)}")}};}}']; open(out, 'w').write('\n'.join(o) + '\n'); print(NAME, 'limits', caps, 'signals', len(posts), 'crossings', shut)
