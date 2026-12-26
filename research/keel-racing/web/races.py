#!/usr/bin/env python3
"""Races as the page reads them, from what programs/race_down prints.   races.py OUT RACE.txt...
A line of JSON, then for each race five 16-bit numbers for every horse every fifth of a second: metres along the rail (1/16), out from it (cm), cm/s, thousandths of its strength in use, thousandths of its store left."""
import json
import sys

import numpy as np

index, blob = [], b''
for path in sys.argv[2:]:
    horses, home, leads, rows = [], [], [], []
    for line in open(path):
        w = line.split()
        if w[0] == 'horse':
            horses.append([int(x) for x in w[1:]])
        elif w[0] == 'home':
            home.append([int(w[1]), int(w[2])])
        elif w[0] == 'leads':
            leads.append([int(w[1]), int(w[2])])
        elif w[0] not in ('at', 'overlaps'):
            rows.append([int(x) for x in w])
    r = np.array(rows).reshape(-1, len(horses), 5)
    r[:, :, 0] = np.round(r[:, :, 0] * .16)
    assert r.min() >= 0 and r.max() < 65536
    index.append(dict(at=len(blob), n=len(r), gate=[h[0] for h in horses], home=home, leads=leads))
    blob += r.astype('<u2').tobytes()
top = json.dumps(index, separators=(',', ':')).encode()
top += b' ' * (-(len(top) + 1) % 4) + b'\n'
open(sys.argv[1], 'wb').write(top + blob)
print(len(index), 'races', len(top) + len(blob))
