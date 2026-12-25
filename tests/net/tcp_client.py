#!/usr/bin/env python3
"""net/0.1 TCP client against local peers (docs/proposals/NETWORK-CLIENT-V0.1.md).

Builds tests/net/tcp_client.cap from the C backend and from the
C-free native backend (Linux x86-64), and runs every scenario of tcp_client.cap against a
peer written here on ::1:

  echo         a round trip; a closed stream refuses further use
  refused      nothing listens: NET_REFUSED, and no reservation is left behind
  silent       the peer says nothing: "" at the deadline, the stream intact
  slow         the peer trickles a byte every 100 ms: one absolute deadline still ends it
  noread       the peer never reads: the send times out and poisons the stream
  oversized    the peer sends 1000 bytes against a 100-byte budget: refused, nothing beyond it delivered
  close        the peer sends "bye" and closes: the bytes, then HOST_PEER_CLOSED
  budget       live-connection and byte budgets, and release exactly once
  revoke       closing the authority revokes its streams
  deadclock    closing the clock invalidates its deadlines
  unsupported  socket() fails with ENOSYS under a seccomp filter: HOST_UNSUPPORTED, nothing leaked

It also checks that the IPv4 family exists only in a --net-ipv4 build (Schooner allows no
IPv4, David, 7 December 2026): without the option the generated C, preprocessed, and the
native executable's symbol map contain none of the IPv4 code; with it, tests/net/tcp4_client.cap
reaches 127.0.0.1 from both backends.

Usage: tcp_client.py capstanc cc [cflags...]
"""
import os, platform, socket, subprocess, sys, tempfile, threading, time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LIBS = ["lib/shroud/host_errors.cap", "lib/net/net_errors.cap"]
SCENARIOS = ["echo", "refused", "silent", "slow", "noread", "oversized", "close", "budget", "revoke", "deadclock"]

SECCOMP_LAUNCHER = r"""
#include <errno.h>
#include <stddef.h>
#include <stdio.h>
#include <unistd.h>
#include <linux/audit.h>
#include <linux/filter.h>
#include <linux/seccomp.h>
#include <sys/prctl.h>
#include <sys/syscall.h>
/* Run argv[1..] with socket() failing as ENOSYS, as on a kernel without it. */
int main(int argc, char **argv) {
    if (argc < 2) return 2;
    struct sock_filter f[] = {
        BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, arch)),
        BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, AUDIT_ARCH_X86_64, 1, 0),
        BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_ALLOW),
        BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, nr)),
        BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, __NR_socket, 0, 1),
        BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_ERRNO | (ENOSYS & SECCOMP_RET_DATA)),
        BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_ALLOW),
    };
    struct sock_fprog prog = { (unsigned short)(sizeof f / sizeof f[0]), f };
    if (prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) != 0) { perror("no_new_privs"); return 3; }
    if (prctl(PR_SET_SECCOMP, SECCOMP_MODE_FILTER, &prog) != 0) { perror("seccomp"); return 3; }
    execv(argv[1], argv + 1);
    perror("execv");
    return 3;
}
"""


def run(cmd, **kw):
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, **kw)


def build_c(capstanc, cc, cflags, tmp, files, name, extra=()):
    c, exe = os.path.join(tmp, name + ".c"), os.path.join(tmp, name)
    # The client tests' raw receive is a gated row of the test table: the test compiler grants it
    # only under --privileged-tests (option B, CSOURCE-V0.2 section 12).
    r = run([capstanc, "build", "--strict", "--privileged-tests", *extra, "-o", c] + files)
    if r.returncode != 0:
        sys.exit(f"{name} does not compile:\n{r.stdout}{r.stderr}")
    v4 = ["-DCAPSTAN_NET_IPV4=1"] if "--net-ipv4" in extra else []      # the switch is not in the C text
    r = run([cc] + cflags + v4 + ["-I", os.path.join(ROOT, "runtime"), c, "-o", exe])
    if r.returncode != 0:
        sys.exit(f"{name}: C compiler failed:\n{r.stderr}")
    return exe, c


def build_native(capstanc, tmp, files, name, extra=()):
    exe, sym = os.path.join(tmp, name + "-native"), os.path.join(tmp, name + ".map")
    r = run([capstanc, "native", "--privileged-tests", *extra, "-o", exe, "--map", sym, "--rt", "lib/native/rt.cap"] + files)
    if r.returncode != 0:
        sys.exit(f"{name}: the native backend did not build it:\n{r.stdout}{r.stderr}")
    os.chmod(exe, 0o700)
    return exe, open(sym).read()


class Peer:
    """A listener on ::1 (or 127.0.0.1) that runs one scenario's behaviour per connection."""

    def __init__(self, scenario, family=socket.AF_INET6):
        self.scenario = scenario
        self.stop = threading.Event()
        self.conns = []
        if scenario == "unsupported":              # the program never gets a socket
            self.ls, self.port = None, 9
            return
        self.ls = socket.socket(family, socket.SOCK_STREAM)
        self.ls.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        if scenario == "noread":
            self.ls.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4096)
        self.ls.bind(("::1" if family == socket.AF_INET6 else "127.0.0.1", 0))
        self.port = self.ls.getsockname()[1]
        self.conns = []
        if scenario == "refused":
            self.ls.close()                    # nothing listens on the port
            self.ls = None
            return
        self.ls.listen(16)
        self.ls.settimeout(0.1)
        self.thread = threading.Thread(target=self.loop, daemon=True)
        self.thread.start()

    def loop(self):
        while not self.stop.is_set():
            try:
                c, _ = self.ls.accept()
            except (socket.timeout, OSError):
                continue
            self.conns.append(c)
            threading.Thread(target=self.serve, args=(c,), daemon=True).start()

    def serve(self, c):
        s = self.scenario
        try:
            if s == "echo":
                got = b""
                c.settimeout(5)
                while len(got) < 4:
                    part = c.recv(16)
                    if not part:
                        return
                    got += part
                if got == b"ping":
                    c.sendall(b"pong")
            elif s == "slow":
                while not self.stop.is_set():
                    c.sendall(b"x")
                    time.sleep(0.1)
            elif s == "oversized":
                c.sendall(b"y" * 1000)
            elif s == "close":
                c.sendall(b"bye")
                c.shutdown(socket.SHUT_RDWR)
                c.close()
                return
            self.stop.wait(10)                 # silent, noread, budget, revoke: hold it open
        except OSError:
            pass

    def close(self):
        self.stop.set()
        for c in self.conns:
            try:
                c.close()
            except OSError:
                pass
        if self.ls:
            self.ls.close()


def peer_text(family, port):
    """The peer as a NetAddress argument (docs/proposals/SINK-TYPES-NETWORK-V0.1.md)."""
    return f"[::1]:{port}" if family == socket.AF_INET6 else f"127.0.0.1:{port}"


def scenario(exe, name, launcher=None, family=socket.AF_INET6):
    peer = Peer(name, family)
    try:
        cmd = ([launcher] if launcher else []) + [exe, name, peer_text(family, peer.port)]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    finally:
        peer.close()
    if r.returncode != 0 or not r.stdout.strip().startswith("ok " + name):
        sys.exit(f"{os.path.basename(exe)} {name}: exit {r.returncode}\n{r.stdout}{r.stderr}")


def ipv6_loopback():
    try:
        s = socket.socket(socket.AF_INET6, socket.SOCK_STREAM)
        s.bind(("::1", 0))
        s.close()
        return True
    except OSError:
        return False


def ipv4_variant(name="tcp_client", call="host_tcp(peer, "):
    """tcp_client.cap over IPv4 (127.0.0.1, host_tcp4), for a --net-ipv4 build: the checked-in
    tests/net/tcp_client_ipv4.cap, which must be exactly that variant. It is checked in because the
    raw receive belongs to texts pinned by content (the Makefile's PRIV_NET_RECEIVE), not to a
    tests/net/ path (review rv37, B2). tests/net/actors.py has one of its own."""
    text = open(os.path.join(ROOT, f"tests/net/{name}.cap")).read()
    if text.count(call) != 1:
        sys.exit(f"tests/net/{name}.cap: expected exactly one {call}...) to make the IPv4 variant")
    path = os.path.join(ROOT, f"tests/net/{name}_ipv4.cap")
    if open(path).read() != text.replace(call, call.replace("host_tcp(", "host_tcp4(")):
        sys.exit(f"tests/net/{name}_ipv4.cap is not {name}.cap with host_tcp4: regenerate it")
    return path


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    capstanc, cc, cflags = sys.argv[1], sys.argv[2], sys.argv[3:]
    if platform.system() != "Linux":
        print("net: Linux only; skipped")
        return
    native = platform.machine() in ("x86_64", "AMD64")
    have6 = ipv6_loopback()
    notes = []
    with tempfile.TemporaryDirectory() as tmp:
        v4src = ipv4_variant()
        builds = []   # (backend, tcp6, tcp4, ipv4 table, symbol map or None, generated C or None)
        tcp6, tcp6_c = build_c(capstanc, cc, cflags, tmp, LIBS + ["tests/net/tcp_client.cap"], "tcp_client")
        tcp4, tcp4_c = build_c(capstanc, cc, cflags, tmp, LIBS + [v4src], "tcp_client4", ["--net-ipv4"])
        tab4, _ = build_c(capstanc, cc, cflags, tmp, LIBS + ["tests/net/tcp4_client.cap"], "tcp4_client", ["--net-ipv4"])
        builds.append(("C", tcp6, tcp4, tab4, None, (tcp6_c, tcp4_c)))
        if native:
            ntcp6, map6 = build_native(capstanc, tmp, LIBS + ["tests/net/tcp_client.cap"], "tcp_client")
            ntcp4, map4 = build_native(capstanc, tmp, LIBS + [v4src], "tcp_client4", ["--net-ipv4"])
            ntab4, _ = build_native(capstanc, tmp, LIBS + ["tests/net/tcp4_client.cap"], "tcp4_client", ["--net-ipv4"])
            builds.append(("native", ntcp6, ntcp4, ntab4, (map6, map4), None))

        # IPv4 exists only in a --net-ipv4 build: not in the generated C (preprocessed), not
        # in the native executable.
        for backend, _, _, _, maps, csrc in builds:
            if csrc:
                for path, want in ((csrc[0], False), (csrc[1], True)):
                    pre = run([cc, "-E"] + (["-DCAPSTAN_NET_IPV4=1"] if want else []) + ["-I", os.path.join(ROOT, "runtime"), path])
                    if pre.returncode != 0:
                        sys.exit(f"preprocessing the generated C failed:\n{pre.stderr}")
                    for name in ("cap_host_tcp4", "cap_net4_issue", "cap_net4_parse", "cap_net4_class"):
                        if (name in pre.stdout) != want:
                            sys.exit(f"{name} {'missing from' if want else 'present in'} a build {'with' if want else 'without'} --net-ipv4")
            if maps:
                if any("rt_net4_" in line for line in maps[0].splitlines()):
                    sys.exit("the native executable has IPv4 code without --net-ipv4")
                if "rt_net4_host_tcp" not in maps[1]:
                    sys.exit("--net-ipv4 did not put the IPv4 family in the native executable")

        launcher = os.path.join(tmp, "noso")
        src = launcher + ".c"
        open(src, "w").write(SECCOMP_LAUNCHER)
        if platform.machine() != "x86_64" or run([cc, "-O2", src, "-o", launcher]).returncode != 0:
            launcher = None
            notes.append("the seccomp launcher could not be built here, so socket() refused by the kernel was not run")
        for backend, tcp6, tcp4, tab4, _, _ in builds:
            if have6:
                for name in SCENARIOS:
                    scenario(tcp6, name)
                if launcher:
                    scenario(tcp6, "unsupported", launcher)
            else:
                # A kernel without IPv6: the IPv6 socket fails closed, and nothing falls back to IPv4.
                scenario(tcp6, "unsupported")
            for name in SCENARIOS:
                scenario(tcp4, name, family=socket.AF_INET)
            if launcher:
                scenario(tcp4, "unsupported", launcher, family=socket.AF_INET)
            scenario(tab4, "echo", family=socket.AF_INET)
        if not have6:
            notes.append("this kernel has no IPv6, so the IPv6 scenarios ran as the unsupported-kernel case only")
        backends = " and ".join(b[0] for b in builds)
        print(f"net TCP client ({backends}): {len(SCENARIOS)} scenarios over "
              f"{'IPv6 (::1) and ' if have6 else ''}IPv4 (127.0.0.1, --net-ipv4 build); IPv4 code absent without --net-ipv4"
              + "".join("; " + n for n in notes))


if __name__ == "__main__":
    main()
