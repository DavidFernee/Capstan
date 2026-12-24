#!/usr/bin/env python3
"""One of the crew showing calm, surprise, anger, disgust, contempt, happiness, fear and sadness, to judge whether each can be told.
moods.py OUT.png WHO [turn degrees]"""
import math, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); from client import *
from PIL import Image
K7 = Path(__file__).resolve().parents[1]; out, who = sys.argv[1:3]; a = math.radians(180 + float((sys.argv + ["342"])[3] if len(sys.argv) > 3 else 342))
host = Host((ALL, 1100)); c = host.ch[0]; w, h = 420, 480; st, tg = c.target(w, h); st, p = c.pack(load(f"crew{who}")[0]); assert st == OK, st; ims = []
for l in subprocess.run([str(K7 / "build/moods-native"), who], capture_output=True, text=True, check=True).stdout.splitlines():
    tall, *m = (int(x) for x in l.split()); y = 5000 + 1628 * tall // 1770; far = 640
    v = [int(far*math.cos(a)), y + 6, int(far*math.sin(a)), 0, y, 0, 420, 215000, 38000, 360, 230, 200, 62000, 1000, 30, 66, 52, 0, 0, 15300, 5000, 17000, 0, 0]
    st, f, _ = c.submit(tg, 4000, v, [(p, 0, 5000, 0, 0, 1 << 16)], [m]); assert st == OK, st; assert c.wait(f) == OK; st, px = c.read(tg, f, w, h); ims.append(Image.frombuffer("RGBA", (w, h), px).convert("RGB"))
s = Image.new("RGB", (w*4, h*2)); [s.paste(m, (i % 4 * w, i // 4 * h)) for i, m in enumerate(ims)]; s.save(out); print("OK", host.close())
