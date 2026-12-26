"""Joins the interleaved rows that programs/photo.cap writes: join.py part0.png part1.png ... beach.png"""
import sys
import numpy as np
from PIL import Image

*parts, out = sys.argv[1:]
rows = [np.asarray(Image.open(p).convert("RGB")) for p in parts]
whole = np.zeros((sum(len(r) for r in rows), rows[0].shape[1], 3), np.uint8)
for i, r in enumerate(rows):
    whole[i :: len(rows)] = r
Image.fromarray(whole).save(out)
