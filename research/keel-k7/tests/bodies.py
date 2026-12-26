#!/usr/bin/env python3
"""The bodies under the clothes (lib/people/bare), to judge necks, shoulders, backs, knees and ankles.
bodies.py OUT.png WHO,WHO,... [KIND,KIND,...] [turn,turn,... degrees] [full|top|legs|knee] : a row for each person, a column for each stance and turn.
WHO: crew0..7 or person0..63. KIND: as in people/motion; 0 stands, 8 calls with an arm up, 11 reaches overhead. Turn 0 is from in front, 180 from behind."""
import math, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); from client import *; from faces import stances
from PIL import Image
K7 = Path(__file__).resolve().parents[1]; arg = sys.argv + [None] * 6
out, who = arg[1], arg[2].split(","); kinds = [int(k) for k in (arg[3] or "0").split(",")]; turns = [float(t) for t in (arg[4] or "0,90,180").split(",")]
far, eye, at, fov, w, h = {"full": (3.4, 1.35, .93, 640, 300, 620), "top": (1.9, 1.55, 1.36, 440, 400, 370), "legs": (2.3, .75, .5, 560, 300, 500), "knee": (1.3, .62, .45, 460, 420, 460)}[arg[5] or "full"]
host = Host((ALL, 1100)); c = host.ch[0]; st, tg = c.target(w, h); assert st == OK, st; ims = []
for name in who:
    pack = subprocess.run([str(K7 / "build/crew_pack-native"), name.replace("person", "bare").replace("crew", "barecrew")], check=True, capture_output=True).stdout
    st, p = c.pack(pack); assert st == OK, (name, st)
    for k in kinds:
        tall, *m = stances(k, [name], 200 if k else 700)[0]; up = tall / 1770
        for t in turns:
            a = math.radians(180 + t); v = [int(far*1000*math.cos(a)), int(5000 + eye*1000*up), int(far*1000*math.sin(a)), 0, int(5000 + at*1000*up), 0, fov, int(1000*(math.degrees(a) + 40)) % 360000, 38000, 360, 230, 0, 62000, 1000, 30, 66, 52, 0, 0, 15300, 5000, 17000, 0, 0]
            st, f, _ = c.submit(tg, 4000, v, [(p, 0, 5000, 0, 0, 1 << 16)], [m]); assert st == OK, st; assert c.wait(f) == OK; st, px = c.read(tg, f, w, h); ims.append(Image.frombuffer("RGBA", (w, h), px).convert("RGB"))
    c.release(p)
n = len(kinds) * len(turns); s = Image.new("RGB", (w*n, h*len(who))); [s.paste(m, (i % n * w, i // n * h)) for i, m in enumerate(ims)]; s.save(out); print("OK", host.close())
