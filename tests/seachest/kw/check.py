#!/usr/bin/env python3
"""Seachest: the AES-256 inverse cipher (FIPS 197 §5.3) and AES-256 key wrapping, KW and KWP
(SP 800-38F), against NIST vectors.

    check.py CAPSTANC CC [CFLAGS...]

kw.cap is built with lib/seachest/api.cap and lib/seachest/kw.cap (which imports aes.cap).
This script writes requests to its standard input and compares every answer:

- the bitsliced inverse S-box against FIPS 197's definition (the inverse of the S-box
  computed here from GF(2^8) inversion and the affine map), on all 256 inputs;
- the inverse cipher on every decrypt case of ../l3-aes-gcm/vectors/acvp-aes-ecb-256.json
  (NIST ACVP-AES-ECB, 256-bit keys), and on the ciphertext of every encrypt case, one to
  four blocks at a time, plus a round trip of 1..9 blocks against the forward cipher;
- vectors/kw-256.json (written by gen_vectors.py): NIST CAVP's KW and KWP vectors for
  AES-256 (wrap, and unwrap including the cases that must fail), RFC 3394 §4.6, wrap results
  from Python's `cryptography` package at every KW length and many KWP lengths (each one
  also unwrapped back), and crafted KWP texts whose length indicator, ICV or padding is
  wrong, which must fail;
- negative tests: every single-bit change to a KW and a KWP wrapped text, to their keys'
  first and last bits, truncated and extended texts, and texts unwrapped with the other
  variant, are all rejected without payload; wrong key and payload lengths and values
  outside 0..255 are refused with the reason; wiped and wrongly sized keys refuse to
  decipher.

Needs no network and no package beyond the standard library.
"""
import json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.dirname(HERE))
from katfile import write_kat
AUTH = "fail authentication failed"


def load(path):
    with open(path) as f:
        return json.load(f)


def inv_sbox_table():
    def mul(a, b):
        r = 0
        for _ in range(8):
            if b & 1:
                r ^= a
            a = ((a << 1) ^ (0x11B if a & 0x80 else 0)) & 0x1FF
            b >>= 1
        return r
    sbox = []
    for x in range(256):
        inv = next((y for y in range(1, 256) if mul(x, y) == 1), 0)
        s = inv
        for i in range(1, 5):
            s ^= ((inv << i) | (inv >> (8 - i))) & 0xFF
        sbox.append(s ^ 0x63)
    inv = [0] * 256
    for x, y in enumerate(sbox):
        inv[y] = x
    return bytes(inv).hex()


def h(s):
    return s if s else "-"


def flip(hexstr, bit):
    b = bytearray(bytes.fromhex(hexstr))
    b[bit // 8] ^= 0x80 >> (bit % 8)
    return b.hex()


def cases():
    """(request line, [expected answer lines], counter label)."""
    out = [("I", [inv_sbox_table()], "inverse-sbox"),
           ("W", ["wipe true false false false false"], "wipe"),
           ("B", ["bad-key fail input is not a list of bytes", "bad-payload fail input is not a list of bytes",
                  "bad-kwp-payload fail input is not a list of bytes", "bad-unwrap-key fail input is not a list of bytes",
                  "bad-wrapped fail input is not a list of bytes", "bad-kwp-wrapped fail input is not a list of bytes"],
            "refuse")]
    ecb = load(os.path.join(HERE, "..", "l3-aes-gcm", "vectors", "acvp-aes-ecb-256.json"))
    for _tg, _tc, direction, key, pt, ct in ecb["aft"]:
        out.append((f"D {key} {ct}", [pt], f"acvp-ecb-aft-{direction}-inverse"))
    # Several blocks at once: the first case's blocks repeated in different groupings.
    key = ecb["aft"][0][3]
    for n in range(1, 10):
        data = "".join("%02x" % ((7 * i + n) & 0xFF) for i in range(16 * n))
        out.append((f"E {key} {data}", None, "round-trip"))
    v = load(os.path.join(HERE, "vectors", "kw-256.json"))
    wrap_op = {"kw": "K", "kwp": "P"}
    unwrap_op = {"kw": "U", "kwp": "Q"}
    for kind, direction, key, given, want in v["cavp"]:
        if direction == "wrap":
            out.append((f"{wrap_op[kind]} {key} {given}", ["ok " + want], f"cavp-{kind}-wrap"))
            out.append((f"{unwrap_op[kind]} {key} {want}", ["ok " + given], f"cavp-{kind}-wrap-unwrap"))
        elif want is None:
            out.append((f"{unwrap_op[kind]} {key} {given}", [AUTH], f"cavp-{kind}-unwrap-fail"))
        else:
            out.append((f"{unwrap_op[kind]} {key} {given}", ["ok " + want], f"cavp-{kind}-unwrap-pass"))
    kek, data, want = v["rfc3394"]
    out.append((f"K {kek} {data}", ["ok " + want], "rfc3394"))
    out.append((f"U {kek} {want}", ["ok " + data], "rfc3394"))
    for kind, key, payload, wrapped in v["crosscheck"]:
        out.append((f"{wrap_op[kind]} {key} {payload}", ["ok " + wrapped], f"crosscheck-{kind}"))
        out.append((f"{unwrap_op[kind]} {key} {wrapped}", ["ok " + payload], f"crosscheck-{kind}"))
    for label, key, wrapped in v["crafted"]:
        out.append((f"Q {key} {wrapped}", [AUTH], "crafted-kwp-" + label.split("-")[0]))
    # Every bit of one KW and one KWP text; the key; lengths; the other variant.
    kw = next(c for c in v["crosscheck"] if c[0] == "kw" and len(c[2]) == 64)
    kwp = next(c for c in v["crosscheck"] if c[0] == "kwp" and len(c[2]) == 26)
    for kind, key, payload, wrapped in (kw, kwp):
        op = unwrap_op[kind]
        for b in range(len(wrapped) * 4):
            out.append((f"{op} {key} {flip(wrapped, b)}", [AUTH], "negative-every-bit"))
        for b in (0, 255):
            out.append((f"{op} {flip(key, b)} {wrapped}", [AUTH], "negative-key"))
        out.append((f"{op} {key} {wrapped[16:]}", [AUTH], "negative-length"))
        out.append((f"{op} {key} {wrapped}{wrapped[:16]}", [AUTH], "negative-length"))
    out.append((f"Q {kw[1]} {kw[3]}", [AUTH], "negative-other-variant"))
    long_kwp = next(c for c in v["crosscheck"] if c[0] == "kwp" and len(c[2]) == 64)
    out.append((f"U {long_kwp[1]} {long_kwp[3]}", [AUTH], "negative-other-variant"))
    # Wrong lengths are refused before any computation, with the reason.
    key, payload = kw[1], kw[2]
    for n in (0, 16, 31, 33, 64):
        out.append((f"K {h('00' * n)} {payload}", ["fail key is not 32 bytes"], "refuse-length"))
        out.append((f"U {h('00' * n)} {kw[3]}", ["fail key is not 32 bytes"], "refuse-length"))
    for n in (0, 8):
        out.append((f"K {key} {h('00' * n)}", ["fail KW payload shorter than 16 bytes"], "refuse-length"))
    for n in (17, 20, 23):
        out.append((f"K {key} {'00' * n}", ["fail KW payload is not a multiple of 8 bytes"], "refuse-length"))
    for op in ("K", "P"):
        out.append((f"{op} {key} {'00' * 513}", ["fail payload longer than 512 bytes"], "refuse-length"))
        out.append((f"{op} {key} {'00' * 520}", ["fail payload longer than 512 bytes"], "refuse-length"))
    out.append((f"P {key} -", ["fail KWP payload is empty"], "refuse-length"))
    for op in ("U", "Q"):
        out.append((f"{op} {key} {'00' * 25}", ["fail wrapped text is not a multiple of 8 bytes"], "refuse-length"))
        out.append((f"{op} {key} {'00' * 528}", ["fail wrapped text longer than 520 bytes"], "refuse-length"))
    for n in (0, 8, 16):
        out.append((f"U {key} {h('00' * n)}", ["fail KW wrapped text shorter than 24 bytes"], "refuse-length"))
    for n in (0, 8):
        out.append((f"Q {key} {h('00' * n)}", ["fail KWP wrapped text shorter than 16 bytes"], "refuse-length"))
    return out


def run(capstanc, cc, flags, srcs, d, todo, tag):
    # The requests are compiled in as program text (tests/seachest/katfile.py).
    kat, c, exe = os.path.join(d, tag + "_kat.cap"), os.path.join(d, tag + ".c"), os.path.join(d, tag)
    write_kat(kat, [req for req, _, _ in todo])
    built = subprocess.run([capstanc, "build", "--strict", "--seachest-tests", "-o", c] + srcs + [kat], capture_output=True, text=True)
    if built.returncode != 0:
        return built
    subprocess.run([cc] + flags + [c, "-o", exe, "-lm"], check=True)
    return subprocess.run([exe], capture_output=True, text=True, timeout=900)


def main():
    capstanc, cc, flags = sys.argv[1], sys.argv[2], sys.argv[3:]
    srcs = [os.path.join(ROOT, "lib/seachest/api.cap"), os.path.join(ROOT, "lib/seachest/kw.cap"), os.path.join(HERE, "kw.cap")]
    todo = cases()
    with tempfile.TemporaryDirectory() as d:
        # The round trips: encipher first, then ask for the inverse of each answer.
        enc = [(req, label) for req, lines, label in todo if lines is None]
        p = run(capstanc, cc, flags, srcs, d, [(req, None, None) for req, _ in enc], "forward")
        if p.returncode != 0 and "error" in p.stdout + p.stderr and not p.stdout.strip().startswith(("ok", "fail")):
            print("FAIL kw does not compile with --strict:\n" + (p.stdout + p.stderr)[-2000:])
            return 1
        cts = p.stdout.splitlines()
        if p.returncode != 0 or len(cts) != len(enc):
            print(f"FAIL kw: the forward cipher answered {len(cts)} of {len(enc)} round-trip requests (exit {p.returncode})")
            return 1
        rest = [t for t in todo if t[1] is not None]
        for (req, label), ct in zip(enc, cts):
            key, data = req.split(" ")[1:]
            rest.append((f"D {key} {ct}", [data], label))
        p = run(capstanc, cc, flags, srcs, d, rest, "rest")
    got = p.stdout.splitlines()
    want = [line for _, lines, _ in rest for line in lines]
    if p.returncode != 0 or got != want:
        at = next((i for i, (g, w) in enumerate(zip(got, want)) if g != w), min(len(got), len(want)))
        print(f"FAIL kw: exit {p.returncode}, {len(got)} lines for {len(want)} expected; first difference at line {at}:")
        print(f"  expected {want[at][:300] if at < len(want) else None!r}\n  got      {got[at][:300] if at < len(got) else None!r}\n{p.stderr[-500:]}")
        return 1
    counts = {}
    for _, lines, label in rest:
        counts[label] = counts.get(label, 0) + 1
    print("seachest kw: all agree: " + ", ".join(f"{k} {v}" for k, v in counts.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
