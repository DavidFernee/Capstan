#!/usr/bin/env python3
"""Differential test of lib/std/text.cap against Python's bytes methods, on both backends.

Inputs are short haystacks and needles over a small alphabet (so matches, overlaps and failure
table paths are frequent), plus random bytes. Python's find/count/startswith/endswith/split,
strip(b" \\t\\n\\x0c\\r") and an A-Z/a-z-only case mapping are the reference.

Usage: python3 -I tests/std/text_diff.py [ROOT] [--records N] [--seed S] [--native]
"""
import os, random, subprocess, sys, tempfile

# Every Capstan program is linked as it ships, by tools/capstan-cc (static-pie against musl on
# Linux, the hardened runtime on macOS): one linked any other way refuses to run. CC, if set,
# names the C compiler under it.
# CAPSTAN_TEST_LINK (tests/coverage.py) names a linker that itself goes through tools/capstan-cc.
CAPSTAN_LINK = os.environ.get("CAPSTAN_TEST_LINK") or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools", "capstan-cc")

WS = b" \t\n\x0c\r"

def show(b):
    return b.hex()

def lower(b):
    return bytes(c + 32 if 65 <= c <= 90 else c for c in b)

def upper(b):
    return bytes(c - 32 if 97 <= c <= 122 else c for c in b)

def find(h, n, start):
    return -1 if start > len(h) else h.find(n, start)

def expected(h, n):
    parts = h.split(b",")
    split = "none" if len(parts) > 8 else "".join("[" + show(p) + "]" for p in parts)
    count = 0 if not n else h.count(n)
    eqic = len(h) == len(n) and lower(h) == lower(n)
    tf = lambda b: "true" if b else "false"
    return "%d %d %d %s %s %s | %s | %s | %s | %s" % (
        find(h, n, 0), find(h, n, 3), count, tf(h.startswith(n)), tf(h.endswith(n)), tf(eqic),
        split, show(h.strip(WS)), show(lower(h)), show(upper(h)))

def records(n, seed):
    rnd = random.Random(seed)
    out = [(b"", b""), (b"abc", b""), (b"", b"a"), (b"aaaaab", b"aab"), (b"a,b,,c", b","),
           (b",,,,,,,,", b","), (b" \t\x0b\x0cx\r\n ", b"x"), (b"Content-Type", b"content-type")]
    alpha = b"ab,A \t"
    while len(out) < n:
        if rnd.random() < 0.8:
            h = bytes(rnd.choice(alpha) for _ in range(rnd.randrange(0, 30)))
            if h and rnd.random() < 0.5:
                i = rnd.randrange(len(h)); j = rnd.randrange(i, min(len(h), i + 6) + 1)
                nd = h[i:j]
            else:
                nd = bytes(rnd.choice(alpha) for _ in range(rnd.randrange(0, 6)))
        else:
            h = bytes(rnd.randrange(256) for _ in range(rnd.randrange(0, 40)))
            nd = bytes(rnd.randrange(256) for _ in range(rnd.randrange(0, 3)))
        out.append((h, nd))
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
    srcs = [os.path.join(root, "lib", "std", "text.cap"), os.path.join(root, "lib", "std", "encoding.cap"),
            os.path.join(root, "tests", "std", "text_diff.cap")]
    recs = records(n, seed)
    with tempfile.TemporaryDirectory() as tmp:
        data = os.path.join(tmp, "in.bin")
        with open(data, "wb") as f:
            for h, nd in recs:
                f.write((h.hex() + " " + nd.hex() + "\n").encode())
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
        want = [expected(h, nd) for h, nd in recs]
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
                print("pass  text differential (%s): %d records agree with Python's bytes methods" % (name, len(recs)))
        sys.exit(1 if failed else 0)

if __name__ == "__main__":
    main()
