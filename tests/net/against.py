"""By hand: lib/net's packets, TCP and names against code that shares nothing with them.

    python3 tests/net/against.py PARTS [PEER]

PARTS is tests/net/parts.cap built with the library. Packets are checked against scapy, names against
dnspython, and TCP against gVisor's (PEER is tests/net/peer built with Go), over a line that loses,
repeats and reorders packets.
"""

import random
import selectors
import struct
import sys
import time

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from calls import Parts, num  # noqa: E402

CARD, ROUTER = bytes.fromhex("025254aabbcc"), bytes.fromhex("0252aa000001")
OWN, THEIRS = bytes.fromhex("26060000000000000000000000000001"), bytes.fromhex("26060000000000000000000000000002")
HERE = (CARD, ROUTER, OWN)


def packets(parts, rng, rounds):
    from scapy.all import Ether, ICMPv6ND_NA, ICMPv6ND_NS, ICMPv6NDOptSrcLLAddr, IPv6, TCP, UDP, Raw, raw
    import ipaddress
    own, theirs = str(ipaddress.IPv6Address(OWN)), str(ipaddress.IPv6Address(THEIRS))
    mac = lambda b: b.hex(":")
    down = Ether(src=mac(ROUTER), dst=mac(CARD))
    asked = f"ff02::1:ff00:1"
    for _ in range(rounds):
        data = rng.randbytes(rng.choice([0, 1, 2, 5, 6, 7, rng.randrange(1200)]))
        a, b, seq, ack, win = rng.randrange(1, 65536), rng.randrange(1, 65536), rng.getrandbits(32), rng.getrandbits(32), rng.getrandbits(16)
        flags = rng.randrange(32)
        most = rng.choice([0, rng.randrange(1, 65536)]) if flags & 2 else 0
        opts = [("MSS", most)] if most else []
        f = raw(down / IPv6(src=theirs, dst=own) / TCP(sport=a, dport=b, seq=seq, ack=ack, flags=flags, window=win, options=opts) / Raw(data))
        f = f.ljust(60, b"\0")
        assert parts("S", f, *HERE) == [a, b, seq, ack, flags, win, most, data], (parts("S", f, *HERE), f.hex())
        f = raw(down / IPv6(src=theirs, dst=own) / UDP(sport=a, dport=b) / Raw(data)).ljust(60, b"\0")
        assert parts("U", f, *HERE) == [a, b, data], f.hex()
        # Damage is always found, wherever the checksum or a strict rule reaches.
        bad = bytearray(f)
        at = rng.randrange(12, 62 + len(data))
        bad[at] ^= 1 << rng.randrange(8)
        got = parts("U", bytes(bad), *HERE)
        assert got != [a, b, data] or at in (14, 15, 16, 17, 21), (at, got)
        # And what is sent reads back in scapy, with scapy's own checksums.
        up = parts("s", CARD, ROUTER, OWN, THEIRS, num(a), num(b), num(seq), num(ack), num(flags), num(win), num(most), data)[0]
        want = raw(Ether(dst=mac(ROUTER), src=mac(CARD)) / IPv6(src=own, dst=theirs) / TCP(sport=a, dport=b, seq=seq, ack=ack, flags=flags, window=win, options=opts) / Raw(data))
        assert up == want, (up.hex(), want.hex())
        up = parts("u", CARD, ROUTER, OWN, THEIRS, num(a), num(b), data)[0]
        assert up == raw(Ether(dst=mac(ROUTER), src=mac(CARD)) / IPv6(src=own, dst=theirs) / UDP(sport=a, dport=b) / Raw(data))
    q = raw(Ether(src=mac(ROUTER), dst="33:33:ff:00:00:01") / IPv6(src=theirs, dst=asked, hlim=255) / ICMPv6ND_NS(tgt=own) / ICMPv6NDOptSrcLLAddr(lladdr=mac(ROUTER)))
    got = Ether(parts("N", q, *HERE)[0])
    assert got[ICMPv6ND_NA].tgt == own and got[ICMPv6ND_NA].lladdr == mac(CARD) and got.dst == mac(ROUTER) and got[IPv6].dst == theirs and got[IPv6].hlim == 255
    kept = got[ICMPv6ND_NA].cksum
    del got[ICMPv6ND_NA].cksum
    assert Ether(raw(got))[ICMPv6ND_NA].cksum == kept
    for wrong in (dict(hlim=254), dict(src="::")):
        w = raw(Ether(src=mac(ROUTER), dst="33:33:ff:00:00:01") / IPv6(**{**dict(src=theirs, dst=asked, hlim=255), **wrong}) / ICMPv6ND_NS(tgt=own) / ICMPv6NDOptSrcLLAddr(lladdr=mac(ROUTER)))
        assert parts("N", w, *HERE) == [None], wrong
    return f"{rounds} segments and datagrams each way, and the router's question, agree with scapy"


def names(parts, rng, rounds):
    import dns.flags, dns.message, dns.rrset
    good = 0
    for _ in range(rounds):
        name = ".".join("".join(rng.choice("abcxyz") for _ in range(rng.randrange(1, 12))) for _ in range(rng.randrange(2, 5)))
        q = parts("Q", name.encode())[0]
        m = dns.message.from_wire(q)
        assert m.id == 0 and str(m.question[0].name) == name + "." and m.question[0].rdtype == 28 and m.flags == dns.flags.RD
        r = dns.message.make_response(m, recursion_available=True)
        at = name + "."
        for i in range(rng.randrange(0, 4)):
            to = f"Alias{i}.example.net."
            r.answer.append(dns.rrset.from_text(at, 60, "IN", "CNAME", to))
            at = to
        want = []
        for _ in range(rng.randrange(1, 4)):
            a = b"\x26\x06" + rng.randbytes(14)
            want.append(a)
        import ipaddress
        r.answer.append(dns.rrset.from_text(at, 60, "IN", "AAAA", *[str(ipaddress.IPv6Address(a)) for a in want], "fe80::1", "::1", "2002:7f00:1::"))
        wire = r.to_wire()
        assert sorted(parts("D", wire, name.encode())) == sorted(want), (wire.hex(), name)
        good += 1
        parts("D", wire[:rng.randrange(len(wire))], name.encode())
        bad = bytearray(wire)
        for _ in range(rng.randrange(1, 4)):
            bad[rng.randrange(len(bad))] = rng.randrange(256)
        got = parts("D", bytes(bad), name.encode())
        if isinstance(got, list):
            assert all(ipaddress.IPv6Address(a).is_global for a in got), got
    return f"{good} questions and answers agree with dnspython"


def talk(parts, peer, rng, size, loss, seconds):
    """Sends size bytes to a machine that echoes them, over a line that spoils some of what it carries."""
    import os
    import subprocess
    p = subprocess.Popen([peer], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    os.set_blocking(p.stdout.fileno(), False)
    sel = selectors.DefaultSelector()
    sel.register(p.stdout, selectors.EVENT_READ)
    say, heard, sent, ended, buf = rng.randbytes(size), b"", 0, False, b""
    line, count, lost = [], 0, 0        # (when, order, which way, packet)
    head = CARD + ROUTER + b"\x86\xdd"

    def put(way, b):
        nonlocal count, lost
        for _ in range(1 + (rng.random() < loss)):
            if rng.random() < loss:
                lost += 1
                continue
            count += 1
            line.append((time.time() + rng.random() * (0.02 if loss else 0.0), count, way, b))

    assert parts("O", num(rng.randrange(1024, 65536)), num(443), num(rng.getrandbits(32))) == [1]
    began = time.time()
    while time.time() - began < seconds:
        now = int((time.time() - began) * 1000) + 1
        if sent < size and parts("Y", say[sent:sent + 5000]) == [1]:
            sent += 5000
        if sent >= size and not ended:
            parts("E")
            ended = True
        while (f := parts("X", CARD, ROUTER, OWN, THEIRS, num(now))[0]) is not None:
            put("up", f[14:])
        if rng.random() < 0.7:
            heard += parts("T")[0]
        state = parts("W")
        if state[1]:
            break
        for item in sorted(i for i in line if i[0] <= time.time()):
            line.remove(item)
            if item[2] == "up":
                p.stdin.write(struct.pack(">H", len(item[3])) + item[3])
                p.stdin.flush()
            else:
                parts("A", head + item[3], *HERE, num(now))
        if sel.select(0.002):
            buf += p.stdout.read() or b""
            while len(buf) >= 2 and len(buf) >= 2 + struct.unpack(">H", buf[:2])[0]:
                n = struct.unpack(">H", buf[:2])[0]
                put("down", buf[2:2 + n])
                buf = buf[2 + n:]
    p.kill()
    heard += parts("T")[0]
    assert heard == say, (len(heard), size, state)
    assert state[1] == 1 and len(state) == 3, state
    return f"TCP: {size} bytes to gVisor and back, {lost} packets lost, in {time.time() - began:.1f} s"


def main():
    parts = Parts(sys.argv[1])
    rng = random.Random(1)
    print(packets(parts, rng, 300))
    print(names(parts, rng, 300))
    for size, loss in ((0, 0), (1, 0), (200000, 0), (60000, 0.05), (30000, 0.15)) if len(sys.argv) > 2 else ():
        print(talk(parts, sys.argv[2], rng, size, loss, 50), flush=True)


main()
