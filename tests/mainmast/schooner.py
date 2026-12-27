#!/usr/bin/env python3
"""Mainmast's two windows open pages over Schooner's network: python3 -I tests/mainmast/schooner.py ROOT CAPSTANC PAGE_HERE [QEMU]

This builds kernel/mainmast_test_image.cap and boots it on the ARM board, whose network card is wired to this program. The router, the
directory of names, TCP and the board are tests/helm/internet.py's; the sites are here, with TLS from Python's ssl. Nothing leaves this
machine: the names of real endings, such as gov.au, are answered by this test. PAGE_HERE is tests/mainmast/page_here.cap built for this machine.
  - A page with its style sheet and pictures comes out of the network exactly as it does from a folder here: the same depth, links and dots.
  - Another site's pictures and scripts are never asked for, and nothing is sent about who asks.
  - The ordinary window opens the trusted list and no more; the untrusted one the site approved for its start, never a trusted one.
  - A site that says "go there instead" is followed only to where the window may go, always over https, and only so often.
  - What is not a page, is too long, or has another's certificate isn't shown; a page made to hurt is, and the next one opens after it.
  - A page that needs more memory than the start plan gives a window ends that window alone.
"""
import os
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(os.path.dirname(HERE), "helm"), HERE]
import internet  # noqa: E402
from board import Board, run  # noqa: E402
from hostile import P as HURTS, png  # noqa: E402

SITES = os.path.join(HERE, "..", "..", "examples", "shroud", "schooner", "pilot", "sites")
SHROUD = ["shroud/" + n for n in ("geom", "path", "color", "raster", "png", "ttf", "text", "theme", "view", "layout", "paint", "a11y", "ui")]
ENGINE = ["halyard/" + n for n in ("picture", "inflate", "png_read", "jpeg_read", "gif_read", "still")] + [
    "mainmast/" + n for n in ("names", "entities", "html", "tree", "foreign", "css", "style", "values", "ours", "flow", "address", "pictures", "page", "trusted")]
MAINMAST = SHROUD + ["std/text"] + ENGINE
FACES = ["Sans", "Bold", "Serif", "SerifBold", "Italic", "Mono"]
HOSTS = ["www.harbour.gov.au", "news.bbc.co.uk", "one.example", "two.example", "impostor.gov.au"]
SHUT = "shut.example"
STARTS = 3                                  # of the machine, for the ordinary window's addresses


def kept(*path):
    with open(os.path.join(SITES, *path), "rb") as f:
        return f.read()


def hurt(name, most):
    b = HURTS[name]
    return (b if isinstance(b, bytes) else b.encode("utf-8", "surrogatepass"))[:most]


BAY = kept("tides.example", "bay.page") + b'''<p><img src="breakwater.jpg" width="300"> <img src="https://pictures.example/a.png">
<img src="/moved.png"> <img src="//one.example/b.png"><script src="/c.js"></script><link rel="stylesheet" href="https://pictures.example/d.css">'''
PLAIN = b"<!doctype html><title>Plain</title><h1>Plain words</h1><p>And a <a href=/>way back</a>."
HTML, OTHER = "text/html; charset=utf-8", "application/octet-stream"
# host and path: what the site says. A move is its status and where to.
SAYS = {
    ("www.harbour.gov.au", "/"): (HTML, BAY), ("www.harbour.gov.au", "/style.css"): ("text/css", kept("tides.example", "style.css")),
    ("www.harbour.gov.au", "/week.png"): ("image/png", png(136, 30, 2)),
    ("www.harbour.gov.au", "/breakwater.jpg"): ("image/jpeg", kept(HERE, "breakwater-small.jpg")),
    ("www.harbour.gov.au", "/moved.png"): (302, "https://pictures.example/a.png"),
    ("www.harbour.gov.au", "/plain"): ("TEXT/HTML", PLAIN), ("www.harbour.gov.au", "/moved"): (301, "sub/../plain"),
    ("www.harbour.gov.au", "/down"): (307, "http://www.harbour.gov.au/plain"), ("www.harbour.gov.au", "/across"): (308, "//news.bbc.co.uk/plain"),
    ("news.bbc.co.uk", "/plain"): (HTML, PLAIN),
    ("www.harbour.gov.au", "/away"): (302, "https://one.example/"), ("www.harbour.gov.au", "/like"): (302, "https://www.harbour.gov.au.evil.example/"),
    ("www.harbour.gov.au", "/as"): (302, "https://www.harbour.gov.au@one.example/"), ("www.harbour.gov.au", "/number"): (302, "https://2130706433/"),
    ("www.harbour.gov.au", "/script"): (302, "javascript:alert(1)"), ("www.harbour.gov.au", "/port"): (302, "https://www.harbour.gov.au:8443/"),
    ("www.harbour.gov.au", "/nowhere"): (302, None), ("www.harbour.gov.au", "/round"): (302, "/round"),
    ("www.harbour.gov.au", "/file"): (OTHER, PLAIN), ("www.harbour.gov.au", "/no-kind"): (None, PLAIN), ("www.harbour.gov.au", "/words"): ("text/plain", PLAIN),
    ("www.harbour.gov.au", "/like-html"): ("text/htmlx", PLAIN), ("www.harbour.gov.au", "/long"): (HTML, b"<p>" + b"long " * 210000),
    ("www.harbour.gov.au", "/bytes"): (HTML, hurt("not text", 60000)), ("www.harbour.gov.au", "/deep"): (HTML, hurt("deep inline", 60000)),
    ("www.harbour.gov.au", "/table"): (HTML, hurt("spans fight", 30000)), ("www.harbour.gov.au", "/huge"): (HTML, hurt("huge lengths", 60000)),
    ("www.harbour.gov.au", "/hungry"): (HTML, hurt("formatting", 30000)),
    ("one.example", "/"): (HTML, PLAIN), ("one.example", "/to-two"): (302, "https://two.example/"), ("one.example", "/to-list"): (302, "https://www.harbour.gov.au/"),
    ("two.example", "/"): (HTML, PLAIN),
}
H = "https://www.harbour.gov.au"
# What a window says at its end when a page needs more memory than the plan gives it.
STARVED = "mainmast_test_browser.cap:0: runtime check failed: memory limit exceeded (raise it with CAPSTAN_MAX_HEAP) [CWE-400 prevented]"
# What the ordinary window is asked to open, what must come of it, and the page that must then be drawn as it is here.
OPENS = [
    ("www.harbour.gov.au", "200 " + H + "/: brought 3, ", "/"), ("http://www.harbour.gov.au/plain", "200 " + H + "/plain: brought 0, ", "/plain"),
    (H + "/moved", "200 " + H + "/plain: brought 0, ", "/plain"), (H + "/down", "200 " + H + "/plain: brought 0, ", "/plain"),
    (H + "/across", "200 https://news.bbc.co.uk/plain: brought 0, ", "/plain"), (H + "/not-there", "404 " + H + "/not-there: brought 0, ", "/plain"),
    (H + "/away", "it says to go to: https://one.example/", None), (H + "/like", "it says to go to: https://www.harbour.gov.au.evil.example/", None),
    (H + "/as", "a move to nowhere", None), (H + "/number", "a move to nowhere", None), (H + "/script", "a move to nowhere", None), (H + "/port", "a move to nowhere", None),
    (H + "/nowhere", "a move to nowhere", None), (H + "/round", "moved too often", None),
    (H + "/file", "not a page: " + H + "/file", None), (H + "/no-kind", "not a page: " + H + "/no-kind", None), (H + "/words", "not a page: " + H + "/words", None),
    (H + "/like-html", "not a page: " + H + "/like-html", None), (H + "/long", "no answer: longer_than_allowed", None),
    ("https://impostor.gov.au/", "no answer: a_certificate_for_another_name", None), ("https://one.example/", "not for this window: https://one.example/", None),
    ("https://evilgov.au/", "not for this window: https://evilgov.au/", None),
    (H + "/bytes", "200 " + H + "/bytes: brought 0, ", "/bytes"), (H + "/deep", "200 " + H + "/deep: brought 0, ", "/deep"),
    (H + "/table", "200 " + H + "/table: brought 0, ", "/table"), (H + "/huge", "200 " + H + "/huge: brought 0, ", "/huge"),
    (H + "/plain", "200 " + H + "/plain: brought 0, ", "/plain"),
]
# ... and with a third of the memory: a page that is too much ends the window and nothing else.
SHORT = [(H + "/plain", "200 " + H + "/plain: brought 0, ", "/plain"), (H + "/hungry", None, None)]
# The same for each start of the untrusted window. Nobody approves anything for the first; then a person approves one.example, then two.example.
VISITS = [
    [("https://one.example/", "no answer: the_network_has_no_way_to_that", None)],
    [("https://one.example/", "200 https://one.example/: brought 0, ", "/plain"), ("https://one.example/to-two", "it says to go to: https://two.example/", None),
     ("https://one.example/to-list", "it says to go to: " + H + "/", None), ("https://www.one.example/", "not for this window: https://www.one.example/", None),
     (H + "/", "not for this window: " + H + "/", None)],
    [("https://two.example/", "200 https://two.example/: brought 0, ", "/plain"), ("https://one.example/", "not for this window: https://one.example/", None)],
]


class World(internet.World):
    heads = []

    def answer(self, place, request):
        if place == internet.DIRECTORY or b"\r\n\r\n" not in request:
            return super().answer(place, request)
        lines = request.split(b"\r\n\r\n", 1)[0].decode().split("\r\n")
        way, path, _ = lines[0].split(" ")
        fields = dict(line.split(": ", 1) for line in lines[1:])
        self.requests.append((way, fields.pop("host"), path))
        self.heads.append(tuple(sorted(fields)))
        kind, body = SAYS.get(self.requests[-1][1:], ("", b""))
        status, more = "200 OK", ""
        if kind == "":
            status, kind, body = "404 Not Found", HTML, PLAIN
        if isinstance(kind, int):
            status, more, kind, body = "%d Moved" % kind, "location: %s\r\n" % body if body else "", None, b""
        if kind:
            more += "content-type: %s\r\n" % kind
        return ("HTTP/1.1 %s\r\n%scontent-length: %d\r\n\r\n" % (status, more, len(body))).encode() + body, True


def text_of(name, parts):
    """A function that gives text number i, as Capstan."""
    return "export string %s(int i) {\n%s    return \"\";\n}\n" % (name, "".join('    if (i == %d) { return "%s"; }\n' % (i, p) for i, p in enumerate(parts)))


def build(root, capstanc, board, tmp, point, opens, visits):
    with open(os.path.join(tmp, "faces.cap"), "w") as f:
        f.write(text_of("face_hex", [open(os.path.join(root, "lib", "mainmast", "fonts", "Page-%s.ttf" % n), "rb").read().hex() for n in FACES]))
    with open(os.path.join(tmp, "lists.cap"), "w") as f:
        f.write('export string page_list() { return "%s"; }\n' % "\\n".join(a for a, _, _ in opens) + "export int window_pages() { return %d; }\n" % (16384 if opens == SHORT else 49152) + text_of("visit_list", ["\\n".join(a for a, _, _ in v) for v in visits]))
    window = MAINMAST + [os.path.join(tmp, "faces"), os.path.join(root, "tests", "mainmast", "page_sum")]
    programs = {"network_card": [], "network_stack": internet.LIBRARY, "mainmast_test_browser": window, "mainmast_test_desktop": ["std/text"], "mainmast_test_visitor": window}
    return internet.build(root, capstanc, board, tmp, point, programs, "mainmast_test_image", [os.path.join(root, "lib", "mainmast", "trusted.cap"), os.path.join(tmp, "lists.cap")])


def page_here(root, program, tmp):
    """Every page that must be shown, as one line, opened on this machine."""
    folder = os.path.join(tmp, "pages")
    os.mkdir(folder)
    for (host, path), (kind, body) in SAYS.items():
        if host == "www.harbour.gov.au" and isinstance(body, bytes):
            with open(os.path.join(folder, path[1:] or "front"), "wb") as f:
                f.write(body)
    lines = {}
    for path in {p for _, _, p in OPENS + sum(VISITS, []) if p}:
        status, out = run(os.path.join(root, "bin", "capstan-launch"), program, folder, os.path.join(root, "lib", "mainmast", "fonts"), path[1:] or "front")
        if status != 0:
            sys.exit("here: %s: %s" % (path, out[-500:]))
        lines[path] = out.strip()
    return lines


def due(opens):
    """What the sites must be asked for: each address once for each time it is opened, where it moves to, and what the front page brings along."""
    out = []
    for address, line, _ in opens:
        if line is None:
            out.append(("www.harbour.gov.au", "/hungry"))
            continue
        if line.startswith("not for this window") or "certificate" in line or "no_way" in line:
            continue
        host, _, path = address.split("://")[-1].partition("/")
        now = (host, "/" + path)
        out.append(now)
        if path == "round":
            out += [now] * 5
        elif line.startswith("200 ") and line[4:].split(": ")[0] != "https://" + "".join(now):
            out.append(tuple(line[4:].split(": ")[0][8:].split("/")[0:1]) + ("/plain",))
        elif now == ("www.harbour.gov.au", "/"):
            out += [(host, p) for p in ("/style.css", "/week.png", "/breakwater.jpg", "/moved.png")]
    return sorted(out)


def boot(root, capstanc, board, tmp, point, contexts, lines, opens, visits):
    """One start of the machine: what these addresses give in the ordinary window, and these in each start of the untrusted one. Returns what is wrong, what was said and how long it took."""
    os.mkdir(tmp)
    kernel = build(root, capstanc, board, tmp, point, opens, visits)
    began = time.time()
    said, world = internet.start(board, kernel, tmp, contexts)
    took = time.time() - began
    if "browser says" not in said:
        return ["it did not start: " + said[-1500:]], said, took
    said = said.split("\n")

    def wanted(some):
        return ["%d %s%s" % (k, line, lines[page] if page else "") for k, (_, line, page) in enumerate(some) if line]

    def heard(who):
        lead = who + " says "
        return [line[len(lead):] for line in said if line.startswith(lead) and not line.startswith(lead + "took ")]
    problems = []
    for who, want in (("browser", ["let through: 0"] + wanted(opens) + ["that is all" if all(line for _, line, _ in opens) else STARVED]), ("visitor", sum((["left over: 3"] + wanted(v) for v in visits or [[]]), [])),
                      ("desktop", ["approved one.example: 0", "approved two.example: 0"] * (len(visits) > 1) + ["that is all"])):
        got = heard(who)
        problems += ["%s: wanted %r, got %r" % (who, w, g) for w, g in zip(want + [None] * len(got), got + [None] * len(want)) if w != g]
    if "sites in the plan: 170, left out: gov int" not in said:
        problems.append("the plan: %s" % [line for line in said if line.startswith("sites in")])
    if "mainmast image: done" not in said:
        problems.append("it did not end")
    pages = [r for r in world.requests if r[1] != "directory.example"]
    asked = sorted((h, p) for _, h, p in pages)
    if asked != due(opens + sum(visits, [])):
        problems.append("asked for %s, and should have for %s" % (asked, due(opens + sum(visits, []))))
    if not {w for w, _, _ in pages} <= {"GET"} or not set(sum(world.heads, ())) <= {"accept-encoding", "connection"}:
        problems.append("what was said of who asks: %s" % set(world.heads))
    if not set(world.names) <= set(HOSTS):
        problems.append("the directory was asked for %s" % sorted(set(world.names)))
    if world.wrong:
        problems.append("sent, and should not have been: " + ", ".join(world.wrong[:5]))
    return problems, "\n".join(said), took


def main():
    root, capstanc, here = sys.argv[1:4]
    board = Board("arm", *sys.argv[4:])
    board.command[board.command.index("1G")] = "2G"             # programs have what lies above the first 512 MiB, and a window needs 96
    internet.PLACES.clear()
    internet.PLACES.update({h: internet.address(i + 1) for i, h in enumerate(HOSTS + [SHUT])})
    internet.World = World
    # A start of the machine for each part, side by side: the emulator takes some seconds for each connection.
    parts = [(OPENS[i::STARTS], []) for i in range(STARTS)] + [([], VISITS), (SHORT, [])]
    with tempfile.TemporaryDirectory() as tmp:
        point = internet.authority(tmp, "ours")
        contexts = {internet.PLACES[h]: internet.site(tmp, "ours", "elsewhere.gov.au" if h == "impostor.gov.au" else h) for h in HOSTS}
        contexts[internet.DIRECTORY] = internet.site(tmp, "ours", "directory.example")
        lines = page_here(root, here, tmp)
        with ThreadPoolExecutor(4) as pool:
            done = list(pool.map(lambda k: boot(root, capstanc, board, os.path.join(tmp, "start%d" % k), point, contexts, lines, *parts[k]), range(len(parts))))
    for problems, said, took in done:
        print("\n".join([line for line in said.split("\n") if " says took " in line][:40 if problems else 2]))
        if problems:
            print("\n".join(problems) + "\n" + said[-1500:] + "\n%d s" % took)
    if any(problems for problems, _, _ in done):
        return 1
    every = OPENS + SHORT + sum(VISITS, [])
    print("%d pages came through Schooner's network as they are drawn here, %d addresses were turned away with the reason, and nothing was asked of any other site (%d s)" %
          (sum(1 for o in every if o[2]), sum(1 for o in every if o[1] and not o[2]), max(took for _, _, took in done)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
