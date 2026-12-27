"""Cuts Aldis's sample people out of its artwork as plain red, green and blue.   faces.py ART.png out.rgb"""
import pathlib, sys
from PIL import Image
art = Image.open(sys.argv[1]).convert('RGB')
sheet = Image.new('RGB', (336, 305))
# Where each is in the artwork, and where aldis.cap looks for it: a caller, you, James Ward, a fingerprint.
for box, at in (((158, 512, 492, 721), (0, 0)), ((503, 526, 625, 612), (0, 209)), ((184, 302, 226, 344), (124, 209)), ((948, 191, 1044, 283), (168, 209))):
    sheet.paste(art.crop(box), at)
pathlib.Path(sys.argv[2]).write_bytes(sheet.tobytes())
