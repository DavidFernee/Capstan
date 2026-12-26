#!/usr/bin/env python3
"""Every muscle of the face must be seen to move it, and leave alone what it has no business with. The faces are drawn from in front and from the side,
with one muscle pulled as far as it goes, and set against the same face at rest."""
import subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); from client import *
import numpy as np
K7 = Path(__file__).resolve().parents[1]; ROOT = K7.parents[1]; sys.path.insert(0, str(K7)); from sources import PEOPLE
B = "research/keel-k7/"; subprocess.run(["build/capstanc-native", "native", "--strict", "--release", "--root", ".", "--rt", "lib/native/rt.cap", "-o", B + "build/moods-native", *[B + n for n in PEOPLE + ["capstan/moods.cap"]]], cwd=ROOT, check=True, capture_output=True)
(K7 / "build/moods-native").chmod(0o700); first = subprocess.run([str(K7 / "build/moods-native"), "1"], capture_output=True, text=True, check=True).stdout.split("\n")[0]; tall, *rest = (int(x) for x in first.split())
FACE = 13*12 + 16; W, H = 480, 560; FAR = 560; host = Host((ALL, 1100)); c = host.ch[0]; st, tg = c.target(W, H); st, p = c.pack(load("crew1")[0]); assert st == OK, st; eye = 5000 + (-71*rest[28] + 1651*rest[29])//16384 + rest[31]
def drawn(pulls, side):
    m = list(rest); m[FACE:FACE + 13] = [0]*13
    for k, v in pulls.items(): m[FACE + k] = v
    v = [0 if side else -FAR, eye, FAR if side else 0, 0, eye, 0, 420, 215000, 38000, 360, 230, 200, 62000, 1000, 30, 66, 52, 0, 0, 15300, 5000, 17000, 0, 0]
    st, f, _ = c.submit(tg, 4000, v, [(p, 0, 5000, 0, 0, 1 << 16)], [m]); assert st == OK, st; assert c.wait(f) == OK; st, px = c.read(tg, f, W, H); return np.frombuffer(px, np.uint8).reshape(H, W, 4)[..., :3].astype(int)
still = [drawn({}, s) for s in (0, 1)]; assert all((drawn({}, s) == still[s]).all() for s in (0, 1)); print("PASS: a face at rest is drawn the same twice")
mm = 3.1; EYES = 280                             # points to a millimetre on the front of the face, and the height of the eyes in the picture
at = lambda y0, y1, z0, z1: (slice(int(EYES - (y1 - 1651)*mm), int(EYES - (y0 - 1651)*mm)), slice(int(W/2 + z0*mm), int(W/2 + z1*mm)))
part = {"brows": at(1655, 1690, -60, 60), "between": at(1662, 1700, -9, 9), "eyes": at(1640, 1660, -55, 55), "nose": at(1600, 1640, -20, 20), "mouth": at(1565, 1605, -36, 36), "chin": at(1540, 1565, -30, 30)}
NAMES = "smile left, smile right, jaw, brows, knitting, squint, purse, clench, sneer left, sneer right, wide eyes, pressed lips, grief".split(", ")
WHERE = ["mouth", "mouth", "mouth", "brows", "brows", "eyes", "mouth", "", "nose", "nose", "eyes", "mouth", "brows"]; seen = {}
for k, name in enumerate(NAMES):
    d = [np.abs(drawn({k: 1024}, s) - still[s]).max(2) for s in (0, 1)]; n = [int((x > 14).sum()/mm/mm) for x in d]; seen[k] = d[0]; assert max(n) > 100, (name, n)
    if WHERE[k]: here = (d[0][part[WHERE[k]]] > 14).mean(); assert here > .06, (name, here)
    print(f"  {name}: {n[0]} square millimetres of the face changed from in front, {n[1]} from the side")
print("PASS: each of the thirteen moves the face, and where it should")
for k in (3, 12): share = (seen[k][part["between"]] > 8).mean(); assert share > .25, (NAMES[k], share)
print("PASS: lifted or grieving, the middle of the brow moves as well as the ends")
for k in (3, 4, 12): assert (seen[k][part["mouth"]] > 14).mean() < .02, NAMES[k]
for k in (0, 1, 6, 11): assert (seen[k][part["brows"]] > 14).mean() < .02, NAMES[k]
assert (seen[0][at(1565, 1605, -36, -8)] > 14).mean() < .5*(seen[0][at(1565, 1605, 8, 36)] > 14).mean() or (seen[0][at(1565, 1605, 8, 36)] > 14).mean() < .5*(seen[0][at(1565, 1605, -36, -8)] > 14).mean()
print("PASS: the brows leave the mouth alone, the mouth leaves the brows alone, and one corner can smile without the other"); assert host.close() == 0; print("ALL PASS")
