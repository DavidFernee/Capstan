#!/usr/bin/env python3
"""net/0.1 connected UDP against local peers (docs/proposals/NETWORK-CLIENT-V0.1.md).

Builds tests/net/udp_client.cap from the C backend and the C-free native backend (Linux
x86-64), over IPv6 (::1) where the kernel has it and over IPv4 (127.0.0.1) in a --net-ipv4
build, and runs each scenario against a peer written here:

  echo         a round trip; a closed channel refuses further use
  dropped      a datagram longer than the bound and an empty one are dropped whole
  silent       nothing arrives: "" at the deadline, the channel intact
  refused      nothing listens: the port-unreachable report poisons with NET_REFUSED
  budget       live-channel and byte budgets; an over-budget datagram poisons
  revoke       closing the authority revokes its channels
  unsupported  socket() fails with ENOSYS under a seccomp filter (or the kernel has no
               IPv6): HOST_UNSUPPORTED, nothing leaked

It also checks that no IPv4 code is in a build without --net-ipv4 (that host_udp4 does not
compile there is tests/diagnostics/net_udp4_not_in_build.cap). Usage: udp_client.py capstanc cc [cflags...]
"""
import os, platform, socket, subprocess, sys, tempfile, threading

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LIBS = ["lib/shroud/host_errors.cap", "lib/net/net_errors.cap"]
SCENARIOS = ["echo", "dropped", "silent", "refused", "budget", "revoke"]
SECCOMP = os.path.join(ROOT, "tests/net/tcp_client.py")


def run(cmd, **kw):
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, **kw)


def build(capstanc, cc, cflags, tmp, src, name, extra=()):
    c, exe = os.path.join(tmp, name + ".c"), os.path.join(tmp, name)
    # The client tests' raw receive is a gated row of the test table: the test compiler grants it
    # only under --privileged-tests (option B, CSOURCE-V0.2 section 12).
    r = run([capstanc, "build", "--strict", "--privileged-tests", *extra, "-o", c] + LIBS + [src])
    if r.returncode != 0:
        sys.exit(f"{name} does not compile:\n{r.stdout}{r.stderr}")
    v4 = ["-DCAPSTAN_NET_IPV4=1"] if "--net-ipv4" in extra else []      # the switch is not in the C text
    r = run([cc] + cflags + v4 + ["-I", os.path.join(ROOT, "runtime"), c, "-o", exe])
    if r.returncode != 0:
        sys.exit(f"{name}: C compiler failed:\n{r.stderr}")
    out = [exe]
    if platform.machine() == "x86_64":
        nexe, sym = exe + "-native", exe + ".map"
        r = run([capstanc, "native", "--privileged-tests", *extra, "-o", nexe, "--map", sym, "--rt", "lib/native/rt.cap"] + LIBS + [src])
        if r.returncode != 0:
            sys.exit(f"{name}: the native backend did not build it:\n{r.stdout}{r.stderr}")
        os.chmod(nexe, 0o700)
        if ("--net-ipv4" in extra) != ("rt_net4_host_udp" in open(sym).read()):
            sys.exit(f"{name}: the native IPv4 family is {'missing' if extra else 'present'}")
        out.append(nexe)
    pre = run([cc, "-E"] + v4 + ["-I", os.path.join(ROOT, "runtime"), c])
    if ("--net-ipv4" in extra) != ("cap_host_udp4" in pre.stdout):
        sys.exit(f"{name}: the C runtime's IPv4 family is {'missing' if extra else 'present'}")
    return out


class Peer:
    def __init__(self, scenario, family):
        self.scenario, self.stop = scenario, threading.Event()
        self.port, self.s = 9, None
        if scenario == "unsupported":
            return
        self.s = socket.socket(family, socket.SOCK_DGRAM)
        self.s.bind(("::1" if family == socket.AF_INET6 else "127.0.0.1", 0))
        self.port = self.s.getsockname()[1]
        if scenario == "refused":
            self.s.close()
            self.s = None
            return
        self.s.settimeout(0.1)
        threading.Thread(target=self.loop, daemon=True).start()

    def loop(self):
        while not self.stop.is_set():
            try:
                data, addr = self.s.recvfrom(65536)
            except (socket.timeout, OSError):
                continue
            try:
                if self.scenario == "echo" and data == b"ping":
                    self.s.sendto(b"pong", addr)
                elif self.scenario == "dropped":
                    self.s.sendto(b"z" * 100, addr)
                    self.s.sendto(b"", addr)
                    self.s.sendto(b"ok", addr)
                elif self.scenario == "budget":
                    self.s.sendto(data, addr)
            except OSError:
                pass

    def close(self):
        self.stop.set()
        if self.s:
            self.s.close()


def peer_text(family, port):
    """The peer as a NetAddress argument (docs/proposals/SINK-TYPES-NETWORK-V0.1.md)."""
    return f"[::1]:{port}" if family == socket.AF_INET6 else f"127.0.0.1:{port}"


def scenario(exe, name, family, launcher=None):
    peer = Peer(name, family)
    try:
        r = subprocess.run(([launcher] if launcher else []) + [exe, name, peer_text(family, peer.port)], capture_output=True, text=True, timeout=30)
    finally:
        peer.close()
    if r.returncode != 0 or not r.stdout.startswith("ok " + name):
        sys.exit(f"{os.path.basename(exe)} {name}: exit {r.returncode}\n{r.stdout}{r.stderr}")


def seccomp_launcher(cc, tmp):
    """The launcher from tcp_client.py: socket() fails with ENOSYS."""
    text = open(SECCOMP).read()
    src = text.split('SECCOMP_LAUNCHER = r"""', 1)[1].split('"""', 1)[0]
    path = os.path.join(tmp, "noso")
    open(path + ".c", "w").write(src)
    if platform.machine() != "x86_64" or run([cc, "-O2", path + ".c", "-o", path]).returncode != 0:
        return None
    return path


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    capstanc, cc, cflags = sys.argv[1], sys.argv[2], sys.argv[3:]
    if platform.system() != "Linux":
        print("net UDP: Linux only; skipped")
        return
    try:
        socket.socket(socket.AF_INET6, socket.SOCK_DGRAM).close()
        have6 = True
    except OSError:
        have6 = False
    with tempfile.TemporaryDirectory() as tmp:
        # The IPv4 variant is checked in (the raw receive belongs to texts pinned by content, the
        # Makefile's PRIV_NET_RECEIVE, not to a tests/net/ path: review rv37, B2); it must be
        # exactly udp_client.cap with host_udp4.
        text = open(os.path.join(ROOT, "tests/net/udp_client.cap")).read()
        if text.count('host_udp(peer, ') != 1:
            sys.exit('tests/net/udp_client.cap: expected exactly one host_udp(peer, ...)')
        v4src = os.path.join(ROOT, "tests/net/udp_client_ipv4.cap")
        if open(v4src).read() != text.replace('host_udp(peer, ', 'host_udp4(peer, '):
            sys.exit("tests/net/udp_client_ipv4.cap is not udp_client.cap with host_udp4: regenerate it")
        six = build(capstanc, cc, cflags, tmp, "tests/net/udp_client.cap", "udp_client")
        four = build(capstanc, cc, cflags, tmp, v4src, "udp_client4", ["--net-ipv4"])
        launcher = seccomp_launcher(cc, tmp)
        for exe in six:
            if have6:
                for name in SCENARIOS:
                    scenario(exe, name, socket.AF_INET6)
                if launcher:
                    scenario(exe, "unsupported", socket.AF_INET6, launcher)
            else:
                scenario(exe, "unsupported", socket.AF_INET6)
        for exe in four:
            for name in SCENARIOS:
                scenario(exe, name, socket.AF_INET)
            if launcher:
                scenario(exe, "unsupported", socket.AF_INET, launcher)
    backends = "C and native" if len(six) == 2 else "C"
    print(f"net UDP ({backends}): {len(SCENARIOS)} scenarios over {'IPv6 (::1) and ' if have6 else ''}IPv4 (127.0.0.1, --net-ipv4 build)"
          + ("" if launcher else "; seccomp launcher not built, unsupported-kernel case not run")
          + ("" if have6 else "; this kernel has no IPv6, so IPv6 ran as the unsupported-kernel case only")
          + "; IPv4 code absent without --net-ipv4")


if __name__ == "__main__":
    main()
