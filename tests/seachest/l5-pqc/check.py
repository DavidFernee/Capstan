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
sys.path.insert(0, os.path.dirname(HERE))
from katfile import write_kat  # requests as program text (IMPLICIT-FLOW-V0.1 decision 19)
VEC = os.path.join(HERE, "vectors")


def build(capstanc, cc, flags, d, name, sources, requests):
    c, exe = os.path.join(d, name + ".c"), os.path.join(d, name)
    sources = sources + [os.path.join(d, name + "_kat.cap")]
    write_kat(sources[-1], requests)
    p = subprocess.run([capstanc, "build", "--strict", "--seachest-tests", "-o", c] + sources, capture_output=True, text=True)
    if p.returncode != 0:
        raise SystemExit(f"FAIL {name} does not compile with --strict:\n" + (p.stdout + p.stderr)[-2000:])
    subprocess.run([cc] + flags + [c, "-o", exe, "-lm"], check=True)
    return exe


def run(exe, requests, want, what):
    p = subprocess.run([exe], capture_output=True, text=True, timeout=900)
    got = p.stdout.splitlines()
    # An expected line "sha256:H" stands for any line whose SHA-256 is H (vectors/ stores
    # long outputs, such as key pairs, that way).
    got = [("sha256:" + hashlib.sha256(g.encode()).hexdigest()) if i < len(want) and want[i].startswith("sha256:") else g
           for i, g in enumerate(got)]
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


def mlkem_cases():
    req, want, counts = [], [], {}
    names = {"1": "keyGen AFT", "2": "encapsulation AFT", "3": "decapsulation VAL", "4": "encapsulationKeyCheck VAL",
             "5": "decapsulationKeyCheck VAL", "6": "cryptography cross-check"}
    dk1024, c1024 = None, None
    for v in lines("mlkem.txt"):
        op, P, exp = v[0], v[1], v[-1]
        req.append(" ".join(v[:-1]))
        want.append(exp)
        key = f"ML-KEM-{P} {names[op]}"
        counts[key] = counts.get(key, 0) + 1
        if op == "3" and P == "1024" and dk1024 is None:
            dk1024, c1024 = v[2], v[3]
        if op == "2" and P == "1024":
            ek1024, m1024 = v[2], v[3]
    # Negative cases. A ciphertext with one bit changed decapsulates to the implicit-
    # rejection key J(z || c) = SHAKE256(z || c, 32), z the last 32 bytes of dk.
    z = bytes.fromhex(dk1024[-64:])
    c = bytes.fromhex(c1024)
    for pos, bit in ((0, 1), (700, 4), (len(c) - 1, 128), (1407, 2)):
        bad = bytearray(c)
        bad[pos] ^= bit
        req.append(f"3 1024 {dk1024} {bytes(bad).hex()}")
        want.append(hashlib.shake_256(z + bytes(bad)).hexdigest(32))
    dk, ek = bytes.fromhex(dk1024), bytes.fromhex(ek1024)
    bad_dk = bytearray(dk)
    bad_dk[3000] ^= 1  # inside the embedded ek: the hash check fails
    bad_ek = bytearray(ek)
    bad_ek[0], bad_ek[1] = 0x01, (bad_ek[1] & 0xF0) | 0x0D  # first coefficient 0xD01 = 3329 = q
    rejects = [
        ("3 1024", dk.hex(), c[:-1].hex()), ("3 1024", dk.hex(), (c + b"\0").hex()), ("3 1024", dk.hex(), "-"),
        ("3 1024", dk[:-1].hex(), c.hex()), ("3 1024", (dk + b"\0").hex(), c.hex()), ("3 1024", bytes(bad_dk).hex(), c.hex()),
        ("2 1024", ek[:-1].hex(), m1024), ("2 1024", (ek + b"\0").hex(), m1024), ("2 1024", bytes(bad_ek).hex(), m1024),
        ("2 1024", ek.hex(), m1024[:-2]), ("2 1024", ek.hex(), m1024 + "00"),
        ("1 1024", m1024[:-2], m1024), ("1 1024", m1024, "-"),
        ("2 768", ek.hex(), m1024), ("3 512", dk.hex(), c.hex()),
    ]
    for head, a, b in rejects:
        req.append(f"{head} {a} {b}")
        want.append("reject" if head[0] != "1" else " ")
    for head, a, w in (("4 1024", bytes(bad_ek).hex(), "false"), ("4 1024", ek[:-1].hex(), "false"),
                       ("5 1024", bytes(bad_dk).hex(), "false"), ("5 1024", dk[:-1].hex(), "false"),
                       ("4 1024", ek.hex(), "true"), ("5 1024", dk.hex(), "true")):
        req.append(f"{head} {a}")
        want.append(w)
    counts["negative cases"] = 4 + len(rejects) + 6
    return req, want, counts


def mldsa_cases():
    req, want, counts = [], [], {}
    names = {"1": "keyGen AFT", "2": "sigGen AFT internal", "3": "sigGen AFT external-mu", "4": "sigGen AFT external pure",
             "5": "sigVer AFT internal", "6": "sigVer AFT external-mu", "7": "sigVer AFT external pure", "10": "cryptography cross-check"}
    good = None
    for v in lines("mldsa.txt"):
        req.append(" ".join(v[:-1]))
        want.append(v[-1])
        key = f"ML-DSA-{v[1]} {names[v[0]]}"
        counts[key] = counts.get(key, 0) + 1
        if v[0] == "7" and v[1] == "87" and v[-1] == "true" and good is None:
            good = v
        if v[0] == "4" and v[1] == "87":
            sk87 = v[2]
    # Negative cases on a valid ML-DSA-87 signature (external pure interface). Layout:
    # c-tilde 64 bytes, z 7 x 640 bytes, then the hint: 75 index bytes and 8 counts.
    pk, msg, ctx, sig = good[2], good[3], good[4], bytes.fromhex(good[5])
    hint, omega, k = 64 + 7 * 640, 75, 8
    counts_ = list(sig[hint + omega:])
    tampered = []

    def change(at, value):
        s = bytearray(sig)
        s[at] = value
        return bytes(s)

    tampered.append(("c-tilde", change(0, sig[0] ^ 1)))
    tampered.append(("z", change(100, sig[100] ^ 0x10)))
    s = bytearray(sig)
    s[64], s[65], s[66] = 0, 0, s[66] & 0xF0  # z[0] = gamma1: over the norm bound
    tampered.append(("z out of range", bytes(s)))
    tampered.append(("hint count above omega", change(hint + omega + k - 1, omega + 1)))
    first = next(i for i in range(k) if counts_[i] > 0)
    if first + 1 < k:
        tampered.append(("hint counts decreasing", change(hint + omega + first + 1, counts_[first] - 1)))
    if counts_[-1] < omega:
        tampered.append(("hint padding not zero", change(hint + omega - 1, 1)))
    lo = 0
    for i in range(k):
        if counts_[i] - lo >= 2:
            s = bytearray(sig)
            s[hint + lo], s[hint + lo + 1] = s[hint + lo + 1], s[hint + lo]
            tampered.append(("hint indices not increasing", bytes(s)))
            s = bytearray(sig)
            s[hint + lo + 1] = s[hint + lo]
            tampered.append(("hint index repeated", bytes(s)))
            break
        lo = counts_[i]
    tampered += [("signature one byte short", sig[:-1]), ("signature one byte long", sig + b"\0"), ("empty signature", b"")]
    if len(tampered) != 11:
        raise SystemExit(f"FAIL ML-DSA: the chosen signature does not allow every hint test ({len(tampered)} cases)")
    req.append(f"7 87 {pk} {msg} {ctx} {sig.hex()}")
    want.append("true")
    for _, t in tampered:
        req.append(f"7 87 {pk} {msg} {ctx} {t.hex() or '-'}")
        want.append("false")
    big = "ab" * 256
    req += [f"7 87 {pk[:-2]} {msg} {ctx} {sig.hex()}", f"7 87 {pk} {msg} {big} {sig.hex()}", f"7 44 {pk} {msg} {ctx} {sig.hex()}"]
    want += ["false"] * 3
    zero = "00" * 32
    req += [f"4 87 {sk87[:-2]} {msg} {ctx} {zero}", f"4 87 {sk87} {msg} {big} {zero}", f"4 87 {sk87} {msg} {ctx} {zero[:-2]}",
            f"3 87 {sk87} {'11' * 63} {zero}", f"2 65 {sk87} {msg} {zero}"]
    want += ["reject"] * 5
    counts["negative cases"] = 1 + len(tampered) + 8
    # Round trips: KeyGen, Sign (pure), then Verify of the signature (true) and with another
    # context, another message and another key (each false).
    seeds = [hashlib.sha256(b"rt-%d" % i).hexdigest() for i in range(4)]
    for P, xi, m, c, rnd in (("87", seeds[0], "-", "-", zero), ("87", seeds[1], "61" * 1000, "cd" * 255, seeds[2]),
                             ("65", seeds[2], "00", "01", zero), ("44", seeds[3], "ff" * 77, "-", seeds[0])):
        req.append(f"8 {P} {xi} {m} {c} {rnd}")
        want.append("true false false false")
    req.append(f"8 87 {seeds[0]} 00 {big} {zero}")
    want.append("reject")
    counts["round trips"] = 5
    return req, want, counts


def main():
    capstanc, cc, flags = sys.argv[1], sys.argv[2], sys.argv[3:]
    lib = os.path.join(ROOT, "lib/seachest")
    summary = []
    with tempfile.TemporaryDirectory() as d:
        req, want, counts = keccak_cases()
        exe = build(capstanc, cc, flags, d, "keccak", [os.path.join(lib, "keccak.cap"), os.path.join(HERE, "keccak_test.cap")], req)
        run(exe, req, want, "SHA-3/SHAKE")
        summary.append("keccak " + ", ".join(f"{k} {v}" for k, v in counts.items()))
        req, want, counts = mlkem_cases()
        exe = build(capstanc, cc, flags, d, "mlkem", [os.path.join(lib, "mlkem.cap"), os.path.join(HERE, "mlkem_test.cap")], req)
        run(exe, req, want, "ML-KEM")
        summary.append("ML-KEM " + ", ".join(f"{k} {v}" for k, v in counts.items()))
        req, want, counts = mldsa_cases()
        exe = build(capstanc, cc, flags, d, "mldsa", [os.path.join(lib, "mldsa.cap"), os.path.join(HERE, "mldsa_test.cap")], req)
        run(exe, req, want, "ML-DSA")
        summary.append("ML-DSA " + ", ".join(f"{k} {v}" for k, v in counts.items()))
    print("seachest l5-pqc: ACVP vectors pass: " + "; ".join(summary))
    return 0


if __name__ == "__main__":
    sys.exit(main())
