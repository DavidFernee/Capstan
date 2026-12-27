#!/usr/bin/env python3
"""Where a jockey's feet and hands belong on one build of horse, for programs/jockey_down.   seats.py HORSES_FOLDER WHICH OUT.csv
Eight moments of the race gallop, a third of the twenty-four that horse_down prints, and then the horse standing: withers, irons and hands, millimetres."""
import sys
folder, which, out = sys.argv[1:4]
def seat(name):
    with open(f'{folder}/{which}_{name}.txt') as f:
        for line in f:
            if line.startswith('seat'): return line.split()[1:16]
rows = [seat(f'2_{k}') for k in range(0, 24, 3)] + [seat('0_0')]
open(out, 'w').write('\n'.join(','.join(r) for r in rows) + '\n')
