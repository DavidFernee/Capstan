#!/usr/bin/env python3
"""Differential test of lib/std/json.cap against a strict profile of Python's json module.

The reference accepts exactly what RFC 8259 plus I-JSON (RFC 7493) allow: the bytes must be
strict UTF-8, json.loads must accept them with NaN/Infinity refused, no member name may repeat
in one object, no decoded string may contain a lone surrogate, and nesting is limited to 64.
Accepted documents are compared structurally (number texts and string bytes exactly).

Usage: python3 -I tests/std/json_diff.py [ROOT] [--records N] [--seed S] [--native]
"""
import json, os, random, subprocess, sys, tempfile

# Every Capstan program is linked as it ships, by tools/capstan-cc (static-pie against musl on
# Linux, the hardened runtime on macOS): one linked any other way refuses to run. CC, if set,
# names the C compiler under it.
# CAPSTAN_TEST_LINK (tests/coverage.py) names a linker that itself goes through tools/capstan-cc.
CAPSTAN_LINK = os.environ.get("CAPSTAN_TEST_LINK") or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools", "capstan-cc")

class Refuse(Exception):
    pass

def pairs(ps):
    names = [k for k, _ in ps]
    if len(set(names)) != len(names):
        raise Refuse()
    return ("obj", ps)

def const(_):
    raise Refuse()

def check(v, depth):
    if isinstance(v, tuple) and v[0] == "obj":
        if depth >= 64: raise Refuse()
        for k, x in v[1]:
            check(k, depth + 1); check(x, depth + 1)
    elif isinstance(v, list):
        if depth >= 64: raise Refuse()
        for x in v: check(x, depth + 1)
    elif isinstance(v, str):
        if any(0xD800 <= ord(ch) <= 0xDFFF for ch in v): raise Refuse()

def hx(b):
    return b.hex()

def dump(v):
    if v is None: return "n"
    if v is True: return "t"
    if v is False: return "f"
    if isinstance(v, tuple) and v[0] == "num": return "#" + hx(v[1].encode())
    if isinstance(v, tuple) and v[0] == "obj":
        return "{" + ",".join("s" + hx(k.encode()) + ":" + dump(x) for k, x in v[1]) + "}"
    if isinstance(v, str): return "s" + hx(v.encode())
    return "[" + ",".join(dump(x) for x in v) + "]"

def expected(b):
    try:
        text = b.decode("utf-8")
        v = json.loads(text, object_pairs_hook=pairs, parse_constant=const,
                       parse_int=lambda s: ("num", s), parse_float=lambda s: ("num", s))
        check(v, 0)
        return dump(v)
    except (ValueError, Refuse, RecursionError):
        return "ERR"

def gen(rnd, d):
    r = rnd.random()
    if d > 4 or r < 0.3:
        return rnd.choice(("null", "true", "false", "0", "-1", "12.5", "1e9", "-0.0e-1",
                           json.dumps(rnd.choice(("", "a", "é", "\U0001F600", "\n", "\\", "\"", " ")))))
    if r < 0.6:
        return "[" + ",".join(gen(rnd, d + 1) for _ in range(rnd.randrange(0, 4))) + "]"
    ks = [rnd.choice(("a", "b", "c", "é")) for _ in range(rnd.randrange(0, 4))]
    return "{" + ",".join(json.dumps(k) + ":" + gen(rnd, d + 1) for k in ks) + "}"

def records(n, seed):
    rnd = random.Random(seed)
    out = [b"", b"[1,]", b"01", b"NaN", b'"\\ud800"', b'"\\ud83d\\ude00"', b'{"a":1,"a":2}',
           b'{"a":1,"\\u0061":2}', b"[" * 64 + b"]" * 64, b"[" * 65 + b"]" * 65, b'"\xc0\x80"',
           b"1 ", b" \t\n\r1", b"\x0c1", b'"a\tb"', b"-", b"1.", b"1e+", b"tru"]
    edits = b'[]{},:"\\0123456789-+.eEtrufalsn \t\x00\xff\xc3'
    while len(out) < n:
        doc = bytearray(gen(rnd, 0).encode("utf-8"))
        if doc and rnd.random() < 0.6:
            for _ in range(rnd.randrange(1, 3)):
                j = rnd.randrange(len(doc) + 1)
                op = rnd.randrange(3)
                if op == 0 and j < len(doc): doc[j] = rnd.choice(edits)
                elif op == 1: doc.insert(j, rnd.choice(edits))
                elif j < len(doc): del doc[j]
        out.append(bytes(doc))
    return out

# Programs take their file through the launcher, which opens the directory it names (D1).
LAUNCH = [sys.executable, "-I", "-S", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "bin", "capstan-launch")]

def main():
    argv = sys.argv[1:]
    root = os.path.abspath(argv[0]) if argv and not argv[0].startswith("--") else \
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    n = int(argv[argv.index("--records") + 1]) if "--records" in argv else 20000
    seed = int(argv[argv.index("--seed") + 1]) if "--seed" in argv else 20261208
    capstanc = os.path.join(root, "build", "capstanc")
    # The driver imports std "json", which imports std "core", "collections" and "utf8".
    srcs = ["--stdlib", os.path.join(root, "lib", "std"),
            os.path.join(root, "tests", "std", "json_diff.cap")]
    recs = records(n, seed)
    with tempfile.TemporaryDirectory() as tmp:
        data = os.path.join(tmp, "in.bin")
        with open(data, "wb") as f:
            for r in recs:
                f.write(r.hex().encode("ascii") + b"\n")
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
                    print("FAIL %s: input %r\n  python  %s\n  capstan %s" % (name, r[:120], w[:200], g[:200]))
                print("%s: %d of %d records differ" % (name, len(bad), len(recs)))
            else:
                accepted = sum(1 for w in want if w != "ERR")
                print("pass  json differential (%s): %d records agree with strict Python json (%d accepted)" % (name, len(recs), accepted))
        sys.exit(1 if failed else 0)

if __name__ == "__main__":
    main()
