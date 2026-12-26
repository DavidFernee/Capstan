#!/usr/bin/env python3
"""Pictures of the schooner at the quay from all round, a sixtieth of a turn apart, for the page to show and turn while she herself is
on her way. Drawn by the page itself (build/web must be built and whole), so that she takes a picture's place without a jump.
Usage: round_pictures.py [t|w] [DEGREES ...]; writes build/web/round/t001.webp ... (a telephone held upright) and w001.webp ... (on its side)."""
import functools, http.server, io, sys, threading
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright
W = Path(__file__).resolve().parents[1] / "build/web"
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(W)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
turns = [int(a) for a in sys.argv[1:] if a.isdigit()] or range(1, 360, 6)
(W / "round").mkdir(exist_ok=True)
HOLD = "window.voyage={ease(a){clock=5;cam=0;Object.assign(orbit,{a});Object.assign(eased,orbit)},"
def patched(route):
    r = route.fetch(); s = r.text(); assert s.count("window.voyage={") == 1
    route.fulfill(response=r, body=s.replace("window.voyage={", HOLD))
with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
    for name, seen, kept in (("t", (540, 844), (480, 750)), ("w", (844, 390), (844, 390))):
        if {"t", "w"} & set(sys.argv[1:]) and name not in sys.argv[1:]: continue
        g = b.new_page(viewport={"width": seen[0], "height": seen[1]}, device_scale_factor=1.5)
        g.route("**/gempier.html", patched); g.goto(f"http://127.0.0.1:{srv.server_port}/gempier.html")
        g.wait_for_function("window.voyage&&voyage.whole", timeout=300000)
        g.evaluate("voyage.film(true);for(const e of document.body.children)if(e.id!='gl')e.style.display='none';voyage.jump(0)")
        for a in turns:
            g.evaluate("a=>{voyage.ease(a);voyage.step(0);voyage.step(0)}", a)
            im = Image.open(io.BytesIO(g.screenshot(timeout=60000))).convert("RGB").resize(kept, Image.LANCZOS)
            assert max(im.convert("L").resize((64, 64)).getextrema()) > 60 and len(im.resize((64, 64)).getcolors(4096)) > 200, f"{name}{a:03d} is blank"   # the graphics may have stopped
            im.save(W / f"round/{name}{a:03d}.webp", "WEBP", quality=40, method=6)
        g.close()
    b.close()
