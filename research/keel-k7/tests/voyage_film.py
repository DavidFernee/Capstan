#!/usr/bin/env python3
"""Look at the voyage page off screen. look OUT tick:camera... | clip OUT START FRAMES RATE CAMERA"""
import functools, http.server, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
R = Path(__file__).resolve().parents[1] / "build/web"
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(R))); threading.Thread(target=srv.serve_forever, daemon=True).start()
STEP = """dt=>new Promise(async r=>{const f=()=>new Promise(q=>requestAnimationFrame(q));await f();let e=voyage.step(dt),n=0;while(e==-5&&n++<900){await new Promise(q=>setTimeout(q,20));e=voyage.step(0)}await f();r(e)})"""
with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]); g = b.new_page(viewport={"width": 1280, "height": 720})
    g.on("pageerror", lambda e: print("PAGE ERROR", e, flush=True)); g.on("console", lambda m: print("CONSOLE", m.text) if m.type == "error" and "ERR_" not in m.text else None)
    g.goto(f"http://127.0.0.1:{srv.server_port}/gempier.html"); g.wait_for_function("window.voyage&&(voyage.ready()||/could not/.test(document.getElementById('say').textContent))", timeout=400000)
    assert g.evaluate("voyage.ready()"), g.inner_text("#say"); g.evaluate("voyage.film(true)"); print("times", g.evaluate("JSON.stringify(voyage.times())")); out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "look":
        assert g.evaluate(STEP, .1) == 0; g.screenshot(path=str(out / "card.png")); g.evaluate("voyage.start()")
        for k, a in enumerate(sys.argv[3:]):
            t, c = map(int, a.split(":")); g.evaluate(f"voyage.jump({t});voyage.cam({c})")
            for _ in range(2): assert g.evaluate(STEP, .05) == 0
            g.screenshot(path=str(out / f"look{k}.png")); print(t, c, g.inner_text("#say").replace("\n", " | "), "|", g.inner_text("#top").replace("\n", " "), flush=True)
    else:
        st, n, rate, cam = map(int, sys.argv[3:7]); g.evaluate("voyage.start()"); g.evaluate(f"voyage.jump({st});voyage.cam({cam});voyage.rate({rate})")
        for i in range(n): assert g.evaluate(STEP, 1 / 24) == 0; g.screenshot(path=str(out / f"f{i:05d}.jpg"), type="jpeg", quality=94)
        print("FILMED", n)
    b.close()
