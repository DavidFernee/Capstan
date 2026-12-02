#!/usr/bin/env python3
"""Inbound descriptors on a display connection: display_expect_fd and display_read_fd.

usage: inbound_fd.py CAPSTANC CC [cflags...]

Builds tests/shroud/fd_probe.cap and plays the compositor over a real Unix socket with
real SCM_RIGHTS descriptor passing. For each scenario it checks the probe's output,
and counts the probe's open descriptors (/proc/PID/fd) while it waits, so a held or
leaked descriptor is caught: each must be closed exactly once.

  keymap        announced memfd: read, closed
  unannounced   a descriptor nobody announced: poisoned (HOST_PROTOCOL_VIOLATION)
  two           two descriptors where one was announced: poisoned
  oversize      size above max: none, poisoned (HOST_LIMIT_EXCEEDED), closed
  short         a file shorter than size: none, poisoned, closed
  double        a second read: none, connection still open
  pipe          a pipe instead of a file: refused without blocking, poisoned, closed
  expect_twice  a second announcement: HOST_INVALID_ARGUMENT, the first still works
"""
import os, socket, subprocess, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
KEYMAP = b"xkb_keymap"   # 10 bytes


def build(capstanc, cc, cflags, tmp):
    c, exe = os.path.join(tmp, "fd_probe.c"), os.path.join(tmp, "fd_probe")
    r = subprocess.run([capstanc, "build", "-o", c, os.path.join(ROOT, "tests/shroud/fd_probe.cap")], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"fd_probe.cap does not compile:\n{r.stdout}{r.stderr}")
    r = subprocess.run([cc] + cflags + ["-I", os.path.join(ROOT, "runtime"), c, "-o", exe], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"fd_probe.cap: C compiler failed:\n{r.stderr}")
    return exe


def memfd(data):
    fd = os.memfd_create("keymap")
    os.write(fd, data)
    return fd


def open_fds(pid):
    return len(os.listdir(f"/proc/{pid}/fd"))


def run(exe, tmp, scenario):
    path = os.path.join(tmp, "wl-" + scenario)
    srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    srv.bind(path)
    srv.listen(1)
    env = dict(os.environ, WAYLAND_DISPLAY=path)
    p = subprocess.Popen([exe, scenario], env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    srv.settimeout(10)
    conn, _ = srv.accept()
    conn.settimeout(10)
    keep = []
    if scenario == "two":
        fds = [memfd(KEYMAP), memfd(KEYMAP)]
    elif scenario == "short":
        fds = [memfd(b"short")]
    elif scenario == "pipe":
        r, w = os.pipe()
        fds, keep = [r], [w]
    else:
        fds = [memfd(KEYMAP)]
    time.sleep(0.2)   # let the probe announce before the descriptor arrives
    socket.send_fds(conn, [b"keymap-event"], fds)
    for fd in fds:
        os.close(fd)
    # The probe either sends "R" (connection open) or the connection closes (poisoned).
    try:
        data = conn.recv(8)
    except socket.timeout:
        data = b"?"
    count = open_fds(p.pid) if p.poll() is None else -1
    if data == b"R":
        conn.sendall(b"END")
    else:
        p.stdin.write(b"x\n")
        p.stdin.flush()
    out, err = p.communicate(timeout=10)
    for fd in keep:
        os.close(fd)
    conn.close()
    srv.close()
    return out.decode(), err.decode(), p.returncode, data, count


# scenario: (expected stdout, connection still open at the end)
EXPECT = {
    "keymap": ("expect 0\nreceive 12\nstatus 0\nread 10 xkb_keymap\nstatus 0\nend 3\n", True),
    "unannounced": ("receive none\nstatus -14\nread none\nstatus -14\nend 1\n", False),
    "two": ("expect 0\nreceive none\nstatus -14\nread none\nstatus -14\nend 1\n", False),
    "oversize": ("expect 0\nreceive 12\nstatus 0\nread none\nstatus -8\nend 1\n", False),
    "short": ("expect 0\nreceive 12\nstatus 0\nread none\nstatus -14\nend 1\n", False),
    "double": ("expect 0\nreceive 12\nstatus 0\nread 10 xkb_keymap\nagain none\nstatus 0\nend 3\n", True),
    "pipe": ("expect 0\nreceive 12\nstatus 0\nread none\nstatus -14\nend 1\n", False),
    "expect_twice": ("expect 0\nagain -1\nreceive 12\nstatus 0\nread 10 xkb_keymap\nstatus 0\nend 3\n", True),
}


def main():
    if not sys.platform.startswith("linux"):
        print("inbound descriptors: skipped (Linux only)")
        return 0
    capstanc, cc, cflags = sys.argv[1], sys.argv[2], sys.argv[3:]
    failures = []
    with tempfile.TemporaryDirectory() as tmp:
        exe = build(capstanc, cc, cflags, tmp)
        for scenario, (want, open_at_end) in EXPECT.items():
            out, err, code, data, count = run(exe, tmp, scenario)
            if out != want or code != 0:
                failures.append(f"{scenario}: status {code}, stdout {out!r}, want {want!r}; stderr {err[:200]!r}")
            # Standard input, output and error, plus the connection while it is open:
            # nothing else, so no inbound descriptor is left open.
            want_count = 4 if open_at_end else 3
            if count != want_count:
                failures.append(f"{scenario}: {count} descriptors open while waiting, want {want_count}")
            if (data == b"R") != open_at_end:
                failures.append(f"{scenario}: connection {'open' if data == b'R' else 'closed'} at the end")
    if failures:
        print("\n".join(failures))
        return 1
    print(f"inbound descriptors: {len(EXPECT)} scenarios (announced read, unannounced, two, oversize, short file, "
          "double read, pipe, double announcement); every descriptor closed exactly once")
    return 0


if __name__ == "__main__":
    sys.exit(main())
