#!/usr/bin/env python3
"""Download NIST ACVP vectors for stage L5 and write the trimmed copies under vectors/.

    python3 -I gen_vectors.py [keccak|mlkem|mldsa ...]   (default: all)

Not run by CI (CI has no network): run by hand when the selection changes, then commit
vectors/. Source: the ACVP-Server repository's gen-val/json-files/<ALG>/internalProjection.json
(U.S. Government work), pinned to the commit below. Every file in vectors/ is plain text,
one case per line, fields separated by single spaces, with '#' comment lines recording the
source and the selection.

Where Python's `cryptography` package implements the same algorithm and parameter set, the
selected cases are also checked against it here (never in check.py).
"""
import hashlib, json, os, ssl, sys, urllib.request

COMMIT = "c719d09ba78c58c8a2083f0967c23fafb2e088bc"  # ACVP-Server master, retrieved 2026-12-02
BASE = f"https://raw.githubusercontent.com/usnistgov/ACVP-Server/{COMMIT}/gen-val/json-files"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "vectors")


def fetch(alg):
    url = f"{BASE}/{alg}/internalProjection.json"
    ctx = ssl.create_default_context(cafile=os.environ.get("SSL_CERT_FILE"))
    with urllib.request.urlopen(url, context=ctx, timeout=120) as r:
        return url, json.load(r)


def digest(line):
    # Long expected outputs are stored as the SHA-256 of the expected output line, which
    # check.py compares with the SHA-256 of the line the test program prints.
    return "sha256:" + hashlib.sha256(line.encode()).hexdigest()


def header(f, url, note):
    f.write(f"# source: {url}\n# ACVP-Server commit {COMMIT}\n")
    for line in note.strip().splitlines():
        f.write(f"# {line}\n")


# --- SHA-3 and SHAKE -----------------------------------------------------------------

def keep_aft(n, rate_bits):
    # Every bit length up to 256 bits (the padding with partial bytes and domain bits
    # spilling into the next byte), every length within 12 bits of one and two blocks,
    # and three multi-block cases of up to eight blocks.
    return n <= 256 or abs(n - rate_bits) <= 12 or abs(n - 2 * rate_bits) <= 12


def keccak():
    algs = [("SHA3-256-2.0", 1, 1088, None), ("SHA3-512-2.0", 2, 576, None),
            ("SHAKE-128-1.0", 3, 1344, hashlib.shake_128), ("SHAKE-256-1.0", 4, 1088, hashlib.shake_256)]
    path = os.path.join(OUT, "keccak.txt")
    with open(path, "w") as f:
        f.write("# op nbits msghex outbits expectedhex   (op: 1 SHA3-256, 2 SHA3-512, 3 SHAKE128, 4 SHAKE256)\n")
        f.write("# op 5/6 0 seedhex 0 md1|md2|...|md100   SHA3-256/512 Monte Carlo test (all 100 checkpoints)\n")
        f.write("# op 9/10 minbytes seedhex maxbytes md1|...|md100   SHAKE128/256 Monte Carlo test\n")
        for alg, op, rate_bits, shake in algs:
            url, d = fetch(alg)
            counts = {}
            for g in d["testGroups"]:
                tt = g["testType"]
                tests = g["tests"]
                if tt == "AFT":
                    longs = [t for t in tests if 2 * rate_bits + 12 < int(t["len"]) <= 8 * rate_bits]
                    longs = sorted(longs, key=lambda t: int(t["len"]))
                    picked = set(id(t) for t in longs[:: max(1, len(longs) // 3)][:3])
                    sel = [t for t in tests if keep_aft(int(t["len"]), rate_bits) or id(t) in picked]
                elif tt == "VOT":
                    sel = tests[::8]
                elif tt == "MCT":
                    sel = tests
                else:
                    continue  # LDT: gigabyte messages, out of scope
                for t in sel:
                    n = int(t["len"])
                    msg = t["msg"].lower() if n else "00"
                    if tt == "MCT":
                        mds = "|".join(r["md"].lower() for r in t["resultsArray"])
                        if shake:
                            f.write(f"{op + 6} {g['minOutLen'] // 8} {msg} {g['maxOutLen'] // 8} {mds}\n")
                        else:
                            f.write(f"{op + 4} 0 {msg} 0 {mds}\n")
                        if shake:
                            cross_shake_mct(shake, bytes.fromhex(t["msg"]), g["minOutLen"] // 8, g["maxOutLen"] // 8, t["resultsArray"])
                    else:
                        outbits = int(t.get("outLen", 0))
                        f.write(f"{op} {n} {msg} {outbits} {t['md'].lower()}\n")
                        if n % 8 == 0:
                            cross(op, shake, bytes.fromhex(t["msg"])[: n // 8], outbits, t["md"])
                counts[tt] = len(sel)
            f.write(f"# {alg}: {counts} of {[(g['testType'], len(g['tests'])) for g in d['testGroups']]}\n")
            print(alg, counts)
    print("wrote", path, os.path.getsize(path), "bytes")


def cross(op, shake, msg, outbits, md):
    if op == 1:
        got = hashlib.sha3_256(msg).digest()
    elif op == 2:
        got = hashlib.sha3_512(msg).digest()
    else:
        got = bytearray(shake(msg).digest((outbits + 7) // 8))
        if outbits % 8:
            got[-1] &= (1 << (outbits % 8)) - 1
    assert bytes(got).hex() == md.lower(), (op, msg.hex())


def cross_shake_mct(shake, seed, mn, mx, results):
    out, outb = seed, mx
    for j in range(100):
        for _ in range(1000):
            out = shake((out[:16] + bytes(16))[:16]).digest(outb)
            outb = mn + int.from_bytes(out[-2:], "big") % (mx - mn + 1)
        assert out.hex() == results[j]["md"].lower()


# --- ML-KEM -------------------------------------------------------------------------

def mlkem():
    from cryptography.hazmat.primitives.asymmetric import mlkem as cmlkem
    path = os.path.join(OUT, "mlkem.txt")
    # How many cases of each group to keep, by parameter set: ML-KEM-1024 is the one
    # Seachest offers; two of each for 512 and 768 show the parameters are not hard-wired.
    keep = {"1024": {"keyGen": 25, "encapsulation": 25, "decapsulation": 10,
                     "decapsulationKeyCheck": 10, "encapsulationKeyCheck": 10}}
    other = 2
    with open(path, "w") as f:
        f.write("# op P fields... expected   (P: parameter set 512/768/1024)\n")
        f.write("# 1 P d z sha256:H   keyGen, H = SHA-256 of the output line 'ek dk' (lowercase hex)\n")
        f.write("# 2 P ek m sha256:H   encapsulation, H = SHA-256 of 'c k';  3 P dk c k   decapsulation\n")
        f.write("# 4 P ek true|false   encapsulation-key check;  5 P dk true|false   decapsulation-key check\n")
        f.write("# 6 P d z c k   cross-check: KeyGen(d, z) then Decaps(c) against Python cryptography\n")
        for alg in ("ML-KEM-keyGen-FIPS203", "ML-KEM-encapDecap-FIPS203"):
            url, d = fetch(alg)
            f.write(f"# source: {url}\n")
            counts = {}
            for g in d["testGroups"]:
                P = g["parameterSet"].split("-")[-1]
                fn = g.get("function", "keyGen")
                n = keep.get(P, {}).get(fn, other)
                sel = g["tests"][:n]
                for t in sel:
                    L = {k: str(v).lower() for k, v in t.items()}
                    if fn == "keyGen":
                        f.write(f"1 {P} {L['d']} {L['z']} {digest(L['ek'] + ' ' + L['dk'])}\n")
                        if P == "1024":
                            key = cmlkem.MLKEM1024PrivateKey.from_seed_bytes(bytes.fromhex(L["d"] + L["z"]))
                            assert key.public_key().public_bytes_raw().hex() == L["ek"]
                    elif fn == "encapsulation":
                        f.write(f"2 {P} {L['ek']} {L['m']} {digest(L['c'] + ' ' + L['k'])}\n")
                    elif fn == "decapsulation":
                        f.write(f"3 {P} {L['dk']} {L['c']} {L['k']}\n")
                    elif fn == "encapsulationKeyCheck":
                        f.write(f"4 {P} {L['ek']} {L['testPassed']}\n")
                    elif fn == "decapsulationKeyCheck":
                        f.write(f"5 {P} {L['dk']} {L['testPassed']}\n")
                counts[f"{P} {fn}"] = f"{len(sel)} of {len(g['tests'])}"
            f.write(f"# {alg}: {counts}\n")
            print(alg, counts)
        # Cross-check with Python cryptography: keys from fixed seeds, ciphertexts from its
        # encapsulation, and the same ciphertexts with one byte changed (implicit rejection).
        f.write("# Python cryptography cross-check (ML-KEM-1024): 4 valid and 4 modified ciphertexts\n")
        for i in range(4):
            seed = hashlib.sha512(b"seachest-l5-mlkem-%d" % i).digest()
            key = cmlkem.MLKEM1024PrivateKey.from_seed_bytes(seed)
            shared, ct = key.public_key().encapsulate()
            f.write(f"6 1024 {seed[:32].hex()} {seed[32:].hex()} {ct.hex()} {shared.hex()}\n")
            bad = bytearray(ct)
            bad[(i * 397) % len(bad)] ^= 1 << i
            f.write(f"6 1024 {seed[:32].hex()} {seed[32:].hex()} {bytes(bad).hex()} {key.decapsulate(bytes(bad)).hex()}\n")
            assert key.decapsulate(bytes(bad)) == hashlib.shake_256(seed[32:] + bytes(bad)).digest(32)
    print("wrote", path, os.path.getsize(path), "bytes")


def main():
    os.makedirs(OUT, exist_ok=True)
    which = sys.argv[1:] or ["keccak", "mlkem", "mldsa"]
    for w in which:
        globals()[w]()


if __name__ == "__main__":
    main()
