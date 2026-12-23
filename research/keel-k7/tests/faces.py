#!/usr/bin/env python3
"""Portraits of the crew, to judge heads, hair, hands and cloth close to.
faces.py OUT.png [wind cm/s] [face|half|full] [turn degrees] [ms]"""
import math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); from client import *
from PIL import Image
REST = [0,950,0, 0,1400,0, -15,1650,0, 0,1430,185, 40,1150,235, -30,915,255, 0,1430,-185, 40,1150,-235, -30,915,-255, 0,930,95, 0,510,105, 10,90,110, -170,40,125, 0,930,-95, 0,510,-105, 10,90,-110, -170,40,-125, -160,1650,0]
if __name__ == "__main__":
    out = sys.argv[1]; wind = int((sys.argv + ["300"])[2]) if len(sys.argv) > 2 else 300; shot = sys.argv[3] if len(sys.argv) > 3 else "face"; turn = float(sys.argv[4]) if len(sys.argv) > 4 else 25; ms = int(sys.argv[5]) if len(sys.argv) > 5 else 4000
    look = {"face": (1.0, 1.655, 1.655, 340, 420, 480), "half": (2.0, 1.62, 1.33, 500, 420, 560), "full": (3.3, 1.5, .92, 640, 420, 760)}[shot]; far, eye, at, fov, w, h = look
    host = Host((ALL, 1100)); c = host.ch[0]; st, tg = c.target(w, h); assert st == OK, st; ims = []
    for i in range(8):
        st, p = c.pack(load(f"crew{i}")[0]); assert st == OK, st
        a = math.radians(180 + turn); v = [int(far*1000*math.cos(a)), int(5000 + eye*1000), int(far*1000*math.sin(a)), 0, int(5000 + at*1000), 0, fov, 215000, 38000, 360, 230, wind, 62000, 1000, 30, 66, 52, 0, 0, 15300, 5000, 17000, 0, 0]
        st, f, _ = c.submit(tg, ms, v, [(p, 0, 5000, 0, 0, 1 << 16)], [REST]); assert st == OK, st; assert c.wait(f) == OK; st, px = c.read(tg, f, w, h); assert st == OK
        ims.append(Image.frombuffer("RGBA", (w, h), px).convert("RGB")); c.release(p)
    s = Image.new("RGB", (w*4, h*2)); [s.paste(m, (i % 4 * w, i // 4 * h)) for i, m in enumerate(ims)]; s.save(out); print("OK", host.close())
