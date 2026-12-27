"""Requests and answers by lib/net/http.cap, beside h11, which shares nothing with it.

    python3 tests/net/http.py PARTS

An answer h11 reads must be read the same, unless it is in a form lib/net refuses on purpose; an answer
h11 refuses must be refused; and no answer that is cut short is ever called whole.
"""

import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from calls import Parts, num  # noqa: E402
import h11  # noqa: E402


def ours(parts, wire, rng, closed=True, bare=False, most=1 << 20):
    parts("h", num(most), b"x" if bare else b"")
    at, body = 0, b""
    while at < len(wire):
        n = rng.choice([1, 2, 7, 100, len(wire)])
        parts("b", wire[at:at + n])
        body += parts("t")[0]
        at += n
    whole = parts("w")[0]
    if closed:
        parts("c", b"x")
    s = parts("w")
    assert s[0] + s[1] == 1 or not closed
    return (s[2], body) if s[0] else None, " ".join(str(w) for w in s[3:]), whole


def theirs(wire, way=b"GET"):
    c = h11.Connection(h11.CLIENT)
    c.send(h11.Request(method=way, target="/", headers=[("host", "a.example"), ("connection", "close")]))
    c.send(h11.EndOfMessage())
    try:
        c.receive_data(wire)
        c.receive_data(b"")
        status, body = None, b""
        while True:
            e = c.next_event()
            if isinstance(e, h11.Response):
                status = e.status_code
            elif isinstance(e, h11.Data):
                body += bytes(e.data)
            elif isinstance(e, h11.EndOfMessage):
                return (status, body) if not c.trailing_data[0] else None
            elif isinstance(e, h11.ConnectionClosed) or e in (h11.NEED_DATA, h11.PAUSED):
                return None
    except h11.RemoteProtocolError:
        return None


def make(rng):
    body = rng.randbytes(rng.choice([0, 1, 10, 3000]))
    head = b"HTTP/1.1 100 Continue\r\n\r\n" * rng.choice([0, 0, 1, 2])
    head += b"HTTP/1.1 %d %s\r\n" % (rng.choice([200, 404, 500, 302]), rng.choice([b"OK", b"Not Found", b""]))
    for _ in range(rng.randrange(4)):
        head += b"X-Thing: %s\r\n" % rng.choice([b"a", b"", b" b c ", b"\tq"])
    way = rng.randrange(3)
    if way == 0:
        return head + b"Content-Length: %d\r\n\r\n" % len(body) + body, body
    if way == 1:
        head, left = head + b"Transfer-Encoding: chunked\r\n\r\n", body
        while left:
            n = rng.randrange(1, len(left) + 1)
            head += b"%x\r\n" % n + left[:n] + b"\r\n"
            left = left[n:]
        return head + b"0\r\n\r\n", body
    return head + b"\r\n" + body, body


def main():
    parts, rng = Parts(sys.argv[1]), random.Random(4)
    for _ in range(300):
        wire, body = make(rng)
        a, why, _ = ours(parts, wire, rng)
        assert a == theirs(wire) and a[1] == body, (wire[:300], a, why)
        if b"Content-Length" in wire or b"chunked" in wire:
            cut = wire[:rng.randrange(len(wire))]
            assert ours(parts, cut, rng)[0] is None, cut
    print("300 answers read as h11 reads them; none that was cut short is believed")

    stricter = {}
    for _ in range(3000):
        wire = bytearray(make(rng)[0])
        for _ in range(rng.randrange(1, 3)):
            at = rng.randrange(min(len(wire), 200))
            wire[at:at + rng.randrange(2)] = rng.choice([b"\r", b"\n", b" ", b":", b"0", b"1", b"a", b"\0", b"", b",", b"\t", b"-", b"\r\n"])
        a, why, _ = ours(parts, bytes(wire), rng)
        b = theirs(bytes(wire))
        if a is None and b is not None:
            stricter[why] = stricter.get(why, 0) + 1
        elif a is not None:
            assert a == b, (bytes(wire[:300]), a, b)
    print("3000 damaged answers: whatever is read, h11 reads the same. Refused here though h11 reads them:", stricter)

    ok = b"HTTP/1.1 200 OK\r\n"
    for what, wire in {
        "both lengths": ok + b"Content-Length: 5\r\nTransfer-Encoding: chunked\r\n\r\n0\r\n\r\n",
        "two lengths": ok + b"Content-Length: 5\r\nContent-Length: 5\r\n\r\nhello",
        "a signed length": ok + b"Content-Length: +5\r\n\r\nhello",
        "a list of lengths": ok + b"Content-Length: 5, 5\r\n\r\nhello",
        "a space before the colon": ok + b"Content-Length : 5\r\n\r\nhello",
        "a folded header": ok + b"X-A: b\r\n c\r\nContent-Length: 5\r\n\r\nhello",
        "bare line ends": ok.replace(b"\r", b"") + b"Content-Length: 5\n\nhello",
        "chunked twice": ok + b"Transfer-Encoding: chunked, chunked\r\n\r\n0\r\n\r\n",
        "something else chunked": ok + b"Transfer-Encoding: gzip, chunked\r\n\r\n0\r\n\r\n",
        "a piece with more to say": ok + b"Transfer-Encoding: chunked\r\n\r\n5;x=y\r\nhello\r\n0\r\n\r\n",
        "a piece of 0x5": ok + b"Transfer-Encoding: chunked\r\n\r\n0x5\r\nhello\r\n0\r\n\r\n",
        "a huge piece": ok + b"Transfer-Encoding: chunked\r\n\r\nffffffffffffffff\r\nhello",
        "more after the end": ok + b"Content-Length: 5\r\n\r\nhelloHTTP/1.1 200 OK\r\n\r\n",
        "another language": b"HTTP/1.1 101 Switching Protocols\r\nUpgrade: x\r\n\r\nhello",
        "an old version": b"HTTP/1.0 200 OK\r\n\r\nhello",
        "too many before the answer": b"HTTP/1.1 100 Continue\r\n\r\n" * 9 + ok + b"\r\nx",
        "too many headers": ok + b"a: b\r\n" * 129 + b"\r\nx",
        "too long a line": ok + b"a: " + b"b" * 17000 + b"\r\n\r\nx",
        "longer than allowed": ok + b"Content-Length: 1048577\r\n\r\n",
    }.items():
        got, why, _ = ours(parts, wire, rng)
        assert got is None, (what, got)
        print(f"  {what}: {why}")
    assert ours(parts, ok + b"Content-Length: 5\r\n\r\n", rng, bare=True)[0] == (200, b"")

    q = parts("q", b"POST", b"a.example", b"/x?y=1", b"body", b"content-type", b"text/plain")[0]
    c = h11.Connection(h11.SERVER)
    c.receive_data(q)
    e = c.next_event()
    assert e.method == b"POST" and e.target == b"/x?y=1" and dict(e.headers)[b"content-length"] == b"4" and dict(e.headers)[b"content-type"] == b"text/plain"
    assert bytes(c.next_event().data) == b"body"
    for bad in ((b"GET", b"a.example", b"/x y", b""), (b"GET", b"a.example", b"/\r\nx: y", b""), (b"GET", b"a.example\r\n", b"/", b""), (b"GET", b"a.example", b"x", b""),
                (b"get", b"a.example", b"/", b""), (b"GET", b"a.example", b"/", b"body"), (b"GET", b"a.example", b"/", b"", b"host", b"b"),
                (b"GET", b"a.example", b"/", b"", b"x", b"a\r\nb: c"), (b"GET", b"a.example", b"/", b"", b"x y", b"a"), (b"GET", b"a.example", b"/", b"", b"x", b"a\0")):
        assert parts("q", *bad) == [None], bad
    print("Requests are what h11 reads; ten that would say more than they should are not written")


main()
