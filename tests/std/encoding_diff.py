#!/usr/bin/env python3
"""Differential test of lib/std/encoding.cap against Python's base64 and binascii modules.

Encoders must match byte for byte. For decoders the reference is the canonical-form rule of
RFC 4648 §3.5: a string is accepted exactly when Python decodes it (alphabet-validated) to at most
64 bytes and re-encoding the result gives the same string back, so non-zero unused bits, missing
or misplaced padding, whitespace and the other alphabet are all refused. Inputs: random bytes,
valid encodings of random bytes, and encodings with one edit.

Usage: python3 -I tests/std/encoding_diff.py [ROOT] [--records N] [--seed S] [--native]
"""
import base64, binascii, os, random, re, subprocess, sys, tempfile

# Every Capstan program is linked as it ships, by tools/capstan-cc (static-pie against musl on
# Linux, the hardened runtime on macOS): one linked any other way refuses to run. CC, if set,
# names the C compiler under it.
# CAPSTAN_TEST_LINK (tests/coverage.py) names a linker that itself goes through tools/capstan-cc.
CAPSTAN_LINK = os.environ.get("CAPSTAN_TEST_LINK") or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools", "capstan-cc")

HEX = re.compile(rb"(?:[0-9a-fA-F]{2})*\Z")
STD = re.compile(rb"[A-Za-z0-9+/]*={0,2}\Z")
URL = re.compile(rb"[A-Za-z0-9_-]*\Z")

def show(b):
    return b.hex()

def opt(b):
    return "none" if b is None else "[" + show(b) + "]"

def dec_hex(b):
    if not HEX.match(b):
        return None
    d = bytes.fromhex(b.decode())
    return d if len(d) <= 64 else None

def dec_std(b):
    if len(b) % 4 or not STD.match(b):
        return None
    try:
        d = base64.b64decode(b, validate=True)
    except binascii.Error:
        return None
    return d if base64.b64encode(d) == b and len(d) <= 64 else None

def dec_url(b):
    if not URL.match(b) or len(b) % 4 == 1:
        return None
    try:
        d = base64.urlsafe_b64decode(b + b"=" * (-len(b) % 4))
    except binascii.Error:
        return None
    return d if base64.urlsafe_b64encode(d).rstrip(b"=") == b and len(d) <= 64 else None

def expected(b):
    return "%s | %s | %s | %s | %s | %s" % (
        show(b.hex().encode()), show(base64.b64encode(b)), show(base64.urlsafe_b64encode(b).rstrip(b"=")),
        opt(dec_hex(b)), opt(dec_std(b)), opt(dec_url(b)))

def records(n, seed):
    rnd = random.Random(seed)
    out = [b"", b"=", b"==", b"Zg==", b"Zh==", b"Zg", b"Zh", b"Zm9=", b"Zm8=", b"-_-_", b"+/+/",
           b"Zg==Zg==", b"00", b"0", b"AA==", b"AB==", b"AAA=", b"AAB="]
    alpha = b"ABZaz09+/-_=gh \n"
    while len(out) < n:
        r = rnd.random()
        raw = bytes(rnd.randrange(256) for _ in range(rnd.randrange(0, 40)))
        if r < 0.2:
            out.append(raw)
        elif r < 0.55:
            enc = rnd.choice((base64.b64encode(raw), base64.urlsafe_b64encode(raw).rstrip(b"="),
                              base64.urlsafe_b64encode(raw), raw.hex().encode(), raw.hex().upper().encode()))
            out.append(enc)
        elif r < 0.85:
            enc = bytearray(rnd.choice((base64.b64encode(raw), base64.urlsafe_b64encode(raw).rstrip(b"="),
                                        raw.hex().encode())))
            if enc:
                j = rnd.randrange(len(enc))
                op = rnd.randrange(3)
                if op == 0: enc[j] = rnd.choice(alpha)
                elif op == 1: enc.insert(j, rnd.choice(alpha))
                else: del enc[j]
            out.append(bytes(enc))
        else:
            out.append(bytes(rnd.choice(alpha) for _ in range(rnd.randrange(0, 12))))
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
    srcs = [os.path.join(root, "lib", "std", "encoding.cap"), os.path.join(root, "lib", "std", "text.cap"),
            os.path.join(root, "tests", "std", "encoding_diff.cap")]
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
                    print("FAIL %s: input %r\n  python  %s\n  capstan %s" % (name, r, w, g))
                print("%s: %d of %d records differ" % (name, len(bad), len(recs)))
            else:
                print("pass  encoding differential (%s): %d records agree with Python's canonical base64 and hex" % (name, len(recs)))
        sys.exit(1 if failed else 0)

if __name__ == "__main__":
    main()
