#!/usr/bin/env python3
"""Windows in native programs for a Mac, without a Mac: lib/native/rt_mac_window.cap against a stand-in for AppKit
(window.h, part of loader.c).

examples/shroud/window.cap is built for a Mac, unchanged, and started. It must start itself again as its display part,
and what reaches AppKit there must be the very pixels that the same program built for x86-64 gives a Wayland compositor
(tests/shroud/wayland_host.py). Then the user clicks, turns the wheel, resizes and closes the window; and where macOS
will not make a socket, start a program or load AppKit, the program must say that it has no display and end. Last, what
is written to shared memory must be there, whatever the offset.
Whether a window appears on a Mac, only a Mac can say.

Usage: window.py ROOT CAPSTANC. Prints one line; exits with 0 if all is well, 1 if not, 3 without the emulator.
"""
import array
import os
import shutil
import socket
import struct
import subprocess
import sys
import tempfile

GCC, QEMU = "aarch64-linux-gnu-gcc", "qemu-aarch64"
OFFSETS = (0, 4, 16380, 16384, 20000, 40000)
EVERY_TIME = {"CAPSTAN_GC_STRESS": "1", "CAPSTAN_GC_VERIFY": "1"}
# kind, x and y in 256ths, and the wheel's steps (lib/shroud/ui.cap): each point is counted from the middle of a pixel
EVENTS = "\n".join(("1 2688 5248 0", "1 7808 10368 0", "2 7808 10368 0", "1 64128 -7552 0", "3 64128 -7552 0", "7 0 0 0", "1 128 128 0", "1 1408 1408 0",
                    "4 1408 1408 -1", "4 1408 1408 1", "4 1408 1408 1", "4 1408 1408 1", "9 0 0 0", "10 0 0 0", "7 0 0 0", ""))
# what is said of each request of window_wrong.cap
WRONG = ["", "a request to no object", "a pool without its memory", "a pool larger than its memory", "a buffer outside its pool", "a buffer outside its pool",
         "a buffer outside its pool", "no such buffer", "an object with an unexpected number", "a frame before the first configure",
         "a request that is not known here", "a malformed request", "a pool larger than its memory", "a buffer outside its pool", "an unknown format",
         "a request that is too short", "more than one window", "an unexpected scale", "a frame that does not fit its scale"]
SHARED = """int main() {
    if (let auth = host_shm(65536)) {
        if (let m = shm_create(auth, 65536)) {
            List<int> px = new List<int>();
            for (int i = 0; i < 6000; i += 1) { px.push(4278190080 + i); }
            println(int_to_str(shm_write_pixels(m, OFFSET, px, 0, 6000)));
            host_close(m);
        }
        host_close(auth);
    }
    return 0;
}
"""


class Windows:
    def __init__(self, root, capstanc, tmp):
        self.root, self.capstanc, self.tmp = root, capstanc, tmp
        self.loader = os.path.join(tmp, "loader")
        self.ran = 0

    def build(self, out, sources, *flags):
        done = subprocess.run([self.capstanc, "native", *flags, "-o", out, "--rt", "lib/native/rt.cap", *sources], cwd=self.root, capture_output=True, text=True, check=False)
        if done.returncode != 0:
            sys.exit("building %s: %s%s" % (out, done.stdout, done.stderr))
        os.chmod(out, 0o700)
        return out

    def start(self, made, *args, **more):
        env = {k: v for k, v in os.environ.items() if not k.startswith("MAC_")}
        env.update(more, MAC_QEMU=shutil.which(QEMU), MAC_LOADER=self.loader)
        try:
            done = subprocess.run([QEMU, self.loader, made, *args], cwd=self.root, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=240, text=True, check=False)
        except subprocess.TimeoutExpired as late:
            return -1, "still running: %r" % late.stdout
        return done.returncode, done.stdout

    def serves(self, made, fault):
        """Started by somebody else as a display part: whether it answers a request, and its status."""
        ours, theirs = socket.socketpair()
        env = {k: v for k, v in os.environ.items() if not k.startswith("MAC_")}
        env.update(MAC_ARGV0="capstan-display", MAC_FAULT=fault)
        # a shell puts the socket at 3, which Python would have to do between fork and exec
        with subprocess.Popen(["sh", "-c", 'exec "$@" 3<&0 0</dev/null', "sh", QEMU, self.loader, made], env=env, stdin=theirs) as p:
            theirs.close()
            ours.settimeout(60)
            try:
                ours.sendall(struct.pack("<3I", 1, 12 << 16, 2))            # wl_display.sync
                answer = ours.recv(4096)
            except OSError:
                answer = b""
            ours.close()
            return answer != b"", p.wait(60)

    def show(self, made, steps, *args, **more):
        """The program's status and output, and the frames that were shown."""
        self.ran += 1
        out = os.path.join(self.tmp, "frames%d" % self.ran)
        os.mkdir(out)
        status, said = self.start(made, *args, MAC_WINDOW=steps, MAC_WINDOW_OUT=out, **more)
        frames = []
        while os.path.exists(os.path.join(out, str(len(frames) + 1))):
            with open(os.path.join(out, str(len(frames) + 1)), "rb") as f:
                b = f.read()
            size = array.array("I", b[:8])
            frames.append((size[0], size[1], array.array("I", b[8:])))
        title = ""
        if os.path.exists(os.path.join(out, "title")):
            with open(os.path.join(out, "title"), encoding="utf-8") as f:
                title = f.read()
        return status, said, frames, title


def check(root, capstanc, tmp):
    sys.path.insert(0, os.path.join(root, "tests", "shroud"))
    import wayland_host
    w = Windows(root, capstanc, tmp)
    done = subprocess.run([GCC, "-O1", "-static", "-Wall", "-Werror", "-o", w.loader, os.path.join(root, "tests", "mac", "loader.c")], capture_output=True, text=True, check=False)
    if done.returncode != 0:
        return "the stand-in for a Mac does not build: " + done.stderr
    sources = wayland_host.LIB + ["examples/shroud/window.cap"]
    mac = w.build(os.path.join(tmp, "window.mac"), sources, "--macos")
    here = w.build(os.path.join(tmp, "window"), sources)

    status, said, frames, title = w.show(mac, "frame 1;close", CAPSTAN_MAX_HEAP="1G")
    if status != 0 or "clicks 0" not in said or len(frames) < 1:
        return "opening and closing: it ended with %d after %d frames and said %r" % (status, len(frames), said)
    if title != "Shroud on Wayland":
        return "the title is %r" % title
    status, said, compositor = wayland_host.run_scenario(here, "resize")
    if status != 0 or frames[0] != compositor.frames[0]:
        return "the first frame is not the one a Wayland compositor gets"

    x, y = wayland_host.find_accent(frames[0])
    status, said, frames, _ = w.show(mac, "frame 1;move %d %d;down %d %d;up %d %d;right %d %d;frame 2;away;wait 300;back;close" % (x - 30, y, x, y, x, y, x, y))
    if status != 0 or "clicks 1," not in said or len(frames) < 2:
        return "a click: it ended with %d after %d frames and said %r" % (status, len(frames), said)
    # The press goes on outside the button; and where AppKit keeps the end of one to itself, it is not held for ever.
    status, said, _, _ = w.show(mac, "frame 1;move %d %d;down %d %d;move 5 5;up 5 5;wait 100;down %d %d;swallow;wait 300;close" % (x, y, x, y, x, y))
    if status != 0 or "clicks 1," not in said:
        return "a press let go elsewhere: it ended with %d and said %r" % (status, said)
    status, said, frames, _ = w.show(mac, "frame 1;size 500 300;wait 1500;turn 3 0;glide -40 0;key 0 0;wait 300;key 12 1048576")
    if status != 0 or not frames or frames[-1][:2] != (500, 300):
        return "a new size: it ended with %d, the last frame %r, and said %r" % (status, frames and frames[-1][:2], said)
    status, said, compositor = wayland_host.run_scenario(here, "resize")
    if [f for f in frames if f[0] == 500][0] != [f for f in compositor.frames if f[0] == 500][0]:
        return "the frame of the new size is not the one a Wayland compositor gets"
    # A screen with two pixels for each point, and then another with one.
    status, said, compositor = wayland_host.run_scenario(here, "sharp")
    if status != 0 or not compositor.frames or compositor.frames[0][:2] != (1280, 960):
        return "a dense screen on Linux: it ended with %d and said %r" % (status, said)
    x, y = wayland_host.find_accent(compositor.frames[0])
    status, said, frames, _ = w.show(mac, "frame 1;move %d %d;down %d %d;up %d %d;frame 2;scale 1;wait 1500;close" % ((x // 2, y // 2) * 3), MAC_SCALE="2")
    if status != 0 or "clicks 1," not in said or frames[0] != compositor.frames[0] or frames[-1][:2] != (640, 480):
        return "a dense screen: it ended with %d, frames of %r, and said %r" % (status, [f[:2] for f in frames], said)
    status, said, frames, _ = w.show(mac, "frame 1;close", MAC_NO_SCREEN="1")
    if status != 0 or not frames or frames[0][:2] != (640, 480):
        return "without a screen: it ended with %d and said %r" % (status, said)
    status, said, _, _ = w.show(mac, "frame 1", "--exit-after", "1500")
    if status != 0 or "clicks 0" not in said:
        return "closed by the program: it ended with %d and said %r" % (status, said)

    events = w.build(os.path.join(tmp, "events"), wayland_host.LIB + ["tests/mac/window_events.cap"], "--macos")
    status, said, frames, _ = w.show(events, "frame 1;move 10 20;move 10 20;down 30 40;move 250 -30;up 250 -30;move 260 0;move 0 0;right 5 5;"
                                     "turn 1 0;glide -25 0;glide -5 0;away;wait 200;back;wait 200;close", **EVERY_TIME)
    if (status, said) != (0, EVENTS) or frames != [(200, 100, array.array("I", [0xFFFF0000] * 20000))]:
        return "the events: it ended with %d and said %r" % (status, said)
    status, said, _, _ = w.show(w.build(os.path.join(tmp, "wrong"), ["tests/mac/window_wrong.cap"], "--macos"), "")
    lines = said.split("\n")
    if status != 0 or len(lines) != len(WRONG) + 1 or not lines[0].startswith("0 false "):
        return "requests that are wrong: it ended with %d and said %r" % (status, said)
    for n, reason in enumerate(WRONG[1:], 1):
        if not lines[n].startswith("%d true " % n) or reason not in lines[n]:
            return "wrong request %d is not refused as %r: %r" % (n, reason, lines[n])

    for fault in ("nopair", "nospawn"):
        status, said, frames, _ = w.show(mac, "", MAC_FAULT=fault)
        if status != 1 or "no Wayland display" not in said or frames:
            return "with %s it ended with %d and said %r" % (fault, status, said)
    status, said, frames, _ = w.show(mac, "", MAC_NO_APPKIT="1")
    if status != 1 or "peer_closed" not in said or frames:
        return "without AppKit it ended with %d and said %r" % (status, said)

    # Whoever starts a program chooses its name: one with rights that its starter lacks must not load AppKit.
    for fault, wanted in (("", (True, 0)), ("setuid", (False, 1))):
        if w.serves(mac, fault) != wanted:
            return "started as a display part with %r, it does not do as it should" % fault

    pixels = array.array("I", [0xFF000000 + i for i in range(6000)]).tobytes()
    for offset in OFFSETS:
        source, out = os.path.join(tmp, "shared.cap"), os.path.join(tmp, "shared.out")
        with open(source, "w", encoding="utf-8") as f:
            f.write(SHARED.replace("OFFSET", str(offset)))
        status, said = w.start(w.build(os.path.join(tmp, "shared"), [source], "--macos"), MAC_SHM_OUT=out)
        with open(out, "rb") as f:
            holds = f.read()
        if (status, said) != (0, "0\n") or holds != b"\0" * offset + pixels + b"\0" * (65536 - offset - len(pixels)):
            return "shared memory written at %d is not what was written: %d, %r" % (offset, status, said)
    return ""


def main():
    root, capstanc = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    missing = [t for t in (GCC, QEMU) if not shutil.which(t)]
    if missing:
        print(", ".join(missing) + " not installed")
        return 3
    with tempfile.TemporaryDirectory() as tmp:
        problem = check(root, capstanc, tmp)
    print(problem or "windows on a Mac: a Shroud program's frames are the very ones a Wayland compositor gets; a click, the wheel, a new size, a dense screen and closing "
          "arrive, and %d wrong requests end the display; without a socket, a second process or AppKit it has no display; shared memory holds what was written at %d offsets" % (len(WRONG) - 1, len(OFFSETS)))
    return 1 if problem else 0


if __name__ == "__main__":
    sys.exit(main())
