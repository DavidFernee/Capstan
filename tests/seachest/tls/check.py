#!/usr/bin/env python3
"""Seachest's TLS 1.3 client keys (RFC 9846, TLS_AES_256_GCM_SHA384) against a server written here.

    check.py CAPSTANC CC [CFLAGS...]

The server is this script, from the standards alone: P-256 and P-384 (SP 800-186), HKDF and HMAC
over SHA-384, AES-256-GCM (FIPS 197, SP 800-38D). It holds a whole connection with tls.cap on each
curve: both Finished values, records both ways under the handshake's and the application's keys, and
after new keys. Then every step out of its turn, and every wrong share, Finished, transcript and record,
must be refused and must end the connection. The post-quantum group is held against OpenSSL and Go
by tests/net/tls.py, which needs both; here only its share's length and its refusals are checked.

Needs no network and no package beyond the standard library.
"""
import hashlib
import hmac
import os
import random
import struct
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "tests/net"))
from calls import Parts

CURVES = {   # p, b, order, x, y; a is -3
    "256": (2**256 - 2**224 + 2**192 + 2**96 - 1,
            0x5AC635D8AA3A93E7B3EBBD55769886BC651D06B0CC53B0F63BCE3C3E27D2604B,
            0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551,
            0x6B17D1F2E12C4247F8BCE6E563A440F277037D812DEB33A0F4A13945D898C296,
            0x4FE342E2FE1A7F9B8EE7EB4A7C0F9E162BCE33576B315ECECBB6406837BF51F5),
    "384": (2**384 - 2**128 - 2**96 + 2**32 - 1,
            0xB3312FA7E23EE7E4988E056BE3F82D19181D9C6EFE8141120314088F5013875AC656398D8A2ED19D2A85C8EDD3EC2AEF,
            0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFC7634D81F4372DDF581A0DB248B0A77AECEC196ACCC52973,
            0xAA87CA22BE8B05378EB1C71EF320AD746E1D3B628BA79B9859F741E082542A385502F25DBF55296C3A545E3872760AB7,
            0x3617DE4A96262C6F5D9E98BF9292DC29F8F41DBD289A147CE9DA3113B5F0B8C00A60B1CE1D7E819D7A431D7C90EA0E5F)}


def add(p, one, two):
    if one is None or two is None:
        return one or two
    (a, b), (c, d) = one, two
    if a == c:
        if (b + d) % p == 0:
            return None
        s = (3 * a * a - 3) * pow(2 * b, -1, p)
    else:
        s = (d - b) * pow(c - a, -1, p)
    x = (s * s - a - c) % p
    return x, (s * (a - x) - b) % p


def times(p, k, point):
    out = None
    while k:
        if k & 1:
            out = add(p, out, point)
        point = add(p, point, point)
        k >>= 1
    return out


def aes_tables():
    log, exp, x = [0] * 256, [0] * 512, 1
    for i in range(255):
        exp[i] = exp[i + 255] = x
        log[x] = i
        x ^= (x << 1) ^ (0x11B if x & 0x80 else 0)
    box = []
    for v in range(256):
        i = exp[255 - log[v]] if v else 0
        box.append(0x63 ^ i ^ (i << 1 | i >> 7) & 255 ^ (i << 2 | i >> 6) & 255 ^ (i << 3 | i >> 5) & 255 ^ (i << 4 | i >> 4) & 255)
    return box


BOX = aes_tables()


def twice(v):
    return (v << 1) ^ (0x11B if v & 0x80 else 0)


def aes_key(key):
    w, r = [list(key[i:i + 4]) for i in range(0, 32, 4)], 1
    for i in range(8, 60):
        t = list(w[i - 1])
        if i % 8 == 0:
            t = [BOX[t[1]] ^ r, BOX[t[2]], BOX[t[3]], BOX[t[0]]]
            r = twice(r)
        elif i % 8 == 4:
            t = [BOX[v] for v in t]
        w.append([a ^ b for a, b in zip(w[i - 8], t)])
    return [sum(w[i:i + 4], []) for i in range(0, 60, 4)]


def aes(keys, block):
    s = [a ^ b for a, b in zip(block, keys[0])]
    for n in range(1, 15):
        s = [BOX[s[(i + 4 * (i % 4)) % 16]] for i in range(16)]
        if n < 14:
            out = []
            for c in range(0, 16, 4):
                a = s[c:c + 4]
                out += [twice(a[i]) ^ twice(a[(i + 1) % 4]) ^ a[(i + 1) % 4] ^ a[(i + 2) % 4] ^ a[(i + 3) % 4] for i in range(4)]
            s = out
        s = [a ^ b for a, b in zip(s, keys[n])]
    return bytes(s)


def ghash(h, data):
    y = 0
    for i in range(0, len(data), 16):
        y ^= int.from_bytes(data[i:i + 16], "big")
        z, v = 0, h
        for bit in range(127, -1, -1):
            if y >> bit & 1:
                z ^= v
            v = v >> 1 ^ (0xE1 << 120 if v & 1 else 0)
        y = z
    return y


def gcm(key, iv, head, data, opening=False):
    """What sealing gives, or, opening, what was sealed (None if the tag is wrong)."""
    keys, tag = aes_key(key), None
    if opening:
        data, tag = data[:-16], data[-16:]
    mask = b"".join(aes(keys, iv + struct.pack(">I", n)) for n in range(1, len(data) // 16 + 3))
    out = bytes(a ^ b for a, b in zip(data, mask[16:]))
    sealed = data if opening else out
    pad = lambda b: b + bytes(-len(b) % 16)
    y = ghash(int.from_bytes(aes(keys, bytes(16)), "big"), pad(head) + pad(sealed) + struct.pack(">QQ", 8 * len(head), 8 * len(sealed)))
    mine = bytes(a ^ b for a, b in zip(y.to_bytes(16, "big"), mask))
    if opening:
        return out if mine == tag else None
    return out + mine


def extract(salt, key):
    return hmac.new(salt, key, hashlib.sha384).digest()


def label(secret, name, context, size):
    info = struct.pack(">HB", size, 6 + len(name)) + b"tls13 " + name + bytes([len(context)]) + context
    return hmac.new(secret, info + b"\1", hashlib.sha384).digest()[:size]


def digest(b):
    return hashlib.sha384(b).digest()


class Way:
    """One direction's keys on the server's side."""

    def __init__(self, secret):
        self.secret, self.count = secret, 0
        self.key, self.iv = label(secret, b"key", b"", 32), label(secret, b"iv", b"", 12)

    def next_iv(self):
        self.count += 1
        return (int.from_bytes(self.iv, "big") ^ self.count - 1).to_bytes(12, "big")

    def seal(self, inner):
        return gcm(self.key, self.next_iv(), struct.pack(">BHH", 23, 0x303, len(inner) + 16), inner)

    def open(self, record):
        return gcm(self.key, self.next_iv(), record[:5], record[5:], True)

    def finished(self, said):
        return hmac.new(label(self.secret, b"finished", b"", 48), digest(said), hashlib.sha384).digest()

    def update(self):
        return Way(label(self.secret, b"traffic upd", b"", 48))


wrong = []


def expect(what, right):
    if not right:
        wrong.append(what)


class Server:
    def __init__(self, client, curve, dice):
        self.client, self.curve = client, curve
        said = client("O")
        expect("a new connection is never called approved", said == [0])
        self.share, approved = client("K", curve)
        expect("a share is never called approved", approved == 0)
        p, b, order, x, y = CURVES[curve]
        size = int(curve) // 8
        expect(f"P-{curve}: a share's form", self.share[0] == 4 and len(self.share) == 1 + 2 * size)
        theirs = int.from_bytes(self.share[1:1 + size], "big"), int.from_bytes(self.share[1 + size:], "big")
        expect(f"P-{curve}: a share on the curve", (theirs[1] ** 2 - theirs[0] ** 3 + 3 * theirs[0] - b) % p == 0)
        d = dice.randrange(1, order)
        mine = times(p, d, (x, y))
        self.mine = b"\4" + mine[0].to_bytes(size, "big") + mine[1].to_bytes(size, "big")
        self.said = dice.randbytes(300)
        early = extract(b"", bytes(48))
        shared = times(p, d, theirs)[0].to_bytes(size, "big")
        self.handshake = extract(label(early, b"derived", digest(b""), 48), shared)
        self.traffic(self.handshake, b"hs")

    def traffic(self, secret, kind):
        self.theirs = Way(label(secret, b"c " + kind + b" traffic", digest(self.said), 48))
        self.mine_way = Way(label(secret, b"s " + kind + b" traffic", digest(self.said), 48))

    def agree(self):
        return self.client("A", self.curve, self.mine, self.said) == [1]

    def talk(self, what, dice):
        for n in (1, 15, 16, 17, 300, 1500):
            inner = dice.randbytes(n)
            expect(f"{what}: the server's record of {n}", self.client("R", self.mine_way.seal(inner)) == [inner, 0])
            record, approved = self.client("S", inner)
            expect(f"{what}: the client's record of {n}", self.theirs.open(record) == inner and approved == 0)

    def to_finished(self):
        self.said += b"certificate and signature"
        ok = self.client("V", self.said, self.mine_way.finished(self.said)) == [1]
        self.said += b"the server's Finished"
        return ok

    def to_open(self):
        value = self.client("F", self.said)
        ok = value == [self.theirs.finished(self.said), 0]
        ok = ok and self.client("P", self.said) == [1]
        self.traffic(extract(label(self.handshake, b"derived", digest(b""), 48), bytes(48)), b"ap")
        return ok


def is_over(client):
    """Nothing works any more."""
    return (client("S", b"hello") == ["no"] and client("R", bytes(40)) == ["no"] and client("K", "256") == ["no"]
            and client("P", b"x") == [0] and client("U") == [0] and client("F", b"x") == ["no"])


def whole(client, curve, dice):
    s = Server(client, curve, dice)
    expect(f"P-{curve}: keys agreed", s.agree())
    s.talk(f"P-{curve}, handshake", dice)
    expect(f"P-{curve}: the server's Finished", s.to_finished())
    expect(f"P-{curve}: the client's Finished, and the application's keys", s.to_open())
    s.talk(f"P-{curve}, open", dice)
    expect("no new key is due after a few records", client("D") == [0])
    for ours in (True, False, True):
        expect("a new key", client("U" if ours else "N") == [1])
        if ours:
            s.theirs = s.theirs.update()
        else:
            s.mine_way = s.mine_way.update()
        s.talk(f"P-{curve}, a new key", dice)
    client("C")
    expect("nothing after a close", is_over(client))


def refusals(client, dice):
    def broken(b, at, how=1):
        return b[:at] + bytes([b[at] ^ how]) + b[at + 1:]

    def at(stage):
        s = Server(client, "256", dice)
        if stage > 0:
            expect("agreed", s.agree())
        if stage > 1:
            expect("the server's Finished", s.to_finished())
        if stage > 2:
            expect("open", s.to_open())
        return s

    cases = []
    for name, stage, call in [
            ("a share not on the curve", 0, lambda s: ("A", "256", broken(s.mine, 40), s.said)),
            ("a share of the other form", 0, lambda s: ("A", "256", broken(s.mine, 0), s.said)),
            ("a short share", 0, lambda s: ("A", "256", s.mine[:-1], s.said)),
            ("a share of zeros", 0, lambda s: ("A", "256", b"\4" + bytes(64), s.said)),
            ("no share", 0, lambda s: ("A", "256", b"", s.said)),
            ("a share for another group", 0, lambda s: ("A", "384", s.mine, s.said)),
            ("a hybrid share that is too short", 0, lambda s: ("A", "both", s.mine, s.said)),
            ("a hybrid share of zeros", 0, lambda s: ("A", "both", b"\4" + bytes(96 + 1568), s.said)),
            ("a group that is not offered", 0, lambda s: ("A", "x25519", s.mine, s.said)),
            ("too long a conversation", 0, lambda s: ("A", "256", s.mine, bytes(1048577))),
            ("a Finished before any key", 0, lambda s: ("V", s.said, bytes(48))),
            ("application keys before any other", 0, lambda s: ("P", s.said)),
            ("agreeing twice", 1, lambda s: ("A", "256", s.mine, s.said)),
            ("a wrong Finished", 1, lambda s: ("V", s.said, broken(s.mine_way.finished(s.said), 47))),
            ("a Finished over other words", 1, lambda s: ("V", s.said + b"x", s.mine_way.finished(s.said))),
            ("the client's Finished sent back", 1, lambda s: ("V", s.said, s.theirs.finished(s.said))),
            ("a short Finished", 1, lambda s: ("V", s.said, s.mine_way.finished(s.said)[:47])),
            ("application keys before the server's Finished", 1, lambda s: ("P", s.said)),
            ("new keys before the application's", 1, lambda s: ("U",)),
            ("application keys before the client's Finished", 2, lambda s: ("P", s.said)),
            ("the server's Finished twice", 2, lambda s: ("V", s.said, s.mine_way.finished(s.said))),
            ("application keys twice", 3, lambda s: ("P", s.said))]:
        cases.append(name)
        s = at(stage)
        expect(f"refused: {name}", client(*call(s)) == [0])
        expect(f"over after: {name}", is_over(client))
    for name, stage, call in [
            ("the client's Finished before the server's", 1, lambda s: ("F", s.said)),
            ("a record before any key", 0, lambda s: ("S", b"hello")),
            ("a record of nothing", 1, lambda s: ("S", b"")),
            ("too long a record", 1, lambda s: ("S", bytes(16641))),
            ("a changed record", 1, lambda s: ("R", broken(s.mine_way.seal(b"hello"), 2))),
            ("a changed tag", 1, lambda s: ("R", broken(s.mine_way.seal(b"hello"), -1 % 21))),
            ("a record too short to be one", 1, lambda s: ("R", bytes(16))),
            ("a record out of its turn", 3, lambda s: (s.mine_way.seal(b"one"), ("R", s.mine_way.seal(b"two")))[1]),
            ("the client's own record sent back", 3, lambda s: ("R", client("S", b"hello")[0][5:])),
            ("a record under the old key", 3, lambda s: (client("N"), ("R", s.mine_way.seal(b"old")))[1])]:
        cases.append(name)
        s = at(stage)
        expect(f"refused: {name}", client(*call(s)) == ["no"])
        expect(f"over after: {name}", is_over(client))
    s = at(3)
    record = s.mine_way.seal(b"once")
    expect("a record", client("R", record) == [b"once", 0])
    expect("refused: the same record again", client("R", record) == ["no"] and is_over(client))
    return len(cases) + 1


def main():
    capstanc, cc, flags = sys.argv[1], sys.argv[2], sys.argv[3:]
    # The script's own AES-256-GCM and point arithmetic: GCM's published test case 14.
    expect("this script's AES-GCM", gcm(bytes(32), bytes(12), b"", bytes(16)).hex() == "cea7403d4d606b6e074ec5d3baf39d18d0d1c8a799996bf0265b98b5d48ab919")
    for p, b, order, x, y in CURVES.values():
        expect("this script's curves", (y * y - x ** 3 + 3 * x - b) % p == 0 and times(p, order, (x, y)) is None)
    with tempfile.TemporaryDirectory() as d:
        c, exe = os.path.join(d, "tls.c"), os.path.join(d, "tls")
        built = subprocess.run([capstanc, "build", "--strict", "-o", c, os.path.join(ROOT, "lib/seachest/api.cap"), os.path.join(ROOT, "lib/std/text.cap"),
                                os.path.join(ROOT, "tests/net/calls.cap"), os.path.join(HERE, "tls.cap")], capture_output=True, text=True)
        if built.returncode != 0:
            print("FAIL the TLS test does not compile:\n" + (built.stdout + built.stderr)[-2000:])
            return 1
        subprocess.run([cc] + flags + [c, "-o", exe, "-lm"], check=True)
        parts, dice = Parts(exe), random.Random(9846)

        def client(call, *args):
            return parts(call, *[a.encode() if isinstance(a, str) else a for a in args])


        for curve in CURVES:
            whole(client, curve, dice)
        client("O")
        expect("the hybrid's share", len(client("K", "both")[0]) == 1 + 96 + 1568)
        refused = refusals(client, dice)
    for w in wrong:
        print("FAIL " + w)
    if not wrong:
        print(f"TLS 1.3 client keys: whole connections on P-256 and P-384 agree with a server written from the standards; {refused} wrong steps refused")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
