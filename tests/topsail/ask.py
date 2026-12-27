"""Asks tests/topsail/parts.cap what Topsail makes of a request."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../net"))
from calls import Parts, num  # noqa: E402

HOST = b"a.example"


def read(parts, wire, rng=None, fields=(), headers=(), **more):
    """The way, the names of the path, the fields and headers asked about, and the body; or (code, why)."""
    assert parts("o", num(more.get("most", 1 << 20)), *more.get("hosts", (HOST, b"localhost:8443"))) == [1]
    at = 0
    while at < len(wire):
        n = rng.choice([1, 2, 7, 100, len(wire)]) if rng else len(wire)
        parts("b", wire[at:at + n])
        at += n
        if not parts("w")[0]:
            assert parts("r") == [0], "given before it was whole"
    s = parts("w")
    if not s[0]:
        parts("c")
        s = parts("w")
        assert s[:2] == [0, 1] and 400 <= s[2] <= 505 and parts("r") == [0], s
        return s[2], " ".join(str(w) for w in s[3:])
    assert parts("r") == [1]
    p = parts("p")
    assert p[:2] == [0, b""] and p[-2:] == [0, b""] and all(p[2:-2:2]), p
    got = (parts("m")[0], p[3:-2:2], {n: _one(parts("f", n)) for n in fields}, {n: _one(parts("g", n)) for n in headers}, parts("d")[0])
    return got


def _one(found):
    return found[1] if found[0] else None

