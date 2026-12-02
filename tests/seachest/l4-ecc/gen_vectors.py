#!/usr/bin/env python3
"""Regenerate the committed P-256/P-384 vectors in tests/seachest/l4-ecc/vectors/.

    gen_vectors.py [DOWNLOAD_DIR]

Not run by CI: CI has no network and no extra packages. check.py reads only the
committed files this script writes.

Sources (U.S. Government works):
- NIST ACVP-Server, gen-val/json-files/<ALG>/internalProjection.json, at the commit
  recorded below, for ECDSA-KeyGen-FIPS186-5 and ECDSA-KeyVer-FIPS186-5;
- NIST CAVP "KASValidityTest_ECCStaticUnified_NOKC_ZZOnly" initiator and responder
  response files (CAVS 11.0, SP 800-56A ECC CDH, parameter sets EC = P-256 and
  ED = P-384), as mirrored unchanged in pyca/cryptography at the commit recorded below
  (csrc.nist.gov is not reachable from the build machine). The ACVP KAS-ECC-SSC
  sample file has no P-256/P-384 groups, so the CAVP file is the NIST source for ECDH;
- arithmetic and point cases computed here with Python integers and cross-checked against
  the `cryptography` package (OpenSSL).

ecdh.txt and ecdsa.txt use keys and signatures that OpenSSL draws at random, so they
change on every run; every other file is reproduced exactly.

Each vector file has one case per line: a request for tests/seachest/l4-ecc/ecc.cap, a
tab, and the expected answer. Lines starting with # are comments.
"""
import hashlib, json, os, random, sys, urllib.request

ACVP_COMMIT = "c719d09ba78c58c8a2083f0967c23fafb2e088bc"  # ACVP-Server master, 2 December 2026
ACVP_URL = "https://raw.githubusercontent.com/usnistgov/ACVP-Server/" + ACVP_COMMIT + "/gen-val/json-files/{}/internalProjection.json"
PYCA_COMMIT = "c7eee4a82e8aaa7d835b894b3e0122d154a4254b"  # pyca/cryptography main, 2 December 2026
CAVP_KAS_URL = ("https://raw.githubusercontent.com/pyca/cryptography/" + PYCA_COMMIT
                + "/vectors/cryptography_vectors/asymmetric/ECDH/KASValidityTest_ECCStaticUnified_NOKC_ZZOnly_{}.fax")
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "vectors")

CURVES = {
    "P-256": dict(
        bytes=32,
        p=0xffffffff00000001000000000000000000000000ffffffffffffffffffffffff,
        n=0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551,
        b=0x5ac635d8aa3a93e7b3ebbd55769886bc651d06b0cc53b0f63bce3c3e27d2604b,
        gx=0x6b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296,
        gy=0x4fe342e2fe1a7f9b8ee7eb4a7c0f9e162bce33576b315ececbb6406837bf51f5),
    "P-384": dict(
        bytes=48,
        p=int("fffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffeffffffff0000000000000000ffffffff", 16),
        n=int("ffffffffffffffffffffffffffffffffffffffffffffffffc7634d81f4372ddf581a0db248b0a77aecec196accc52973", 16),
        b=int("b3312fa7e23ee7e4988e056be3f82d19181d9c6efe8141120314088f5013875ac656398d8a2ed19d2a85c8edd3ec2aef", 16),
        gx=int("aa87ca22be8b05378eb1c71ef320ad746e1d3b628ba79b9859f741e082542a385502f25dbf55296c3a545e3872760ab7", 16),
        gy=int("3617de4a96262c6f5d9e98bf9292dc29f8f41dbd289a147ce9da3113b5f0b8c00a60b1ce1d7e819d7a431d7c90ea0e5f", 16)),
}


def h(v, nbytes):
    return format(v, "0{}x".format(2 * nbytes))


# --- A small affine reference (variable time; for generating answers only) -----------

def ec_add(c, P, Q):
    p = c["p"]
    if P is None:
        return Q
    if Q is None:
        return P
    if P[0] == Q[0] and (P[1] + Q[1]) % p == 0:
        return None
    if P == Q:
        l = (3 * P[0] * P[0] - 3) * pow(2 * P[1], -1, p) % p
    else:
        l = (Q[1] - P[1]) * pow(Q[0] - P[0], -1, p) % p
    x = (l * l - P[0] - Q[0]) % p
    return (x, (l * (P[0] - x) - P[1]) % p)


def ec_mul(c, d, P):
    R = None
    for bit in bin(d)[2:] if d > 0 else "":
        R = ec_add(c, R, R)
        if bit == "1":
            R = ec_add(c, R, P)
    return R


def pt_text(c, P):
    return "identity" if P is None else h(P[0], c["bytes"]) + " " + h(P[1], c["bytes"])


def cross_check_base(name, d, P):
    """d*G from OpenSSL must equal the reference's answer (1 <= d < n only)."""
    from cryptography.hazmat.primitives.asymmetric import ec
    curve = {"P-256": ec.SECP256R1(), "P-384": ec.SECP384R1()}[name]
    nums = ec.derive_private_key(d, curve).public_key().public_numbers()
    assert P == (nums.x, nums.y), (name, d)


def fetch_text(url, path):
    if not os.path.exists(path):
        with urllib.request.urlopen(url) as r:
            data = r.read()
        with open(path, "wb") as f:
            f.write(data)
    with open(path) as f:
        return f.read()


def cryptography_curve(name):
    from cryptography.hazmat.primitives.asymmetric import ec
    return {"P-256": ec.SECP256R1(), "P-384": ec.SECP384R1()}[name]


def fetch(alg, cache):
    path = os.path.join(cache, alg + ".json")
    if not os.path.exists(path):
        with urllib.request.urlopen(ACVP_URL.format(alg)) as r:
            data = r.read()
        with open(path, "wb") as f:
            f.write(data)
    with open(path) as f:
        return json.load(f)


def write(name, header, cases):
    with open(os.path.join(OUT, name), "w") as f:
        for line in header:
            f.write("# " + line + "\n")
        for req, want in cases:
            f.write(req + "\t" + want + "\n")
    print(f"{name}: {len(cases)} cases")


# --- Vector files --------------------------------------------------------------------

def field_cases(rng):
    cases = []
    for name, c in CURVES.items():
        nb = c["bytes"]
        for which in ("p", "n"):
            m = c[which]
            special = [0, 1, 2, m - 1, m - 2, (m - 1) // 2, (1 << (8 * nb - 1)) % m, (1 << 28) - 1, 1 << 28]
            values = special + [rng.randrange(m) for _ in range(24)]
            for i, a in enumerate(values):
                b = values[(i * 7 + 3) % len(values)]
                cases.append((f"{name} fadd {which} {h(a, nb)} {h(b, nb)}", h((a + b) % m, nb)))
                cases.append((f"{name} fsub {which} {h(a, nb)} {h(b, nb)}", h((a - b) % m, nb)))
                cases.append((f"{name} fmul {which} {h(a, nb)} {h(b, nb)}", h(a * b % m, nb)))
                cases.append((f"{name} finv {which} {h(a, nb)}", h(pow(a, -1, m) if a else 0, nb)))
    return cases


def point_cases(rng):
    cases = []
    for name, c in CURVES.items():
        nb, n = c["bytes"], c["n"]
        G = (c["gx"], c["gy"])
        scalars = [0, 1, 2, 3, 15, 16, 17, n - 1, n - 2, n, n + 1, (1 << (8 * nb)) - 1, (n - 1) // 2, (n + 1) // 2]
        scalars += [rng.randrange(1, n) for _ in range(20)]
        for d in scalars:
            P = ec_mul(c, d % n, G)
            if P is not None and 1 <= d < n:
                cross_check_base(name, d, P)
            cases.append((f"{name} base {h(d, nb)}", pt_text(c, P)))
        for _ in range(8):
            q, d = rng.randrange(1, n), rng.randrange(1, n)
            Q = ec_mul(c, q, G)
            R = ec_mul(c, d * q % n, G)
            cross_check_base(name, d * q % n, R)
            cases.append((f"{name} mul {h(d, nb)} {h(Q[0], nb)} {h(Q[1], nb)}", pt_text(c, R)))
        # Q of order n times n, n - 1 and 0.
        Q = ec_mul(c, rng.randrange(1, n), G)
        for d in (0, n - 1, n):
            cases.append((f"{name} mul {h(d, nb)} {h(Q[0], nb)} {h(Q[1], nb)}", pt_text(c, ec_mul(c, d % n, Q))))
        for d in [1, 2, 7, n - 1] + [rng.randrange(1, n) for _ in range(4)]:
            P2 = ec_mul(c, 2 * d % n, G)
            cases.append((f"{name} dbl {h(d, nb)}", pt_text(c, P2) + " " + pt_text(c, P2)))
        # Public-key validation (SP 800-56A §5.6.2.3.3).
        x, y = Q
        p = c["p"]
        cases.append((f"{name} valid {h(x, nb)} {h(y, nb)}", "true"))
        cases.append((f"{name} valid {h(c['gx'], nb)} {h(c['gy'], nb)}", "true"))
        cases.append((f"{name} valid {h(x, nb)} {h((y + 1) % p, nb)}", "false"))   # off the curve
        cases.append((f"{name} valid {h(x, nb)} {h(p - y, nb)}", "true"))          # -Q
        cases.append((f"{name} valid {h(x, nb)} {h(y + p, nb + 1)}", "false"))     # y + p: too long
        cases.append((f"{name} valid {h(0, nb)} {h(0, nb)}", "false"))             # "infinity"
        cases.append((f"{name} valid {h(p, nb)} {h(y, nb)}", "false"))             # x = p
        cases.append((f"{name} valid {h(x, nb)} {h(p, nb)}", "false"))             # y = p
        cases.append((f"{name} valid {h(x, nb)[2:]} {h(y, nb)}", "false"))         # x too short
        # A point with x + p in range of the encoding cannot exist for these p (p is
        # within 2^-32 of 2^bits), so y = p + small is the out-of-range case.
        for xx in range(0, 8):
            rhs = (xx ** 3 - 3 * xx + c["b"]) % p
            yy = pow(rhs, (p + 1) // 4, p)
            if yy * yy % p == rhs:
                cases.append((f"{name} valid {h(xx, nb)} {h(yy, nb)}", "true"))
                if yy + p < (1 << (8 * nb)):
                    cases.append((f"{name} valid {h(xx, nb)} {h(yy + p, nb)}", "false"))
                break
        cases.append((f"{name} mul {h(5, nb)} {h(x, nb)} {h((y + 1) % p, nb)}", "invalid"))
    return cases


def keygen_cases(cache):
    data = fetch("ECDSA-KeyGen-FIPS186-5", cache)
    cases = []
    for g in data["testGroups"]:
        if g["curve"] not in CURVES:
            continue
        c = CURVES[g["curve"]]
        for t in g["tests"]:
            d, qx, qy = int(t["d"], 16), int(t["qx"], 16), int(t["qy"], 16)
            assert ec_mul(c, d, (c["gx"], c["gy"])) == (qx, qy)
            cross_check_base(g["curve"], d, (qx, qy))
            cases.append((f"{g['curve']} base {h(d, c['bytes'])}", pt_text(c, (qx, qy))))
    return cases


def keyver_cases(cache):
    data = fetch("ECDSA-KeyVer-FIPS186-5", cache)
    cases = []
    for g in data["testGroups"]:
        if g["curve"] not in CURVES:
            continue
        for t in g["tests"]:
            cases.append((f"{g['curve']} valid {t['qx'].lower()} {t['qy'].lower()}", "true" if t["testPassed"] else "false"))
    return cases


def ecdh_cases(rng):
    """Key generation from candidates, key-pair consistency and the CDH primitive,
    each shared secret cross-checked against cryptography's ECDH."""
    from cryptography.hazmat.primitives.asymmetric import ec
    cases = []
    for name, c in CURVES.items():
        nb, n, p = c["bytes"], c["n"], c["p"]
        G = (c["gx"], c["gy"])
        curve = cryptography_curve(name)
        # FIPS 186-5 A.4.2: accept c <= n - 2 with d = c + 1, reject c > n - 2.
        for cand in [0, 1, n - 3, n - 2, n - 1, n, n + 1, (1 << (8 * nb)) - 1] + [rng.randrange(1 << (8 * nb)) for _ in range(4)]:
            if cand <= n - 2:
                Q = ec_mul(c, cand + 1, G)
                cross_check_base(name, cand + 1, Q)
                want = h(cand + 1, nb) + " " + pt_text(c, Q)
            else:
                want = "rejected"
            cases.append((f"{name} keygen {h(cand, nb)}", want))
        cases.append((f"{name} keygen {h(5, nb - 1)}", "rejected"))       # short candidate
        cases.append((f"{name} keygen {h(5, nb + 1)}", "rejected"))       # long candidate
        # Shared secrets against OpenSSL.
        for _ in range(10):
            a = ec.generate_private_key(curve)
            b = ec.generate_private_key(curve)
            d = a.private_numbers().private_value
            Q = b.public_key().public_numbers()
            z = a.exchange(ec.ECDH(), b.public_key())
            assert ec_mul(c, d, (Q.x, Q.y))[0] == int.from_bytes(z, "big")
            cases.append((f"{name} ecdh {h(d, nb)} {h(Q.x, nb)} {h(Q.y, nb)}", z.hex()))
            mine = a.public_key().public_numbers()
            cases.append((f"{name} pair {h(d, nb)} {h(mine.x, nb)} {h(mine.y, nb)}", "true"))
            cases.append((f"{name} pair {h(d, nb)} {h(Q.x, nb)} {h(Q.y, nb)}", "false"))
            cases.append((f"{name} pair {h(d, nb)} {h(mine.x, nb)} {h(p - mine.y, nb)}", "false"))
        # Rejections: invalid peer keys and private keys out of range.
        d = rng.randrange(1, n)
        x, y = ec_mul(c, rng.randrange(1, n), G)
        bad = "error invalid public key"
        cases.append((f"{name} ecdh {h(d, nb)} {h(x, nb)} {h((y + 1) % p, nb)}", bad))   # off the curve
        cases.append((f"{name} ecdh {h(d, nb)} {h(0, nb)} {h(0, nb)}", bad))             # (0, 0) for O
        cases.append((f"{name} ecdh {h(d, nb)} {h(x + p, nb + 1)} {h(y, nb)}", bad))     # x + p
        cases.append((f"{name} ecdh {h(d, nb)} {h(p, nb)} {h(y, nb)}", bad))             # x = p
        cases.append((f"{name} ecdh {h(d, nb)} {h(x, nb)} {h(p, nb)}", bad))             # y = p
        cases.append((f"{name} ecdh {h(d, nb)} {h(x, nb)[2:]} {h(y, nb)}", bad))         # short x
        badd = "error invalid private key"
        for dd in (0, n, n + 1, (1 << (8 * nb)) - 1):
            cases.append((f"{name} ecdh {h(dd, nb)} {h(x, nb)} {h(y, nb)}", badd))
        cases.append((f"{name} ecdh {h(d, nb)[2:]} {h(x, nb)} {h(y, nb)}", badd))       # short d
        cases.append((f"{name} ecdh {h(n - 1, nb)} {h(x, nb)} {h(y, nb)}", h(x, nb)))    # (n-1)Q = -Q
        cases.append((f"{name} pair {h(0, nb)} {h(c['gx'], nb)} {h(c['gy'], nb)}", "false"))
        cases.append((f"{name} pair {h(n + 1, nb)} {h(c['gx'], nb)} {h(c['gy'], nb)}", "false"))
        cases.append((f"{name} pair {h(1, nb)} {h(c['gx'], nb)} {h(c['gy'], nb)}", "true"))
    return cases


def kas_cases(cache):
    """Every P-256/P-384 case of the CAVP KAS validity files (initiator and responder)."""
    cases = []
    sections = {"EC": "P-256", "ED": "P-384"}
    for role in ("init", "resp"):
        text = fetch_text(CAVP_KAS_URL.format(role), os.path.join(cache, f"KAS_ZZOnly_{role}.fax"))
        name, case = None, {}
        for line in text.splitlines():
            line = line.strip()
            if line.startswith("[") and " - " in line:
                name = sections.get(line[1:3])
                continue
            if name is None or "=" not in line:
                continue
            key, val = [t.strip() for t in line.split("=", 1)]
            case[key] = val
            if key == "Result":
                c = CURVES[name]
                nb = c["bytes"]
                want = val[0]
                # Check the expected verdict with the reference before trusting it.
                d, qx, qy = int(case["dsIUT"], 16), int(case["QsIUTx"], 16), int(case["QsIUTy"], 16)
                px, py, z = int(case["QsCAVSx"], 16), int(case["QsCAVSy"], 16), int(case["Z"], 16)
                on = lambda X, Y: X < c["p"] and Y < c["p"] and (Y * Y - X ** 3 + 3 * X - c["b"]) % c["p"] == 0
                ok = (1 <= d < c["n"] and on(qx, qy) and ec_mul(c, d, (c["gx"], c["gy"])) == (qx, qy)
                      and on(px, py) and ec_mul(c, d, (px, py))[0] == z)
                assert ok == (want == "P"), (role, name, case)
                cases.append((f"{name} kas {case['dsIUT']} {case['QsIUTx']} {case['QsIUTy']} "
                              f"{case['QsCAVSx']} {case['QsCAVSy']} {case['Z']}", want))
                case = {}
    return cases


# FIPS 186-5 hash functions: SHAKE128 gives 256 bits and SHAKE256 512 bits.
def digest(alg, msg):
    names = {"SHA2-224": "sha224", "SHA2-256": "sha256", "SHA2-384": "sha384", "SHA2-512": "sha512",
             "SHA2-512/224": "sha512_224", "SHA2-512/256": "sha512_256", "SHA3-224": "sha3_224",
             "SHA3-256": "sha3_256", "SHA3-384": "sha3_384", "SHA3-512": "sha3_512"}
    if alg == "SHAKE-128":
        return hashlib.shake_128(msg).digest(32)
    if alg == "SHAKE-256":
        return hashlib.shake_256(msg).digest(64)
    return hashlib.new(names[alg], msg).digest()


def ref_e(c, dig):
    return int.from_bytes(dig[:c["bytes"]], "big")


def ref_sign(c, d, dig, k):
    n = c["n"]
    r = ec_mul(c, k, (c["gx"], c["gy"]))[0] % n
    s = pow(k, -1, n) * (ref_e(c, dig) + r * d) % n
    return r, s


def ref_verify(c, Q, dig, r, s):
    n = c["n"]
    if not (1 <= r < n and 1 <= s < n):
        return False
    w = pow(s, -1, n)
    R = ec_add(c, ec_mul(c, ref_e(c, dig) * w % n, (c["gx"], c["gy"])), ec_mul(c, r * w % n, Q))
    return R is not None and R[0] % n == r


def ossl_verify(name, Q, dig, r, s):
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec, utils
    alg = {32: hashes.SHA256(), 48: hashes.SHA384(), 64: hashes.SHA512()}[len(dig)]
    key = ec.EllipticCurvePublicNumbers(Q[0], Q[1], cryptography_curve(name)).public_key()
    try:
        key.verify(utils.encode_dss_signature(r, s), dig, ec.ECDSA(utils.Prehashed(alg)))
        return True
    except InvalidSignature:
        return False


def siggen_cases(cache):
    """ACVP SigGen groups that give k: every P-256/P-384 group except the SP 800-106
    (randomized hashing) ones, which Seachest does not offer."""
    data = fetch("ECDSA-SigGen-FIPS186-5", cache)
    cases = []
    for g in data["testGroups"]:
        if g["curve"] not in CURVES or g.get("conformance") or g.get("componentTest"):
            continue
        c = CURVES[g["curve"]]
        nb, d = c["bytes"], int(g["d"], 16)
        for t in g["tests"]:
            dig = digest(g["hashAlg"], bytes.fromhex(t["message"]))
            k, r, s = int(t["k"], 16), int(t["r"], 16), int(t["s"], 16)
            assert ref_sign(c, d, dig, k) == (r, s), (g["tgId"], t["tcId"])
            cases.append((f"{g['curve']} sign {h(d, nb)} {dig.hex()} {h(k, nb)}", h(r, nb) + " " + h(s, nb)))
    return cases


def sigver_cases(cache):
    data = fetch("ECDSA-SigVer-FIPS186-5", cache)
    cases = []
    for g in data["testGroups"]:
        if g["curve"] not in CURVES or g.get("conformance") or g.get("componentTest"):
            continue
        c = CURVES[g["curve"]]
        for t in g["tests"]:
            dig = digest(g["hashAlg"], bytes.fromhex(t["message"]))
            Q = (int(t["qx"], 16), int(t["qy"], 16))
            r, s = int(t["r"], 16), int(t["s"], 16)
            assert ref_verify(c, Q, dig, r, s) == t["testPassed"], (g["tgId"], t["tcId"])
            cases.append((f"{g['curve']} verify {t['qx'].lower()} {t['qy'].lower()} {dig.hex()} {t['r'].lower()} {t['s'].lower()}",
                          "true" if t["testPassed"] else "false"))
    return cases


def ecdsa_cases(rng):
    """Signatures cross-checked against OpenSSL both ways, and rejections."""
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec, utils
    cases = []
    for name, c in CURVES.items():
        nb, n, p = c["bytes"], c["n"], c["p"]
        G = (c["gx"], c["gy"])
        key = ec.generate_private_key(cryptography_curve(name))
        d = key.private_numbers().private_value
        pub = key.public_key().public_numbers()
        Q = (pub.x, pub.y)
        qtext = f"{h(Q[0], nb)} {h(Q[1], nb)}"
        for dlen, alg in ((32, hashes.SHA256()), (48, hashes.SHA384()), (64, hashes.SHA512())):
            for _ in range(3):
                dig = bytes(rng.randrange(256) for _ in range(dlen))
                # Ours (the reference with a fixed k) must verify under OpenSSL ...
                k = rng.randrange(1, n)
                r, s = ref_sign(c, d, dig, k)
                assert ossl_verify(name, Q, dig, r, s)
                cases.append((f"{name} sign {h(d, nb)} {dig.hex()} {h(k, nb)}", h(r, nb) + " " + h(s, nb)))
                # ... and OpenSSL's must verify under ours.
                r2, s2 = utils.decode_dss_signature(key.sign(dig, ec.ECDSA(utils.Prehashed(alg))))
                cases.append((f"{name} verify {qtext} {dig.hex()} {h(r2, nb)} {h(s2, nb)}", "true"))
                cases.append((f"{name} verify {qtext} {dig.hex()} {h(r2, nb)} {h(n - s2, nb)}", "true"))  # -s also verifies
                cases.append((f"{name} verify {qtext} {dig.hex()} {h(r2 ^ 1, nb)} {h(s2, nb)}", str(ref_verify(c, Q, dig, r2 ^ 1, s2)).lower()))
                cases.append((f"{name} verify {qtext} {dig.hex()} {h(r2, nb)} {h(s2 ^ (1 << 77), nb)}", str(ref_verify(c, Q, dig, r2, s2 ^ (1 << 77))).lower()))
                bad = bytes([dig[0] ^ 0x80]) + dig[1:]
                cases.append((f"{name} verify {qtext} {bad.hex()} {h(r2, nb)} {h(s2, nb)}", "false"))
        # Truncation (§6.4.1): only the leftmost len(n) bits of the digest count.
        dig = bytes(rng.randrange(256) for _ in range(64))
        k = rng.randrange(1, n)
        r, s = ref_sign(c, d, dig, k)
        cases.append((f"{name} verify {qtext} {dig[:nb].hex()} {h(r, nb)} {h(s, nb)}", "true"))
        cases.append((f"{name} verify {qtext} {(dig[:nb] + bytes(64 - nb)).hex()} {h(r, nb)} {h(s, nb)}", "true"))
        # A digest of n's value or more is reduced mod n.
        big = (n + 5).to_bytes(nb, "big")
        r, s = ref_sign(c, d, big, k)
        cases.append((f"{name} sign {h(d, nb)} {big.hex()} {h(k, nb)}", h(r, nb) + " " + h(s, nb)))
        # Range and format rejections in verification.
        dig = bytes(rng.randrange(256) for _ in range(nb))
        r, s = ref_sign(c, d, dig, k)
        assert ossl_verify(name, Q, dig, r, s)
        good = f"{name} verify {qtext} {dig.hex()}"
        cases.append((f"{good} {h(r, nb)} {h(s, nb)}", "true"))
        for rr, ss in ((0, s), (r, 0), (n, s), (r, n), (r + n if r + n < (1 << (8 * nb)) else n + 1, s), (r, n + 1), (s, r)):
            cases.append((f"{good} {h(rr, nb)} {h(ss, nb)}", str(ref_verify(c, Q, dig, rr, ss)).lower()))
        cases.append((f"{good} {h(r, nb)[2:]} {h(s, nb)}", "false"))           # short r
        cases.append((f"{good} {h(r, nb)} {h(s, nb + 1)}", "false"))           # long s
        cases.append((f"{name} verify {qtext} {'00' * 65} {h(r, nb)} {h(s, nb)}", "false"))  # 65-byte digest
        other = ec_mul(c, rng.randrange(1, n), G)
        cases.append((f"{name} verify {h(other[0], nb)} {h(other[1], nb)} {dig.hex()} {h(r, nb)} {h(s, nb)}", "false"))
        cases.append((f"{name} verify {h(Q[0], nb)} {h((Q[1] + 1) % p, nb)} {dig.hex()} {h(r, nb)} {h(s, nb)}", "false"))  # off curve
        cases.append((f"{name} verify {h(Q[0], nb)} {h(p - Q[1], nb)} {dig.hex()} {h(r, nb)} {h(s, nb)}", "false"))      # -Q
        # Signing rejections.
        for kk in (0, n, n + 1):
            cases.append((f"{name} sign {h(d, nb)} {dig.hex()} {h(kk, nb)}", "error invalid per-message secret"))
        for dd in (0, n):
            cases.append((f"{name} sign {h(dd, nb)} {dig.hex()} {h(k, nb)}", "error invalid private key"))
        cases.append((f"{name} sign {h(d, nb)[2:]} {dig.hex()} {h(k, nb)}", "error invalid private key"))
        cases.append((f"{name} sign {h(d, nb)} {'00' * 65} {h(k, nb)}", "error digest is not 1..64 bytes"))
        # k = n - 1 and k = 1 are in range.
        for kk in (1, n - 1):
            r, s = ref_sign(c, d, dig, kk)
            cases.append((f"{name} sign {h(d, nb)} {dig.hex()} {h(kk, nb)}", h(r, nb) + " " + h(s, nb)))
        # The pairwise consistency test.
        cases.append((f"{name} pct {h(d, nb)} {qtext} {h(k, nb)}", "true"))
        cases.append((f"{name} pct {h(d, nb)} {h(other[0], nb)} {h(other[1], nb)} {h(k, nb)}", "false"))
        cases.append((f"{name} pct {h(d, nb)} {qtext} {h(0, nb)}", "false"))
        cases.append((f"{name} pct {h((d + 1) % n, nb)} {qtext} {h(k, nb)}", "false"))
    return cases


def main():
    cache = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, ".download")
    os.makedirs(cache, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    rng = random.Random(20261202)
    src = f"ACVP-Server {ACVP_COMMIT} (2 December 2026), gen-val/json-files/{{}}/internalProjection.json"
    write("field.txt", ["Arithmetic mod p and mod n, computed with Python integers by gen_vectors.py."], field_cases(rng))
    write("points.txt", ["Scalar multiples, doubling and public-key validation, computed by gen_vectors.py",
                         "and cross-checked against the cryptography package (OpenSSL)."], point_cases(rng))
    write("keygen.txt", ["d*G for every P-256/P-384 case of " + src.format("ECDSA-KeyGen-FIPS186-5")], keygen_cases(cache))
    write("keyver.txt", ["Every P-256/P-384 case of " + src.format("ECDSA-KeyVer-FIPS186-5")], keyver_cases(cache))
    write("ecdh.txt", ["Key generation from candidates (FIPS 186-5 A.4.2), key-pair consistency and ECC CDH,",
                       "cross-checked against the cryptography package (OpenSSL); random keys from OpenSSL."], ecdh_cases(rng))
    write("kas.txt", ["Every P-256/P-384 case (parameter sets EC and ED) of the CAVP files",
                      "KASValidityTest_ECCStaticUnified_NOKC_ZZOnly_{init,resp}.fax (CAVS 11.0),",
                      "from pyca/cryptography " + PYCA_COMMIT + " vectors/cryptography_vectors/asymmetric/ECDH/."], kas_cases(cache))
    write("sign.txt", ["Every P-256/P-384 case of " + src.format("ECDSA-SigGen-FIPS186-5"),
                       "except the SP 800-106 (randomized hashing) groups; the request holds the digest of",
                       "the case's message under the group's hash function, computed with hashlib."], siggen_cases(cache))
    write("sigver.txt", ["Every P-256/P-384 case of " + src.format("ECDSA-SigVer-FIPS186-5"),
                         "with the message digest computed with hashlib."], sigver_cases(cache))
    write("ecdsa.txt", ["ECDSA cases cross-checked against the cryptography package (OpenSSL) both ways,",
                        "truncation, and rejections of out-of-range or malformed keys, digests and signatures."], ecdsa_cases(rng))


if __name__ == "__main__":
    main()
