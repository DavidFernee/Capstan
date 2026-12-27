"""Topsail's request reader beside h11, which shares nothing with it. Run by hand: it needs h11.

    python3 tests/topsail/against.py PARTS

Whatever Topsail lets through, h11 must read the same; what h11 refuses, Topsail must refuse. A request cut
short is never given.
"""

import os
import random
import sys
from urllib.parse import parse_qsl, unquote_to_bytes

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ask import Parts, read  # noqa: E402
import h11  # noqa: E402

NAMES = (b"host", b"content-length", b"x-thing", b"cookie")


def theirs(wire):
    c = h11.Connection(h11.SERVER)
    try:
        c.receive_data(wire)
        c.receive_data(b"")
        asked, body = None, b""
        while True:
            e = c.next_event()
            if isinstance(e, h11.Request):
                asked = e
            elif isinstance(e, h11.Data):
                body += bytes(e.data)
            elif isinstance(e, h11.EndOfMessage):
                return (asked, body, bytes(c.trailing_data[0]))
            else:
                return None
    except h11.RemoteProtocolError:
        return None


def make(rng):
    path = b"/" + b"/".join(rng.choice([b"a", b"doc", b"caf%C3%A9", b"x.y", b"a%20b"]) for _ in range(rng.randrange(4)))
    fields = b"&".join(rng.choice([b"a", b"b", b"c"]) + b"%d=" % i + rng.choice([b"", b"1", b"x+y", b"%26"]) for i in range(rng.randrange(4)))
    body = rng.randbytes(rng.choice([0, 1, 10, 3000]))
    way = rng.choice([b"GET", b"HEAD", b"DELETE", b"POST", b"PUT", b"PATCH"])
    brings = way in (b"POST", b"PUT", b"PATCH")
    head = way + b" " + path + (b"?" + fields if fields else b"") + b" HTTP/1.1\r\nHost: a.example\r\n"
    if rng.randrange(2):
        head += b"X-Thing: " + rng.choice([b"a", b"", b" b c ", b"\tq"]) + b"\r\n"
    if brings:
        head += b"Content-Length: %d\r\n" % len(body)
    return head + b"\r\n" + (body if brings else b"")


def same(wire, got):
    asked, body, rest = theirs(wire) or (None, None, None)
    assert asked is not None and not rest, ("h11 refuses it", wire[:300], got)
    path, _, query = bytes(asked.target).partition(b"?")
    heads = dict((bytes(n), bytes(v)) for n, v in asked.headers)
    names = [unquote_to_bytes(p) for p in path.split(b"/")[1:]] if path != b"/" else []
    fields = dict(parse_qsl(query, keep_blank_values=True))
    assert got[:2] == (bytes(asked.method), names) and got[4] == body, (wire[:300], got)
    assert got[2] == {n: fields.get(n) for n in got[2]}, (wire[:300], got, fields)
    assert got[3] == {n: heads.get(n) for n in NAMES}, (wire[:300], got, heads)


def main():
    parts, rng = Parts(sys.argv[1]), random.Random(4)
    fields = tuple(b"%c%d" % (n, i) for n in b"abc" for i in range(4))
    for _ in range(300):
        wire = make(rng)
        got = read(parts, wire, rng, fields=fields, headers=NAMES)
        assert len(got) == 5, (wire[:300], got)
        same(wire, got)
        assert len(read(parts, wire[:rng.randrange(len(wire))], rng)) == 2
    print("300 requests read as h11 reads them; none that was cut short is given")

    let, stricter = 0, {}
    for _ in range(3000):
        wire = bytearray(make(rng))
        for _ in range(rng.randrange(1, 3)):
            at = rng.randrange(min(len(wire), 150))
            wire[at:at + rng.randrange(2)] = rng.choice([b"\r", b"\n", b" ", b":", b"0", b"1", b"a", b"\0", b"", b",", b"\t", b"-", b"\r\n", b"%", b"/", b".", b"&", b"=", b"?", b"\xff"])
        got = read(parts, bytes(wire), rng, fields=fields, headers=NAMES)
        if len(got) == 5:
            let += 1
            same(bytes(wire), got)
        elif theirs(bytes(wire)):
            stricter[got[1]] = stricter.get(got[1], 0) + 1
    print(f"3000 damaged requests: h11 reads the {let} that are let through the same. Refused here though h11 reads them:", stricter)


main()
