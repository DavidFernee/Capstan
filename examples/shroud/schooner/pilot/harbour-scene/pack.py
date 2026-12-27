"""Turns drawn plates into what the pilot loads.   pack.py PLATES LIGHT OUT [raw]
PLATES holds 0-LIGHT.png to 3-LIGHT.png: sky, shore, schooner, ketch. Writes OUT/LIGHT.txt, the background's list,
and its pictures as OUT/LIGHT-N.webp or, for a program that has no decoder, OUT/LIGHT-N.raw: blue, green, red and
alpha a dot, multiplied already. Needs Pillow."""
import pathlib, sys
from PIL import Image
src, light, out = pathlib.Path(sys.argv[1]), int(sys.argv[2]), pathlib.Path(sys.argv[3]); raw = 'raw' in sys.argv; coarse = 'coarse' in sys.argv
out.mkdir(parents=True, exist_ok=True)
SEA = ['16 52 66 62', '58 92 104 40', '14 78 104 74', '6 15 28 44'][light]
SUN = ['-65 26 210 255 176 96 620 9 0 -1', '150 78 260 255 226 176 520 10 0 -1', None, '-250 368 150 214 226 255 420 9 0 -1'][light]
pics, sizes, lines = [], [], []
for n in range(4):
    a = Image.open(src / f'{n}-{light}.png'); half = {0: 2, 1: 3, 2: 4, 3: 4}[n]; line = 0
    if n >= 2:                                      # cut close, the middle kept in the middle, the last row at the water
        up = {2: 430, 3: 125}[n]; a = a.convert('RGBA'); b = a.getchannel('A').point(lambda v: 255 * (v > 24)).getbbox(); w = a.width // 2; r = max(w - b[0], b[2] - w)
        line = round((b[3] - up * 2) / 2); a = a.crop((w - r, b[1], w + r, b[3]))
    if n == 0: a = a.convert('RGB')
    if coarse and half > 2: a = a.resize((a.width * 2 // half, a.height * 2 // half), Image.LANCZOS); half = 2
    pics.append(a); sizes.append((a.width, a.height, half)); lines.append(line)
t = ['background 1', f'sea {SEA}'] + ['picture %d %d %d' % s for s in sizes] + ['sky 0 44 80']
if light in (0, 3): t += ['stars %d' % (90 if light == 0 else 330)]
if SUN: t += ['light ' + SUN]
t += ['shore 1']
if light in (0, 3):                                 # the lighthouse, the cottage and the shed
    t += ['light -331 58 46 255 226 160 900 2 8 -1', 'light -372 13 9 255 196 110 800 1 0 -1', 'light -500 8 10 255 190 100 800 1 0 -1', 'light 590 9 8 255 200 120 700 1 0 -1', 'light 640 13 7 255 200 120 700 1 0 -1']
at = len(t) - 1 - len(sizes)       # which line the first of those afloat is, the pictures aside
t += ['afloat 3 -262 120 %d 62 8 7 5 10' % round(lines[3] * 62 / 100), 'afloat 3 -128 -60 %d 100 10 9 6 14' % lines[3], 'afloat 2 348 0 %d 100 9 14 8 16' % lines[2]]
if light in (0, 3):
    t += ['light 13 92 13 255 240 200 900 1 0 %d' % at, 'light 13 92 15 255 240 200 900 1 0 %d' % (at + 1), 'light 79 371 22 255 240 200 1000 1 0 %d' % (at + 2)]
    t += ['light %d %d 17 255 184 96 900 1 0 %d' % (x, y, at + 2) for x, y in ((-116, 38), (-102, 38), (-6, 37), (10, 37), (26, 37))]
(out / f'{light}.txt').write_text('\n'.join(t) + '\n')
for n, a in enumerate(pics):
    if raw: (out / f'{light}-{n}.raw').write_bytes(a.convert('RGBa' if a.mode == 'RGBA' else 'RGBA').tobytes('raw', 'BGRa' if a.mode == 'RGBA' else 'BGRA'))
    else: a.save(out / f'{light}-{n}.webp', quality=[84, 80, 84, 80][n], alpha_quality=90, method=6)
