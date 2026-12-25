#!/usr/bin/env python3
"""Stage L1b: SHA-384, SHA-512, HMAC, HKDF, PBKDF2 and the constant-time comparison
agree with NIST's ACVP vectors, the RFC vectors and Python's hashlib/hmac.

    check.py CAPSTANC CC [CFLAGS...]

l1b.cap is built with lib/seachest/{sha512,hmac,kdf,ct}.cap (and sha256.cap, which
they import). This script writes one command per line to its standard input and
compares each output line with the expected one. The vectors are the committed files
in vectors/ (made by gen_vectors.py; there is no network in CI):

- sha2.json: ACVP SHA2-384 and SHA2-512 AFT (whole-byte messages, a subset) and both
  Monte Carlo tests in full (SHA2-384 standard, SHA2-512 alternate);
- hmac.json: RFC 4231 and ACVP HMAC-SHA2-256/384/512 (a third of each group);
- hkdf.json: RFC 5869 and ACVP KDA-HKDF-Sp800-56Cr2 (SHA2-256/384/512, AFT and VAL;
  a VAL case marked as failing must give a different result);
- pbkdf2.json: RFC 7914 and generated PBKDF2-HMAC-SHA-256/512 cases.

Then inputs from a seeded generator are checked against hashlib and hmac, and
parameters outside each function's bounds must be refused (an empty result, "-").
"""
import hashlib, hmac, json, os, random, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.dirname(HERE))
from katfile import write_kat  # requests as program text (IMPLICIT-FLOW-V0.1 decision 19)
LIB = os.path.join(ROOT, "lib/seachest")
HASH = {256: hashlib.sha256, 384: hashlib.sha384, 512: hashlib.sha512}
OUT_LEN = {256: 32, 384: 48, 512: 64}
BLOCK = {256: 64, 384: 128, 512: 128}


def h(b):
    return b.hex() if b else "-"


def load(name):
    with open(os.path.join(HERE, "vectors", name)) as f:
        return json.load(f)


class Plan:
    """Commands for l1b.cap, the lines expected back, and a tally per kind."""

    def __init__(self):
        self.cmds, self.want, self.tally = [], [], {}

    def add(self, kind, cmd, *want):
        self.cmds.append(cmd)
        self.want.append((kind, list(want)))
        self.tally[kind] = self.tally.get(kind, 0) + 1


def plan_vectors(p):
    sha2 = load("sha2.json")
    for alg, tc, msg, md in sha2["aft"]:
        p.add(f"ACVP SHA2-{alg} AFT", f"sha {alg} {msg or '-'}", md)
    for alg, tc, alternate, init_len, seed, mds in sha2["mct"]:
        p.add(f"ACVP SHA2-{alg} MCT ({len(mds)} outer iterations)", f"mct {alg} {alternate} {init_len} {seed}", *mds)
    for alg, label, key, msg, mac in load("hmac.json")["cases"]:
        src = "RFC 4231" if label.startswith("rfc") else "ACVP"
        kind = f"{src} HMAC-SHA2-{alg}"
        p.add(kind, f"hmac {alg} {key or '-'} {msg or '-'} {len(mac) // 2}", mac)
        p.add(kind + " verify", f"hmacv {alg} {key or '-'} {msg or '-'} {mac}", "true")
        bad = bytearray(bytes.fromhex(mac))
        bad[-1] ^= 1
        p.add("HMAC rejects a wrong tag", f"hmacv {alg} {key or '-'} {msg or '-'} {bad.hex()}", "false")
    for alg, label, salt, ikm, info, length, okm, passed in load("hkdf.json")["cases"]:
        src = "RFC 5869" if label.startswith("rfc") else "ACVP KDA-HKDF-Sp800-56Cr2"
        cmd = f"hkdf {alg} {salt or '-'} {ikm or '-'} {info or '-'} {length}"
        if passed:
            p.add(f"{src} HKDF-SHA2-{alg}", cmd, okm)
        else:
            p.add(f"{src} HKDF-SHA2-{alg} VAL (must differ)", cmd, ("!=", okm))
    for alg, label, pw, salt, it, n, dk in load("pbkdf2.json")["cases"]:
        src = "RFC 7914" if label.startswith("rfc") else "generated"
        op = "pbkdf2any" if len(salt) < 32 else "pbkdf2"
        p.add(f"{src} PBKDF2-HMAC-SHA2-{alg}", f"{op} {alg} {pw or '-'} {salt or '-'} {it} {n}", dk)


def plan_generated(p):
    rng = random.Random(1729)
    rb = lambda n: bytes(rng.randrange(256) for _ in range(n))
    for alg in (384, 512):
        for n in list(range(0, 300)) + [1000, 4096, 10007]:
            m = rb(n)
            p.add(f"hashlib SHA-{alg}", f"sha {alg} {h(m)}", HASH[alg](m).hexdigest())
    for alg in (256, 384, 512):
        for kl in (0, 1, 13, 31, 32, 63, 64, 65, 111, 127, 128, 129, 200, 300):
            for ml in (0, 1, 55, 56, 64, 111, 112, 128, 129, 500):
                k, m = rb(kl), rb(ml)
                p.add(f"hmac HMAC-SHA2-{alg}", f"hmac {alg} {h(k)} {h(m)} {OUT_LEN[alg]}", hmac.new(k, m, HASH[alg]).hexdigest())
        k, m = rb(40), rb(40)
        full = hmac.new(k, m, HASH[alg]).digest()
        # Truncated tags verify; empty, overlong, wrong-length-prefix and flipped tags do not.
        p.add("HMAC verify (truncated)", f"hmacv {alg} {h(k)} {h(m)} {full[:10].hex()}", "true")
        p.add("HMAC refuses", f"hmacv {alg} {h(k)} {h(m)} -", "false")
        p.add("HMAC refuses", f"hmacv {alg} {h(k)} {h(m)} {(full + b'x').hex()}", "false")
        p.add("HMAC refuses", f"hmacv {alg} {h(k)} {h(m)} {full[1:].hex()}", "false")
        p.add("HMAC refuses", f"hmacv {alg} {h(k + b'x')} {h(m)} {full.hex()}", "false")
        p.add("HMAC refuses", f"hmacv {alg} {h(k)} {h(m + b'x')} {full.hex()}", "false")
        # HKDF bounds: L from 1 to 255 x HashLen; IKM not empty; PRK at least HashLen.
        hl = OUT_LEN[alg]
        prk = hmac.new(b"salt", b"ikm", HASH[alg]).digest()
        p.add("HKDF extract", f"extract {alg} {h(b'salt')} {h(b'ikm')}", prk.hex())
        p.add("HKDF expand at 255 x HashLen", f"expand {alg} {prk.hex()} {h(b'ctx')} {255 * hl}", expand_ref(alg, prk, b"ctx", 255 * hl).hex())
        for cmd in (f"expand {alg} {prk.hex()} - {255 * hl + 1}", f"expand {alg} {prk.hex()} - 0",
                    f"expand {alg} {prk[1:].hex()} - 16", f"extract {alg} {h(b'salt')} -",
                    f"hkdf {alg} - - - 16", f"hkdf {alg} - {h(rb(65537))} - 16",
                    f"hkdf {alg} - 00 {h(rb(65537))} 16"):
            p.add("HKDF refuses an out-of-range parameter", cmd, "-")
    for alg in (224, 0, 1):
        p.add("unsupported algorithm refused", f"hmac {alg} 00 00 32", "-")
        p.add("unsupported algorithm refused", f"hkdf {alg} - 00 - 16", "-")
        p.add("unsupported algorithm refused", f"pbkdf2 {alg} 00 {h(bytes(16))} 1 16", "-")
    p.add("unsupported algorithm refused", f"pbkdf2 384 00 {h(bytes(16))} 1 16", "-")
    pw, salt = b"correct horse", bytes(range(16))
    p.add("PBKDF2 at the work bound (600,000 x 1 block)", f"pbkdf2 256 {h(pw)} {h(salt)} 600000 32",
          hashlib.pbkdf2_hmac("sha256", pw, salt, 600000, 32).hex())
    for cmd in (f"pbkdf2 256 {h(pw)} {h(salt[:15])} 1 32",          # salt under 128 bits
                f"pbkdf2 256 {h(pw)} {h(rb(1025))} 1 32",           # salt over 1024 bytes
                f"pbkdf2any 256 {h(pw)} {h(rb(1025))} 1 32",
                f"pbkdf2 256 {h(rb(257))} {h(salt)} 1 32",          # password over 256 bytes
                f"pbkdf2 512 {h(pw)} {h(salt)} 1 0",                 # empty key
                f"pbkdf2 512 {h(pw)} {h(salt)} 1 1025",              # key over 1024 bytes
                f"pbkdf2 256 {h(pw)} {h(salt)} 0 32",                # no iterations
                f"pbkdf2 256 {h(pw)} {h(salt)} 600001 32",           # work over 600,000
                f"pbkdf2 256 {h(pw)} {h(salt)} 300001 64",           # 2 blocks x 300,001
                f"pbkdf2 512 {h(pw)} {h(salt)} 37501 1024"):        # 16 blocks x 37,501
        p.add("PBKDF2 refuses an out-of-range parameter", cmd, "-")
    p.add("PBKDF2 at the edge of every bound", f"pbkdf2 512 {h(rb(256))} {h(rb(1024))} 1 1024", None)
    for a, b, eq in ((b"", b"", True), (b"\x01", b"\x01", True), (rb(64), None, True),
                     (b"abc", b"abd", False), (b"abc", b"bbc", False), (b"abc", b"ab", False),
                     (b"", b"\x00", False), (b"\x80", b"\x00", False), (b"\x00" * 31 + b"\x01", bytes(32), False)):
        b = a if b is None else b
        p.add("sc_ct_equal", f"ct {h(a)} {h(b)}", "true" if eq else "false")


def expand_ref(alg, prk, info, length):
    out, t, i = b"", b"", 1
    while len(out) < length:
        t = hmac.new(prk, t + info + bytes([i]), HASH[alg]).digest()
        out += t
        i += 1
    return out[:length]


def main():
    capstanc, cc, flags = sys.argv[1], sys.argv[2], sys.argv[3:]
    p = Plan()
    plan_vectors(p)
    plan_generated(p)
    # The edge-of-bounds PBKDF2 case: compute its answer here (it is slow-ish in Python too).
    for i, (kind, want) in enumerate(p.want):
        if want == [None]:
            f = p.cmds[i].split()
            p.want[i] = (kind, [hashlib.pbkdf2_hmac("sha512", bytes.fromhex(f[2]), bytes.fromhex(f[3]), int(f[4]), int(f[5])).hex()])
    srcs = [os.path.join(LIB, n) for n in ("kdf.cap", "ct.cap")] + [os.path.join(HERE, "l1b.cap")]
    with tempfile.TemporaryDirectory() as d:
        c, exe = os.path.join(d, "l1b.c"), os.path.join(d, "l1b")
        srcs.append(os.path.join(d, "kat.cap"))
        write_kat(srcs[-1], p.cmds)
        built = subprocess.run([capstanc, "build", "--strict", "--seachest-tests", "-o", c] + srcs, capture_output=True, text=True)
        if built.returncode != 0:
            print("FAIL stage L1b does not compile with --strict:\n" + (built.stdout + built.stderr)[-2000:])
            return 1
        subprocess.run([cc] + flags + [c, "-o", exe, "-lm"], check=True)
        r = subprocess.run([exe], capture_output=True, text=True, timeout=900)
    if r.returncode != 0:
        print(f"FAIL l1b exited {r.returncode}: {r.stderr[-800:]}")
        return 1
    got = r.stdout.splitlines()
    at = 0
    for cmd, (kind, want) in zip(p.cmds, p.want):
        lines = got[at:at + len(want)]
        at += len(want)
        for g, w in zip(lines, want):
            ok = (g != w[1] and g != "-") if isinstance(w, tuple) else g == w
            if not ok:
                print(f"FAIL {kind}: {cmd[:160]}\n  expected {w!r}\n  got      {g!r}")
                return 1
        if len(lines) != len(want):
            print(f"FAIL {kind}: {cmd[:160]}: output ended early")
            return 1
    if at != len(got):
        print(f"FAIL {len(got) - at} unexpected output lines")
        return 1
    for kind in sorted(p.tally):
        print(f"  {p.tally[kind]:5d}  {kind}")
    print(f"seachest L1b: {len(p.cmds)} cases pass (SHA-384/512, HMAC, HKDF, PBKDF2, constant-time compare), "
          "including ACVP and RFC vectors and every refused parameter")
    return 0


if __name__ == "__main__":
    sys.exit(main())
