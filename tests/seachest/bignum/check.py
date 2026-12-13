#!/usr/bin/env python3
"""Seachest's big-number arithmetic (lib/seachest/bignum.cap) against Python's integers.

    check.py CAPSTANC CC [CFLAGS...]

bignum.cap is module-internal, so bignum.cap here is built with it under --seachest-tests, as
the L4 test builds the elliptic-curve field. Python's arbitrary-precision integers are the
oracle (pow, *, %). The cases come from a fixed seed, so every run sends the same requests:

- modular exponentiation for odd moduli of 3 to 512 bytes (17 to 4,096 bits), including RSA
  sizes 2048, 3072 and 4096 with the top bit set; bases 0, 1, 2, m - 1 and random; exponents
  0, 1, 3, 65537, random up to 256 bits, and longer than the modulus;
- Montgomery products through two multiplications, including m - 1 squared;
- the moduli sc_bn_mod_ok refuses (even, a leading zero byte, 2 bytes, 513 bytes) and bases
  that are not below the modulus;
- comparison, bit length, and bytes through limbs and back (truncating and padding).

Each case is checked in the C build, and natively on Linux x86-64.
"""
import os, platform, random, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.dirname(HERE))
from katfile import write_kat  # requests as program text (IMPLICIT-FLOW-V0.1 decision 19)


def h(v, n):
    return v.to_bytes(n, "big").hex()


def odd_modulus(rng, nbytes, top=False):
    m = rng.getrandbits(nbytes * 8) | 1
    m |= 1 << (nbytes * 8 - 1) if top else 1 << (nbytes * 8 - 1 - rng.randrange(8))
    return m


def cases():
    rng = random.Random(20261208)
    out = []

    def exp(m, n, b, e, elen=None):
        elen = elen if elen is not None else max(1, (e.bit_length() + 7) // 8)
        out.append(("exp %s %s %s" % (h(m, n), h(b, n), h(e, elen)), h(pow(b, e, m), n)))

    sizes = [3, 4, 5, 7, 8, 13, 14, 15, 16, 31, 32, 33, 48, 64, 127, 128, 255, 256, 257, 384, 511, 512]
    for n in sizes:
        for _ in range(3):
            m = odd_modulus(rng, n)
            for b in (0, 1, 2, m - 1, rng.randrange(m)):
                for e in (0, 1, 3, 65537, rng.getrandbits(256) | (1 << 255)):
                    exp(m, n, b, e)
            exp(m, n, rng.randrange(m), 0, 4)             # a zero exponent written in 4 bytes
            exp(m, n, rng.randrange(m), rng.getrandbits(8 * n + 40), n + 5)  # longer than m
    for bits in (2048, 3072, 4096):
        n = bits // 8
        for _ in range(4):
            m = odd_modulus(rng, n, top=True)
            for e in (3, 65537, rng.getrandbits(256) | (1 << 255) | 1):
                exp(m, n, rng.randrange(m), e)
        m = (1 << bits) - 1                              # all ones: odd, largest of its size
        exp(m, n, m - 1, 65537)
        exp(m, n, rng.randrange(m), rng.getrandbits(bits), n)
    for n in (3, 16, 33, 256, 512):
        for _ in range(6):
            m = odd_modulus(rng, n)
            a, b = rng.randrange(m), rng.randrange(m)
            out.append(("mul %s %s %s" % (h(m, n), h(a, n), h(b, n)), h(a * b % m, n)))
        out.append(("mul %s %s %s" % (h(m, n), h(m - 1, n), h(m - 1, n)), h((m - 1) * (m - 1) % m, n)))
    # Refused moduli and bases.
    m = odd_modulus(rng, 16)
    out += [("exp %s 01 03" % h(m - 1, 16), "badmod"),                        # even
            ("exp 00%s 01 03" % h(m, 16), "badmod"),                          # leading zero byte
            ("exp ffff 01 03", "badmod"),                                     # 2 bytes
            ("exp %s 01 03" % h((1 << 4104) - 1, 513), "badmod"),             # 513 bytes
            ("exp %s %s 03" % (h(m, 16), h(m, 16)), "big"),                   # base = m
            ("exp %s %s 03" % (h(m, 16), h(m + 2, 16)), "big"),               # base > m
            ("mul %s %s 01" % (h(m, 16), h((1 << 128) - 1, 16)), "big")]
    for _ in range(40):
        n = rng.choice([1, 3, 16, 64, 512])
        a = rng.getrandbits(8 * n)
        b = rng.choice([a, a + 1, a - 1 if a else 0, rng.getrandbits(8 * n)])
        out.append(("cmp %s %s" % (h(a, n), h(b, (b.bit_length() + 7) // 8 or 1)), str((a > b) - (a < b))))
    for v in (0, 1, 2, 255, 256, (1 << 2048) - 1, 1 << 4095, rng.getrandbits(1000)):
        n = max(1, (v.bit_length() + 7) // 8)
        out.append(("bits %s" % h(v, n + 1), str(v.bit_length())))
    for _ in range(20):
        n = rng.randrange(1, 513)
        v = rng.getrandbits(8 * n)
        want = rng.choice([n, n + 3, max(1, n - 2)])
        out.append(("bytes %s %d" % (h(v, n), want), h(v % (1 << (8 * want)), want)))
    return out


def run(exe, reqs, label):
    start = time.monotonic()
    p = subprocess.run([exe], capture_output=True, text=True, timeout=1500)
    took = time.monotonic() - start
    got = p.stdout.splitlines()
    if p.returncode != 0 or len(got) != len(reqs):
        return "FAIL %s build: exit %d, %d answers for %d requests\n%s" % (label, p.returncode, len(got), len(reqs), p.stderr[-500:]), took
    bad = [(r, w, g) for (r, w), g in zip(reqs, got) if g != w]
    if bad:
        lines = ["FAIL %s build: %d of %d cases" % (label, len(bad), len(reqs))]
        for r, w, g in bad[:4]:
            lines.append("  %s\n    expected %s\n    got      %s" % (r[:160], w[:160], g[:160]))
        return "\n".join(lines), took
    return "", took


def main():
    capstanc, cc, flags = sys.argv[1], sys.argv[2], sys.argv[3:]
    reqs = cases()
    srcs = [os.path.join(ROOT, "lib", "seachest", "bignum.cap"), os.path.join(HERE, "bignum.cap")]
    native = platform.system() == "Linux" and platform.machine() in ("x86_64", "AMD64")
    with tempfile.TemporaryDirectory() as d:
        srcs.append(os.path.join(d, "kat.cap"))
        write_kat(srcs[-1], [r for r, _ in reqs])
        c, exe = os.path.join(d, "bn.c"), os.path.join(d, "bn")
        r = subprocess.run([capstanc, "build", "--strict", "--seachest-tests", "-o", c] + srcs, capture_output=True, text=True)
        if r.returncode != 0:
            print("FAIL the bignum test does not compile with --strict:\n" + (r.stdout + r.stderr)[-2000:])
            return 1
        subprocess.run([cc] + flags + [c, "-o", exe, "-lm"], check=True)
        why, took = run(exe, reqs, "C")
        if not why and native:
            nexe = os.path.join(d, "bnn")
            r = subprocess.run([capstanc, "native", "--seachest-tests", "-o", nexe, "--rt", os.path.join(ROOT, "lib", "native", "rt.cap")] + srcs,
                               capture_output=True, text=True)
            if r.returncode != 0:
                print("FAIL the bignum test does not build natively:\n" + (r.stdout + r.stderr)[-2000:])
                return 1
            os.chmod(nexe, 0o700)
            why, ntook = run(nexe, reqs, "native")
            took = "C %.1fs, native %.1fs" % (took, ntook)
        else:
            took = "C %.1fs" % took
        if why:
            print(why)
            return 1
    kinds = {}
    for r, _ in reqs:
        kinds[r.split()[0]] = kinds.get(r.split()[0], 0) + 1
    print("seachest bignum: %d cases agree with Python's integers (%s), moduli of 17 to 4,096 bits; %s"
          % (len(reqs), ", ".join("%d %s" % (v, k) for k, v in sorted(kinds.items())), took))
    return 0


if __name__ == "__main__":
    sys.exit(main())
