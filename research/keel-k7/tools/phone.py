#!/usr/bin/env python3
"""The page for a telephone, from the one page there is: the light models on whatever it is opened with, its own name, and a still
picture of her at the quay to look at while she loads. Usage: phone.py [PICTURE.jpg]; writes build/web/phone.html."""
import base64, sys
from pathlib import Path
K = Path(__file__).resolve().parents[1]
s = (K / "web/gempier.html").read_text()
def put(a, b):
    global s
    assert s.count(a) == 1, a; s = s.replace(a, b)
put('<html lang="en">', '<html lang="en" data-models="light">')
put("<title>Yanonung Quay to Gem Pier</title>", "<title>Enterprize, Melbourne to Williamstown</title>")
put("Animated crew work the tiller, halyards, fenders and lines.", "Animated crew work the tiller and halyards, bring fenders and boards out, climb with lanyards, and handle mooring and heaving lines. Made to run on a phone.")
P = Path(sys.argv[1]) if len(sys.argv) > 1 else K / "web/poster.jpg"
if P.exists():
    b = P.read_bytes(); assert b[:2] == b"\xff\xd8"
    put("#poster{", "#poster{background-image:url(data:image/jpeg;base64," + base64.b64encode(b).decode() + ")!important;")
(K / "build/web/phone.html").write_text(s)
