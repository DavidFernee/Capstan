#!/usr/bin/env python3
"""Portraits of the crew, to judge heads, hair, hands and cloth close to.
faces.py OUT.png [wind cm/s] [close|face|half|full] [turn degrees] [ms] [kind] [who,who,...]"""
import math, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); from client import *
from PIL import Image
K7 = Path(__file__).resolve().parents[1]
def stances(kind, who, at=700, walked=300):
    """Each person's own height, bones and muscles, from capstan/stand.cap."""
    r = subprocess.run([str(K7 / "build/stand-native"), str(kind), str(at), str(walked), *who], capture_output=True, text=True, check=True).stdout.split("\n")
    return [[int(x) for x in l.split()] for l in r if l]
if __name__ == "__main__":
    out = sys.argv[1]; wind = int((sys.argv + ["300"])[2]) if len(sys.argv) > 2 else 300; shot = sys.argv[3] if len(sys.argv) > 3 else "face"; turn = float(sys.argv[4]) if len(sys.argv) > 4 else 25; ms = int(sys.argv[5]) if len(sys.argv) > 5 else 4000; kind = int(sys.argv[6]) if len(sys.argv) > 6 else 0; who = sys.argv[7].split(",") if len(sys.argv) > 7 else [f"crew{i}" for i in range(8)]
    tall = [s[0] for s in stances(kind, who)]; joints = [s[1:] for s in stances(kind, who)]
    look = {"face": (1.0, 1.655, 1.655, 340, 420, 480), "close": (.78, 1.65, 1.645, 360, 800, 900), "portrait": (.95, 1.65, 1.63, 260, 800, 1000), "half": (2.0, 1.62, 1.33, 500, 420, 560), "full": (3.3, 1.5, .92, 640, 420, 760)}[shot]; far, eye, at, fov, w, h = look
    host = Host((ALL, 1100)); c = host.ch[0]; st, tg = c.target(w, h); assert st == OK, st; ims = []
    for i, name in enumerate(who):
        st, p = c.pack(load(name)[0]); assert st == OK, st
        a = math.radians(180 + turn); up = 0 if shot == "full" else tall[i]/1770 - 1; v = [int(far*1000*math.cos(a)), int(5000 + (eye + 1.6*up)*1000), int(far*1000*math.sin(a)), 0, int(5000 + (at + 1.6*up)*1000), 0, fov, 215000, 38000, 360, 230, wind, 62000, 1000, 30, 66, 52, 0, 0, 15300, 5000, 17000, 0, 0]
        st, f, _ = c.submit(tg, ms, v, [(p, 0, 5000, 0, 0, 1 << 16)], [joints[i]]); assert st == OK, st; assert c.wait(f) == OK; st, px = c.read(tg, f, w, h); assert st == OK
        ims.append(Image.frombuffer("RGBA", (w, h), px).convert("RGB")); c.release(p)
    n = 2 if shot in ("close", "portrait") else 4; s = Image.new("RGB", (w*n, h*((len(who) + n - 1)//n))); [s.paste(m, (i % n * w, i // n * h)) for i, m in enumerate(ims)]; s.save(out); print("OK", host.close())
