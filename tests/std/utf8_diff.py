#!/usr/bin/env python3
"""Differential test of lib/std/utf8.cap against Python's strict and replacing UTF-8 codecs.

Builds tests/std/utf8_diff.cap with the C backend (and, where available, the native backend),
feeds both the same records and compares, for every record, the first error offset, the scalar
count and the U+FFFD-scrubbed bytes with what Python computes. The records are boundary cases
for every lead byte plus random strings biased towards UTF-8 lead and continuation bytes.

Usage: python3 -I tests/std/utf8_diff.py [ROOT] [--records N] [--seed S] [--native]
"""
import os, random, subprocess, sys, tempfile

# Every Capstan program is linked as it ships, by tools/capstan-cc (static-pie against musl on
# Linux, the hardened runtime on macOS): one linked any other way refuses to run. CC, if set,
# names the C compiler under it.
# CAPSTAN_TEST_LINK (tests/coverage.py) names a linker that itself goes through tools/capstan-cc.
CAPSTAN_LINK = os.environ.get("CAPSTAN_TEST_LINK") or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools", "capstan-cc")

def expected(b):
    try:
        s = b.decode("utf-8")
        off, count = -1, len(s)
    except UnicodeDecodeError as e:
        off, count = e.start, -1
    fixed = b.decode("utf-8", errors="replace").encode("utf-8")
    return "%d %d %s" % (off, count, fixed.hex())

def records(n, seed):
    rnd = random.Random(seed)
    out = [b""]
    interesting = list(range(0x00, 0x100))
    for lead in interesting:                       # every lead byte with every second byte
        for second in (0x00, 0x41, 0x7F, 0x80, 0x8F, 0x90, 0x9F, 0xA0, 0xBF, 0xC0, 0xFF):
            out.append(bytes([lead, second]))
            out.append(bytes([lead, second, 0x80]))
            out.append(bytes([lead, second, 0x80, 0x80]))
    for cp in (0, 0x7F, 0x80, 0x7FF, 0x800, 0xD7FF, 0xE000, 0xFFFD, 0xFFFF, 0x10000, 0x10FFFF):
        out.append(chr(cp).encode("utf-8"))
    pool = [0x41, 0x7F, 0x80, 0x9F, 0xA0, 0xBF, 0xC0, 0xC1, 0xC2, 0xDF, 0xE0, 0xED, 0xEF,
            0xF0, 0xF4, 0xF5, 0xFF]
    while len(out) < n:
        k = rnd.randrange(0, 24)
        if rnd.random() < 0.5:
            b = bytes(rnd.choice(pool) if rnd.random() < 0.7 else rnd.randrange(256) for _ in range(k))
        else:   # mostly valid text with one corruption
            s = "".join(chr(rnd.choice((rnd.randrange(0x80), rnd.randrange(0x80, 0x800),
                                        rnd.randrange(0x800, 0xD800), rnd.randrange(0xE000, 0x10000),
                                        rnd.randrange(0x10000, 0x110000)))) for _ in range(k))
            b = bytearray(s.encode("utf-8"))
            if b and rnd.random() < 0.8:
                op = rnd.randrange(3)
                j = rnd.randrange(len(b))
                if op == 0: b[j] = rnd.randrange(256)
                elif op == 1: del b[j]
                else: b = b[:j]
            b = bytes(b)
        out.append(b)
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
    srcs = [os.path.join(root, "lib", "std", "utf8.cap"), os.path.join(root, "lib", "std", "text.cap"),
            os.path.join(root, "lib", "std", "encoding.cap"), os.path.join(root, "tests", "std", "utf8_diff.cap")]
    recs = records(n, seed)
    with tempfile.TemporaryDirectory() as tmp:
        data = os.path.join(tmp, "in.bin")
        with open(data, "wb") as f:
            for r in recs:
                f.write((r.hex() + "\n").encode())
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
                    print("FAIL %s: input %s\n  python  %s\n  capstan %s" % (name, r.hex(), w, g))
                print("%s: %d of %d records differ" % (name, len(bad), len(recs)))
            else:
                print("pass  utf8 differential (%s): %d records agree with Python's codec" % (name, len(recs)))
        sys.exit(1 if failed else 0)

if __name__ == "__main__":
    main()
