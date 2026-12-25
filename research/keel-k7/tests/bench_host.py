#!/usr/bin/env python3
"""Per-frame cost of the K6 one-shot worker against the K7 persistent host, on
this machine's software rasteriser. Compares architecture (what is repeated
every frame), not image quality: K7 also draws far more per frame."""
import json, re, statistics as S, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); from client import *
K6 = ROOT.parents[1] / "keel-k6"; W, H = 1200, 800; out = {"size": [W, H], "note": "Mesa llvmpipe, CPU only"}
if (K6 / "packet-native").exists():
    sys.path.insert(0, str(K6)); import broker, protocol
    pk = subprocess.check_output([K6 / "packet-native", "enterprize", "first"]); tot, parts = [], []
    for _ in range(12):
        s = broker.Session(W, H); t = time.monotonic(); _, d = s.execute(pk); tot.append((time.monotonic() - t) * 1e3); parts.append([float(x) * 1e3 for x in re.findall(r"=([0-9.]+)", d.decode())])
    m = [S.median(c) for c in zip(*parts)]
    out["k6"] = {"bytes_per_frame": len(pk), "triangles": len(protocol.parse(pk).triangles), "frame_ms": round(S.median(tot), 1), "compile_ms": round(m[0], 1), "preprocess_upload_ms": round(m[1], 1), "draw_ms": round(m[2], 1)}
d, v = load("enterprize"); t = time.monotonic(); h = Host((ALL, 900)); c = h.ch[0]; c.hello(); boot = (time.monotonic() - t) * 1e3
t = time.monotonic(); _, p = c.pack(d); up = (time.monotonic() - t) * 1e3; _, tg = c.target(W, H); c.profile(1); f, tm = [], []
for i in range(26):
    t = time.monotonic(); st, e, x = c.submit(tg, 4000 + 16 * i, v[0], [(p, 0, 0, 0, 0, 1)]); assert st == OK and c.wait(e) == OK; r = c.read(tg, e, W, H); assert r[0] == OK
    f.append((time.monotonic() - t) * 1e3); tm.append(x[4:11])
s = c.stats(); names = ("sky", "ocean", "shadow", "reflection", "depth_ao", "main", "post")
out["k7"] = {"start_and_compile_once_ms": round(boot, 1), "admit_and_upload_once_ms": round(up, 1), "first_frame_ms": round(f[0], 1), "bytes_per_frame": 16 + 5872, "triangles_in_pack": int.from_bytes(d[24:28], "little") // 3, "frame_ms": round(S.median(f[2:]), 1), "compile_ms": 0, "upload_ms": 0,
             "pass_ms": {n: round(S.median(y[i] for y in tm[2:]), 1) for i, n in enumerate(names)}, "device_mib": s["bytes"] >> 20}
h.close(); print(json.dumps(out, indent=1))
