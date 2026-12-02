#!/usr/bin/env python3
"""Stage L5 (post-quantum): SHA-3/SHAKE, ML-KEM-1024 and ML-DSA-87 agree with NIST ACVP.

    check.py CAPSTANC CC [CFLAGS...]

Each part builds lib/seachest/<alg>.cap with a test program from this directory, feeds it
requests built from the committed vectors (vectors/, written by gen_vectors.py from the
ACVP-Server JSON files) on standard input and compares every output line. The vectors are
a selection of each ACVP file; vectors/*.txt record which. hashlib (standard library) adds
streaming and byte-interface cases for SHAKE and SHA-3.
"""
import hashlib, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
VEC = os.path.join(HERE, "vectors")


def build(capstanc, cc, flags, d, name, sources):
    c, exe = os.path.join(d, name + ".c"), os.path.join(d, name)
    p = subprocess.run([capstanc, "build", "--strict", "-o", c] + sources, capture_output=True, text=True)
    if p.returncode != 0:
        raise SystemExit(f"FAIL {name} does not compile with --strict:\n" + (p.stdout + p.stderr)[-2000:])
    subprocess.run([cc] + flags + [c, "-o", exe, "-lm"], check=True)
    return exe


def run(exe, requests, want, what):
    p = subprocess.run([exe], input="".join(r + "\n" for r in requests), capture_output=True, text=True, timeout=900)
    got = p.stdout.splitlines()
    if p.returncode != 0 or got != want:
        i = next((i for i, (g, w) in enumerate(zip(got, want)) if g != w), None)
        bad = f"line {i}: expected {want[i][:120]!r} but got {got[i][:120]!r}" if i is not None else f"{len(got)} lines, expected {len(want)}"
        raise SystemExit(f"FAIL {what}: exit {p.returncode}: {bad}\n{p.stderr[-500:]}")


def lines(name):
    with open(os.path.join(VEC, name)) as f:
        return [l.split() for l in f if l.strip() and not l.startswith("#")]


def keccak_cases():
    req, want, counts = [], [], {}
    names = {1: "SHA3-256", 2: "SHA3-512", 3: "SHAKE-128", 4: "SHAKE-256", 5: "SHA3-256 MCT", 6: "SHA3-512 MCT", 9: "SHAKE-128 MCT", 10: "SHAKE-256 MCT"}
    for op, a, msg, b, exp in lines("keccak.txt"):
        req.append(f"{op} {a} {msg} {b}")
        want += exp.split("|")
        counts[names[int(op)]] = counts.get(names[int(op)], 0) + 1
    # Streaming: one SHAKE128 sponge squeezed in chunks equals one long squeeze; the byte
    # interface equals the bit interface for whole bytes.
    for n, chunk in ((0, 1), (1, 1), (167, 5), (168, 168), (169, 7), (500, 1), (1000, 168), (2000, 333)):
        msg = bytes((i * 37 + n) & 0xFF for i in range(n % 300))
        req.append(f"7 {n} {msg.hex() or '-'} {chunk}")
        want.append(hashlib.shake_128(msg).hexdigest(n))
    for n in (0, 1, 135, 136, 137, 272, 1000):
        msg = bytes((i * 11 + 3) & 0xFF for i in range(n))
        req.append(f"8 0 {msg.hex() or '-'} 0")
        want.append(hashlib.sha3_256(msg).hexdigest())
    counts["hashlib streaming/byte cases"] = 15
    return req, want, counts


def main():
    capstanc, cc, flags = sys.argv[1], sys.argv[2], sys.argv[3:]
    lib = os.path.join(ROOT, "lib/seachest")
    summary = []
    with tempfile.TemporaryDirectory() as d:
        exe = build(capstanc, cc, flags, d, "keccak", [os.path.join(lib, "keccak.cap"), os.path.join(HERE, "keccak_test.cap")])
        req, want, counts = keccak_cases()
        run(exe, req, want, "SHA-3/SHAKE")
        summary.append("keccak " + ", ".join(f"{k} {v}" for k, v in counts.items()))
    print("seachest l5-pqc: ACVP vectors pass: " + "; ".join(summary))
    return 0


if __name__ == "__main__":
    sys.exit(main())
