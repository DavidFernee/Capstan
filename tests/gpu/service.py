#!/usr/bin/env python3
"""lib/gpu/gpu.cap and the GpuConnection operations, against a scripted graphics service.

Builds tests/gpu/draw.cap with both back ends (the native one on Linux x86-64) and runs it against
a service implemented here over a real Unix socket, which speaks the first version of
virglrenderer's test protocol and checks every message as it arrives: its length, that every
handle it names was made and is of the right kind, that no buffer is drawn before it was filled,
no picture looked at or resolved before it was cleared, and that every index, layout and constant
is in bounds. Scenarios:

  draw        the whole drawing is well formed and the picture comes back
  silent      no answer: gpu_read() gives up and says so
  hangup      the service closes: the same
  short       it closes half-way through the picture: no partial picture is given
  absent      no service: host_gpu() gives none
  MISTAKES    each is found before the message it would have spoilt, with its own words, and
              the Gpu then sends nothing more

If virgl_test_server is installed the drawing is also made by a real renderer and its pixels are
checked (skipped otherwise; the scripted service is the gate).
Usage: service.py capstanc cc [cflags...]
"""
import os, platform, shutil, socket, struct, subprocess, sys, tempfile, threading, time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SOURCES = ["lib/gpu/shader.cap", "lib/gpu/gpu.cap", "tests/gpu/draw.cap"]
MISTAKES = {
    "inside": "used after it closed", "constant": "there is no constant 1", "foreign": "a value from another shader",
    "parts": "parts are four letters", "unclosed": "a result given only sometimes", "unplaced": "shade_place() was never called",
    "huge": "1 to 8192 pixels", "budget": "more of the card's memory", "corner": "a triangle with corner 4 of 4",
    "notwhole": "the corners are not whole", "carries": "value 1 was never carried on", "samples": "gpu_resolve() it first",
    "kind": "a colour picture where the shader compares depth", "feedback": "looked at while it is drawn to",
    "few": "constants that are not those", "stranger": "a target of another Gpu",
}
FORMAT_BYTES = {31: 16, 46: 12, 57: 4, 49: 4, 67: 4}


class Bad(Exception):
    pass


class Service:
    def __init__(self, sock, scenario):
        self.s, self.scenario = sock, scenario
        self.res, self.obj = {}, {}         # handle -> what it is
        self.bound = {}
        self.draws, self.closed = 0, False
        self.colour = self.depth = 0
        self.vb = self.ib = None

    def take(self, n):
        b = b""
        while len(b) < n:
            m = self.s.recv(min(65536, n - len(b)))
            if not m:
                if b:
                    raise Bad("the connection closed inside a message")
                raise EOFError
            b += m
        return b

    def words(self, n):
        return list(struct.unpack("<%dI" % n, self.take(4 * n)))

    def need(self, ok, why):
        if not ok:
            raise Bad(why)

    def run(self):
        first = True
        try:
            while True:
                n, op = self.words(2)
                if first:
                    self.need(op == 8, "the first message is not the name")
                    name = self.take(n)
                    self.need(name.endswith(b"\0") and b"\0" not in name[:-1], "a name without its end")
                    first = False
                elif op == 2:
                    self.make(self.words(n))
                elif op == 5:
                    self.fill(self.words(n))
                elif op == 6:
                    self.orders(self.words(n))
                elif op == 4:
                    self.need(n == 11, "a read of the wrong length")
                    if not self.read(self.words(n)):
                        return
                else:
                    raise Bad("message %d" % op)
        except EOFError:
            pass

    def make(self, w):
        self.need(len(w) == 10, "a resource of the wrong length")
        h, kind, fmt, use, wide, high, deep, layers, last, samples = w
        self.need(h not in self.res and h not in self.obj, "a handle used twice")
        self.need((kind, deep, layers, last) in ((0, 1, 1, 0), (2, 1, 1, 0)) and wide > 0 and high > 0 and samples in (0, 4), "a resource of an odd shape")
        self.res[h] = dict(kind=kind, fmt=fmt, use=use, w=wide, h=high, samples=samples, ready=False)

    def fill(self, w):
        self.need(len(w) >= 11, "a fill of the wrong length")
        r = self.res.get(w[0])
        self.need(r and r["kind"] == 0 and not r["ready"], "a fill of something else")
        self.need(w[7] == w[10] == r["w"] == 4 * (len(w) - 11), "a fill that is not the whole buffer")
        r["ready"], r["data"] = True, w[11:]

    def object(self, kind, h):
        self.need(h in self.obj and self.obj[h][0] == kind, "handle %d is not a %d" % (h, kind))
        return self.obj[h][1]

    def orders(self, w):
        i = 0
        while i < len(w):
            op, kind, n = w[i] & 255, w[i] >> 8 & 255, w[i] >> 16
            a = w[i + 1:i + 1 + n]
            self.need(len(a) == n, "an order longer than its message")
            i += 1 + n
            self.order(op, kind, a)

    def order(self, op, kind, a):
        lens = {1: {1: 11, 2: 9, 3: 5, 6: 6, 7: 9, 8: 5}.get(kind), 2: 1, 4: 7, 6: 3, 7: 8, 8: 12, 11: 3, 16: 21, 28: 1, 29: 1, 31: 2}
        self.need(op in lens or op in (5, 10, 12, 18), "order %d" % op)
        self.need(lens.get(op) in (None, len(a)), "order %d of length %d" % (op, len(a)))
        if op == 1:
            self.need(a[0] not in self.obj and a[0] not in self.res, "a handle used twice")
            self.obj[a[0]] = (kind, a)
            if kind == 4:
                self.need(a[1] in (0, 1) and (a[2] + 3) // 4 == len(a) - 5, "a shader of the wrong length")
                text = struct.pack("<%dI" % (len(a) - 5), *a[5:])[:a[2]]
                self.need(text.endswith(b"END\n\0") and b"\0" not in text[:-1], "a shader without its end")
                self.shader(text[:-1].decode("ascii"), a[1])
            elif kind == 5:
                self.need(len(a) % 4 == 1 and all(a[1 + 4 * k + 3] in FORMAT_BYTES for k in range(len(a) // 4)), "a layout")
            elif kind in (6, 8):
                self.need(a[1] in self.res and self.res[a[1]]["fmt"] == a[2], "a view of something else")
                self.need(kind == 8 or self.res[a[1]]["samples"] == 0, "a view of several samples")
        elif op == 2:
            self.object(kind, a[0])
            self.bound[kind] = a[0]
        elif op == 5:
            self.need(len(a) == 2 + a[0] and a[0] in (0, 1), "a target of the wrong length")
            self.depth = self.object(8, a[1])[1] if a[1] else 0
            self.colour = self.object(8, a[2])[1] if a[0] else 0
            sizes = {(self.res[r]["w"], self.res[r]["h"], self.res[r]["samples"]) for r in (self.colour, self.depth) if r}
            self.need(len(sizes) == 1, "a target of two sizes")
        elif op == 7:
            for r, bit in ((self.colour, 4), (self.depth, 1)):
                self.need(bool(r) == bool(a[0] & bit), "a clear of what is not there")
                if r:
                    self.res[r]["ready"] = True
        elif op == 6:
            r = self.res.get(a[2])
            self.need(r and r["use"] == 16 and r["ready"] and a[1] == 0, "corners that are not there")
            self.vb = (a[0], r)
        elif op == 11:
            r = self.res.get(a[0])
            self.need(r and r["use"] == 32 and r["ready"] and a[1:] == [4, 0], "triangles that are not there")
            self.ib = r
        elif op == 12:
            self.need(a[0] in (0, 1) and a[1] == 0 and len(a) % 4 == 2, "constants of the wrong length")
            self.bound["constants", a[0]] = (len(a) - 2) // 4
        elif op in (10, 18):
            self.need(a[0] == 1 and a[1] == 0, "looks for another stage")
            for h in a[2:]:
                self.object(6 if op == 10 else 7, h)
            self.bound["views" if op == 10 else "samplers"] = a[2:]
        elif op == 31:
            self.need(self.object(4, a[0])[1] == a[1], "a shader for the other stage")
            self.bound["shader", a[1]] = a[0]
        elif op == 16:
            to, frm = self.res.get(a[3]), self.res.get(a[12])
            self.need(to and frm and frm["ready"] and frm is not to and (to["w"], to["h"], to["fmt"]) == (frm["w"], frm["h"], frm["fmt"]), "a resolve")
            self.need([a[9], a[10], a[18], a[19]] == [to["w"], to["h"]] * 2, "a resolve of another size")
            to["ready"] = True
        elif op == 8:
            self.draw(a)

    def shader(self, text, stage):
        lines = text.split("\n")
        self.need(lines[0] == ("FRAG" if stage else "VERT") and "BGNLOOP" not in text and "BRA" not in text, "a shader")
        have = {}
        for l in lines[1:]:
            if l.startswith("DCL "):
                name, rest = l[4:].split("[", 1)
                last = rest.split("]")[0].split("..")[-1]
                have[name] = max(have.get(name, 0), int(last) + 1)
            elif l.startswith("IMM["):
                have["IMM"] = have.get("IMM", 0) + 1
            elif ": " in l:
                for part in l.replace("|", " ").replace("-", " ").replace(",", " ").split():
                    if "[" in part and "ADDR[0].x+" not in part:
                        name, k = part.split("[")[0], int(part.split("[")[1].split("]")[0])
                        self.need(k < have.get(name, 0), "a shader that reads %s, which it did not declare" % part)

    def draw(self, a):
        for k in (1, 2, 3, 5, ("shader", 0), ("shader", 1)):
            self.need(k in self.bound, "a draw before %s was set" % (k,))
        stride, corners = self.vb
        many = corners["w"] // stride
        self.need(a[1] == len(self.ib["data"]) and a[2:5] == [4, 1, 1] and a[10] == many - 1, "a draw of more than the mesh")
        self.need(max(self.ib["data"]) < many, "a corner past the end")
        layout = self.object(5, self.bound[5])
        self.need(all(layout[1 + 4 * k] + FORMAT_BYTES[layout[4 + 4 * k]] <= stride for k in range(len(layout) // 4)), "a layout past the corner")
        for r in (self.colour, self.depth):
            self.need(not r or self.res[r]["ready"], "a draw on a picture never cleared")
        views = self.bound.get("views", [])
        self.need(len(views) == len(self.bound.get("samplers", [])), "views without samplers")
        text = struct.pack("<%dI" % (len(self.obj[self.bound["shader", 1]][1]) - 5), *self.obj[self.bound["shader", 1]][1][5:])
        for h in views[:text.count(b"DCL SAMP")]:
            r = self.object(6, h)[1]
            self.need(self.res[r]["ready"] and r not in (self.colour, self.depth), "a look at a picture that is not ready")
        self.draws += 1

    def read(self, w):
        r = self.res.get(w[0])
        n = w[10]
        self.need(r and r["ready"] and r["fmt"] == 67 and n == r["w"] * r["h"] * 4 and w[7:9] == [r["w"], r["h"]], "a read of something else")
        if self.scenario == "silent":
            try:
                self.take(1)
            except EOFError:
                pass
            return False
        if self.scenario == "hangup":
            return False
        data = bytes(k * 7 & 255 for k in range(n))
        if self.scenario == "short":
            self.s.sendall(data[:n // 2])
            return False
        for k in range(0, n, 1000):         # in pieces, as a busy service answers
            self.s.sendall(data[k:k + 1000])
        return True


def scripted(exe, scenario, arg):
    """Run exe against the service; its output, exit status, and what the service saw wrong."""
    with tempfile.TemporaryDirectory() as d:
        path, wrong, seen = os.path.join(d, "gpu"), [], []
        ls = socket.socket(socket.AF_UNIX)
        ls.bind(path)
        ls.listen(2)

        def serve(s):
            v = Service(s, scenario)
            seen.append(v)
            try:
                v.run()
            except Bad as e:
                wrong.append(str(e))
            except (ConnectionError, BrokenPipeError):
                pass
            s.close()

        def accept():
            while True:
                try:
                    s, _ = ls.accept()
                except OSError:
                    return
                threading.Thread(target=serve, args=(s,), daemon=True).start()

        threading.Thread(target=accept, daemon=True).start()
        r = run(exe, path, arg)
        time.sleep(0.05)
        ls.close()
        return r.stdout, r.returncode, wrong, max([v.draws for v in seen] or [0])


def run(exe, path, arg, seconds=120):
    env = dict(os.environ, CAPSTAN_GPU=path)
    return subprocess.run([exe] + ([arg] if arg else []), env=env, capture_output=True, text=True, timeout=seconds)


def check(ok, what, detail=""):
    if not ok:
        sys.exit("FAIL %s: %s" % (what, detail))


def scenarios(exe, name):
    out, code, wrong, draws = scripted(exe, "draw", "")
    check(code == 0 and not wrong and draws == 5 and out.startswith("read 16384 "), name + " draw", (out, code, wrong, draws))
    data = bytes(k * 7 & 255 for k in range(16384))
    shown = " ".join(str(b) for px in (3 * 64 + 60, 32 * 64 + 24, 32 * 64 + 40, 60 * 64 + 3) for b in data[4 * px:4 * px + 4])
    check(out.split("\n")[0] == "read 16384 " + shown + " ", name + " draw: the bytes that came back", out)
    for scenario, words, arg in (("silent", "did not answer in time", "hurried"), ("hangup", "closed the connection", ""), ("short", "closed the connection", "")):
        out, code, wrong, _ = scripted(exe, scenario, arg)
        check(code == 0 and not wrong and out.startswith("fault: ") and words in out, name + " " + scenario, (out, code, wrong))
    for mistake, words in MISTAKES.items():
        out, code, wrong, _ = scripted(exe, "draw", mistake)
        check(code == 0 and not wrong and out.startswith("fault: ") and words in out, name + " " + mistake, (out, code, wrong))
    r = run(exe, "/nonexistent/gpu", "")
    check(r.stdout == "no graphics service\n", name + " absent", r.stdout)


def real(exes):
    server = shutil.which("virgl_test_server")
    if not server:
        return "real renderer skipped (no virgl_test_server)"
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "gpu")
        env = dict(os.environ, EGL_PLATFORM="surfaceless", LIBGL_ALWAYS_SOFTWARE="1")
        outs = set()
        for exe in exes:
            if os.path.exists(path):
                os.unlink(path)
            p = subprocess.Popen([server, "--no-loop-or-fork", "--use-egl-surfaceless", "--socket-path", path], env=env,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
            try:
                for _ in range(100):
                    if os.path.exists(path) or p.poll() is not None:
                        break
                    time.sleep(0.05)
                if p.poll() is not None:
                    return "real renderer skipped (it does not start here)"
                r = run(exe, path, "")
                outs.add(r.stdout)
                check(r.stdout.startswith("read 16384 "), "real renderer", (r.stdout, r.stderr))
            finally:
                p.terminate()
                said = p.communicate()[1]
            check("error" not in said.lower().replace("gl_error", ""), "real renderer said", said)
    check(len(outs) == 1, "the two back ends' pictures differ", outs)
    px = [int(v) for v in outs.pop().split("\n")[0].split()[2:]]
    corner, left, right, rim = px[0:4], px[4:8], px[8:12], px[12:16]
    near = lambda a, b: all(abs(x - y) <= 2 for x, y in zip(a[:3], b))
    # The rim is green, full where nothing is nearer to the light, and darker left of the middle;
    # the square is blue under a half-green pane, in its own shadow.
    check(near(corner, (0, 255, 0)) and near(rim, (0, 128, 0)), "real renderer: rim", px)
    check(right[1] > left[1] and right[2] > 20, "real renderer: square", px)
    return "real renderer agrees"


def main():
    capstanc, cc, cflags = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3:]
    with tempfile.TemporaryDirectory() as tmp:
        c, exe, exes = os.path.join(tmp, "draw.c"), os.path.join(tmp, "draw"), []
        r = subprocess.run([capstanc, "build", "--strict", "-o", c] + SOURCES, cwd=ROOT, capture_output=True, text=True)
        check(r.returncode == 0, "draw.cap does not compile", r.stdout + r.stderr)
        r = subprocess.run([cc] + cflags + ["-I", os.path.join(ROOT, "runtime"), c, "-o", exe], capture_output=True, text=True)
        check(r.returncode == 0, "draw.cap: C compiler", r.stderr)
        scenarios(exe, "C")
        exes.append(exe)
        if platform.system() == "Linux" and platform.machine() == "x86_64" and not any("sanitize" in f for f in cflags):
            nat = os.path.join(tmp, "draw-native")
            r = subprocess.run([capstanc, "native", "-o", nat, "--rt", "lib/native/rt.cap"] + SOURCES, cwd=ROOT, capture_output=True, text=True)
            check(r.returncode == 0, "draw.cap: native", r.stdout + r.stderr)
            os.chmod(nat, 0o700)
            scenarios(nat, "native")
            exes.append(nat)
        print("graphics: %d mistakes found before they were sent, on %d back ends; %s" % (len(MISTAKES), len(exes), real(exes)))


main()
