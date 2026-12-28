#!/usr/bin/env python3
"""Shackle CBOR codec: RFC 8949 vectors, a reference decoder and hostile input.

    python3 tests/shackle/check_cbor.py <capstanc> <cc> [cflags...]

tests/shackle/cbor_dump.cap decodes hex lines and prints a diagnostic form,
plus whether the canonical encoder reproduces the input exactly.

1. Every example of RFC 8949 Appendix A, with the expected result under
   Shackle's CTAP2 subset: accepted with the given value, or rejected (floats,
   tags, undefined and other simple values, indefinite lengths, integers outside
   the signed 64-bit range).
2. Strictness cases: non-shortest heads, duplicate and non-scalar map keys,
   invalid UTF-8, trailing bytes, truncation, depth, item and size budgets.
3. 4,000 seeded random documents from an independent reference encoder must
   decode to the same value and re-encode byte for byte, and 4,000 mutations of
   them must give the same accept or reject verdict as the reference decoder
   below, which implements the same rules separately.
"""
import os, random, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LIB = ["lib/seachest/api.cap"] + sorted(os.path.join("lib/shackle", f) for f in os.listdir(os.path.join(ROOT, "lib/shackle")) if f.endswith(".cap"))

MAX_BYTES, MAX_ITEMS, MAX_DEPTH, MAX_PAIRS, MAX_ARRAY = 65536, 2048, 4, 256, 1024

# RFC 8949 Appendix A: (hex, expected diagnostic or None for rejected).
RFC = [
    ("00", "0"), ("01", "1"), ("0a", "10"), ("17", "23"), ("1818", "24"), ("1819", "25"),
    ("1864", "100"), ("1903e8", "1000"), ("1a000f4240", "1000000"),
    ("1b000000e8d4a51000", "1000000000000"), ("1bffffffffffffffff", None),
    ("c249010000000000000000", None), ("3bffffffffffffffff", None), ("c349010000000000000000", None),
    ("20", "-1"), ("29", "-10"), ("3863", "-100"), ("3903e7", "-1000"),
    ("f90000", None), ("f98000", None), ("f93c00", None), ("fb3ff199999999999a", None),
    ("f93e00", None), ("f97bff", None), ("fa47c35000", None), ("fa7f7fffff", None),
    ("fb7e37e43c8800759c", None), ("f90001", None), ("f90400", None), ("f9c400", None),
    ("fbc010666666666666", None), ("f97c00", None), ("f97e00", None), ("f9fc00", None),
    ("fa7f800000", None), ("fa7fc00000", None), ("faff800000", None),
    ("fb7ff0000000000000", None), ("fb7ff8000000000000", None), ("fbfff0000000000000", None),
    ("f4", "false"), ("f5", "true"), ("f6", "null"), ("f7", None), ("f0", None), ("f818", None),
    ("f8ff", None), ("c074323031332d30332d32315432303a30343a30305a", None), ("c11a514b67b0", None),
    ("c1fb41d452d9ec200000", None), ("d74401020304", None), ("d818456449455446", None),
    ("d82076687474703a2f2f7777772e6578616d706c652e636f6d", None),
    ("40", "b[]"), ("4401020304", "b[1.2.3.4]"), ("60", "t[]"), ("6161", "t[97]"),
    ("6449455446", "t[73.69.84.70]"), ("62225c", "t[34.92]"), ("62c3bc", "t[195.188]"),
    ("63e6b0b4", "t[230.176.180]"), ("64f0908591", "t[240.144.133.145]"),
    ("80", "[]"), ("83010203", "[1, 2, 3]"), ("8301820203820405", "[1, [2, 3], [4, 5]]"),
    ("98190102030405060708090a0b0c0d0e0f101112131415161718181819",
     "[" + ", ".join(str(i) for i in range(1, 26)) + "]"),
    ("a0", "{}"), ("a201020304", "{1: 2, 3: 4}"), ("a26161016162820203", "{t[97]: 1, t[98]: [2, 3]}"),
    ("826161a161626163", "[t[97], {t[98]: t[99]}]"),
    ("a56161614161626142616361436164614461656145",
     "{t[97]: t[65], t[98]: t[66], t[99]: t[67], t[100]: t[68], t[101]: t[69]}"),
    ("5f42010243030405ff", None), ("7f657374726561646d696e67ff", None), ("9fff", None),
    ("9f018202039f0405ffff", None), ("9f01820203820405ff", None), ("83018202039f0405ff", None),
    ("83019f0203ff820405", None), ("9f0102030405060708090a0b0c0d0e0f101112131415161718181819ff", None),
    ("bf61610161629f0203ffff", None), ("826161bf61626163ff", None), ("bf6346756ef563416d7421ff", None),
]

STRICT = [
    ("1817", None, "non-shortest 1-byte head"), ("190017", None, "non-shortest 2-byte head"),
    ("1a0000ffff", None, "non-shortest 4-byte head"), ("1b00000000ffffffff", None, "non-shortest 8-byte head"),
    ("5801ff", None, "non-shortest byte-string length"), ("1b7fffffffffffffff", "9223372036854775807", "largest signed 64-bit"),
    ("3b7fffffffffffffff", "-9223372036854775808", "smallest signed 64-bit"),
    ("a201020103", None, "duplicate integer key"), ("a2616101616102", None, "duplicate text key"),
    ("a1800102", None, "array as a map key"), ("a1f501", None, "boolean map key"), ("a14001", None, "byte-string map key"),
    ("62c0af", None, "overlong UTF-8"), ("63eda080", None, "UTF-16 surrogate in UTF-8"),
    ("64f4908080", None, "code point above U+10FFFF"), ("61ff", None, "invalid UTF-8 byte"),
    ("62c3", None, "truncated text"), ("0000", None, "trailing bytes"), ("", None, "empty input"),
    ("1c", None, "reserved additional information 28"), ("5a00010000", None, "byte string longer than the input"),
    ("9a00010000", None, "array longer than the input"), ("ba00010000", None, "map longer than the input"),
    ("8181818180", None, "five nested containers"),
    ("81818180", "[[[[]]]]", "four nested containers"),
    ("a201020102", None, "duplicate key with a different value"), ("a2200120 02", None, "duplicate negative key"),
]


def build(capstanc, cc, cflags, tmp):
    c = os.path.join(tmp, "cbor.c")
    exe = os.path.join(tmp, "cbor")
    r = subprocess.run([capstanc, "build", "--strict", "-o", c] + LIB + ["lib/std/text.cap", "tests/shackle/cbor_dump.cap"], cwd=ROOT, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"cbor: capstanc failed:\n{r.stdout}{r.stderr}")
    r = subprocess.run([cc] + cflags + ["-I", os.path.join(ROOT, "runtime"), c, "-o", exe, "-lm"], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"cbor: {cc} failed:\n{r.stdout}{r.stderr}")
    return exe


def run(exe, hexes, wants):
    """What the program answers to each item: "error: for a reason", or the expected decoding (wants, "-" for none)
    or "differs" for another one, then " =" or " ~". The program compares; it may not print what it computed."""
    r = subprocess.run([exe], cwd=ROOT, input="".join(f"{h}\n{w}\n" for h, w in zip(hexes, wants, strict=True)), capture_output=True, text=True, timeout=600)
    if r.returncode != 0:
        sys.exit(f"cbor: driver exit {r.returncode}:\n{r.stderr[-2000:]}")
    out = r.stdout.splitlines()
    if len(out) != len(hexes):
        sys.exit(f"cbor: {len(out)} results for {len(hexes)} inputs")
    return [w + o[4:] if o.startswith("same ") else o for o, w in zip(out, wants)]


def expected(data):
    """The reference's decoding of data, or "-" where it rejects it."""
    try:
        return diag(ref_decode(data))
    except Reject:
        return "-"


# ---- independent reference decoder (same rules, written separately) ----------------------

class Reject(Exception):
    pass


def ref_decode(data, start=0, allow_trailing=False, ends=None):
    """Decodes one item at start. Without allow_trailing it must fill the input.
    With it, the item's end offset is appended to ends."""
    data = data[start:]
    if len(data) > MAX_BYTES:
        if not allow_trailing:
            raise Reject("size")
        data = data[:MAX_BYTES]
    state = {"items": 0}

    def utf8(b):
        try:
            s = b.decode("utf-8", "strict")
        except UnicodeDecodeError:
            raise Reject("utf8")
        if any(0xD800 <= ord(ch) <= 0xDFFF for ch in s):
            raise Reject("surrogate")
        return s

    def arg(info, p):
        if info < 24:
            return info, p
        n = {24: 1, 25: 2, 26: 4, 27: 8}.get(info)
        if n is None:
            raise Reject("info")
        if len(data) - p < n:
            raise Reject("truncated")
        if n == 8 and data[p] >= 0x80:
            raise Reject("range")
        v = int.from_bytes(data[p:p + n], "big")
        if v < {1: 24, 2: 0x100, 4: 0x10000, 8: 0x100000000}[n]:
            raise Reject("shortest")
        return v, p + n

    def item(p, depth):
        if state["items"] >= MAX_ITEMS:
            raise Reject("items")
        if p >= len(data):
            raise Reject("truncated")
        ib = data[p]
        p += 1
        major, info = ib >> 5, ib & 31
        state["items"] += 1
        if major == 7:
            if info == 20:
                return ("false",), p
            if info == 21:
                return ("true",), p
            if info == 22:
                return ("null",), p
            raise Reject("simple")
        if major == 6:
            raise Reject("tag")
        v, p = arg(info, p)
        if major == 0:
            return ("int", v), p
        if major == 1:
            return ("int", -1 - v), p
        if major in (2, 3):
            if v > len(data) - p:
                raise Reject("long")
            b = data[p:p + v]
            if major == 3:
                utf8(b)
                return ("text", b), p + v
            return ("bytes", b), p + v
        if depth >= MAX_DEPTH:
            raise Reject("depth")
        if major == 4:
            if v > MAX_ARRAY or v > len(data) - p:
                raise Reject("array")
            out = []
            for _ in range(v):
                x, p = item(p, depth + 1)
                out.append(x)
            return ("array", out), p
        if v > MAX_PAIRS or v * 2 > len(data) - p:
            raise Reject("map")
        pairs, keys = [], []
        for _ in range(v):
            k, p = item(p, depth + 1)
            if k[0] not in ("int", "text"):
                raise Reject("key")
            if k in keys:
                raise Reject("dup")
            keys.append(k)
            val, p = item(p, depth + 1)
            pairs.append((k, val))
        return ("map", pairs), p

    v, p = item(0, 0)
    if not allow_trailing and p != len(data):
        raise Reject("trailing")
    if ends is not None:
        ends.append(start + p)
    return v


def diag(v):
    t = v[0]
    if t == "int":
        return str(v[1])
    if t in ("false", "true", "null"):
        return t
    if t in ("bytes", "text"):
        return ("b[" if t == "bytes" else "t[") + ".".join(str(b) for b in v[1]) + "]"
    if t == "array":
        return "[" + ", ".join(diag(x) for x in v[1]) + "]"
    return "{" + ", ".join(diag(k) + ": " + diag(x) for k, x in v[1]) + "}"


def head(major, n):
    if n < 24:
        return bytes([major << 5 | n])
    for size, info in ((1, 24), (2, 25), (4, 26), (8, 27)):
        if n < 1 << (8 * size):
            return bytes([major << 5 | info]) + n.to_bytes(size, "big")


def enc(v):
    t = v[0]
    if t == "int":
        return head(0, v[1]) if v[1] >= 0 else head(1, -1 - v[1])
    if t == "false":
        return b"\xf4"
    if t == "true":
        return b"\xf5"
    if t == "null":
        return b"\xf6"
    if t == "bytes":
        return head(2, len(v[1])) + v[1]
    if t == "text":
        return head(3, len(v[1])) + v[1]
    if t == "array":
        return head(4, len(v[1])) + b"".join(enc(x) for x in v[1])
    pairs = sorted(((enc(k), enc(x)) for k, x in v[1]), key=lambda kv: (len(kv[0]), kv[0]))
    return head(5, len(pairs)) + b"".join(k + x for k, x in pairs)


def random_value(rng, depth, budget):
    budget[0] -= 1
    r = rng.random()
    if depth >= MAX_DEPTH or budget[0] <= 0 or r < 0.55:
        c = rng.randrange(7)
        if c == 0:
            return ("int", rng.choice([0, 23, 24, 255, 256, 65535, 65536, 2**32 - 1, 2**32, 2**63 - 1, rng.randrange(-2**63, 2**63)]))
        if c == 1:
            return ("int", rng.randrange(-300, 300))
        if c == 2:
            return ("bytes", bytes(rng.randrange(256) for _ in range(rng.choice([0, 1, 23, 24, 70, 300]))))
        if c == 3:
            s = "".join(rng.choice(["a", "Z", "é", "水", "𐅑", "\u0000", "~"]) for _ in range(rng.randrange(0, 30)))
            return ("text", s.encode("utf-8"))
        return (rng.choice(["false", "true", "null"]),)
    if r < 0.8:
        return ("array", [random_value(rng, depth + 1, budget) for _ in range(rng.randrange(0, 6))])
    pairs, seen = [], set()
    for _ in range(rng.randrange(0, 6)):
        k = ("int", rng.randrange(-30, 30)) if rng.random() < 0.5 else ("text", rng.choice([b"fmt", b"authData", b"attStmt", b"a", b"", b"sig", b"x5c"]))
        if enc(k) in seen:
            continue
        seen.add(enc(k))
        pairs.append((k, random_value(rng, depth + 1, budget)))
    return ("map", pairs)


def mutate(data, rng):
    b = bytearray(data)
    op = rng.randrange(4)
    if op == 0 and b:
        b[rng.randrange(len(b))] = rng.randrange(256)
    elif op == 1 and b:
        del b[rng.randrange(len(b)):]
    elif op == 2:
        at = rng.randrange(len(b) + 1)
        b[at:at] = bytes(rng.randrange(256) for _ in range(rng.randrange(1, 4)))
    elif b:
        at = rng.randrange(len(b))
        del b[at:at + rng.randrange(1, 4)]
    return bytes(b)


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    capstanc = os.path.abspath(sys.argv[1]) if os.path.exists(sys.argv[1]) else sys.argv[1]
    cc, cflags = sys.argv[2], sys.argv[3:]
    if not any(f.startswith("-O") for f in cflags):
        cflags = ["-O2"] + cflags
    with tempfile.TemporaryDirectory() as tmp:
        exe = build(capstanc, cc, cflags, tmp)
        fixed = [(h.replace(" ", ""), want, "RFC 8949 " + h[:16]) for h, want in RFC] + [(h.replace(" ", ""), want, why) for h, want, why in STRICT]
        out = run(exe, [h for h, _, _ in fixed], [want or "-" for _, want, _ in fixed])
        # The comparison is the program's, so it must tell a wrong decoding from a right one.
        if run(exe, ["00", "820102", "4401020304"], ["1", "[1, 3]", "b[1.2.3]"]) != ["differs ="] * 3:
            sys.exit("cbor: the program takes a wrong decoding for the expected one")
        for (h, want, why), got in zip(fixed, out):
            if want is None:
                if not got.startswith("error: "):
                    sys.exit(f"cbor: {why} ({h}) should be rejected, got {got!r}")
            elif got not in (want + " =", want + " ~"):
                sys.exit(f"cbor: {why} ({h}): want {want!r}, got {got!r}")
            # Every accepted fixed vector here is canonical.
            elif not got.endswith(" ="):
                sys.exit(f"cbor: {why} ({h}) did not re-encode to the same bytes")
        # The reference decoder must agree with the expectations too.
        for h, want, why in fixed:
            try:
                ref = diag(ref_decode(bytes.fromhex(h)))
            except Reject:
                ref = None
            if ref != want:
                sys.exit(f"cbor: reference decoder disagrees on {why}: {ref!r}")
        # Budgets.
        big = [
            (head(2, MAX_BYTES - 3) + bytes(MAX_BYTES - 3)).hex(),                    # exactly 64 KiB: accepted
            (head(2, MAX_BYTES - 2) + bytes(MAX_BYTES - 2)).hex(),                    # one byte over: rejected
            (head(4, MAX_ARRAY) + bytes(MAX_ARRAY)).hex(),                            # 1,024 items: accepted
            (head(4, MAX_ARRAY + 1) + bytes(MAX_ARRAY + 1)).hex(),                    # 1,025: rejected
            (head(4, 2) + (head(4, MAX_ARRAY) + bytes(MAX_ARRAY)) * 2).hex(),         # 2,051 nodes: rejected (items)
            enc(("map", [(("int", i), ("int", i)) for i in range(MAX_PAIRS)])).hex(),  # 256 pairs: accepted
            enc(("map", [(("int", i), ("int", i)) for i in range(MAX_PAIRS + 1)])).hex(),
        ]
        verdict = [True, False, True, False, False, True, False]
        bout = run(exe, big, ["-"] * len(big))
        for i, (got, ok) in enumerate(zip(bout, verdict)):
            if got.startswith("error: ") == ok:
                sys.exit(f"cbor: budget case {i}: {got[:80]!r}")
        # Random canonical documents and mutations against the reference decoder.
        rng = random.Random(int(os.environ.get("CBOR_SEED", "8949")))
        docs = [enc(random_value(rng, 0, [40])) for _ in range(4000)]
        out = run(exe, [d.hex() for d in docs], [diag(ref_decode(d)) for d in docs])
        for d, got in zip(docs, out):
            want = diag(ref_decode(d)) + " ="
            if got != want:
                sys.exit(f"cbor: random document {d.hex()[:120]}: want {want[:200]!r}, got {got[:200]!r}")
        mutants = [mutate(rng.choice(docs), rng) for _ in range(4000)]
        out = run(exe, [m.hex() for m in mutants], [expected(m) for m in mutants])
        accepted = 0
        for m, got in zip(mutants, out):
            try:
                ref = ref_decode(m)
            except Reject:
                ref = None
            if ref is None:
                if not got.startswith("error: "):
                    sys.exit(f"cbor: mutant {m.hex()[:120]} accepted ({got[:120]!r}); the reference rejects it")
            else:
                accepted += 1
                want = diag(ref)
                if got not in (want + " =", want + " ~") or (got.endswith(" =") != (enc(ref) == m)):
                    sys.exit(f"cbor: mutant {m.hex()[:120]}: want {want[:160]!r}, got {got[:160]!r}")
    print(f"{len(RFC)} RFC 8949 Appendix A examples and {len(STRICT)} strictness cases; {len(big)} budget cases; "
          f"4000 random documents decode and re-encode byte for byte; 4000 mutations agree with the reference decoder "
          f"({accepted} still well-formed)")


if __name__ == "__main__":
    main()
