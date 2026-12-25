#!/usr/bin/env python3
"""Pictures of the guests at the party, dressed and dancing, to judge clothes, hands, feet and skirts close to.
dancers.py OUT.png [full|half|feet|back] [turn degrees] [ways] [time] [guest,guest,...] [greet]   time in hundredths of a second; several times: 700+40x6"""
import math, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); from client import *
from PIL import Image
K7 = Path(__file__).resolve().parents[1]; arg = lambda i, d: sys.argv[i] if len(sys.argv) > i else d
def poses(guest, ways, t, greet):
    r = subprocess.run([str(K7 / "build/party-native"), "pose", str(guest), str(ways), str(t), str(greet)], capture_output=True, text=True, check=True).stdout.split("\n"); return [[int(x) for x in l.split()][1:] for l in r if l]
if __name__ == "__main__":
    shot, turn, ways, at, who, greet = arg(2, "full"), float(arg(3, "25")), arg(4, "64"), arg(5, "700"), [int(x) for x in arg(6, "0,1,2,3,4,5,6,7,8,9,10").split(",")], arg(7, "0")
    times = [int(at)] if "+" not in at else [int(at.split("+")[0]) + i * int(at.split("+")[1].split("x")[0]) for i in range(int(at.split("x")[1]))]
    far, eye, look, fov, w, h = {"full": (3.4, 1.45, .98, 640, 330, 600), "half": (1.9, 1.5, 1.28, 500, 420, 480), "feet": (1.7, .8, .30, 500, 420, 400), "back": (3.4, 1.45, .98, 640, 330, 600)}[shot]
    host = Host((ALL, 1100)); c = host.ch[0]; st, tg = c.target(w, h); assert st == OK, st; ims = []
    for g in who:
        st, body = c.pack(load(f"guest{g}")[0]); assert st == OK, st; skirt = 0; f = K7 / f"build/skirt{g}.k7"
        if f.exists() and f.stat().st_size: st, skirt = c.pack(load(f"skirt{g}")[0]); assert st == OK, st
        st, deck = c.pack(load("board")[0]); assert st == OK
        for t in times:
            p = poses(g, ways, t, greet); a = math.radians(180 + turn)
            v = [int(far*1000*math.cos(a)), int(5000 + eye*1000), int(far*1000*math.sin(a)), 0, int(5000 + look*1000), 0, fov, 215000, 38000, 360, 230, 200, 62000, 1000, 30, 66, 52, 0, 0, 15300, 5000, 17000, 0, 0]
            d = [(deck, z, 5000 - 32, 1040, 0, 0, 90000, 0) for z in ()] + [(body, 0, 5000, 0, 0, 1 << 16)] + ([(skirt, 0, 5000, 0, 0, 2 << 16)] if skirt else [])
            st, fence, _ = c.submit(tg, 4000, v, d, p[:len(d)]); assert st == OK, st; assert c.wait(fence) == OK; st, px = c.read(tg, fence, w, h); assert st == OK
            ims.append(Image.frombuffer("RGBA", (w, h), px).convert("RGB"))
        c.release(body); c.release(deck)
        if skirt: c.release(skirt)
    n = min(len(ims), 6); s = Image.new("RGB", (w*n, h*((len(ims) + n - 1)//n))); [s.paste(m, (i % n * w, i // n * h)) for i, m in enumerate(ims)]; s.save(sys.argv[1]); print("OK", host.close())
