#!/usr/bin/env python3
"""Seachest stage L3: AES-256 (FIPS 197) and AES-256-GCM (SP 800-38D) against NIST vectors.

    check.py CAPSTANC CC [CFLAGS...]

aes_gcm.cap is built with lib/seachest/api.cap and lib/seachest/gcm.cap (which imports
aes.cap). This script writes requests to its standard input and compares every answer:

- the bitsliced S-box against FIPS 197's definition (inverse in GF(2^8), then the affine
  map), computed here, on all 256 inputs;
- vectors/acvp-aes-ecb-256.json: every 256-bit-key ACVP-AES-ECB AFT case (encrypt cases
  directly, decrypt cases by enciphering their plaintext) and the encrypt Monte Carlo test;
- vectors/cavp-gcm-256.json: every CAVP AES-256-GCM case with a 96-bit IV and 128-bit tag,
  encrypt (seal, then open the result) and decrypt (open, including the cases that must
  fail);
- vectors/gcm-spec-and-crosscheck.json: GCM spec test cases 13-16 and results from Python's
  `cryptography` package recorded by gen_vectors.py (lengths 0..80 and longer);
- negative tests: every single-bit change to test case 16's IV, associated data,
  ciphertext and tag, a changed key bit, truncated and extended input, and one bit change
  in each part for every CAVP encrypt case, are all rejected without plaintext; wrong key,
  IV and sealed-text lengths and values outside 0..255 are refused; wiped and wrongly
  sized keys refuse to encipher.

Needs no network and no package beyond the standard library.
"""
import json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.dirname(HERE))
from katfile import write_kat  # requests as program text (IMPLICIT-FLOW-V0.1 decision 19)
AUTH = "fail authentication failed"


def load(name):
    with open(os.path.join(HERE, "vectors", name)) as f:
        return json.load(f)


def sbox_table():
    def mul(a, b):
        r = 0
        for _ in range(8):
            if b & 1:
                r ^= a
            a = ((a << 1) ^ (0x11B if a & 0x80 else 0)) & 0x1FF
            b >>= 1
        return r
    out = []
    for x in range(256):
        inv = next((y for y in range(1, 256) if mul(x, y) == 1), 0)
        s = inv
        for i in range(1, 5):
            s ^= ((inv << i) | (inv >> (8 - i))) & 0xFF
        out.append(s ^ 0x63)
    return bytes(out).hex()


def h(s):
    return s if s else "-"


def flip(hexstr, bit):
    b = bytearray(bytes.fromhex(hexstr))
    b[bit // 8] ^= 0x80 >> (bit % 8)
    return b.hex()


def cases():
    """(request line, [expected answer lines], counter label)."""
    out = [("X", [sbox_table()], "sbox"),
           ("W", ["wipe true false false false false false 0 0"], "wipe"),
           ("B", ["bad-key fail input is not a list of bytes", "bad-iv fail input is not a list of bytes",
                  "bad-aad fail input is not a list of bytes", "bad-pt fail input is not a list of bytes",
                  "bad-open-key fail input is not a list of bytes", "bad-open-aad fail input is not a list of bytes",
                  "bad-sealed fail input is not a list of bytes"], "refuse")]
    ecb = load("acvp-aes-ecb-256.json")
    for tg, tc, direction, key, pt, ct in ecb["aft"]:
        out.append((f"E {key} {pt}", [ct], f"acvp-ecb-aft-{direction}"))
    for m in ecb["mct"]:
        out.append((f"M {m['key']} {m['pt']}", [" ".join(r) for r in m["results"]], "acvp-ecb-mct-encrypt"))
    gcm = load("cavp-gcm-256.json")
    for key, iv, aad, pt, sealed in gcm["encrypt"]:
        out.append((f"S {key} {iv} {h(aad)} {h(pt)}", ["ok " + sealed], "cavp-gcm-encrypt"))
        out.append((f"O {key} {iv} {h(aad)} {sealed}", ["ok " + pt], "cavp-gcm-encrypt-reopen"))
        n = len(sealed) * 4
        bad = [(key, flip(iv, 7), aad, sealed), (key, iv, aad, flip(sealed, n - 1)), (flip(key, 255), iv, aad, sealed)]
        if aad:
            bad.append((key, iv, flip(aad, 0), sealed))
        if pt:
            bad.append((key, iv, aad, flip(sealed, 3)))
        for k2, iv2, aad2, s2 in bad:
            out.append((f"O {k2} {iv2} {h(aad2)} {s2}", [AUTH], "negative-bitflip"))
    for key, iv, aad, sealed, pt in gcm["decrypt"]:
        out.append((f"O {key} {iv} {h(aad)} {sealed}", [AUTH if pt is None else "ok " + pt],
                    "cavp-gcm-decrypt-fail" if pt is None else "cavp-gcm-decrypt-pass"))
    spec = load("gcm-spec-and-crosscheck.json")
    for name, key, iv, aad, pt, sealed in spec["spec"]:
        out.append((f"S {key} {iv} {h(aad)} {h(pt)}", ["ok " + sealed], "gcm-spec-13-16"))
        out.append((f"O {key} {iv} {h(aad)} {sealed}", ["ok " + pt], "gcm-spec-13-16"))
    for key, iv, aad, pt, sealed in spec["crosscheck"]:
        out.append((f"S {key} {iv} {h(aad)} {h(pt)}", ["ok " + sealed], "crosscheck"))
        out.append((f"O {key} {iv} {h(aad)} {sealed}", ["ok " + pt], "crosscheck"))
    # Test case 16: every bit of IV, aad, ciphertext and tag; truncated and extended input.
    _, key, iv, aad, pt, sealed = spec["spec"][3]
    for b in range(len(iv) * 4):
        out.append((f"O {key} {flip(iv, b)} {aad} {sealed}", [AUTH], "negative-tc16-every-bit"))
    for b in range(len(aad) * 4):
        out.append((f"O {key} {iv} {flip(aad, b)} {sealed}", [AUTH], "negative-tc16-every-bit"))
    for b in range(len(sealed) * 4):
        out.append((f"O {key} {iv} {aad} {flip(sealed, b)}", [AUTH], "negative-tc16-every-bit"))
    for b in (0, 128, 255):
        out.append((f"O {flip(key, b)} {iv} {aad} {sealed}", [AUTH], "negative-tc16-key"))
    out.append((f"O {key} {iv} {aad} {sealed[:-2]}", [AUTH], "negative-length"))
    out.append((f"O {key} {iv} {aad} {sealed}00", [AUTH], "negative-length"))
    out.append((f"O {key} {iv} - {sealed}", [AUTH], "negative-length"))
    out.append((f"O {key} {iv} {aad}00 {sealed}", [AUTH], "negative-length"))
    # Wrong lengths are refused before any computation.
    for n in (0, 16, 24, 31, 33, 64):
        out.append((f"S {h('00' * n)} {iv} {aad} {pt}", ["fail key is not 32 bytes"], "refuse-length"))
        out.append((f"O {h('00' * n)} {iv} {aad} {sealed}", ["fail key is not 32 bytes"], "refuse-length"))
    for n in (0, 1, 8, 11, 13, 16, 60):
        out.append((f"S {key} {h('00' * n)} {aad} {pt}", ["fail IV is not 12 bytes"], "refuse-length"))
        out.append((f"O {key} {h('00' * n)} {aad} {sealed}", ["fail IV is not 12 bytes"], "refuse-length"))
    for n in (0, 1, 15):
        out.append((f"O {key} {iv} {aad} {h('00' * n)}", ["fail sealed text shorter than the tag"], "refuse-length"))
    out.append((f"O {key} {iv} {aad} {'00' * 16}", [AUTH], "negative-length"))
    return out


def main():
    capstanc, cc, flags = sys.argv[1], sys.argv[2], sys.argv[3:]
    srcs = [os.path.join(ROOT, "lib/seachest/api.cap"), os.path.join(ROOT, "lib/seachest/gcm.cap"), os.path.join(HERE, "aes_gcm.cap")]
    todo = cases()
    with tempfile.TemporaryDirectory() as d:
        c, exe = os.path.join(d, "p.c"), os.path.join(d, "p")
        srcs.append(os.path.join(d, "kat.cap"))
        write_kat(srcs[-1], [req for req, _, _ in todo])
        built = subprocess.run([capstanc, "build", "--strict", "--seachest-tests", "-o", c] + srcs, capture_output=True, text=True)
        if built.returncode != 0:
            print("FAIL l3-aes-gcm does not compile with --strict:\n" + (built.stdout + built.stderr)[-2000:])
            return 1
        subprocess.run([cc] + flags + [c, "-o", exe, "-lm"], check=True)
        p = subprocess.run([exe], capture_output=True, text=True, timeout=900)
    got = p.stdout.splitlines()
    want = [line for _, lines, _ in todo for line in lines]
    if p.returncode != 0 or got != want:
        at = next((i for i, (g, w) in enumerate(zip(got, want)) if g != w), min(len(got), len(want)))
        print(f"FAIL l3-aes-gcm: exit {p.returncode}, {len(got)} lines for {len(want)} expected; first difference at line {at}:")
        print(f"  expected {want[at][:300] if at < len(want) else None!r}\n  got      {got[at][:300] if at < len(got) else None!r}\n{p.stderr[-500:]}")
        return 1
    counts = {}
    for _, lines, label in todo:
        counts[label] = counts.get(label, 0) + 1
    print("seachest l3-aes-gcm: all agree: " + ", ".join(f"{k} {v}" for k, v in counts.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
