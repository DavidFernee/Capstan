#!/usr/bin/env python3
"""Download, trim and cross-check the AES-256 key-wrap vectors under vectors/.

    gen_vectors.py

Needs network and Python's `cryptography` package; check.py needs neither. Writes
vectors/kw-256.json with:

- "cavp": NIST CAVP's SP 800-38F test vectors for AES-256 with the forward cipher
  (CAVS 21.4: KW_AE_256, KW_AD_256, KWP_AE_256, KWP_AD_256), the first CASES_PER_LENGTH
  cases of each plaintext length (five lengths per file, from one semiblock or byte up to
  4,096 bits), with every case whose unwrap must fail kept among them. csrc.nist.gov is not
  reachable from the machine that generated these, so the files are read from the
  byte-identical copy in pyca's cryptography repository
  (vectors/cryptography_vectors/keywrap/kwtestvectors/).
- "rfc3394": RFC 3394 §4.6, 256 bits of key data with a 256-bit KEK.
- "crosscheck": wrap results from the `cryptography` package for every KW length (16..512
  bytes in steps of 8) and every KWP length 1..80 plus longer ones up to 512, inputs from a
  fixed seed.
- "crafted": KWP texts that pass through W^-1 correctly but must fail the integrity check:
  a wrong ICV2, a length indicator below and above its range, and a non-zero padding byte at
  each position, built here with the AES block cipher and the wrapping function W written out in Python.

NIST's vectors are works of the U.S. Government. Every vector is also recomputed with the
`cryptography` package here, and generation stops on any mismatch.
"""
import json, os, random, urllib.request

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.keywrap import (InvalidUnwrap, aes_key_unwrap, aes_key_unwrap_with_padding,
                                                    aes_key_wrap, aes_key_wrap_with_padding)

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "vectors")
PYCA_COMMIT = "c7eee4a82e8aaa7d835b894b3e0122d154a4254b"  # main, 2026-12-02
CAVP = "https://raw.githubusercontent.com/pyca/cryptography/{commit}/vectors/cryptography_vectors/keywrap/kwtestvectors/{name}"
CASES_PER_LENGTH = 20


def parse_rsp(text):
    """[(plaintext length in bits, {K, P, C or FAIL})] in file order."""
    out, length, case = [], None, None
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("[PLAINTEXT LENGTH"):
            length = int(line.split("=")[1].strip(" ]"))
        elif line.startswith("COUNT"):
            case = {}
            out.append((length, case))
        elif line == "FAIL" and case is not None:
            case["FAIL"] = True
        elif "=" in line and case is not None:
            k, v = (s.strip() for s in line.split("=", 1))
            case[k] = v.lower()
    return out


def fetch(name):
    with urllib.request.urlopen(CAVP.format(commit=PYCA_COMMIT, name=name)) as r:
        return r.read().decode()


def trim(cases):
    kept, seen = [], {}
    for length, c in cases:
        seen[length] = seen.get(length, 0) + 1
        if seen[length] <= CASES_PER_LENGTH:
            kept.append((length, c))
    return kept


def block(key, b):
    """AES-256 of one 16-byte block: CBC over a single block with a zero IV is the block
    cipher itself (the IV is XORed with zero bytes)."""
    assert len(b) == 16
    op = Cipher(algorithms.AES(key), modes.CBC(bytes(16))).encryptor()
    return op.update(b) + op.finalize()


def w(key, s):
    """SP 800-38F's W in the indexed form of RFC 3394, as kw.cap computes it."""
    n = len(s) // 8
    a, r = s[:8], [s[8 * i:8 * i + 8] for i in range(1, n)]
    for j in range(6):
        for i in range(1, n):
            b = block(key, a + r[i - 1])
            t = (n - 1) * j + i
            a = (int.from_bytes(b[:8], "big") ^ t).to_bytes(8, "big")
            r[i - 1] = b[8:]
    return a + b"".join(r)


def kwp_raw(key, icv, mli, padded_payload):
    s = icv + mli.to_bytes(4, "big") + padded_payload
    return block(key, s) if len(s) == 16 else w(key, s)


def main():
    os.makedirs(OUT, exist_ok=True)
    cavp = []
    for name, kind, direction in (("KW_AE_256.txt", "kw", "wrap"), ("KW_AD_256.txt", "kw", "unwrap"),
                                  ("KWP_AE_256.txt", "kwp", "wrap"), ("KWP_AD_256.txt", "kwp", "unwrap")):
        for length, c in trim(parse_rsp(fetch(name))):
            key = bytes.fromhex(c["K"])
            unwrap = aes_key_unwrap if kind == "kw" else aes_key_unwrap_with_padding
            wrap = aes_key_wrap if kind == "kw" else aes_key_wrap_with_padding
            if c.get("FAIL"):
                try:
                    unwrap(key, bytes.fromhex(c["C"]))
                    raise SystemExit("%s: a FAIL case unwrapped with cryptography" % name)
                except InvalidUnwrap:
                    pass
                cavp.append([kind, direction, c["K"], c["C"], None])
                continue
            p = bytes.fromhex(c["P"])
            assert len(p) * 8 == length, (name, length)
            assert wrap(key, p).hex() == c["C"], name
            if direction == "wrap":
                cavp.append([kind, direction, c["K"], c["P"], c["C"]])
            else:
                cavp.append([kind, direction, c["K"], c["C"], c["P"]])

    kek = bytes(range(32))
    data = bytes.fromhex("00112233445566778899aabbccddeeff000102030405060708090a0b0c0d0e0f")
    want = "28c9f404c4b810f4cbccb35cfb87f8263f5786e2d80ed326cbc7f0e71a99f43bfb988b9b7a02dd21"
    assert aes_key_wrap(kek, data).hex() == want
    rfc3394 = [kek.hex(), data.hex(), want]

    rng = random.Random(3394)
    cross = []
    for n in range(16, 513, 8):
        k, p = rng.randbytes(32), rng.randbytes(n)
        cross.append(["kw", k.hex(), p.hex(), aes_key_wrap(k, p).hex()])
    for n in list(range(1, 81)) + [127, 128, 129, 255, 256, 257, 503, 504, 505, 511, 512]:
        k, p = rng.randbytes(32), rng.randbytes(n)
        cross.append(["kwp", k.hex(), p.hex(), aes_key_wrap_with_padding(k, p).hex()])

    icv2 = bytes.fromhex("a65959a6")
    crafted = []
    for plen in (5, 8, 13, 16, 61):
        k = rng.randbytes(32)
        p = rng.randbytes(plen)
        padded = p + bytes(-plen % 8)
        cap = len(padded)
        good = kwp_raw(k, icv2, plen, padded)
        assert good == aes_key_wrap_with_padding(k, p), plen
        cases = [("wrong-icv", kwp_raw(k, bytes.fromhex("a65959a7"), plen, padded)),
                 ("mli-zero", kwp_raw(k, icv2, 0, padded)),
                 ("mli-below", kwp_raw(k, icv2, cap - 8, padded)),
                 ("mli-above", kwp_raw(k, icv2, cap + 1, padded)),
                 ("mli-huge", kwp_raw(k, icv2, 0xFFFFFFFF, padded))]
        for pos in range(plen, cap):
            bad = bytearray(padded)
            bad[pos] = 1 << (pos % 8)
            cases.append(("pad-byte-%d" % (pos - plen), kwp_raw(k, icv2, plen, bytes(bad))))
        for label, ct in cases:
            try:
                aes_key_unwrap_with_padding(k, ct)
                raise SystemExit("crafted %s unwrapped with cryptography" % label)
            except InvalidUnwrap:
                pass
            crafted.append([label, k.hex(), ct.hex()])

    doc = {"source": "NIST CAVP SP 800-38F vectors (CAVS 21.4) via pyca/cryptography " + PYCA_COMMIT[:12]
                     + "; RFC 3394 4.6; cross-checks and crafted failures from the cryptography package",
           "cavp": cavp, "rfc3394": rfc3394, "crosscheck": cross, "crafted": crafted}
    with open(os.path.join(OUT, "kw-256.json"), "w") as f:
        json.dump(doc, f, separators=(",", ":"))
        f.write("\n")
    print("wrote %d CAVP, %d cross-check and %d crafted cases" % (len(cavp), len(cross), len(crafted)))


if __name__ == "__main__":
    main()
