#!/usr/bin/env python3
"""The authenticated datagram layer, lib/net/sealed.cap (docs/proposals/NETWORK-CLIENT-V0.1.md
section 6; NS3-NS6 of #896), end to end.

tests/net/sealed.cap is both ends of one association, A and B, each over its own connected
UDP channel to the relay here, which forwards between them and attacks: before a's first
datagram reaches b it sends b a datagram too short to be a frame, one with the wrong
version, one with reserved flag bits set and one with a flipped bit (all four must be
dropped and counted, and the association kept); it reflects a's datagram back to a (refused:
the role is authenticated); and it delivers a's second datagram twice (the replay must close
b's association). Built from the C backend and the C-free native backend, over IPv6 (::1)
where the kernel has it, and over IPv4 in a --net-ipv4 build.

Usage: sealed.py capstanc cc [cflags...]
"""
import os, platform, select, socket, subprocess, sys, tempfile, threading

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FILES = ["lib/seachest/api.cap", "lib/shroud/host_errors.cap", "lib/net/net_errors.cap", "lib/net/sealed.cap"]


def run(cmd):
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)


class Relay:
    def __init__(self, family):
        host = "::1" if family == socket.AF_INET6 else "127.0.0.1"
        self.sa, self.sb = socket.socket(family, socket.SOCK_DGRAM), socket.socket(family, socket.SOCK_DGRAM)
        self.sa.bind((host, 0))
        self.sb.bind((host, 0))
        self.ports = (self.sa.getsockname()[1], self.sb.getsockname()[1])
        self.stop = threading.Event()
        self.error = None
        self.thread = threading.Thread(target=self.loop, daemon=True)
        self.thread.start()

    def loop(self):
        addr_a = addr_b = None
        from_a, from_b = [], []
        started = False
        while not self.stop.is_set():
            ready, _, _ = select.select([self.sa, self.sb], [], [], 0.1)
            for s in ready:
                data, addr = s.recvfrom(65536)
                if s is self.sa:
                    addr_a = addr
                    from_a.append(data)
                    if started and len(from_a) == 2:
                        self.sb.sendto(data, addr_b)
                        self.sb.sendto(data, addr_b)          # the replay
                    elif started:
                        self.sb.sendto(data, addr_b)
                else:
                    addr_b = addr
                    from_b.append(data)
                    if started:
                        self.sa.sendto(data, addr_a)
            if not started and from_a and from_b:
                started = True
                a0 = from_a[0]
                self.sb.sendto(b"junk", addr_b)
                self.sb.sendto(bytes([2]) + a0[1:], addr_b)
                self.sb.sendto(a0[:1] + bytes([1]) + a0[2:], addr_b)
                self.sb.sendto(a0[:-1] + bytes([a0[-1] ^ 1]), addr_b)
                self.sb.sendto(a0, addr_b)
                self.sa.sendto(a0, addr_a)                      # reflected back to a
                self.sa.sendto(from_b[0], addr_a)

    def close(self):
        self.stop.set()
        self.thread.join()
        self.sa.close()
        self.sb.close()


def builds(capstanc, cc, cflags, tmp, src, name, extra=()):
    c, exe = os.path.join(tmp, name + ".c"), os.path.join(tmp, name)
    r = run([capstanc, "build", "--strict", *extra, "-o", c] + FILES + [src])
    if r.returncode != 0:
        sys.exit(f"{name} does not compile:\n{r.stdout}{r.stderr}")
    v4 = ["-DCAPSTAN_NET_IPV4=1"] if "--net-ipv4" in extra else []      # the switch is not in the C text
    r = run([cc] + cflags + v4 + ["-I", os.path.join(ROOT, "runtime"), c, "-o", exe])
    if r.returncode != 0:
        sys.exit(f"{name}: C compiler failed:\n{r.stderr}")
    out = [exe]
    if platform.machine() == "x86_64":
        r = run([capstanc, "native", *extra, "-o", exe + "-native", "--rt", "lib/native/rt.cap"] + FILES + [src])
        if r.returncode != 0:
            sys.exit(f"{name}: the native backend did not build it:\n{r.stdout}{r.stderr}")
        os.chmod(exe + "-native", 0o700)
        out.append(exe + "-native")
    return out


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    capstanc, cc, cflags = sys.argv[1], sys.argv[2], sys.argv[3:]
    if platform.system() != "Linux":
        print("net sealed: Linux only; skipped")
        return
    try:
        socket.socket(socket.AF_INET6, socket.SOCK_DGRAM).close()
        have6 = True
    except OSError:
        have6 = False
    with tempfile.TemporaryDirectory() as tmp:
        d = os.path.join(tmp, "tests", "net")
        os.makedirs(d)
        text = open(os.path.join(ROOT, "tests/net/sealed.cap")).read()
        if text.count('host_udp(peer_') != 2:
            sys.exit('tests/net/sealed.cap: expected exactly two host_udp(peer_..., ...)')
        v4 = os.path.join(d, "sealed4.cap")
        open(v4, "w").write(text.replace('host_udp(peer_', 'host_udp4(peer_'))
        plan = []
        if have6:
            plan += [(e, socket.AF_INET6) for e in builds(capstanc, cc, cflags, tmp, "tests/net/sealed.cap", "sealed")]
        plan += [(e, socket.AF_INET) for e in builds(capstanc, cc, cflags, tmp, v4, "sealed4", ["--net-ipv4"])]
        out = ""
        for exe, family in plan:
            relay = Relay(family)
            try:
                host = "[::1]" if family == socket.AF_INET6 else "127.0.0.1"
                r = subprocess.run([exe, f"{host}:{relay.ports[0]}", f"{host}:{relay.ports[1]}"], capture_output=True, text=True, timeout=60)
            finally:
                relay.close()
            if r.returncode != 0 or not r.stdout.startswith("ok sealed"):
                sys.exit(f"{os.path.basename(exe)}: exit {r.returncode}\n{r.stdout}{r.stderr}")
            out = r.stdout.strip()
    backends = "C and native" if platform.machine() == "x86_64" else "C"
    print(f"net sealed datagrams ({backends}, {'IPv6 and ' if have6 else ''}IPv4): {out}: forged, short, "
          "wrong-version, reserved-bit and reflected datagrams dropped and counted; a replay closes the association"
          + ("" if have6 else "; this kernel has no IPv6, so it ran over IPv4 only"))


if __name__ == "__main__":
    main()
