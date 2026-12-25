#!/usr/bin/env python3
"""Browser smoke test on SwiftShader: every scene, a tiny benchmark, context loss."""
import functools, http.server, json, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
R = Path(__file__).resolve().parents[1] / "build/web"
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(R))); threading.Thread(target=srv.serve_forever, daemon=True).start()
out = Path(sys.argv[1]) if len(sys.argv) > 1 else None
with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]); g = b.new_page(viewport={"width": 720, "height": 520})
    errs = []; g.on("pageerror", lambda e: errs.append(str(e))); g.on("console", lambda m: errs.append(m.text) if m.type == "error" and "fonts" not in m.text and "ERR_" not in m.text else None)
    g.goto(f"http://127.0.0.1:{srv.server_port}/index.html"); g.wait_for_function("document.getElementById('wait').hidden", timeout=180000)
    g.click("#bp") if g.inner_text("#bp") == "Pause" else None
    for s in range(10):
        g.evaluate(f"k7show({s})"); g.wait_for_timeout(14000 if s in (1, 2, 3, 6, 7, 8) else 6000)
        assert not g.inner_text("#wait"), g.inner_text("#wait")
        if out: g.screenshot(path=str(out / f"web{s}.png"))
    r = g.evaluate("k7bench(6,320,180)"); assert r and len(r["results"]) == 4 and r["shader_compiles"] == 18, r
    print("PASS: browser build renders all ten views and completes the benchmark on", r["renderer"][:60])
    g.evaluate("window.x=document.getElementById('gl').getContext('webgl2').getExtension('WEBGL_lose_context');x.loseContext()"); g.wait_for_timeout(500); assert "lost" in g.inner_text("#wait")
    g.evaluate("x.restoreContext()"); g.wait_for_function("document.getElementById('wait').hidden", timeout=120000)
    r = g.evaluate("k7bench(4,320,180)"); assert r and len(r["results"]) == 4; print("PASS: real WebGL context loss and restore, then the benchmark again")
    assert not errs, errs; b.close()
