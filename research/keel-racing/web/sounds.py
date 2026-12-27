#!/usr/bin/env python3
"""Packs what programs/sound_down.cap worked out, for the page.   sounds.py OUT.bin FEET.txt SOUNDS.txt...
The first line of the file is JSON: `feet`, when each foot of each build and pace comes down, thousandths of a stride; and for each kind of sound a list of [where, how many, a second, pascals at the
fullest]. Then the sounds, 16 bits a number, a metre from where they are made. A hoof is kept for as long as it is on the ground: the clods it throws, which patter down half a second later a
fiftieth as loud, are left off. Nothing else is changed. Needs numpy."""
import json
import sys

import numpy as np

HOOF = .115  # seconds

feet, heard, data, at = {}, {}, [], 0
for line in open(sys.argv[2]):
    _, build, pace, *lands = line.split()
    feet[build + pace] = [int(x) for x in lands]
for path in sys.argv[3:]:
    for text in open(path).read().split('sound ')[1:]:
        head, *numbers = text.split('\n')
        name, rate = head.split()
        x = np.array([int(n) for n in numbers if n]) / 1e6
        if name in ('fore', 'hind'):
            x = x[:round(int(rate) * HOOF)].copy()
            x[-240:] *= np.linspace(1, 0, 240)
        full = abs(x).max()
        data.append(np.round(x / full * 32767).astype('<i2').tobytes())
        heard.setdefault(name, []).append([at, len(x), int(rate), round(float(full), 4)])
        at += len(x) * 2
with open(sys.argv[1], 'wb') as f:
    f.write(json.dumps({'feet': feet, **heard}).encode() + b'\n' + b''.join(data))
print(sys.argv[1], at, {k: len(v) for k, v in heard.items()})
