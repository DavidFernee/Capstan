"""Topsail's request reader: what it lets through, and every kind of request it refuses.

    python3 -I tests/topsail/request.py PARTS

PARTS is tests/topsail/parts.cap built with tests/net/calls.cap and lib/topsail/request.cap.
"""

import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ask import Parts, num, read  # noqa: E402

H = b"Host: a.example\r\n"


def get(path, more=b""):
    return b"GET " + path + b" HTTP/1.1\r\n" + H + more + b"\r\n"


def post(body, more=None):
    return b"POST /x HTTP/1.1\r\n" + H + (b"Content-Length: %d\r\n" % len(body) if more is None else more) + b"\r\n" + body


LET_THROUGH = {
    "the front page": (get(b"/"), (b"GET", [], b"")),
    "a path": (get(b"/doc/7"), (b"GET", [b"doc", b"7"], b"")),
    "a name with an accent": (get(b"/caf%C3%A9/a%20b"), (b"GET", [b"caf\xc3\xa9", b"a b"], b"")),
    "dots inside a name": (get(b"/.well-known/a..b/..."), (b"GET", [b".well-known", b"a..b", b"..."], b"")),
    "a + in a path": (get(b"/a+b"), (b"GET", [b"a+b"], b"")),
    "an empty question": (get(b"/x?"), (b"GET", [b"x"], b"")),
    "a body": (post(b"ahoy\n"), (b"POST", [b"x"], b"ahoy\n")),
    "a body that looks like a request": (post(get(b"/admin")), (b"POST", [b"x"], get(b"/admin"))),
    "a body of nothing": (post(b""), (b"POST", [b"x"], b"")),
    "a host in capitals": (get(b"/x").replace(b"a.example", b"A.Example"), (b"GET", [b"x"], b"")),
    "a host with its port": (get(b"/x").replace(b"a.example", b"localhost:8443"), (b"GET", [b"x"], b"")),
    "no body to delete": (get(b"/x").replace(b"GET", b"DELETE"), (b"DELETE", [b"x"], b"")),
}

REFUSED = {
    # where one request ends and the next begins (CWE-444)
    "both ways to say a length": (post(b"0\r\n\r\n", b"Content-Length: 5\r\nTransfer-Encoding: chunked\r\n"), 411),
    "in pieces": (post(b"0\r\n\r\n", b"Transfer-Encoding: chunked\r\n"), 411),
    "in pieces, hidden by a tab": (post(b"0\r\n\r\n", b"Content-Length: 5\r\nTransfer-Encoding:\tchunked\r\n"), 411),
    "in pieces, misspelt": (post(b"0\r\n\r\n", b"Content-Length: 5\r\nTransfer-Encoding: xchunked\r\n"), 411),
    "in pieces, with a space before the colon": (post(b"0\r\n\r\n", b"Content-Length: 5\r\nTransfer-Encoding : chunked\r\n"), 400),
    "two lengths": (post(b"hello", b"Content-Length: 5\r\nContent-Length: 6\r\n"), 400),
    "one length twice": (post(b"hello", b"Content-Length: 5\r\nContent-Length: 5\r\n"), 400),
    "a list of lengths": (post(b"hello", b"Content-Length: 5, 5\r\n"), 400),
    "a signed length": (post(b"hello", b"Content-Length: +5\r\n"), 400),
    "a length below nothing": (post(b"hello", b"Content-Length: -5\r\n"), 400),
    "a length with a 0 before it": (post(b"hello", b"Content-Length: 05\r\n"), 400),
    "a length in hex": (post(b"hello", b"Content-Length: 0x5\r\n"), 400),
    "a length of no digits": (post(b"hello", b"Content-Length:\r\n"), 400),
    "a length past any number": (post(b"hello", b"Content-Length: 18446744073709551621\r\n"), 400),
    "a length just too long": (post(b"", b"Content-Length: 1048577\r\n"), 413),
    "no length": (post(b"hello", b""), 411),
    "a body where none belongs": (get(b"/x", b"Content-Length: 5\r\n") + b"hello", 400),
    "a length where no body belongs": (get(b"/x", b"Content-Length: 0\r\n"), 400),
    "a promise of more headers": (post(b"hello", b"Content-Length: 5\r\nTrailer: host\r\n"), 411),
    "a second request behind the first": (get(b"/x") + get(b"/admin"), 400),
    "a second request behind a body": (post(b"hello") + get(b"/admin"), 400),
    "bare line ends": (get(b"/x").replace(b"\r", b""), 400),
    "one bare line end": (get(b"/x", b"A: b\nC: d\r\n"), 400),
    "a carriage return inside a line": (get(b"/x", b"A: b\rC: d\r\n"), 400),
    "a folded header": (get(b"/x", b"A: b\r\n c: d\r\n"), 400),
    "an empty line first": (b"\r\n" + get(b"/x"), 400),
    # what the path is (CWE-22, 41, 172, 180)
    "up a folder": (get(b"/a/../b"), 400),
    "up a folder, said with %": (get(b"/a/%2e%2e/b"), 400),
    "up a folder, half said with %": (get(b"/a/.%2E/b"), 400),
    "said with % twice": (get(b"/a/%252e%252e/b"), 400),
    "a / said with %": (get(b"/a%2fb"), 400),
    "a \\": (get(b"/a\\b"), 400),
    "a \\ said with %": (get(b"/a%5Cb"), 400),
    "the end of a text said with %": (get(b"/a%00.png"), 400),
    "a letter said with %": (get(b"/%61dmin"), 400),
    "here": (get(b"/a/./b"), 400),
    "an empty name": (get(b"/a//b"), 400),
    "two / first": (get(b"//b.example/x"), 400),
    "a / at the end": (get(b"/a/"), 400),
    "a ;": (get(b"/a;b=c/d"), 400),
    "a # ": (get(b"/a#b"), 400),
    "a longer form of /": (get(b"/a%C0%AFb"), 400),
    "a still longer form of /": (get(b"/a%E0%80%AFb"), 400),
    "the longest form of /": (get(b"/a%F0%80%80%AFb"), 400),
    "a character past the last": (get(b"/a%F4%90%80%80b"), 400),
    "a character that rubs out": (get(b"/a%7F"), 400),
    "half of a character": (get(b"/a%C3"), 400),
    "half of a pair": (get(b"/a%ED%A0%80"), 400),
    "a % and nothing": (get(b"/a%"), 400),
    "a % and one digit": (get(b"/a%2"), 400),
    "a % and no digits": (get(b"/a%zz"), 400),
    "too many names": (get(b"/a" * 33), 400),
    "a whole address": (get(b"http://a.example/x"), 400),
    "a star": (get(b"*"), 400),
    # fields (CWE-235)
    "a field twice": (get(b"/x?a=1&a=2"), 400),
    "a field twice, once said with %": (get(b"/x?a=1&%61=2"), 400),
    "a field with no value": (get(b"/x?a"), 400),
    "a field with no name": (get(b"/x?=a"), 400),
    "nothing between two &": (get(b"/x?a=1&&b=2"), 400),
    "a ; between fields": (get(b"/x?a=1;b=2"), 400),
    "the end of a text in a field": (get(b"/x?a=%00"), 400),
    "too many fields": (get(b"/x?" + b"&".join(b"a%d=1" % i for i in range(65))), 400),
    # who it is for, and in what language (CWE-644, 350)
    "another host": (get(b"/x").replace(b"a.example", b"b.example"), 421),
    "a host with another behind it": (get(b"/x").replace(b"a.example", b"a.example, b.example"), 421),
    "a host with a name before it": (get(b"/x").replace(b"a.example", b"me@a.example"), 421),
    "no host": (b"GET /x HTTP/1.1\r\n\r\n", 400),
    "two hosts": (get(b"/x", b"Host: b.example\r\n"), 400),
    "an old version": (get(b"/x").replace(b"1.1", b"1.0"), 505),
    "a newer version": (b"PRI * HTTP/2.0\r\n\r\nSM\r\n\r\n", 505),
    "another way": (get(b"/x").replace(b"GET", b"TRACE"), 501),
    "a way in small letters": (get(b"/x").replace(b"GET", b"get"), 501),
    "a tunnel": (b"CONNECT b.example:443 HTTP/1.1\r\n" + H + b"\r\n", 501),
    "another language": (get(b"/x", b"Upgrade: h2c\r\n"), 400),
    "another language, by the line": (get(b"/x", b"Connection: upgrade\r\n"), 400),
    "a header taken out on the way": (get(b"/x", b"Connection: close, x-user\r\n"), 400),
    "a question before the body": (post(b"hello", b"Content-Length: 5\r\nExpect: 100-continue\r\n"), 417),
    "a packed body": (post(b"hello", b"Content-Length: 5\r\nContent-Encoding: gzip\r\n"), 415),
    # headers
    "a header twice": (get(b"/x", b"X-User: a\r\nx-user: b\r\n"), 400),
    "a _ in a header's name": (get(b"/x", b"X_User: a\r\n"), 400),
    "a header with no name": (get(b"/x", b": a\r\n"), 400),
    "a header with no colon": (get(b"/x", b"abc\r\n"), 400),
    "the end of a text in a header": (get(b"/x", b"A: b\0c\r\n"), 400),
    "a byte past the letters": (get(b"/x", b"A: b\xe9\r\n"), 400),
    "too many headers": (get(b"/x", b"".join(b"a%d: b\r\n" % i for i in range(64))), 431),
    "too long a header": (get(b"/x", b"A: " + b"b" * 8200 + b"\r\n"), 431),
    "too long a head": (get(b"/x", b"".join(b"a%d: %s\r\n" % (i, b"b" * 8000) for i in range(5))), 431),
    "too long a path": (get(b"/" + b"a" * 8200), 414),
    # the first line
    "two spaces": (get(b"/x").replace(b"GET ", b"GET  "), 400),
    "a tab for a space": (get(b"/x").replace(b"GET ", b"GET\t"), 400),
    "more behind the version": (get(b"/x").replace(b"1.1\r", b"1.1 x\r"), 400),
    "something that is not a request": (b"\x16\x03\x01\x02\x00\x01\x00\x01\xfc\x03\x03\r\n", 400),
    "nothing": (b"", 408),
    "cut short in a line": (get(b"/x")[:20], 408),
    "cut short before the end of the head": (get(b"/x")[:-2], 408),
    "cut short in the body": (post(b"hello")[:-1], 408),
}


def main():
    parts, rng = Parts(sys.argv[1]), random.Random(1)
    for what, (wire, (way, path, body)) in LET_THROUGH.items():
        for how in (None, rng, rng):
            got = read(parts, wire, how)
            assert len(got) == 5 and (got[0], got[1], got[4]) == (way, path, body), (what, got)
    for what, (wire, code) in REFUSED.items():
        for how in (None, rng, rng):
            got = read(parts, wire, how)
            assert got[0] == code, (what, got, "wanted", code)
        if "-v" in sys.argv:
            print(f"  {what}: {got[0]} {got[1]}")

    got = read(parts, get(b"/x?a=1+2%2B3&b=&c%20d=%C3%A9%0D%0A&e=f=g&h=%25", b"X-User:  a b \t\r\nCookie: k=v\r\n"), rng,
               fields=(b"a", b"b", b"c d", b"e", b"h", b"z"), headers=(b"x-user", b"host", b"cookie", b"X-User", b"z"))
    assert got[2] == {b"a": b"1 2+3", b"b": b"", b"c d": b"\xc3\xa9\r\n", b"e": b"f=g", b"h": b"%", b"z": None}, got
    assert got[3] == {b"x-user": b"a b", b"host": b"a.example", b"cookie": b"k=v", b"X-User": None, b"z": None}, got

    # The longest body allowed, and one byte more, with the largest limit there can be.
    top = 1 << 24
    assert read(parts, post(b"a" * 2000), most=2000)[4] == b"a" * 2000
    assert read(parts, post(b"a" * 2001), most=2000)[0] == 413
    assert read(parts, post(b"", b"Content-Length: %d\r\n" % top), most=top)[0] == 408
    for n in (top + 1, 10 * top, 10**15):
        assert read(parts, post(b"", b"Content-Length: %d\r\n" % n), most=top)[0] == 413, n
    for hosts, most in (((), 5), ((b"A.example",), 5), ((b"",), 5), ((b"a b",), 5), ((b"a/b",), 5), ((b"a",) * 17, 5), ((b"a",), top + 1)):
        assert parts("o", num(most), *hosts) == [0], (hosts, most)
    print(f"Topsail's requests: {len(LET_THROUGH)} kinds let through as they were sent, {len(REFUSED)} kinds refused, whole and in pieces")


main()
