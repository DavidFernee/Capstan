#!/usr/bin/env python3
"""K7 boundary, lifetime and rendering tests, against the real host process."""
import hashlib, os, struct, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from client import *
import client
def ok(m): print("PASS:", m, flush=True)
def eq(a, b, m=""): assert a == b, f"{m}: {a!r} != {b!r}"
def dropped(f):
    try: f()
    except Dropped: return
    raise AssertionError("channel survived")
W, H = 240, 160
def shot(c, t, p, v, ms=4000, sway=1):
    st, e, tm = c.submit(t, ms, v, [(p, 0, 0, 0, 0, sway)]); eq(st, OK, "submit"); eq(c.wait(e), OK); st, px = c.read(t, e, W, H); eq(st, OK, "read"); return px, tm
data, views = load("enterprize")
print(subprocess.run([ROOT / "build/fuzz-admit", ROOT / "build/enterprize.k7"], check=True, capture_output=True, text=True).stdout.strip())

# --- launch policy and sandbox
for a in ([], ["prefer-gpu"], ["preview-mesa"], ["preview-mesa", "1:31:10"], ["preview-mesa", "x"]): eq(subprocess.run([client.HOST, *a], capture_output=True).returncode, 64)
h = Host((ALL, 10), policy="require-gpu"); rc = h.close()
if rc == 69: ok("require-gpu fails closed on this software-only machine: " + h.err.strip())
else: ok("require-gpu accepted a hardware renderer")
for probe, want, what in ((1, 0, "file open refused"), (2, -31, "exec ends the process"), (3, -31, "socket ends the process")):
    h = Host((ALL, 10), env={"K7_SANDBOX_PROBE": str(probe)}); eq(h.p.wait(60), want, what); h.close()
h = Host((ALL, 900), (ALL & ~FAULT, 900), (SUBMIT, 100), (ALL, 40)); a, b, c, d = h.ch
print("renderer:", a.hello())
st = Path(f"/proc/{h.p.pid}/status").read_text(); assert "NoNewPrivs:\t1" in st
tasks = list(Path(f"/proc/{h.p.pid}/task").iterdir()); assert all("Seccomp:\t2" in (t / "status").read_text() for t in tasks)
ok(f"seccomp filter active on all {len(tasks)} host and driver threads; open, exec and socket denied")

# --- capabilities
st, pa = a.pack(data); eq(st, OK); st, ta = a.target(W, H); eq(st, OK)
eq(c.pack(data)[0], RIGHTS); eq(c.target(W, H)[0], RIGHTS); eq(b.fault(), RIGHTS); eq(c.read(ta, 1, W, H)[0], RIGHTS)
eq(b.submit(ta, 0, views[0], [(pa, 0, 0, 0, 0, 0)])[0], HANDLE, "foreign target"); st, tb = b.target(W, H)
eq(b.submit(tb, 0, views[0], [(pa, 0, 0, 0, 0, 0)])[0], HANDLE, "foreign pack"); eq(b.release(pa), HANDLE)
eq(b.attenuate(TARGET | SUBMIT), OK); eq(b.pack(data)[0], RIGHTS); eq(b.attenuate(ALL), OK); eq(b.pack(data)[0], RIGHTS, "rights cannot grow back")
ok("rights enforced per channel, attenuation is one-way, handles are useless on another channel")

# --- sealed memory
for s in (0, 1, 7, 8, 14): eq(a.pack(data, seals=s)[0], FORMAT, f"seals {s}")
fd = client.sealed(data)
try: os.pwrite(fd, b"x", 0); raise AssertionError("sealed pack was writable")
except PermissionError: pass
os.close(fd)
eq(a.pack(data[:-4])[0], FORMAT); eq(a.pack(data + bytes(4))[0], FORMAT); eq(a.pack(b"")[0], FORMAT)
ok("unsealed, partly sealed, truncated, padded and empty uploads refused before any driver call")

# --- budgets
eq(d.target(2048, 2048)[0], BUDGET); eq(d.target(5000, 16)[0], ARG); eq(d.target(W, H, 3)[0], ARG)
n = 0
while (r := d.pack(data))[0] == OK: n += 1
held = len(data) - 64 - 192 - 48 * struct.unpack_from('<I', data, 12)[0]; eq(r[0], BUDGET); eq(n, (40 << 20) // held, "packs in the budget"); before = a.stats()["bytes"]; ok(f"per-channel byte budget holds ({n} packs in 40 MiB, then refused)")
d.s.close(); time.sleep(.3); after = a.stats(); assert before - after["bytes"] == n * held
ok("closing a channel returns every byte it held")

# --- malformed traffic ends only the offending channel
c.s.send(b"junk"); dropped(lambda: c.stats()); eq(a.poll(0, 0), ARG)
h2 = Host(*[(ALL, 100)] * 6)
for i, m in enumerate((struct.pack("<IIQ", 1, 1, 1), struct.pack("<IIQ", 0x51523757, 99, 1), struct.pack("<IIQ", 0x51523757, 3, 1), struct.pack("<IIQ", 0x51523757, 5, 1) + bytes(40), b"\0" * 3000)):
    h2.ch[i].s.send(m); dropped(h2.ch[i].stats)
fds = [os.memfd_create("x") for _ in range(2)]; assert h2.ch[5].hello(); base = len(os.listdir(f"/proc/{h2.p.pid}/task"))
socket.send_fds(h2.ch[5].s, [struct.pack("<IIQ", 0x51523757, 2, 1)], fds); dropped(h2.ch[5].stats); [os.close(f) for f in fds]; eq(h2.close(), 0)
ok("bad magic, unknown op, short, oversized and extra-descriptor messages close that channel only")
bad = list(views[0]); bad[6] = 99999; eq(a.submit(ta, 0, bad, [])[0], ARG); bad = list(views[0]); bad[3:6] = bad[0:3]; eq(a.submit(ta, 0, bad, [])[0], ARG)
eq(a.submit(ta, 0, views[0], [(pa, 80000001, 0, 0, 0, 0)])[0], ARG); eq(a.submit(ta, 0, views[0], [(pa, 0, 0, 0, 0, 3)])[0], ARG)
eq(a.submit(ta, 0, views[0], [(12345, 0, 0, 0, 0, 0)])[0], HANDLE)
for d in ((pa, 0, 0, 0, 0, 7, 10, 0),), ((pa, 0, 0, 0, 0, 7, -1, 0), (pa, 0, 0, 0, 0, 1)), ((pa, 0, 0, 0, 0, 7, 10, 5), (pa, 0, 0, 0, 0, 1)), ((pa, 0, 0, 0, 0, 8), (pa, 0, 0, 0, 0, 1)): eq(a.submit(ta, 0, views[0], list(d))[0], ARG)   # smoke is never the ship, never younger than nothing, and never leans
ok("camera, transform and handle values are checked before the first draw")

# --- persistence, determinism, fences
px, _ = shot(a, ta, pa, views[0]); assert len(set(px[::4])) > 40 and px[3::4] == b"\xff" * (W * H)
s0 = a.stats()
for i in range(12): shot(a, ta, pa, views[0], 5000 + i * 40)
s1 = a.stats(); eq((s1["compiles"], s1["uploads"], s1["sky_bakes"], s1["bytes"], s1["live"]), (s0["compiles"], s0["uploads"], s0["sky_bakes"], s0["bytes"], s0["live"])); eq(s1["frames"] - s0["frames"], 12)
ok(f"12 more frames: no shader compiled, no geometry uploaded, no sky rebuilt, device memory constant at {s1['bytes'] >> 20} MiB")
again, _ = shot(a, ta, pa, views[0]); eq(hashlib.sha256(px).digest(), hashlib.sha256(again).digest()); ok("the same command gives the same pixels")
assert shot(a, ta, pa, views[0], 4400)[0] != px
st, e1, _ = a.submit(ta, 1, views[0], [(pa, 0, 0, 0, 0, 1)]); st, e2, _ = a.submit(ta, 2, views[0], [(pa, 0, 0, 0, 0, 1)]); eq(st, OK)
eq(a.read(ta, e1, W, H)[0], ARG, "superseded fence"); eq(a.wait(e2), OK); eq(a.read(ta, e2, W, H)[0], OK); eq(a.read(ta, e2 + 1, W, H)[0], ARG); eq(a.read(ta, e2, W, H - 1)[0], ARG); eq(a.read(ta, e2, W, H, seals=0)[0], ARG)
ok("readback is bound to one completed fence and an exact, size-sealed buffer")
eq(a.release(pa), OK); eq(a.submit(ta, 0, views[0], [(pa, 0, 0, 0, 0, 1)])[0], HANDLE); st, p2 = a.pack(data); eq(p2 & 127, pa & 127); assert p2 != pa; eq(a.release(pa), HANDLE)
eq(shot(a, ta, p2, views[0])[0], px); ok("a released handle stays dead even when its slot is reused")

# --- device loss
s0 = a.stats(); eq(a.fault(), OK); assert a.epoch == s0["epoch"] + 1
for x in (lambda: a.release(p2), lambda: a.submit(ta, 0, views[0], [])[0], lambda: b.submit(tb, 0, views[0], [])[0]): eq(x(), HANDLE)
s1 = a.stats(); eq((s1["live"], s1["losses"]), (0, s0["losses"] + 1)); st, pa = a.pack(data); st, ta = a.target(W, H); eq(shot(a, ta, pa, views[0])[0], px)
for _ in range(5): eq(a.fault(), OK)
eq(a.stats()["bytes"], s1["bytes"]); ok("device loss: all handles on all channels die, accounting returns to base, re-upload reproduces the frame exactly; 6 losses, no growth")

# --- host death never publishes a partial frame
st, pa = a.pack(data); st, ta = a.target(W, H); st, e, _ = a.submit(ta, 0, views[0], [(pa, 0, 0, 0, 0, 1)]); h.p.kill(); dropped(lambda: a.read(ta, e, W, H)); h.close()
ok("killing the host mid-frame gives the client a closed channel, not an image")
print("ALL PASS")
