"""Turns the photographs keepsakes.cap drew into what the pilot loads.   pack.py DRAWN SKY OUT
DRAWN holds 9.png to 11.png; SKY is a drawn sky, such as the midday one the harbour's own parts are made from.
Writes OUT/photo-0.webp to photo-2.webp (800 by 500). Needs Pillow."""
import pathlib, sys
from PIL import Image
src, sky, out = map(pathlib.Path, sys.argv[1:4])
out.mkdir(parents=True, exist_ok=True)
high = Image.open(sky).convert('RGB'); high = high.crop((0, 0, high.width, round(high.width * 5 / 8)) if high.height * 8 >= high.width * 5 else (0, 0, round(high.height * 8 / 5), high.height)).resize((800, 500), Image.LANCZOS)
for n in range(3):
    a = Image.open(src / f'{n + 9}.png').convert('RGBA').resize((800, 500), Image.LANCZOS); b = high.copy(); b.paste(a, (0, 0), a.getchannel('A'))
    b.save(out / f'photo-{n}.webp', quality=82, method=6)
