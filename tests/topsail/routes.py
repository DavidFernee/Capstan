"""The routes of tests/topsail/routes.cap, run on whole requests.

    python3 -I tests/topsail/routes.py ROUTES

ROUTES is tests/topsail/routes.cap built with tests/net/calls.cap and lib/topsail/*.cap.
"""

import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../net"))
from calls import Parts  # noqa: E402


def main():
    parts = Parts(sys.argv[1])

    def ask(path, who=b"", way=b"GET"):
        """(how many handlers ran, the number, the headers, the body)"""
        said = parts("q", way + b" " + path + b" HTTP/1.1\r\nHost: a.example\r\n" + (b"X-Who: " + who + b"\r\n" if who else b"") + b"\r\n")
        head, body = said[-1].split(b"\r\n\r\n", 1)
        return said.count("ran"), int(head.split(b" ")[1]), head, body

    ran, code, _, body = ask(b"/")
    assert (ran, code) == (1, 200) and b"Welcome." in body
    ran, code, head, body = ask(b"/note/ada", b"ada")
    assert (ran, code) == (1, 200) and b"<p>ada, for ada</p>" in body and b"text/html" in head
    ran, code, head, body = ask(b"/note/ada/data", b"ada")
    assert (ran, code, body) == (1, 200, b'"ada"') and b"application/json" in head
    ran, code, head, _ = ask(b"/go/ada")
    assert (ran, code) == (1, 303) and re.search(rb"\r\nlocation: /note/ada\r\n", head)

    # Refused by the policy, not found by the loader, and no such page: one answer, to the byte, and no handler ran.
    nothing = ask(b"/no/such/page")
    assert nothing[:2] == (0, 404)
    for path, who in ((b"/note/ada", b"bob"), (b"/note/ada", b""), (b"/note/ada/data", b"bob"), (b"/note/lost", b"lost"), (b"/go/nowhere", b""),
                      (b"/note", b"ada"), (b"/note/ada/other", b"ada"), (b"/note/ada/data/more", b"ada"),
                      (b"/Note/ada", b"ada"), (b"/note/ada/DATA", b"ada"), (b"/note/ada/dat", b"ada"), (b"/note/ada/data1", b"ada"),
                      (b"/%7Bname%7D", b"ada")):
        assert ask(path, who) == nothing, (path, who)
    assert ask(b"/note/%FF", b"ada")[:2] == (0, 400)
    # The ways that change something reach no route. HEAD is GET without the body.
    for way in (b"DELETE", b"OPTIONS"):
        assert ask(b"/note/ada", b"ada", way)[:2] in ((0, 404), (0, 501), (0, 400)), way
    ran, code, head, body = ask(b"/note/ada", b"ada", b"HEAD")
    assert (ran, code, body) == (1, 200, b"") and head == ask(b"/note/ada", b"ada")[2]
    assert ask(b"/note/ada", b"bob", b"HEAD")[2:] == (nothing[2], b"")
    print("Topsail's routes: each request reaches its own route, and a visitor who is refused can't tell it from a page that isn't there")


main()
