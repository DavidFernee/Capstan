#!/usr/bin/env python3
"""The ground's pictures, cut from those that keel-rail's web/stuffs.py makes (Poly Haven, CC0).   ground.py FOLDER_WITH_look.webp_AND_feel.webp     writes build/page/ground.webp: four looks, then four feels"""
import re, sys
from pathlib import Path
from PIL import Image

here = Path(__file__).resolve().parents[1]; stuffs = (here.parent / 'keel-rail/web/stuffs.py').read_text(); names = re.findall(r"'(\w+)'", re.search(r'LIST = \[(.*?)\]', stuffs, re.S)[1])
WANTED = ['asphalt_02', 'concrete_pavement', 'grass_ground', 'gravel_ground_01']
pictures = [Image.open(Path(sys.argv[1]) / f'{n}.webp').convert('RGB') for n in ('look', 'feel')]; w = pictures[0].width; out = Image.new('RGB', (w, w * 8))
for i, p in enumerate(pictures):
    for k, n in enumerate(WANTED): at = names.index(n); out.paste(p.crop((0, at * w, w, at * w + w)), (0, (i * 4 + k) * w))
out.save(here / 'build/page/ground.webp', quality=82, method=6); print(out.size)
