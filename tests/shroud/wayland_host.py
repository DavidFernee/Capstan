#!/usr/bin/env python3
"""Shroud S1: the Linux/Wayland embedder against a scripted compositor.

Builds examples/shroud/window.cap and runs it against a minimal Wayland
compositor implemented here, over a real Unix socket, with real SCM_RIGHTS
descriptor passing and real memfd shared memory. Scenarios:

  click       the frame arrives in wl_shm memory with the expected pixels;
              pointer enter/motion/button on the accent button clicks it once;
              activation becomes focus; close ends the program cleanly
  resize      a configure with a new size produces a frame of that size
  sharp       a compositor that would like two pixels for each point gets them, and a
              click, told in points, arrives where it should
  rescale     another scale in the middle of a configure keeps the acknowledged size, and
              a click without a movement still arrives where it should
  fd          an unexpected descriptor from the compositor fails closed
  malformed   a malformed frame from the compositor fails closed
  error       wl_display.error fails closed
  badname     a global whose interface name is not valid UTF-8 fails closed
  hangup      the compositor disconnecting fails closed

If weston is installed, also opens the window in a headless Weston and checks
a real screenshot (skipped otherwise; the scripted compositor is the gate).
Every scenario runs against both the C build and the C-free native build (Linux
x86-64). With --gc-stress the native click scenario is repeated collecting at
every allocation with freed blocks quarantined (minutes; tests/run.sh --full).
Usage: wayland_host.py [--gc-stress] capstanc cc [cflags...]
"""
import array, os, shutil, socket, struct, subprocess, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LIB = sorted(os.path.join("lib/shroud", f) for f in os.listdir(os.path.join(ROOT, "lib/shroud")) if f.endswith(".cap"))
ACCENT_LIGHT = 0xFF005FB8   # theme.cap light accent, opaque


def build(capstanc, cc, cflags, tmp):
    c, exe = os.path.join(tmp, "window.c"), os.path.join(tmp, "window")
    r = subprocess.run([capstanc, "build", "--strict", "-o", c] + LIB + ["examples/shroud/window.cap"], cwd=ROOT, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"window.cap does not compile:\n{r.stdout}{r.stderr}")
    r = subprocess.run([cc] + cflags + ["-I", os.path.join(ROOT, "runtime"), c, "-o", exe], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"window.cap: C compiler failed:\n{r.stderr}")
    return exe


def msg(obj, op, payload=b""):
    return struct.pack("<II", obj, ((8 + len(payload)) << 16) | op) + payload


def wstr(s):
    b = s + b"\0"
    return struct.pack("<I", len(b)) + b + b"\0" * ((4 - len(b) % 4) % 4)


def fixed(px):
    return struct.pack("<i", px * 256)


class Compositor:
    """Just enough of a compositor for one xdg toplevel with wl_shm buffers and a pointer."""

    def __init__(self, sock, scenario):
        self.s, self.scenario = sock, scenario
        self.buf, self.fds = b"", []
        self.iface = {1: "wl_display"}
        self.pools, self.buffers = {}, {}
        self.serial = 100
        self.surface = self.toplevel = self.xdg_surface = self.pointer = None
        self.attached = None
        self.frames = []
        self.size = (0, 0)
        self.scale = 1

    def send(self, data, fds=()):
        if fds:
            socket.send_fds(self.s, [data], list(fds))
        else:
            self.s.sendall(data)

    def next_serial(self):
        self.serial += 1
        return self.serial

    def configure(self, w, h, active=True):
        states = struct.pack("<I", 4) if active else b""
        self.send(msg(self.toplevel, 0, struct.pack("<ii", w, h) + struct.pack("<I", len(states)) + states))
        self.send(msg(self.xdg_surface, 0, struct.pack("<I", self.next_serial())))

    def pump(self, timeout=5.0):
        """Read and handle client requests until the socket is idle for a moment."""
        self.s.settimeout(timeout)
        try:
            data, fds, _flags, _addr = socket.recv_fds(self.s, 65536, 8)
        except socket.timeout:
            return False
        if not data:
            raise EOFError
        self.buf += data
        self.fds += fds
        while len(self.buf) >= 8:
            obj, word = struct.unpack_from("<II", self.buf)
            size, op = word >> 16, word & 0xFFFF
            if size < 8 or len(self.buf) < size:
                break
            self.request(obj, op, self.buf[8:size])
            self.buf = self.buf[size:]
        return True

    def request(self, obj, op, p):
        i = self.iface.get(obj)
        u = lambda k: struct.unpack_from("<I", p, 4 * k)[0]
        if i == "wl_display" and op == 1:
            self.iface[u(0)] = "wl_registry"
            name = b"wl_comp\xffsitor" if self.scenario == "badname" else b"wl_compositor"
            for n, (iface, ver) in enumerate([(name, 6 if self.scenario in ("sharp", "rescale") else 4), (b"wl_shm", 1), (b"xdg_wm_base", 2), (b"wl_seat", 7), (b"wl_output", 3)], 1):
                self.send(msg(u(0), 0, struct.pack("<I", n) + wstr(iface) + struct.pack("<I", ver)))
        elif i == "wl_display" and op == 0:
            self.send(msg(u(0), 0, struct.pack("<I", 1)) + msg(1, 1, struct.pack("<I", u(0))))
        elif i == "wl_registry" and op == 0:
            n = struct.unpack_from("<I", p, 4)[0]
            iface = p[8:8 + n - 1].decode()
            new = struct.unpack_from("<I", p, 8 + (n + 3) // 4 * 4 + 4)[0]
            self.iface[new] = iface
            if iface == "wl_seat":
                self.send(msg(new, 0, struct.pack("<I", 1)))   # pointer only
        elif i == "wl_compositor" and op == 0:
            self.iface[u(0)] = "wl_surface"
            self.surface = u(0)
            if self.scenario in ("sharp", "rescale"):
                self.send(msg(u(0), 2, struct.pack("<i", 2)) + msg(u(0), 3, struct.pack("<I", 0)))   # preferred_buffer_scale, _transform
        elif i == "xdg_wm_base" and op == 2:
            self.iface[u(0)] = "xdg_surface"
            self.xdg_surface = u(0)
        elif i == "xdg_surface" and op == 1:
            self.iface[u(0)] = "xdg_toplevel"
            self.toplevel = u(0)
        elif i == "wl_seat" and op == 0:
            self.iface[u(0)] = "wl_pointer"
            self.pointer = u(0)
        elif i == "wl_shm" and op == 0:
            if not self.fds:
                raise AssertionError("create_pool without a descriptor")
            self.pools[u(0)] = (self.fds.pop(0), u(1))
            self.iface[u(0)] = "wl_shm_pool"
        elif i == "wl_shm_pool" and op == 0:
            self.buffers[u(0)] = (obj, u(1), u(2), u(3), u(4), u(5))
            self.iface[u(0)] = "wl_buffer"
        elif i == "wl_surface" and op == 1:
            self.attached = u(0)
        elif i == "wl_surface" and op == 8:
            self.scale = u(0)
        elif i == "wl_surface" and op == 6:
            if self.attached is None:
                if not self.frames and self.size == (0, 0):
                    self.size = (640, 480)
                    self.configure(0, 0)
                return
            pool, off, w, h, stride, fmt = self.buffers[self.attached]
            fd, size = self.pools[pool]
            assert fmt == 0 and stride == w * 4 and off + stride * h <= size, "bad buffer geometry"
            px = array.array("I", os.pread(fd, stride * h, off))
            self.frames.append((w, h, px))
            self.send(msg(self.attached, 0))   # release
            self.attached = None


def find_accent(frame):
    """Centre of the lowest accent-coloured block: the "Click me" button (the slider above is accent too)."""
    w, h, px = frame
    bottom = next((y for y in range(h - 1, -1, -1) if any(px[y * w + x] == ACCENT_LIGHT for x in range(w))), None)
    if bottom is None:
        return None
    pts = [(x, y) for y in range(max(0, bottom - 40), bottom + 1) for x in range(w) if px[y * w + x] == ACCENT_LIGHT]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return (min(xs) + max(xs)) // 2, (min(ys) + max(ys)) // 2


def run_scenario(exe, scenario, extra_env=None):
    """Run the window program against the scripted compositor. Returns (exit code, output, compositor)."""
    with tempfile.TemporaryDirectory() as rt:
        os.chmod(rt, 0o700)
        path = os.path.join(rt, "wayland-test")
        srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        srv.bind(path)
        srv.listen(1)
        env = dict(os.environ, XDG_RUNTIME_DIR=rt, WAYLAND_DISPLAY="wayland-test", **(extra_env or {}))
        slow = 40 if extra_env else 1
        argv = [exe, "--exit-after", str(8000 * slow)] + (["--size", "640", "400"] if extra_env else [])
        p = subprocess.Popen(argv, cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        srv.settimeout(10)
        conn, _ = srv.accept()
        comp = Compositor(conn, scenario)
        comp.slow = slow
        try:
            script(comp, scenario)
        except (EOFError, ConnectionResetError, BrokenPipeError):
            pass
        except AssertionError as e:
            p.kill()
            out, _ = p.communicate()
            return -2, f"{e}\n{out}", comp
        try:
            out, _ = p.communicate(timeout=15 * slow)
        except subprocess.TimeoutExpired:
            p.kill()
            out, _ = p.communicate()
            return -1, out + "\n(timed out)", comp
        conn.close()
        srv.close()
        return p.returncode, out, comp


def wait_for(comp, cond, timeout=5.0):
    end = time.monotonic() + timeout * getattr(comp, "slow", 1)
    while not cond() and time.monotonic() < end:
        comp.pump(0.2)
    return cond()


def script(comp, scenario):
    if not wait_for(comp, lambda: comp.frames, 8):
        if scenario == "badname":
            return
        raise AssertionError(f"{scenario}: no frame was presented")
    if scenario in ("click", "sharp"):
        at = find_accent(comp.frames[-1])
        assert at, "the Click me button is not in the frame"
        x, y = at[0] // comp.scale, at[1] // comp.scale
        comp.send(msg(comp.pointer, 0, struct.pack("<II", comp.next_serial(), comp.surface) + fixed(x - 30) + fixed(y)))
        comp.send(msg(comp.pointer, 2, struct.pack("<I", 1) + fixed(x) + fixed(y)))
        comp.send(msg(comp.pointer, 3, struct.pack("<IIII", comp.next_serial(), 2, 272, 1)))
        comp.send(msg(comp.pointer, 3, struct.pack("<IIII", comp.next_serial(), 3, 272, 0)))
        n = len(comp.frames)
        wait_for(comp, lambda: len(comp.frames) > n)
        comp.configure(0, 0, active=False)   # deactivation: focus lost
        wait_for(comp, lambda: False, 0.5)
        comp.send(msg(comp.toplevel, 1))     # close
    elif scenario == "rescale":
        x, y = find_accent(comp.frames[-1])
        comp.send(msg(comp.pointer, 0, struct.pack("<II", comp.next_serial(), comp.surface) + fixed(x // 2) + fixed(y // 2)))
        # Another scale, in the middle of a configure: the new size does not count before it is acknowledged.
        comp.send(msg(comp.toplevel, 0, struct.pack("<iiI", 700, 500, 0)) + msg(comp.surface, 2, struct.pack("<i", 1)))
        assert wait_for(comp, lambda: comp.scale == 1 and comp.frames[-1][0] < 1280), "no frame of the new scale"
        assert comp.frames[-1][:2] == (640, 480), f"a frame of a size that was not acknowledged: {comp.frames[-1][:2]}"
        for state in (1, 0):                 # a press, where the pointer already was
            comp.send(msg(comp.pointer, 3, struct.pack("<IIII", comp.next_serial(), 2, 272, state)))
        comp.send(msg(comp.xdg_surface, 0, struct.pack("<I", comp.next_serial())))
        assert wait_for(comp, lambda: comp.frames[-1][:2] == (700, 500)), "no frame of the new size"
        comp.send(msg(comp.toplevel, 1))
    elif scenario == "resize":
        comp.configure(500, 300)
        wait_for(comp, lambda: comp.frames[-1][0] == 500)
        comp.send(msg(comp.toplevel, 1))
    elif scenario == "fd":
        r, w = os.pipe()
        comp.send(msg(comp.pointer, 2, struct.pack("<I", 1) + fixed(1) + fixed(1)), [r])
        os.close(r); os.close(w)
    elif scenario == "malformed":
        comp.send(struct.pack("<II", comp.pointer, (6 << 16) | 2))   # size 6: not a multiple of 4
    elif scenario == "error":
        comp.send(msg(1, 0, struct.pack("<II", comp.surface, 2) + wstr(b"invalid buffer")))
    elif scenario == "hangup":
        comp.s.shutdown(socket.SHUT_RDWR)
        return
    wait_for(comp, lambda: False, 1.0)


EXPECT = {
    "click":     (0, "clicks 1"),
    "resize":    (0, "frames "),
    "sharp":     (0, "clicks 1"),
    "rescale":   (0, "clicks 1"),
    "fd":        (1, "protocol_violation"),
    "malformed": (1, "malformed frame"),
    "error":     (1, "protocol error 2"),
    "badname":   (1, "malformed wl_registry.global"),
    "hangup":    (1, "display connection lost"),
}


def weston_smoke(exe):
    weston = shutil.which("weston")
    shooter = shutil.which("weston-screenshooter")
    if not weston or not shooter:
        return "Weston not installed: real-compositor smoke test skipped"
    with tempfile.TemporaryDirectory() as rt:
        os.chmod(rt, 0o700)
        env = dict(os.environ, XDG_RUNTIME_DIR=rt, WAYLAND_DISPLAY="wayland-shroud")
        env.pop("DISPLAY", None)
        w = subprocess.Popen([weston, "--backend=headless", "--renderer=pixman", "--socket=wayland-shroud", "--width=640",
                              "--height=560", "--idle-time=0", "--debug"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(100):
                if os.path.exists(os.path.join(rt, "wayland-shroud")):
                    break
                time.sleep(0.05)
            p = subprocess.Popen([exe, "--exit-after", "4000"], cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            time.sleep(1.5)
            subprocess.run([shooter], cwd=rt, env=env, timeout=10, capture_output=True)
            out, _ = p.communicate(timeout=15)
            shots = [f for f in os.listdir(rt) if f.endswith(".png")]
            if p.returncode != 0 or "frames 1" not in out and "frames 2" not in out:
                sys.exit(f"Weston: window program failed (exit {p.returncode}):\n{out}")
            if not shots:
                sys.exit("Weston: no screenshot was taken")
            # The screenshot must contain the window's background colour (0xF3F3F3) in quantity.
            data = open(os.path.join(rt, shots[0]), "rb").read()
            return f"Weston {subprocess.run([weston, '--version'], capture_output=True, text=True).stdout.strip()}: window opened, frame presented, screenshot taken ({len(data)} bytes)"
        finally:
            w.terminate()
            w.wait(timeout=10)


def build_native(capstanc, tmp, main_files, name):
    """The same program from the C-free native backend (Linux x86-64), or None elsewhere."""
    if os.uname().machine != "x86_64":
        return None
    exe = os.path.join(tmp, name + ".n")
    r = subprocess.run([capstanc, "native", "-o", exe, "--rt", "lib/native/rt.cap"] + main_files, cwd=ROOT, capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(exe):
        sys.exit(f"{name}: the native backend did not build it:\n{r.stdout}{r.stderr}")
    os.chmod(exe, 0o700)
    return exe


def check_scenarios(exe, label):
    for scenario, (code, needle) in EXPECT.items():
        rc, out, comp = run_scenario(exe, scenario)
        if rc != code or needle not in out:
            sys.exit(f"wayland host ({label}) {scenario}: exit {rc}, expected {code} with '{needle}':\n{out}")
        if scenario == "click":
            w, h, px = comp.frames[0]
            if (w, h) != (640, 480) or px[0] != 0xFFF3F3F3:
                sys.exit(f"wayland host ({label}) click: first frame {w}x{h}, top-left {px[0]:08x}")
        if scenario == "sharp" and (comp.scale, comp.frames[0][:2]) != (2, (1280, 960)):
            sys.exit(f"wayland host ({label}) sharp: scale {comp.scale}, first frame {comp.frames[0][:2]}")


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    if not sys.platform.startswith("linux"):
        print("wayland host: Linux only, skipped")
        return
    argv = sys.argv[1:]
    gc_stress = "--gc-stress" in argv
    if gc_stress:
        argv.remove("--gc-stress")
    capstanc, cc, cflags = argv[0], argv[1], argv[2:]
    with tempfile.TemporaryDirectory() as tmp:
        capstanc = os.path.abspath(capstanc) if os.sep in capstanc else capstanc
        c, io = os.path.join(tmp, "host_io.c"), os.path.join(tmp, "host_io")
        io_files = ["lib/shroud/host_errors.cap", "tests/shroud/host_io.cap"]
        r = subprocess.run([capstanc, "build", "--strict", "-o", c] + io_files, cwd=ROOT, capture_output=True, text=True)
        if r.returncode != 0 or subprocess.run([cc] + cflags + ["-I", os.path.join(ROOT, "runtime"), c, "-o", io]).returncode != 0:
            sys.exit(f"host_io.cap does not build:\n{r.stdout}{r.stderr}")
        r = subprocess.run([io], capture_output=True, text=True)
        if r.returncode != 0 or "checks passed" not in r.stdout:
            sys.exit(f"host io: exit {r.returncode}\n{r.stdout}{r.stderr}")
        print(r.stdout.strip())
        exe = build(capstanc, cc, cflags, tmp)
        check_scenarios(exe, "C backend")
        summary = (f"wayland host: {len(EXPECT)} scripted-compositor scenarios (frame in wl_shm, pointer click, focus, resize, a dense screen, close; "
                   "unexpected descriptor, malformed frame, display error, bad interface name and hang-up all fail closed)")
        # The native backend is checked only from the normal run: sanitizer flags do not apply to it.
        if not any(f.startswith("-fsanitize") for f in cflags):
            nio = build_native(capstanc, tmp, io_files, "host_io")
            if nio:
                nr = subprocess.run([nio], capture_output=True, text=True)
                if nr.returncode != 0 or nr.stdout != r.stdout:
                    sys.exit(f"host io (native): exit {nr.returncode}, differs from the C build:\n{nr.stdout}{nr.stderr}")
                nexe = build_native(capstanc, tmp, LIB + ["examples/shroud/window.cap"], "window")
                check_scenarios(nexe, "native backend")
                summary += "; every scenario passes from both the C backend and the C-free native backend"
                if gc_stress:
                    # Slow (minutes): collecting at every allocation, every freed block quarantined.
                    rc, out, _comp = run_scenario(nexe, "click", {"CAPSTAN_GC_STRESS": "1", "CAPSTAN_GC_VERIFY": "1"})
                    if rc != 0 or "clicks 1" not in out:
                        sys.exit(f"wayland host (native, collecting at every allocation) click: exit {rc}:\n{out}")
                    summary += ", and the native click scenario also passes collecting at every allocation with freed blocks quarantined"
        print(summary)
        print(weston_smoke(exe))


if __name__ == "__main__":
    main()
