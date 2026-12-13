#!/usr/bin/env python3
"""RSA signature verification (seachest_rsa_verify) through Seachest's public API.

    check.py CAPSTANC CC [CFLAGS...]

Verification only: RSASSA-PKCS1-v1_5 and RSASSA-PSS (MGF1, salt as long as the hash) with
SHA-256, SHA-384 and SHA-512 (FIPS 186-5, RFC 8017). pyca/cryptography makes the keys and
signatures (fresh keys each run). This checks:

- every scheme verifies pyca's signatures under 2048-, 3072- and 4096-bit keys, and under
  2049-bit (PSS's shorter encoded message) and 2560-bit keys;
- a changed signature, a changed message, the wrong hash, PKCS#1 against PSS and PSS with a
  different salt length are invalid, and so are a signature one byte short and one not below
  the modulus;
- the key is refused (an error, not "invalid") when the modulus has 2047 or 4097 bits, is
  even or has a leading zero byte, or the exponent is 3, 65536, even, or 2^256 + 1; and an
  unknown scheme is refused;
- the result is approved only for 2048-, 3072- and 4096-bit moduli, and only natively (the
  validated module); in a C build nothing is.
"""
import os, platform, random, subprocess, sys, tempfile
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives import hashes

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.dirname(HERE))
from katfile import write_kat  # requests as program text (IMPLICIT-FLOW-V0.1 decision 19)
HASHES = {1: hashes.SHA256, 2: hashes.SHA384, 3: hashes.SHA512, 4: hashes.SHA256, 5: hashes.SHA384, 6: hashes.SHA512}


def h(b):
    return b.hex() if b else "-"


def probable_prime(rng, bits):
    while True:
        c = rng.getrandbits(bits) | (3 << (bits - 2)) | 1
        if all(pow(a, c - 1, c) == 1 for a in (2, 3, 5, 7)) and miller_rabin(rng, c):
            return c


def miller_rabin(rng, n, rounds=40):
    d, r = n - 1, 0
    while d % 2 == 0:
        d, r = d // 2, r + 1
    for _ in range(rounds):
        x = pow(rng.randrange(2, n - 1), d, n)
        if x in (1, n - 1):
            continue
        for _ in range(r - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True


def primes_of_bits(bits):
    """Two distinct probable primes whose product has exactly `bits` bits, usable with e = 65537."""
    rng = random.SystemRandom()
    e = 65537
    while True:
        p, q = probable_prime(rng, bits - bits // 2), probable_prime(rng, bits // 2)
        if (p * q).bit_length() != bits or p == q or (p - 1) % e == 0 or (q - 1) % e == 0:
            continue
        return p, q


def modulus_of_bits(bits):
    """A modulus of exactly `bits` bits, for sizes the module must refuse. No key is made: the
    refusal tests need only the public number."""
    p, q = primes_of_bits(bits)
    return p * q


def key_of_bits(bits):
    """A private key whose modulus has exactly `bits` bits (2048 or more: these keys sign the
    test messages). OpenSSL rounds odd sizes down (2049 to 2048), so odd sizes are built from
    primes generated here."""
    assert bits >= 2048
    if bits % 2 == 0:
        return rsa.generate_private_key(public_exponent=65537, key_size=bits)
    e = 65537
    p, q = primes_of_bits(bits)
    n = p * q
    d = pow(e, -1, (p - 1) * (q - 1))
    nums = rsa.RSAPrivateNumbers(p, q, d, d % (p - 1), d % (q - 1), pow(q, -1, p), rsa.RSAPublicNumbers(e, n))
    return nums.private_key()


def sign(key, scheme, msg, salt=None):
    hh = HASHES[scheme]()
    if scheme <= 3:
        return key.sign(msg, padding.PKCS1v15(), hh)
    return key.sign(msg, padding.PSS(mgf=padding.MGF1(hh), salt_length=hh.digest_size if salt is None else salt), hh)


def cases(native):
    rng = random.Random()
    out = []

    def req(scheme, n, e, msg, sig, want):
        out.append(("%d %s %s %s %s" % (scheme, h(n), h(e), h(msg), h(sig)), want))

    def ok(bits):
        return "true" if native and bits in (2048, 3072, 4096) else "false"

    for bits in (2048, 2049, 2560, 3072, 4096):
        key = key_of_bits(bits)
        pn = key.public_key().public_numbers()
        assert pn.n.bit_length() == bits
        k = (bits + 7) // 8
        n, e = pn.n.to_bytes(k, "big"), pn.e.to_bytes(3, "big")
        for scheme in range(1, 7):
            for size in (0, 1, 100, 1000):
                msg = rng.randbytes(size)
                req(scheme, n, e, msg, sign(key, scheme, msg), "true " + ok(bits))
            msg = rng.randbytes(64)
            sig = sign(key, scheme, msg)
            bad = bytearray(sig)
            bad[rng.randrange(k)] ^= 1 << rng.randrange(8)
            req(scheme, n, e, msg, bytes(bad), "false " + ok(bits))
            req(scheme, n, e, msg[:-1] + bytes([msg[-1] ^ 1]), sig, "false " + ok(bits))
            other = scheme + 1 if scheme % 3 else scheme - 2          # same family, another hash
            req(other, n, e, msg, sig, "false " + ok(bits))
            req(scheme + 3 if scheme <= 3 else scheme - 3, n, e, msg, sig, "false " + ok(bits))  # other family
            req(scheme, n, e, msg, sig[1:], "false " + ok(bits))       # one byte short
        req(1, n, e, b"x", n, "false " + ok(bits))                     # signature = n
        for scheme in (4, 5, 6):
            msg = rng.randbytes(32)
            req(scheme, n, e, msg, sign(key, scheme, msg, salt=0), "false " + ok(bits))
            if bits == 2048:
                req(scheme, n, e, msg, sign(key, scheme, msg, salt=HASHES[scheme]().digest_size - 1), "false " + ok(bits))
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pn = key.public_key().public_numbers()
    n, e = pn.n.to_bytes(256, "big"), pn.e.to_bytes(3, "big")
    msg = b"Seachest RSA verification"
    sig = sign(key, 1, msg)
    mod = "error RSA modulus must be 2048 to 4096 bits"
    odd = "error RSA modulus must be odd, with no leading zero byte"
    exp = "error RSA public exponent must be odd, above 2^16 and below 2^256"
    small = modulus_of_bits(2047)
    big = modulus_of_bits(4097)
    assert small.bit_length() == 2047 and big.bit_length() == 4097
    req(1, small.to_bytes(256, "big")[1:], e, msg, sig, mod)
    req(1, big.to_bytes(513, "big"), e, msg, sig, mod)
    req(1, (pn.n - 1).to_bytes(256, "big"), e, msg, sig, odd)
    req(1, b"\x00" + n, e, msg, sig, odd)
    for bad_e in (b"\x03", b"\xff\xff", b"\x01\x00\x00", b"\x01\x00\x02", (2 ** 256 + 1).to_bytes(33, "big"), b"\x00\x01\x00\x01", b""):
        req(1, n, bad_e, msg, sig, exp)
    req(1, n, (2 ** 255 + 1).to_bytes(32, "big"), msg, sig, "false " + ok(2048))   # largest-size e: accepted
    req(7, n, e, msg, sig, "error unknown RSA signature scheme")
    req(0, n, e, msg, sig, "error unknown RSA signature scheme")
    return out


def run(exe, native, label):
    reqs = cases(native)
    p = subprocess.run([exe], capture_output=True, text=True, timeout=1500)
    got = p.stdout.splitlines()
    if p.returncode != 0 or len(got) != len(reqs):
        return "FAIL %s build: exit %d, %d answers for %d requests\n%s" % (label, p.returncode, len(got), len(reqs), p.stderr[-500:]), 0
    bad = [(r, w, g) for (r, w), g in zip(reqs, got) if g != w]
    if bad:
        lines = ["FAIL %s build: %d of %d cases" % (label, len(bad), len(reqs))]
        for r, w, g in bad[:5]:
            lines.append("  %s...\n    expected %s\n    got      %s" % (r[:90], w, g))
        return "\n".join(lines), 0
    return "", len(reqs)


def main():
    capstanc, cc, flags = sys.argv[1], sys.argv[2], sys.argv[3:]
    api, prog = os.path.join(ROOT, "lib", "seachest", "api.cap"), os.path.join(HERE, "rsa.cap")
    native = platform.system() == "Linux" and platform.machine() in ("x86_64", "AMD64")
    with tempfile.TemporaryDirectory() as d:
        c, exe = os.path.join(d, "r.c"), os.path.join(d, "r")
        kat = os.path.join(d, "kat.cap")
        write_kat(kat, [r for r, _ in cases(False)])
        r = subprocess.run([capstanc, "build", "--strict", "-o", c, api, prog, kat], capture_output=True, text=True)
        if r.returncode != 0:
            print("FAIL the RSA program does not compile:\n" + (r.stdout + r.stderr)[-2000:])
            return 1
        subprocess.run([cc] + flags + [c, "-o", exe, "-lm"], check=True)
        why, count = run(exe, False, "C")
        if not why and native:
            nexe = os.path.join(d, "n")
            nkat = os.path.join(d, "nkat.cap")
            write_kat(nkat, [r for r, _ in cases(True)])
            r = subprocess.run([capstanc, "native", "-o", nexe, "--rt", os.path.join(ROOT, "lib", "native", "rt.cap"), api, prog, nkat],
                               capture_output=True, text=True)
            if r.returncode != 0:
                print("FAIL the RSA program does not build natively:\n" + (r.stdout + r.stderr)[-2000:])
                return 1
            os.chmod(nexe, 0o700)
            why, count = run(nexe, True, "native")
        if why:
            print(why)
            return 1
    where = "C and native builds" if native else "C build (native not run: not Linux x86-64)"
    print("seachest rsa: verification agrees with pyca/cryptography for PKCS#1 v1.5 and PSS with SHA-256/384/512 "
          "under 2048- to 4096-bit keys, refuses bad keys and approves only 2048/3072/4096 natively (%d cases; %s)" % (count, where))
    return 0


if __name__ == "__main__":
    sys.exit(main())
