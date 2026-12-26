#!/usr/bin/env python3
"""Writes lib/route.cap, the way as the rules need it, from the same line that the page is cut from.   route.py FOLDER_OF_MAPS ../../lib/route.cap"""
import sys, numpy as np
from line import Line
L = Line(sys.argv[1]); high = np.interp(np.arange(0, L.s[-1], 10), L.s, L.y); DUE = [(0, 25), (190, 215), (295, 320), (402, 427), (545, 575)]
out = ['// Written by web/world/route.py from open maps (OpenStreetMap contributors by way of Overture Maps, ODbL): how long the way is, its platforms, and how high its rails lie.',
       '// REAL: where the platforms are. SUPPOSED: the heights, and the times, which are a good run by the driver in lib/driving.cap with a little to spare. metres, mm, seconds',
       f'export Way to_hawthorn(){{List<Stop> l=new List<Stop>();']
for (n, a, b, side), (due, go) in zip(L.stops, DUE): out.append(f'    l.push(new Stop{{name:"{n.title()}",from:{round(a)},to:{round(b)},side:{side},due:{due},leave:{go}}});')
out.append(f'    return new Way{{long_:{int(L.s[-1])},stops:l,high:numbers("' + ' '.join(str(int(round(h * 1000))) for h in high) + '"),caps:limits(),posts:signals()};}')
open(sys.argv[2], 'w').write('\n'.join(out) + '\n')
