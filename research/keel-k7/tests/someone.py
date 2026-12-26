#!/usr/bin/env python3
"""The person described at the top of lib/people/someone.cap, drawn from in front, from the side and close to. someone.py OUT.png"""
import math, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); from client import *
from PIL import Image
K7 = Path(__file__).resolve().parents[1]
for n in ("someone0", "someoneskirt0"): (K7 / f"build/{n}.k7").write_bytes(subprocess.run([str(K7 / "build/crew_pack-native"), n], check=True, capture_output=True).stdout)
p = [[int(x) for x in l.split()][1:] for l in subprocess.run([str(K7 / "build/party-native"), "someone"], check=True, capture_output=True, text=True).stdout.split("\n") if l]
W, H = 560, 900; host = Host((ALL, 1100)); c = host.ch[0]; st, tg = c.target(W, H); assert st == OK, st; ims = []
packs = []
for n in ("someone0", "someoneskirt0"): st, k = c.pack(load(n)[0]); assert st == OK, st; packs.append(k)
for far, eye, look, turn, fov in ((4.2, 1.25, .90, 15, 520), (4.2, 1.25, .90, 100, 520), (1.6, 1.62, 1.50, 12, 420)):
    a = math.radians(180 + turn); v = [int(far*1000*math.cos(a)), int(5000 + eye*1000), int(far*1000*math.sin(a)), 0, int(5000 + look*1000), 0, fov, int((150 + turn) % 360*1000), 38000, 360, 230, 200, 62000, 1000, 30, 66, 52, 0, 0, 15300, 5000, 17000, 0, 0]
    st, f, _ = c.submit(tg, 4000, v, [(packs[0], 0, 5000, 0, 0, 1 << 16), (packs[1], 0, 5000, 0, 0, 2 << 16)], p); assert st == OK, st; assert c.wait(f) == OK; st, px = c.read(tg, f, W, H); ims.append(Image.frombuffer("RGBA", (W, H), px).convert("RGB"))
s = Image.new("RGB", (W*3, H)); [s.paste(m, (i*W, 0)) for i, m in enumerate(ims)]; s.save(sys.argv[1]); print("OK", host.close())
