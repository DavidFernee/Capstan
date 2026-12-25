#!/usr/bin/env python3
"""Drives the real Windward page one step at a time. film.py look OUTDIR takes
stills; film.py shots OUTDIR A B films frames A..B of the storyboard."""
import functools, http.server, sys, threading, time
from pathlib import Path
from playwright.sync_api import sync_playwright
R = Path(__file__).resolve().parents[1] / "build/web"
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(R))); threading.Thread(target=srv.serve_forever, daemon=True).start()
def page(p, w=1280, h=720):
    b = p.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]); g = b.new_page(viewport={"width": w, "height": h})
    g.on("pageerror", lambda e: print("PAGE ERROR", e, flush=True)); g.on("console", lambda m: print("CONSOLE", m.text) if m.type == "error" and "ERR_" not in m.text else None)
    g.goto(f"http://127.0.0.1:{srv.server_port}/windward.html"); g.wait_for_function("window.windward&&(windward.ready()||/could not/.test(document.getElementById('say').textContent))", timeout=240000)
    assert g.evaluate("windward.ready()"), g.inner_text("#say"); g.evaluate("windward.film(true)"); return b, g
FPS = 24
# seconds, tick to start at, helm orders on the way (tick, what, value), order at the start,
# camera (0 orbit, 1 helm, 2 masthead, 3 boat), bearing it stands on (absolute, or "bow"+degrees), height, range, time rate, drift
SHOTS = [
 (5, 20, [], None, 0, 212, .06, 50, 1, (-.045, .003, -.6)),
 (4, 170, [], None, 1, 0, 0, 0, 1, None),
 (6, 880, [], None, 0, "bow+52", .012, 27, 1, (-.03, 0, 0)),
 (6, 1500, [(1200, 5, 1530)], (3, 0), 0, 214, .13, 48, 10, (.02, .004, 0)),
 (5, 3300, [(2300, 5, 300)], None, 2, 0, 0, 0, 4, None),
 (5, 3700, [], None, 0, 236, .015, 58, 1, (.03, 0, -.5)),
 (6, 4300, [(3900, 5, 3300)], None, 0, 82, .035, 62, 1, (.03, 0, .6)),
]
def run(g, i):
    secs, at, orders, now, cam, brg, e, r, rate, drift = SHOTS[i]
    for t, a, b in orders: g.evaluate(f"windward.skip(Math.max(0,{t}-windward.read(17)));windward.do({a},{b})")
    g.evaluate(f"windward.skip(Math.max(0,{at}-windward.read(17)))")
    if now: g.evaluate(f"windward.do({now[0]},{now[1]})")
    a = f"{brg[4:]}*Math.PI/180" if isinstance(brg, str) else f"({brg}-windward.read(2)/10)*Math.PI/180"
    g.evaluate(f"windward.rate({rate});windward.cam({cam},{{a:{a},e:{e},r:{r}}})"); return secs, drift
STEP = """([dt,o])=>new Promise(async r=>{const f=()=>new Promise(q=>requestAnimationFrame(q));await f();if(o)windward.nudge(o[0]*dt,o[1]*dt,o[2]*dt);let e=windward.step(dt),n=0;
 while(e==-5&&n++<400){await new Promise(q=>setTimeout(q,20));e=windward.step(0)}await f();r(e)})"""
if __name__ == "__main__":
    out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b, g = page(p); g.evaluate("windward.start()")
        if sys.argv[1] == "look":
            for i in range(len(SHOTS)):
                run(g, i)
                for _ in range(2): assert g.evaluate(STEP, [1.4, None]) == 0
                g.screenshot(path=str(out / f"look{i}.png")); print(i, g.inner_text("#top").replace("\n", " "), "|", g.inner_text("#say"), flush=True)
        else:
            n = 0; t0 = time.time()
            for i in range(len(SHOTS)):
                secs, drift = run(g, i)
                for k in range(int(secs * FPS)):
                    assert g.evaluate(STEP, [1 / FPS, drift]) == 0; g.screenshot(path=str(out / f"f{n:05d}.jpg"), type="jpeg", quality=94); n += 1
                    if n % 24 == 0: print(n, round(time.time() - t0), "s", flush=True)
            print("FILMED", n, flush=True)
        b.close()
