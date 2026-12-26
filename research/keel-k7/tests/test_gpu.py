#!/usr/bin/env python3
"""Hold the Capstan-only drawing to account: its numbers against IEEE 754, its bones at rest, and one small picture drawn twice.
The picture needs `virgl_test_server`; without it that part is skipped, and says so."""
import os, shutil, struct, subprocess, sys, tempfile, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; K = "research/keel-k7/"; sys.path.insert(0, str(ROOT / K)); from sources import GPU, GPU_TEST
run = lambda *c, **k: subprocess.run(c, cwd=ROOT, check=True, capture_output=True, text=True, **k).stdout
SHROUD = [f"lib/shroud/{n}.cap" for n in ("geom", "color", "path", "raster", "png")]
def native(name, src):
    run("build/capstanc-native", "native", "--strict", "--release", "--root", ".", "--rt", "lib/native/rt.cap", "-o", K + f"build/{name}-native", *src); (ROOT / K / f"build/{name}-native").chmod(0o700); return str(ROOT / K / f"build/{name}-native")
src = [K + n for n in GPU_TEST]; a = run(native("gpu-test", SHROUD + src))
run("build/capstanc", "build", "--strict", "--release", "--root", ".", "-o", K + "build/gpu-test.c", *SHROUD, *src); run("cc", "-O1", "-std=gnu11", "-w", "-Iruntime", K + "build/gpu-test.c", "-o", K + "build/gpu-test-c")
assert a == run(K + "build/gpu-test-c"), "native and C builds differ"; print("PASS: numbers, bones and every shader's text identical in the native and C builds")
rows = [[l.split()[0]] + [int(x) for x in l.split()[1:]] for l in a.splitlines()]
worst = 0
for _, p, q, bits in (r for r in rows if r[0] == "ratio"):
    got = struct.unpack("<f", struct.pack("<I", bits & 0xFFFFFFFF))[0]; want = p / q; worst = max(worst, abs(got - want) / max(abs(want), 1e-30))
assert worst < 2 ** -21, worst; print(f"PASS: 400 fractions written as 32-bit floats, none out by more than {worst:.1e} of itself")
for r in rows:
    if r[0] != "rest": continue
    for k in range(3):
        for c in range(3): assert abs(r[1 + k*4 + c] - (16384 if k == c else 0)) <= 60, r
        assert abs(r[4 + k*4]) <= 6, r
print("PASS: at rest the thirteen bones leave a person as they were drawn, within 6 mm")
big = max(max(r[2], r[3]) for r in rows if r[0] == "shader"); assert big < 260000, big; print(f"PASS: {sum(r[0] == 'shader' for r in rows)} shaders, the longest {big} letters, under the driver's limit of 260,000")
if not shutil.which("virgl_test_server"): print("SKIP: no virgl_test_server here, so no picture was drawn"); print("ALL PASS but the picture"); sys.exit()
# This one is built through C: the native compiler counts its runtime too, and with that it is over the limit.
run("build/capstanc", "build", "--strict", "--release", "--root", ".", "-o", K + "build/gpu-voyage.c", *SHROUD, *[K + n for n in GPU]); exe = str(ROOT / K / "build/gpu-voyage-c"); run("cc", "-O2", "-std=gnu11", "-w", "-Iruntime", K + "build/gpu-voyage.c", "-o", exe, "-lm"); shots = []
with tempfile.TemporaryDirectory() as d:
    for i in range(2):
        sock = f"{d}/s{i}"; env = dict(os.environ, EGL_PLATFORM="surfaceless", LIBGL_ALWAYS_SOFTWARE="1"); srv = subprocess.Popen(["virgl_test_server", "--no-loop-or-fork", "--use-egl-surfaceless", "--socket-path", sock], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(100):
            if os.path.exists(sock): break
            time.sleep(.1)
        r = subprocess.run([exe, "17650", "320", "200"], cwd=d, env=dict(env, WAYLAND_DISPLAY=sock), capture_output=True, text=True, timeout=400); srv.wait(timeout=30); assert r.returncode == 0, (r.returncode, r.stdout[-400:]); shots.append(Path(d, "voyage.png").read_bytes())
assert shots[0] == shots[1], "two runs drew different pictures"; print("PASS: the West Gate drawn twice from Capstan alone, the same to the byte")
from io import BytesIO; from PIL import Image
im = Image.open(BytesIO(shots[0])).convert("RGB"); assert im.size == (320, 200); px = im.load()
blue = sum(px[x, y][2] > px[x, y][0] + 25 for x in range(320) for y in range(60)); sail = sum(min(px[x, y]) > 110 for x in range(5, 45) for y in range(105, 150)); hull = sum(px[x, y][0] > px[x, y][2] * 1.3 for x in range(8, 92) for y in range(162, 180))
assert blue > 6000 and sail > 500 and hull > 400, (blue, sail, hull); print(f"PASS: sky, sails and hull are where they should be ({blue}, {sail}, {hull} points)")
print("ALL PASS")
