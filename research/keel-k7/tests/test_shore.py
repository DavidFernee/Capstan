#!/usr/bin/env python3
"""The sea ends at the shore. Under a slab of ground held 90 m up there is no sea, seen from below the slab; past its edge the sea is as it was."""
import subprocess, sys
from client import *
import numpy as np
(ROOT / "build/ledge.k7").write_bytes(subprocess.run([str(ROOT / "build/pack-native"), "ledge"], check=True, capture_output=True).stdout)
W, H = 320, 200; host = Host((ALL, 1100)); c = host.ch[0]; st, tg = c.target(W, H); assert st == OK
def look(pack, eye, to):
    st, p = c.pack(pack); assert st == OK, st
    v = [*eye, *to, 900, 180000, 38000, 360, 230, 200, 62000, 1000, 30, 66, 52, 0, 0, 15300, 5000, 17000, 0, 0]
    st, f, _ = c.submit(tg, 4000, v, [(p, 0, 0, 0, 0, 0)], []); assert st == OK, st; assert c.wait(f) == OK
    st, px = c.read(tg, f, W, H); assert st == OK; return np.frombuffer(px, np.uint8).reshape(H, W, 4)[:, :, :3].astype(int)
ledge = load("ledge")[0]; strand = load("strand")[0]    # the second has no ground in it
over, open_ = look(ledge, (0, 30000, 60000), (0, 0, 0)), look(strand, (0, 30000, 60000), (0, 0, 0))
assert np.abs(over - open_)[60:140, 100:220].max(2).mean() > 20, "there is sea under the ground"
a, b = look(ledge, (400000, 30000, 60000), (400000, 0, 0)), look(strand, (400000, 30000, 60000), (400000, 0, 0))
assert np.abs(a - b).max(2).mean() < 1, "the sea past the ground has changed"
print("PASS: no sea under ground that stands out of it, and the sea beyond untouched")
print("ALL PASS")
