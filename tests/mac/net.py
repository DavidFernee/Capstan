#!/usr/bin/env python3
"""The network clients in programs for a Mac, without a Mac: `capstanc native --macos`.

The scenarios and peers are those of tests/net/ (tcp_client.py, udp_client.py, address.py, sealed.py), over IPv6 (::1)
and IPv4 (127.0.0.1, a --net-ipv4 build). The programs run in a stand-in for macOS (loader.c), which refuses to connect
a socket that would stay open in another program, wait, or raise a signal. "unsupported" is a machine that gives no
socket, or none with those three. Whether a Mac's own sockets behave as the stand-in's, only a Mac can say.

Usage: net.py ROOT CAPSTANC-TEST. Prints one line; exits with 0 if all is well, 1 if not, 3 if the emulator or the C compiler for
it is not installed.
"""
import os
import shutil
import socket
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.abspath(sys.argv[1])
sys.path.insert(0, os.path.join(ROOT, "tests", "net"))
import address                                                                          # noqa: E402
import sealed                                                                           # noqa: E402
import tcp_client                                                                       # noqa: E402
import udp_client                                                                       # noqa: E402

GCC, QEMU = "aarch64-linux-gnu-gcc", "qemu-aarch64"
IPV6 = tcp_client.ipv6_loopback()


def build(capstanc, tmp, source, name, ipv4, libs=tcp_client.LIBS, peers=True):
    """A script that runs the program in the stand-in, so that a scenario starts it as any other."""
    made, symbols, start = (os.path.join(tmp, name + end) for end in (".mac", ".map", ""))
    done = subprocess.run([capstanc, "native", "--macos", "--privileged-tests", *(["--net-ipv4"] if ipv4 else []), "-o", made, "--map", symbols,
                           "--rt", "lib/native/rt.cap", *libs, source], cwd=ROOT, capture_output=True, text=True)
    if done.returncode != 0:
        sys.exit(f"{name} is not built for a Mac:\n{done.stdout}{done.stderr}")
    with open(symbols, encoding="utf-8") as f:
        if ("rt_net4_" in f.read()) != ipv4:
            sys.exit(f"{name}: the IPv4 family is {'missing' if ipv4 else 'there without --net-ipv4'}")
    # On a machine without IPv6 the stand-in takes ::1 to be 127.0.0.1, where the peer then is.
    swap = "" if ipv4 or IPV6 or not peers else 'for a; do shift; case "$a" in 127.0.0.1:*) a="[::1]:${a#*:}";; esac; set -- "$@" "$a"; done\nexport MAC_NET6_AS_4=1\n'
    for end, fault in (("", ""), ("-nosocket", "MAC_FAULT=nosocket "), ("-nooption", "MAC_FAULT=nooption ")):
        with open(start + end, "w", encoding="utf-8") as f:
            f.write(f'#!/bin/sh\n{swap}{fault}exec {QEMU} "{tmp}/loader" "{made}" "$@"\n')
        os.chmod(start + end, 0o700)
    return start


def says(words, start):
    """What a program printed, which must be all it should."""
    done = subprocess.run(words, capture_output=True, text=True, timeout=120)
    if done.returncode != 0 or not done.stdout.startswith(start):
        sys.exit(f"{os.path.basename(words[0])}: ended with {done.returncode}\n{done.stdout[-600:]}{done.stderr[-600:]}")


def addresses(capstanc, tmp, ipv4):
    """Every text that address.py has, judged by the runtime of a Mac program as the checker judges it."""
    source = address.issue_variant(tmp) if ipv4 else "tests/net/issue.cap"
    says([build(capstanc, tmp, source, "issue%d" % ipv4, ipv4, [], peers=False), *(x for case in address.expected(ipv4) for x in case)], "issue: ")


def sealed_datagrams(capstanc, tmp, ipv4):
    """sealed.py: forged, short, turned back and repeated datagrams, through its relay."""
    family = socket.AF_INET if ipv4 or not IPV6 else socket.AF_INET6
    source, where = "tests/net/sealed.cap", "[::1]" if family == socket.AF_INET6 else "127.0.0.1"
    if ipv4:
        with open(os.path.join(ROOT, source), encoding="utf-8") as f:
            text = f.read().replace("host_udp(peer_", "host_udp4(peer_")
        source = os.path.join(tmp, "tests", "net", "sealed4.cap")
        os.makedirs(os.path.dirname(source))
        with open(source, "w", encoding="utf-8") as f:
            f.write(text)
    program, relay = build(capstanc, tmp, source, "sealed%d" % ipv4, ipv4, sealed.FILES), sealed.Relay(family)
    try:
        says([program, *(f"{where}:{port}" for port in relay.ports)], "ok sealed")
    finally:
        relay.close()


def main():
    capstanc = os.path.abspath(sys.argv[2])
    if not shutil.which(GCC) or not shutil.which(QEMU):
        print(f"{GCC} or {QEMU} is not installed")
        return 3
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([GCC, "-O1", "-static", "-o", os.path.join(tmp, "loader"), os.path.join(ROOT, "tests/mac/loader.c")], check=True)
        work = []
        with ThreadPoolExecutor(os.cpu_count()) as pool:
            for module, name in ((tcp_client, "tcp_client"), (udp_client, "udp_client")):
                for family, end in ((socket.AF_INET6 if IPV6 else socket.AF_INET, ""), (socket.AF_INET, "_ipv4")):
                    program = build(capstanc, tmp, f"tests/net/{name}{end}.cap", name + end, end != "")
                    work.append(pool.submit(module.scenario, program + "-nosocket", "unsupported", family=family))
                    work += [pool.submit(module.scenario, program, s, family=family) for s in module.SCENARIOS]
                    status = subprocess.run([program + "-nooption", "silent", module.peer_text(family, 9)], capture_output=True, text=True, timeout=30)
                    if status.returncode != 1 or not status.stdout.startswith("FAIL ") or status.stderr:
                        sys.exit(f"{name}{end}: a socket that raises a signal was used: {status.stdout}{status.stderr}")
            work += [pool.submit(addresses, capstanc, tmp, ipv4) for ipv4 in (False, True)]
            work += [pool.submit(sealed_datagrams, capstanc, tmp, ipv4) for ipv4 in (False, True)]
            work.append(pool.submit(lambda: says([build(capstanc, tmp, "tests/net/pick.cap", "pick", False, ["lib/net/address.cap"])], "ok pick")))
            for w in work:
                w.result()
    print(f"the network on a Mac: {len(work)} runs of the TCP and UDP clients, addresses and sealed datagrams over IPv6 and IPv4 end as on Linux"
          + ("" if IPV6 else "; this machine has no IPv6, so its peers were on IPv4"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
