#!/usr/bin/env python3
"""The water that programs/splash_down prints, as the page reads it.   splash.py SPLASH.txt OUT.json

rings: the shape of the ring a blow sends out, 160 distances by 164 times, whole numbers in base 64, each `ring` high
strokes, in the order of strokes.json: drops, foam, puddles and the heap of water in front of the blade every 20 ms; and for whole strokes `wake`: 160 heights from ahead of the bow to astern, 56 rows out from the middle, each `high` metres
"""
import base64, json, sys
import numpy as np
rings, out, now = [], [], None
for l in open(sys.argv[1]):
    k, *w = l.split()
    if k == 'crew': now = dict(boat=int(w[0]), men=int(w[1]), rate=int(w[2]) / 1000, part=int(w[3]), drops=[], foam=[], puddles=[], blows=[], heap=[], w=[]); out.append(now); continue
    if k == 'rings': rings.append([int(x) for x in w]); continue
    w = [int(x) for x in w]
    if k == 'd': now['drops'].append(w)
    elif k == 'f': now['foam'].append(w)
    elif k == 'p': now['puddles'].append(w)
    elif k == 'b': now['blows'].append(w)
    elif k == 'm': now['heap'].append(w[1])
    elif k == 'w': now['w'].append(w)
def packed(a, kind):
    a = np.array(a, float); most = 127 if kind == np.int8 else 32767; top = np.abs(a).max() / most
    return base64.b64encode(np.round(a / top).astype(kind).tobytes()).decode(), top / 1e4
r, ring = packed(rings, np.int16)
for s in out:
    w = s.pop('w')
    if w: s['wake'], s['high'] = packed(w, np.int8)
json.dump(dict(rings=r, ring=ring, strokes=out), open(sys.argv[2], 'w'), separators=(',', ':')); print(len(out), 'strokes')
