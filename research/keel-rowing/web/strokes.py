#!/usr/bin/env python3
"""The strokes that programs/strokes_down prints, as the page reads them.   strokes.py STROKES.txt OUT.json"""
import json, sys
out, now, mass, drag = [], None, 0, 0
for l in open(sys.argv[1]):
    w = l.split()
    if w[0] == 'mass': mass, drag = int(w[1]) / 10, int(w[2]) / 100
    elif w[0] == 'crew': boat, men, rate, effort, speed, watts, drive, a, b, part = map(int, w[1:]); now = dict(boat=boat, men=men, part=part, rate=rate / 1000, speed=speed, watts=watts, drive=drive, from_=a, to=b, mass=mass, drag=drag, m=[]); out.append(now)
    elif w[0] == 'end': now['ms'], now['metres'] = int(w[1]), int(w[2])
    else: now['m'].append([int(x) for x in w])
json.dump(out, open(sys.argv[2], 'w'), separators=(',', ':')); print(len(out), 'strokes')
