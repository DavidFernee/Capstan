"""Turns what keepsakes.cap drew into what the pilot loads.   pack.py DRAWN SKY OUT
DRAWN holds 0.png to 8.png, the programs' objects, and 9.png to 11.png, the photographs; SKY is a drawn sky,
such as the midday one the harbour's own parts are made from. Writes OUT/emblems.webp (the objects in one row,
SIDE dots each) and OUT/photo-0.webp to photo-2.webp (800 by 500). Needs Pillow."""
import pathlib, sys
from PIL import Image
src, sky, out = map(pathlib.Path, sys.argv[1:4]); SIDE = 128
out.mkdir(parents=True, exist_ok=True)
row = Image.new('RGBa', (9 * SIDE, SIDE))
for n in range(9):                                  # each cut close and set in the middle, all at one size
    a = Image.open(src / f'{n}.png').convert('RGBA'); a = a.crop(a.getchannel('A').point(lambda v: 255 * (v > 20)).getbbox()).convert('RGBa')
    k = (SIDE - 6) / max(a.size); a = a.resize((round(a.width * k), round(a.height * k)), Image.LANCZOS)
    row.paste(a, (n * SIDE + (SIDE - a.width) // 2, (SIDE - a.height) // 2))
row.convert('RGBA').save(out / 'emblems.webp', quality=88, alpha_quality=95, method=6)
high = Image.open(sky).convert('RGB'); high = high.crop((0, 0, high.width, round(high.width * 5 / 8)) if high.height * 8 >= high.width * 5 else (0, 0, round(high.height * 8 / 5), high.height)).resize((800, 500), Image.LANCZOS)
for n in range(3):
    a = Image.open(src / f'{n + 9}.png').convert('RGBA').resize((800, 500), Image.LANCZOS); b = high.copy(); b.paste(a, (0, 0), a.getchannel('A'))
    b.save(out / f'photo-{n}.webp', quality=82, method=6)
