#!/usr/bin/env python3
"""Enterprize and Alma Doepel in company in Hobsons Bay, drawn by the K7 host.
company.py still OUT.png | company.py clip OUTDIR FRAMES"""
import math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); from client import *
from PIL import Image
def scene(c, t):
    H = {}
    for n in ("bay", "westgate", "standing", "port0", "alma", "albatross", "dolphin"):
        d, v = load(n); st, H[n] = c.pack(d); assert st == OK, (n, st)
        if n == "standing": view = v[0]
    return H, view
def frame(c, H, view, t, tg, w, h, brg, rng, up, tgt=(17, 8.6), fov=640):
    hd = math.radians(115); fx, fz = math.sin(hd), -math.cos(hd); run = 2.9 * t; sx, sz = -fz, fx; O = (-150 + run * fx, 250 + run * fz)
    at = lambda f, s, u: (int((O[0] + f*fx + s*sx) * 1000), int(u * 1000), int((O[1] + f*fz + s*sz) * 1000)); yaw = 205000
    m = at(tgt[0], -20, tgt[1]); b = math.radians(brg); v = list(view)
    v[:7] = [int(m[0] + rng*1000*math.sin(b)), int(up*1000), int(m[2] - rng*1000*math.cos(b)), *m, fov]; v[17] = 290; v[18] = 3600
    a = t * .55; al = at(20 + 15*math.cos(a), 24 + 12*math.sin(a), 11 + 2*math.sin(a*2)); alh = 205000 + int(math.degrees(math.atan2(12*math.cos(a), -15*math.sin(a)))*1000)
    dr = [(H["bay"], 0, 0, 0, 0, 0), (H["westgate"], -1750000, 0, -3614000, -4000, 0), (H["alma"], *at(47, -40, 0), yaw, 1), (H["albatross"], *al, (alh + 180000) % 360000 - 180000, 0, 0, int(-22000*math.sin(a)))]
    for k in range(2):
        p = ((t + k*1.4) % 3.7) / 1.5
        if p < 1: q = at(17 + 3*k + 2.4*p, 7 + 2.2*k, -.5 + 7.6*p*(1-p)*.9); dr.append((H["dolphin"], *q, yaw, 0, int(-(0.5-p)*88000), 0))
    e = at(0, 0, 0); dr += [(H["port0"], *e, yaw, 1), (H["standing"], *e, yaw, 1)]
    st, f, _ = c.submit(tg, int(t*1000) + 20000, v, dr); assert st == OK, st; assert c.wait(f) == OK; st, px = c.read(tg, f, w, h); assert st == OK; return Image.frombuffer("RGBA", (w, h), px).convert("RGB")
if __name__ == "__main__":
    still = sys.argv[1] == "still"; w, h = (1920, 1080) if still else (1280, 720)
    host = Host((ALL, 1100)); c = host.ch[0]; H, view = scene(c, 0); st, tg = c.target(w, h); assert st == OK
    if still: frame(c, H, view, 5.9, tg, w, h, 212, 82, 3.6).save(sys.argv[2])
    else:
        out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True); n = int(sys.argv[3])
        for i in range(n): u = i / n; frame(c, H, view, i / 24, tg, w, h, 226 - 18*u, 90 - 8*u, 3 + 1.5*u).save(out / f"f{i:05d}.jpg", quality=94)
    print("OK", host.close())
