"""Lays the strips main.cap wrote edge to edge, then the four screens side by side.   join.py FOLDER"""
import os, sys
from PIL import Image, ImageDraw
folder = sys.argv[1]
screens = []
for name in ('notice', 'calls', 'who', 'anyone'):
    paths = [os.path.join(folder, f'{name}-{k}.png') for k in range(4)]
    strips = [Image.open(p).convert('RGB') for p in paths]
    whole = Image.new('RGB', (strips[0].width, sum(s.height for s in strips)))
    y = 0
    for s in strips: whole.paste(s, (0, y)); y += s.height
    whole.save(os.path.join(folder, name + '.png'))
    for p in paths: os.remove(p)
    screens.append(whole)
w, h = screens[0].size
gap, edge = 56, 16
sheet = Image.new('RGB', (4 * w + 5 * gap, h + 2 * gap), '#dfe7e4')
for i, s in enumerate(screens):
    x = gap + i * (w + gap)
    ImageDraw.Draw(sheet).rounded_rectangle((x - edge, gap - edge, x + w + edge - 1, gap + h + edge - 1), 76, '#081820')
    mask = Image.new('L', (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), 60, 255)
    sheet.paste(s, (x, gap), mask)
sheet.save(os.path.join(folder, 'phone-calls.png'))
