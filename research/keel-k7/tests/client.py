"""Reference client for the K7 host: a socket, sealed memfds, nothing else."""
import fcntl, mmap, os, socket, struct, subprocess, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; HOST = ROOT / "build/k7-host"
UPLOAD, TARGET, SUBMIT, READBACK, FAULT = 1, 2, 4, 8, 16; ALL = 31
OK, FORMAT, BUDGET, HANDLE, RIGHTS, BUSY, LOST, DEVICE, ARG, PENDING = 0, -1, -2, -3, -4, -5, -6, -7, -8, -9
SEAL, SHRINK, GROW, WRITE = 1, 2, 4, 8
class Dropped(ConnectionError): pass
def sealed(data, seals=SEAL | SHRINK | GROW | WRITE):
    fd = os.memfd_create("k7", os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING); os.write(fd, data) if len(data) < 1 << 20 else [os.write(fd, data[i:i + (1 << 20)]) for i in range(0, len(data), 1 << 20)]
    if seals: fcntl.fcntl(fd, 1033, seals)
    return fd
class Host:
    def __init__(self, *channels, policy="preview-mesa", env=None):
        pairs = [socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET) for _ in channels]
        args = [str(HOST), policy] + [f"{b.fileno()}:{r}:{mb}" for (_, b), (r, mb) in zip(pairs, channels)]
        self.p = subprocess.Popen(args, pass_fds=[b.fileno() for _, b in pairs], env={"PATH": "/usr/bin:/bin", **(env or {})}, stderr=subprocess.PIPE)
        for _, b in pairs: b.close()
        self.ch = [Channel(a) for a, _ in pairs]
    def close(self):
        for c in self.ch: c.s.close()
        try: self.p.wait(20)
        finally:
            if self.p.returncode is None: self.p.kill(); self.p.wait()
        self.err = self.p.stderr.read().decode(); self.p.stderr.close(); return self.p.returncode
class Channel:
    def __init__(self, s): self.s = s; self.serial = 0; self.epoch = 0; s.settimeout(120)
    def call(self, op, body=b"", fd=None):
        self.serial += 1; m = struct.pack("<IIQ", 0x51523757, op, self.serial) + body
        try:
            if fd is None: self.s.send(m)
            else: socket.send_fds(self.s, [m], [fd])
            r = self.s.recv(4096)
        except (BrokenPipeError, ConnectionResetError): raise Dropped()
        if not r: raise Dropped()
        mg, o, ser, st, ep = struct.unpack_from("<IIQiI", r); assert (mg, o, ser) == (0x53523757, op, self.serial); self.epoch = ep
        return st, r[24:]
    def hello(self): return self.call(1)[1].split(b"\0")[0].decode()
    def pack(self, data, seals=15):
        fd = sealed(data, seals)
        try: st, b = self.call(2, fd=fd)
        finally: os.close(fd)
        return st, struct.unpack("<I", b)[0] if b else 0
    def target(self, w, h, s=4): st, b = self.call(3, struct.pack("<III", w, h, s)); return st, struct.unpack("<I", b)[0]
    def release(self, h): return self.call(4, struct.pack("<I", h))[0]
    def submit(self, target, ms, view, draws, poses=()):
        b = struct.pack("<II24iI", target, ms, *view, len(draws)) + b"".join(struct.pack("<I4iIii", *(tuple(d) + (0, 0))[:8]) for d in draws); b += bytes(32 * (96 - len(draws))) + struct.pack("<I", len(poses)) + b"".join(struct.pack("<211i", *p) for p in poses) + bytes(844 * (32 - len(poses))) + bytes(4 + 960)
        st, r = self.call(5, b); e, = struct.unpack_from("<Q", r); t = struct.unpack_from("<III4x9d", r, 8); return st, e, t
    def poll(self, e, ms=50): return self.call(6, struct.pack("<QI", e, ms))[0]
    def wait(self, e):
        while (st := self.poll(e)) == PENDING: pass
        return st
    def read(self, t, e, w, h, seals=SHRINK | GROW):
        fd = os.memfd_create("rb", os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING); os.ftruncate(fd, w * h * 4)
        if seals: fcntl.fcntl(fd, 1033, seals)
        try: st = self.call(7, struct.pack("<IQ", t, e), fd)[0]; os.lseek(fd, 0, 0); return st, os.pread(fd, w * h * 4, 0)
        finally: os.close(fd)
    def stats(self): return dict(zip(("bytes", "peak", "epoch", "live", "frames", "uploads", "compiles", "sky_bakes", "losses"), struct.unpack("<QQ7I", self.call(8)[1][:44])))
    def fault(self): return self.call(9)[0]
    def attenuate(self, k): return self.call(10, struct.pack("<I", k))[0]
    def profile(self, on): return self.call(11, struct.pack("<I", on))[0]
def load(name):
    d = (ROOT / f"build/{name}.k7").read_bytes(); n = struct.unpack_from("<I", d, 16)[0]
    return d, [list(struct.unpack_from("<24i", d, 64 + 96 * i)) for i in range(n)]
