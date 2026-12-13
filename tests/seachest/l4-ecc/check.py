#!/usr/bin/env python3
"""Seachest P-256/P-384 (stage L4) agree with the committed vectors.

    check.py CAPSTANC CC [CFLAGS...]

tests/seachest/l4-ecc/ecc.cap is built with the module's elliptic-curve files and fed
every request in vectors/*.txt on standard input, one per line; each answer line must
equal the expected answer. The vector files come from NIST ACVP (and CAVP) and from
gen_vectors.py, which cross-checks its own answers against the `cryptography` package;
this script needs neither the network nor any package.
"""
import os, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.dirname(HERE))
from katfile import write_kat  # requests as program text (IMPLICIT-FLOW-V0.1 decision 19)
LIBS = ["lib/seachest/ecdsa.cap"]
FILES = ["field.txt", "points.txt", "keygen.txt", "keyver.txt", "ecdh.txt", "kas.txt", "sign.txt", "sigver.txt", "ecdsa.txt"]


def load():
    cases = []
    for name in FILES:
        with open(os.path.join(HERE, "vectors", name)) as f:
            for line in f:
                line = line.rstrip("\n")
                if line and not line.startswith("#"):
                    req, want = line.split("\t")
                    cases.append((name, req, want))
    return cases


def main():
    capstanc, cc, flags = sys.argv[1], sys.argv[2], sys.argv[3:]
    cases = load()
    with tempfile.TemporaryDirectory() as d:
        c, exe = os.path.join(d, "ecc.c"), os.path.join(d, "ecc")
        srcs = [os.path.join(ROOT, p) for p in LIBS] + [os.path.join(HERE, "ecc.cap"), os.path.join(d, "kat.cap")]
        write_kat(srcs[-1], [req for _, req, _ in cases])
        built = subprocess.run([capstanc, "build", "--strict", "--seachest-tests", "-o", c] + srcs, capture_output=True, text=True)
        if built.returncode != 0:
            print("FAIL the L4 files do not compile with --strict:\n" + (built.stdout + built.stderr)[-2000:])
            return 1
        subprocess.run([cc] + flags + [c, "-o", exe, "-lm"], check=True)
        start = time.monotonic()
        p = subprocess.run([exe], capture_output=True, text=True, timeout=900)
        took = time.monotonic() - start
    got = p.stdout.splitlines()
    if p.returncode != 0 or len(got) != len(cases):
        print(f"FAIL ecc: exit {p.returncode}, {len(got)} answers for {len(cases)} requests\n{p.stderr[-500:]}")
        return 1
    bad = [(f, r, w, g) for (f, r, w), g in zip(cases, got) if g != w]
    if bad:
        for f, r, w, g in bad[:5]:
            print(f"FAIL {f}: {r}\n  expected {w}\n  got      {g}")
        print(f"FAIL {len(bad)} of {len(cases)} cases")
        return 1
    counts = ", ".join(f"{sum(1 for f, _, _ in cases if f == name)} {name[:-4]}" for name in FILES)
    print(f"seachest l4-ecc: {len(cases)} P-256/P-384 cases agree ({counts}) in {took:.1f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
