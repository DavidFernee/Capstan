"""Topsail's answers, read back by Python's own HTTP reader, which shares nothing with ours.

    python3 -I tests/topsail/answer.py PARTS

PARTS is tests/topsail/parts.cap built with tests/net/calls.cap and lib/topsail/{request,answer}.cap.
"""

import http.client
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ask import Parts, num  # noqa: E402

FIXED = {
    "connection": "close",
    "cache-control": "no-store",
    "content-security-policy": "default-src 'none'; img-src 'self'; style-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'",
    "x-content-type-options": "nosniff",
    "referrer-policy": "no-referrer",
    "cross-origin-opener-policy": "same-origin",
    "cross-origin-resource-policy": "same-origin",
    "strict-transport-security": "max-age=63072000",
}
PAGE, DATA = "text/html; charset=utf-8", "application/json"
NASTY = "<script>alert(1)</script>\r\nSet-Cookie: a=b\r\n\r\n\"'&é"


class Wire:
    def __init__(self, sent):
        self.file = io.BytesIO(sent)

    def makefile(self, _mode):
        return self.file


def answer(parts, *what):
    """The number, the words, the headers that aren't on every answer, and the body."""
    code, sent = parts("a", b"GET", *what)
    got = http.client.HTTPResponse(Wire(sent), method="GET")
    got.begin()
    body = got.read()
    names = [n for n, _ in got.getheaders()]
    assert len(set(names)) == len(names) and got.status == code, (names, code)
    headers = dict(got.getheaders())
    for name, value in FIXED.items():
        assert headers.pop(name) == value, name
    length = int(headers.pop("content-length"))
    # What follows the head is the body, all of it and nothing more; HEAD gets the same head alone.
    head = parts("a", b"HEAD", *what)[1]
    assert head.endswith(b"\r\n\r\n") and head.count(b"\r\n\r\n") == 1 and sent == head + body and length == len(body)
    return code, got.reason, headers, body


def main():
    parts = Parts(sys.argv[1])
    code, words, headers, body = answer(parts, b"p", NASTY.encode())
    assert (code, words, headers) == (200, "OK", {"content-type": PAGE})
    assert b"<script" not in body and b"&lt;script&gt;" in body and "é".encode() in body, body
    code, words, headers, body = answer(parts, b"j", NASTY.encode())
    assert (code, words, headers) == (200, "OK", {"content-type": DATA}) and json.loads(body) == NASTY
    big = answer(parts, b"p", b"a" * 1000000)
    assert big[0] == 200 and len(big[3]) > 1000000

    missing = answer(parts, b"n")
    assert missing[:3] == (404, "Not Found", {"content-type": PAGE}) and missing == answer(parts, b"r", num(404))
    pages = set()
    for number, said in {400: "Bad Request", 408: "Request Timeout", 411: "Length Required", 413: "Content Too Large", 414: "URI Too Long",
                         415: "Unsupported Media Type", 417: "Expectation Failed", 421: "Misdirected Request",
                         431: "Request Header Fields Too Large", 500: "Internal Server Error", 501: "Not Implemented",
                         505: "HTTP Version Not Supported"}.items():
        code, words, headers, body = answer(parts, b"r", num(number))
        assert (code, words, headers) == (number, said, {"content-type": PAGE})
        pages.add(body)
    assert len(pages) == 1, "a refusal says more than its number"
    for number in (0, 200, 303, 399, 506, 1 << 40):
        assert answer(parts, b"r", num(number))[0] == 500, number

    places = {
        (): "/",
        (b"doc", b"7"): "/doc/7",
        (b"...", b"-._~", b"aZ09"): "/.../-._~/aZ09",
        (b"evil.example",): "/evil.example",
        (b"/evil.example",): "/%2Fevil.example",
        (b"\\evil.example",): "/%5Cevil.example",
        (b"https://evil.example",): "/https%3A%2F%2Fevil.example",
        (b"a\r\nSet-Cookie: x=y", b"%2e%2e"): "/a%0D%0ASet-Cookie%3A%20x%3Dy/%252e%252e",
        ("é?a=b#c".encode(),): "/%C3%A9%3Fa%3Db%23c",
        (b"a" * 2666,): "/" + "a" * 2666,
        (b"\xff" * 2666,): "/" + "%FF" * 2666,
        (b"a",) * 32: "/a" * 32,
    }
    for names, place in places.items():
        assert answer(parts, b"g", *names) == (303, "See Other", {"location": place}, b""), names
    # Nowhere: an empty name would make "//", which is another site; the others lead up.
    for names in ((b"",), (b"", b"evil.example"), (b"a", b""), (b".",), (b"..",), (b"a", b"..", b"b"), (b"a" * 2667,), (b"a",) * 33):
        assert answer(parts, b"g", *names)[0] == 500, names
    print(f"Topsail's answers: read back whole by another reader; {len(places)} places to go, none on another site")


main()
