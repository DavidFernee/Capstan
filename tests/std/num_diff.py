#!/usr/bin/env python3
"""Differential test of lib/std/num.cap.

Parsing is compared with the C runtime's validate_int() and validate_range() (the code T4
replaces) and with a Python model of the canonical grammar; formatting with int_to_str() and
Python's own formatting. Inputs: the int boundaries, every short string over a digit-heavy
alphabet, and random canonical, near-canonical and over-long numbers.

Usage: python3 -I tests/std/num_diff.py [ROOT] [--records N] [--seed S] [--native]
"""
import itertools, os, random, re, subprocess, sys, tempfile

# Every Capstan program is linked as it ships, by tools/capstan-cc (static-pie against musl on
# Linux, the hardened runtime on macOS): one linked any other way refuses to run. CC, if set,
# names the C compiler under it.
# CAPSTAN_TEST_LINK (tests/coverage.py) names a linker that itself goes through tools/capstan-cc.
CAPSTAN_LINK = os.environ.get("CAPSTAN_TEST_LINK") or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools", "capstan-cc")

MIN, MAX = -2**63, 2**63 - 1
DEC = re.compile(rb"(0|-?[1-9][0-9]*)\Z")
HEX = re.compile(rb"[0-9a-fA-F]+\Z")

def py_dec(b):
    if not DEC.match(b):
        return None
    v = int(b)
    return v if MIN <= v <= MAX else None

def py_hex(b, digits):
    if not (1 <= len(b) <= digits) or not HEX.match(b):
        return None
    v = int(b, 16)
    return v - 2**64 if v > MAX else v

def s(v):
    return "none" if v is None else str(v)

def expected(b):
    d = py_dec(b)
    rng = d if d is not None and -1000 <= d <= 1000 else None
    fmt = "-" if d is None else "%d %d %x %s" % (d, d, d & (2**64 - 1), format(d & (2**64 - 1), "08x"))
    return "%s %s %s %s %s %s | %s" % (s(d), s(d), s(rng), s(rng), s(py_hex(b, 16)), s(py_hex(b, 4)), fmt)

def records(n, seed):
    rnd = random.Random(seed)
    out = []
    for v in (0, 1, -1, 9, 10, -10, 999, 1000, 1001, -1000, -1001, MAX, MIN, MAX - 1, MIN + 1):
        out.append(str(v).encode())
    for b in (b"9223372036854775808", b"-9223372036854775809", b"18446744073709551615",
              b"ffffffffffffffff", b"10000000000000000", b"7fffffffffffffff", b"8000000000000000"):
        out.append(b)
    alphabet = b"0123456789-+ aFx"
    for k in range(0, 4):
        for t in itertools.product(alphabet, repeat=k):
            out.append(bytes(t))
    while len(out) < n:
        r = rnd.random()
        if r < 0.4:
            v = rnd.choice((rnd.randrange(-1100, 1100), rnd.randrange(MIN, MAX + 1),
                            rnd.randrange(-2**rnd.randrange(64), 2**rnd.randrange(64))))
            out.append(str(v).encode())
        elif r < 0.6:
            out.append(format(rnd.randrange(2**rnd.randrange(1, 70)), "x").encode())
        elif r < 0.8:   # a canonical number with one edit
            b = bytearray(str(rnd.randrange(MIN, MAX + 1)).encode())
            j = rnd.randrange(len(b))
            op = rnd.randrange(3)
            if op == 0: b[j] = rnd.choice(b"0123456789-+ ")
            elif op == 1: b.insert(j, rnd.choice(b"0123456789-+ "))
            else: del b[j]
            out.append(bytes(b))
        else:
            out.append(bytes(rnd.choice(b"0123456789-") for _ in range(rnd.randrange(0, 25))))
    return out

# Decision 18: a program reaches the file its command line names only through the directory
# bin/capstan-launch opens and passes.
LAUNCH = [sys.executable, "-I", "-S", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "bin", "capstan-launch")]


def main():
    argv = sys.argv[1:]
    root = os.path.abspath(argv[0]) if argv and not argv[0].startswith("--") else \
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    n = int(argv[argv.index("--records") + 1]) if "--records" in argv else 20000
    seed = int(argv[argv.index("--seed") + 1]) if "--seed" in argv else 20261208
    capstanc = os.path.join(root, "build", "capstanc")
    srcs = [os.path.join(root, "lib", "std", "num.cap"), os.path.join(root, "lib", "std", "text.cap"),
            os.path.join(root, "tests", "std", "num_diff.cap")]
    recs = [r for r in records(n, seed) if b"\n" not in r]
    with tempfile.TemporaryDirectory() as tmp:
        data = os.path.join(tmp, "in.txt")
        with open(data, "wb") as f:
            f.write(b"".join(r + b"\n" for r in recs))
        builds = []
        c = os.path.join(tmp, "d.c"); exe = os.path.join(tmp, "d")
        subprocess.run([capstanc, "build", "--strict", "-o", c] + srcs, check=True)
        subprocess.run([CAPSTAN_LINK, "-O2", "-std=gnu11", "-w",
                        "-I" + os.path.join(root, "runtime"), c, "-o", exe], check=True)
        builds.append(("C backend", exe))
        if "--native" in argv:
            nexe = os.path.join(tmp, "dn")
            subprocess.run([capstanc, "native", "--strict", "-o", nexe, "--rt",
                            os.path.join(root, "lib", "native", "rt.cap")] + srcs, check=True)
            os.chmod(nexe, 0o700)
            builds.append(("native backend", nexe))
        want = [expected(r) for r in recs]
        failed = False
        for name, prog in builds:
            got = subprocess.run(LAUNCH + [prog, data], capture_output=True, text=True, timeout=600)
            lines = got.stdout.splitlines()
            if got.returncode != 0 or len(lines) != len(recs):
                print("FAIL %s: exit %d, %d lines for %d records\n%s" % (name, got.returncode,
                      len(lines), len(recs), got.stderr[-2000:]))
                failed = True
                continue
            bad = [(r, w, g) for r, w, g in zip(recs, want, lines) if w != g]
            if bad:
                failed = True
                for r, w, g in bad[:10]:
                    print("FAIL %s: input %r\n  python  %s\n  capstan %s" % (name, r, w, g))
                print("%s: %d of %d records differ" % (name, len(bad), len(recs)))
            else:
                print("pass  num differential (%s): %d records agree with validate_int/validate_range/int_to_str and Python" % (name, len(recs)))
        sys.exit(1 if failed else 0)

if __name__ == "__main__":
    main()
