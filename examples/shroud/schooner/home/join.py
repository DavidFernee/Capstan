"""Lays the bands main.cap wrote edge to edge.   join.py FOLDER NAME"""
import os, sys
from PIL import Image
folder, name = sys.argv[1:]
paths = []
while os.path.exists(p := os.path.join(folder, f'{name}-{len(paths)}.png')): paths.append(p)
bands = [Image.open(p).convert('RGB') for p in paths]
whole = Image.new('RGB', (bands[0].width, sum(b.height for b in bands)))
y = 0
for b in bands: whole.paste(b, (0, y)); y += b.height
whole.save(os.path.join(folder, name + '.png'))
for p in paths: os.remove(p)
