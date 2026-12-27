#!/usr/bin/env python3
"""NetAddress: one grammar in the checker and in both runtimes (docs/proposals/SINK-TYPES-NETWORK-V0.1.md).

For every text in CASES:

  checker   net_address("TEXT") compiles exactly when the runtime accepts TEXT, with and without
            --net-ipv4; and host_tcp(net_address("TEXT"), ..., "R") (host_tcp4 in a --net-ipv4
            build) compiles exactly when R is the address's class and the family is the issuer's
  runtime   tests/net/issue.cap, given TEXT as a command-line argument, gets an address from
            host_arg_address() exactly then, and an authority for that class only; from the C
            backend and, on x86-64, the native backend, each with and without --net-ipv4
  set-ID    the same program installed set-user-ID and set-group-ID to nobody gets no address
            from the operator (needs root and a file system without nosuid; skipped otherwise)
  pick      tests/net/pick.cap, with lib/net/address.cap: net_pick() chooses among literals by
            Tainted input and gives none for anything else

Stage 0 has no network builtins and runs none of this.

Usage: address.py capstanc cc [cflags...]
"""
import os, platform, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NOBODY = 65534

# IPv6 addresses and their classes ("-": never granted, so no NetAddress), from the issue
# table of NETWORK-CLIENT-V0.1, with port 443.
V6 = [
    ("::1", "loopback"), ("fd00::5", "private"), ("fc00::", "private"), ("fd00:1::1:0:0:1", "private"),
    ("fd00:1:0:0:1::", "private"), ("fd00:0:2:3:4:5:6:7", "private"),
    ("fdff:ffff:ffff:ffff:ffff:ffff:ffff:ffff", "private"), ("2001:4860:4860::8888", "public"),
    ("2606:4700::1111", "public"), ("2a00:1450:4009:81f::200e", "public"), ("3fff:1000::1", "public"),
    ("2001:200::1", "public"), ("2001:4860:4860::8888:0", "public"),
    ("::", "-"), ("fe80::1", "-"), ("ff02::1", "-"), ("::ffff:7f00:1", "-"), ("::7f00:1", "-"),
    ("64:ff9b::7f00:1", "-"), ("64:ff9b:1::1", "-"), ("2001::1", "-"), ("2001:1ff::1", "-"),
    ("2001:db8::1", "-"), ("2002:7f00:1::1", "-"), ("3fff::1", "-"), ("4000::1", "-"), ("1000::1", "-"),
    ("0:0:0:0:0:0:0:1", "-"), ("::0:1", "-"), ("::01", "-"), ("FD00::5", "-"), ("fd00:0::5", "-"),
    ("fd00::0:5", "-"), ("2001:4860:4860:0:0:0:0:8888", "-"), ("2001:4860::0:0:8888", "-"),
    ("2001:0:4860::8888", "-"), ("2001:4860:4860:0::8888:0", "-"), ("fd00::1:0:0:0:1", "-"),
    ("fd00:0:0:1:2:3:4:5", "-"), ("fd00::2:3:4:5:6:7", "-"), ("fd00::2:3:4:5:6:7:8", "-"),
    ("1:2:3:4:5:6:7:8:9", "-"), ("fd00::1::2", "-"), (":::1", "-"), (":1", "-"), ("1:", "-"),
    ("fd00:", "-"), ("::ffff:127.0.0.1", "-"), ("fe80::1%eth0", "-"), (" ::1", "-"), ("::1 ", "-"),
    ("fd00::10000", "-"), ("fd00::g", "-"), ("127.0.0.1", "-"), ("", "-"), ("localhost", "-"),
    # Cloud metadata inside a granted class: never granted (decision N2), and its neighbours are.
    ("fd00:ec2::254", "-"), ("fd00:ec2::253", "private"), ("fd00:ec2::1:254", "private"),
    ("fd00:ec2::23", "-"), ("fd00:ec2::22", "private"), ("fd00:ec2::1:23", "private"),
    ("fd20:ce::254", "-"), ("fd20:ce::253", "private"), ("fd20:ce::1:254", "private"), ("fd20:cf::254", "private"),
]
V6_CASES = [("[%s]:443" % a, c) for a, c in V6]

V4 = [
    ("127.0.0.1", "loopback"), ("10.1.2.3", "private"), ("192.168.1.1", "private"), ("8.8.8.8", "public"),
    ("100.64.0.1", "private"), ("172.31.255.255", "private"), ("169.254.169.254", "-"), ("0.0.0.0", "-"),
    ("224.0.0.1", "-"), ("255.255.255.255", "-"), ("192.0.2.1", "-"), ("198.18.0.1", "-"),
    ("010.0.0.1", "-"), ("127.1", "-"), ("2130706433", "-"), ("0x7f.0.0.1", "-"), ("127.0.0.256", "-"),
    ("127.0.0.1.", "-"), ("::1", "-"),
    ("100.100.100.200", "-"), ("100.100.100.201", "private"), ("168.63.129.16", "-"),
    ("168.63.129.17", "public"), ("192.0.0.192", "-"),
]
V4_CASES = [("%s:443" % a, c) for a, c in V4]

# The address-and-port grammar itself.
GRAMMAR6 = [
    ("[::1]:1", "loopback"), ("[::1]:65535", "loopback"), ("[::1]:8080", "loopback"),
    ("[::1]:0", "-"), ("[::1]:65536", "-"), ("[::1]:0443", "-"), ("[::1]:+443", "-"), ("[::1]:-1", "-"),
    ("[::1]:", "-"), ("[::1]", "-"), ("::1:443", "-"), ("[::1]:443 ", "-"), (" [::1]:443", "-"),
    ("[[::1]]:443", "-"), ("[::1]:4a", "-"), ("[::1]::443", "-"), ("[::1]:443:", "-"), ("[::1]:100000", "-"),
    ("[localhost]:443", "-"), ("localhost:443", "-"), ("[fe80::1%eth0]:443", "-"), ("[]:443", "-"),
    ("[::1]x:443", "-"), ("", "-"),
]
GRAMMAR4 = [
    ("127.0.0.1:1", "loopback"), ("127.0.0.1:0", "-"), ("127.0.0.1:080", "-"), ("127.0.0.1", "-"),
    ("[127.0.0.1]:443", "-"), ("127.0.0.1:443:", "-"), ("127.0.0.1::443", "-"), (":443", "-"),
]

ALL6 = V6_CASES + GRAMMAR6
ALL4 = V4_CASES + GRAMMAR4
REACHES = ("public", "private", "loopback")


def run(cmd, **kw):
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, **kw)


def expected(ipv4):
    """(text, class) for this build: in a --net-ipv4 build an IPv6 address is "other"."""
    if not ipv4:
        return [(t, c) for t, c in ALL6] + [(t, "-") for t, _ in ALL4]
    return [(t, "other" if c != "-" else "-") for t, c in ALL6] + ALL4


def error_lines(capstanc, path, extra):
    r = run([capstanc, "check", *extra, path])
    lines = set()
    for line in (r.stdout + r.stderr).splitlines():
        if ": error[CWE-918]:" in line and line.startswith(path + ":"):
            lines.add(int(line[len(path) + 1:].split(":", 1)[0]))
    others = [l for l in (r.stdout + r.stderr).splitlines() if ": error" in l and ": error[CWE-918]:" not in l]
    if others:
        sys.exit("address.py: unexpected checker errors:\n" + "\n".join(others[:5]))
    return lines


def checker(capstanc, tmp, ipv4):
    """The checker's verdict on every literal, and on each literal against each reach."""
    extra = ["--net-ipv4"] if ipv4 else []
    cases = expected(ipv4)
    lits = os.path.join(tmp, "lits%d.cap" % ipv4)
    with open(lits, "w") as f:
        f.write("int main() {\n")
        for k, (t, _) in enumerate(cases):
            f.write('    NetAddress a%d = net_address("%s");\n' % (k, t))
        f.write("    return 0;\n}\n")
    bad = error_lines(capstanc, lits, extra)
    for k, (t, c) in enumerate(cases):
        if (k + 2 in bad) != (c == "-"):
            sys.exit(f"checker ({'--net-ipv4' if ipv4 else 'IPv6 only'}): net_address({t!r}) "
                     f"{'refused' if k + 2 in bad else 'accepted'}, the runtime class is {c!r}")
    issuer = "host_tcp4" if ipv4 else "host_tcp"
    reach = os.path.join(tmp, "reach%d.cap" % ipv4)
    want = {}
    with open(reach, "w") as f:
        f.write("int main() {\n")
        line = 2
        for t, c in cases:
            if c == "-":
                continue
            for r in REACHES:
                f.write('    if (let x = %s(net_address("%s"), 1, 1, "%s")) { host_close(x); }\n' % (issuer, t, r))
                want[line] = (t, r, c == r)
                line += 1
        f.write("    return 0;\n}\n")
    bad = error_lines(capstanc, reach, extra)
    for line, (t, r, ok) in want.items():
        if (line in bad) == ok:
            sys.exit(f"checker: {issuer}(net_address({t!r}), ..., {r!r}) {'refused' if ok else 'accepted'}")
    return len(cases), len(want)


def build(capstanc, cc, cflags, tmp, src, name, ipv4, libs=()):
    extra = ["--net-ipv4"] if ipv4 else []
    out = []
    c, exe = os.path.join(tmp, name + ".c"), os.path.join(tmp, name)
    r = run([capstanc, "build", "--strict", *extra, "-o", c, *libs, src])
    if r.returncode != 0:
        sys.exit(f"{name} does not compile:\n{r.stdout}{r.stderr}")
    v4 = ["-DCAPSTAN_NET_IPV4=1"] if ipv4 else []      # the switch is not in the C text
    r = run([cc] + cflags + v4 + ["-I", os.path.join(ROOT, "runtime"), c, "-o", exe])
    if r.returncode != 0:
        sys.exit(f"{name}: C compiler failed:\n{r.stderr}")
    out.append(("C", exe))
    if platform.machine() in ("x86_64", "AMD64"):
        nexe = exe + "-native"
        r = run([capstanc, "native", *extra, "-o", nexe, "--rt", "lib/native/rt.cap", *libs, src])
        if r.returncode != 0:
            sys.exit(f"{name}: the native backend did not build it:\n{r.stdout}{r.stderr}")
        os.chmod(nexe, 0o700)
        out.append(("native", nexe))
    return out


def issue_variant(tmp):
    """issue.cap for a --net-ipv4 build: host_tcp4, and IPv4 literals for the budget checks."""
    text = open(os.path.join(ROOT, "tests/net/issue.cap")).read()
    if text.count("host_tcp(") != 10 or text.count('net_address("[::1]:') != 3:
        sys.exit("tests/net/issue.cap: expected 10 host_tcp( and 3 net_address(\"[::1]:...\") to make the IPv4 copy")
    path = os.path.join(tmp, "issue4.cap")
    open(path, "w").write(text.replace("host_tcp(", "host_tcp4(").replace('net_address("[::1]:', 'net_address("127.0.0.1:'))
    return path


def runtime(capstanc, cc, cflags, tmp, ipv4):
    src = issue_variant(tmp) if ipv4 else os.path.join(ROOT, "tests/net/issue.cap")
    cases = expected(ipv4)
    argv = [x for t, c in cases for x in (t, c)]
    exes = build(capstanc, cc, cflags, tmp, src, "issue%d" % ipv4, ipv4)
    out = ""
    for backend, exe in exes:
        r = subprocess.run([exe] + argv, capture_output=True, text=True, timeout=60)
        if r.returncode != 0:
            failed = r.stdout.strip()
            if failed.startswith("FAIL case "):
                k = int(failed.split()[2])
                failed += f" ({cases[k][0]!r})"
            sys.exit(f"{backend} issue ({'--net-ipv4' if ipv4 else 'IPv6 only'}): exit {r.returncode}\n{failed}\n{r.stderr}")
        out = r.stdout.strip()
    return exes, out


def set_id(exes, tmp, cflags):
    """An operator's address is refused in a set-ID process."""
    if any(f.startswith("-fsanitize") for f in cflags):
        # LeakSanitizer stops with a fatal error at exit in a set-ID process; the plain run checks it.
        return "set-ID not run under sanitizers"
    if os.geteuid() != 0 or not sys.platform.startswith("linux"):
        return "set-ID not run (needs root)"
    if os.statvfs(tmp).f_flag & os.ST_NOSUID:
        return "set-ID not run (%s is mounted nosuid)" % tmp
    os.chmod(tmp, 0o700)
    for backend, exe in exes:
        os.chown(exe, NOBODY, NOBODY)
        os.chmod(exe, 0o6700)
        r = subprocess.run([exe, "[::1]:443", "-", "[2001:4860:4860::8888]:443", "-"], capture_output=True, text=True, timeout=60)
        if r.returncode != 0:
            sys.exit(f"{backend} issue, set-ID: the operator's address was not refused\n{r.stdout}{r.stderr}")
    return "set-ID refused"


def pick(capstanc, cc, cflags, tmp):
    for backend, exe in build(capstanc, cc, cflags, tmp, os.path.join(ROOT, "tests/net/pick.cap"), "pick", False,
                              [os.path.join(ROOT, "lib/net/address.cap")]):
        r = subprocess.run([exe], capture_output=True, text=True, timeout=60)
        if r.returncode != 0 or not r.stdout.startswith("ok pick"):
            sys.exit(f"{backend} pick: exit {r.returncode}\n{r.stdout}{r.stderr}")


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    capstanc, cc, cflags = sys.argv[1], sys.argv[2], sys.argv[3:]
    with tempfile.TemporaryDirectory() as tmp:
        n6, r6 = checker(capstanc, tmp, False)
        n4, r4 = checker(capstanc, tmp, True)
        if platform.system() != "Linux":
            print(f"net addresses: checker agrees on {n6 + n4} literals and {r6 + r4} reaches; runtime Linux only, skipped")
            return
        exes, out = runtime(capstanc, cc, cflags, tmp, False)
        _, out4 = runtime(capstanc, cc, cflags, tmp, True)
        pick(capstanc, cc, cflags, tmp)
        sid = set_id(exes, tmp, cflags)
        backends = " and ".join(b for b, _ in exes)
    print(f"net addresses: checker and runtime ({backends}) agree on {n6} texts without and {n4} with --net-ipv4 "
          f"({out}; {out4}); {r6 + r4} literal-against-reach verdicts; net_pick; {sid}")


if __name__ == "__main__":
    main()
