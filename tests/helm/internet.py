#!/usr/bin/env python3
"""From a program to a web site and back: python3 -I tests/helm/internet.py ROOT CAPSTANC [QEMU]

This builds kernel/internet_image.cap and boots it on the ARM board with a network card, whose other end is this test: a router,
a directory of names and some sites, each with TCP written here and TLS from Python's ssl. Nothing leaves this machine.
  - Pages, a letter and a long answer come as the sites sent them, though every 13th frame is lost and wrong ones come between.
  - Of what a site says about its answer, the kind and a new place are handed on, whole or not at all, and no place is ever gone to.
  - A site with another's certificate, with one from an authority nobody knows, one that is cut short, one that is closed, one that
    does not exist and one whose address leads back inside: each gives a reason and no answer.
  - A site that the plan does not give a program is refused, however it is spelled, and nothing goes out for it.
  - A browser opens a site below a listed name. A visitor opens the one site that was approved for its start: not one that is listed, not
    one without approval, not an earlier start's, and nothing of an earlier start's answers is there.
  - Requests that are none are refused, and a program sees nothing of another's.
  - Only IPv6, TCP and port 443 ever leave the machine, only to addresses that the directory gave, and no name is readable but the
    one that TLS itself sends.
"""
import os
import random
import re
import socket
import ssl
import struct
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board import Board, run  # noqa: E402

LIBRARY = ["net/" + n for n in ("wire", "packet", "tcp", "names", "tls_keys", "certificate", "tls", "http", "exchange")] + ["std/text", "seachest/api"]
PROGRAMS = {"network_card": [], "network_stack": LIBRARY, "internet_test_user": ["std/text"], "internet_test_other": ["std/text"],
            "internet_test_browser": ["std/text"], "internet_test_desktop": ["std/text"], "internet_test_visitor": ["std/text"]}
CARD = bytes([0x52, 0x54, 0, 0x12, 0x34, 0x56])
ROUTER = b"\xfe" + b"\xff" * 5
IPV6 = b"\x86\xdd"
OWN = socket.inet_pton(socket.AF_INET6, "2a00:1000::10")
LONGEST = 700                               # seconds


def address(n):
    return socket.inet_pton(socket.AF_INET6, "2a00:1000::1:%x" % n)


DIRECTORY = address(0x53)
PLACES = {"weather.example": address(1), "news.example": address(2), "impostor.example": address(3), "stranger.example": address(4),
          "shut.example": address(5),
          "www.parks.example": address(6), "one.example": address(7), "two.example": address(8), "inside.example": socket.inet_pton(socket.AF_INET6, "fd00::1")}
LONG = random.Random(4).randbytes(120000)


# ---- Certificates ----

def openssl(d, *args):
    done = subprocess.run(["openssl", *args], cwd=d, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if done.returncode != 0:
        sys.exit("openssl: " + done.stderr.decode())
    return done.stdout


def authority(d, name):
    openssl(d, "ecparam", "-name", "secp384r1", "-genkey", "-noout", "-out", name + ".key")
    openssl(d, "req", "-x509", "-new", "-key", name + ".key", "-sha384", "-days", "30", "-subj", "/CN=Root", "-out", name + ".pem",
            "-addext", "keyUsage=critical,keyCertSign")
    return openssl(d, "ec", "-in", name + ".key", "-pubout", "-outform", "DER")[-96:]


def site(d, by, host):
    """A TLS server's settings, with a certificate for host."""
    with open(os.path.join(d, "ext"), "w") as f:
        f.write("basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\nextendedKeyUsage=serverAuth\nsubjectAltName=DNS:%s\n" % host)
    openssl(d, "ecparam", "-name", "secp384r1", "-genkey", "-noout", "-out", "site.key")
    openssl(d, "req", "-new", "-key", "site.key", "-subj", "/CN=site", "-out", "site.csr")
    openssl(d, "x509", "-req", "-in", "site.csr", "-CA", by + ".pem", "-CAkey", by + ".key", "-set_serial", "7", "-sha384", "-days", "20", "-extfile", "ext", "-out", "site.pem")
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_3
    context.load_cert_chain(os.path.join(d, "site.pem"), os.path.join(d, "site.key"))
    context.set_ecdh_curve("secp384r1")
    return context


# ---- Frames ----

def checksum(from_, to, body):
    data = from_ + to + struct.pack(">II", len(body), 6) + body + bytes(len(body) % 2)
    s = sum(struct.unpack(">%dH" % (len(data) // 2), data))
    while s >> 16:
        s = (s & 0xffff) + (s >> 16)
    return ~s & 0xffff


def segment(from_, to, ports, number, answer, flags, data=b""):
    head = struct.pack(">HHIIBBHHH", ports[0], ports[1], number & 0xffffffff, answer & 0xffffffff, 80, flags, 65535, 0, 0)
    s = checksum(from_, to, head + data)
    body = head[:16] + struct.pack(">H", s) + head[18:] + data
    return CARD + ROUTER + IPV6 + struct.pack(">IHBB", 6 << 28, len(body), 6, 60) + from_ + to + body


FIN, SYN, RST, PSH, ACK = 1, 2, 4, 8, 16


class Line:
    """One TCP connection to a site, and what the site says over TLS."""

    def __init__(self, world, place, port, number, context):
        self.world, self.place, self.port = world, place, port
        self.here, self.there = random.getrandbits(32), number + 1      # numbers of the next byte, this side's and the other's
        self.sent, self.wait, self.due = 0, b"", 0          # what is on its way, what is not known to have arrived, when to send again
        self.up, self.ending, self.gone = False, False, False
        self.inn, self.out = ssl.MemoryBIO(), ssl.MemoryBIO()
        self.tls = context.wrap_bio(self.inn, self.out, server_side=True)
        self.shaken, self.request, self.answered = False, b"", False
        self.began = time.time()

    def give(self, flags, data=b"", at=0):
        self.world.send(segment(self.place, OWN, (443, self.port), self.here + at, self.there, flags, data))

    def push(self):
        """Send what waits, from what is on its way on."""
        while self.sent < len(self.wait) and self.sent < 20000:
            piece = self.wait[self.sent:self.sent + 1200]
            self.give(ACK | PSH, piece, self.sent)
            self.sent += len(piece)
        if self.ending and self.sent == len(self.wait):
            self.give(ACK | FIN, b"", self.sent)
        self.due = time.time() + 0.6

    def hear(self, number, answer, flags, data):
        if flags & RST:
            self.gone = True
            return
        if flags & SYN:
            self.give(SYN | ACK, b"", 0)
            return
        if not self.up:
            self.up = True
            self.here += 1
        news = (answer - self.here) & 0xffffffff
        if 0 < news <= len(self.wait) + self.ending:
            self.gone = self.gone or news > len(self.wait)
            self.wait, self.sent = self.wait[news:], max(0, self.sent - news)
            self.here += news
            self.due = time.time() + 0.6
        if number == self.there & 0xffffffff and (data or flags & FIN):
            self.there += len(data) + (flags & FIN)
            self.inn.write(data)
            self.speak()
            self.give(ACK, b"", self.sent)
        elif data:
            self.give(ACK, b"", self.sent)
        if self.wait or self.ending:
            self.push()

    def speak(self):
        try:
            if not self.shaken:
                self.tls.do_handshake()
                self.shaken = True
                self.world.times.append(time.time() - self.began)
            while not self.answered:
                self.request += self.tls.read(65536)
                said, well = self.world.answer(self.place, self.request)
                if said is not None:
                    self.answered = True
                    for i in range(0, len(said), 16384):
                        self.tls.write(said[i:i + 16384])
                    if well:
                        try:
                            self.tls.unwrap()
                        except ssl.SSLWantReadError:
                            pass
                    self.ending = True
        except ssl.SSLWantReadError:
            pass
        except ssl.SSLError:
            self.ending = True
        self.wait += self.out.read()


class World(threading.Thread):
    """The other end of the wire. QEMU sends each frame as one datagram."""

    def __init__(self, here, there, contexts):
        super().__init__(daemon=True)
        self.socket = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        self.socket.bind(here)
        self.socket.settimeout(0.05)
        self.there, self.contexts, self.over = there, contexts, False
        self.lines, self.wrong, self.asked, self.requests, self.names = {}, [], [], [], []
        self.count, self.lost, self.odd, self.times = 0, 0, 0, []
        self.dice = random.Random(17)

    def put(self, frame):
        try:
            self.socket.sendto(frame, self.there)
        except (ConnectionError, FileNotFoundError):
            pass

    def send(self, frame):
        self.count += 1
        if self.count % 13 == 0:
            self.lost += 1
            return
        # Something wrong comes before the right one: a changed bit, another card, a segment that would close the connection or put words in it.
        if self.count % 3 == 0:
            self.odd += 1
            what = self.dice.randrange(5)
            if what == 0:
                at = self.dice.randrange(14, len(frame))
                self.put(frame[:at] + bytes([frame[at] ^ 1 << self.dice.randrange(8)]) + frame[at + 1:])
            ports = struct.unpack(">HH", frame[54:58])
            if what == 1:
                self.put(segment(frame[22:38], OWN, ports, self.dice.getrandbits(32), 0, RST))
            if what == 2:
                self.put(segment(frame[22:38], OWN, ports, self.dice.getrandbits(32), self.dice.getrandbits(32), ACK | PSH, b"believe me"))
            if what == 3:
                self.put(CARD + b"\xfe" + bytes(5) + frame[12:])
            if what == 4:
                self.put(frame[:14] + self.dice.randbytes(self.dice.randrange(50, 200)))
        self.put(frame)

    def answer(self, place, request):
        """What a site says to a request that is whole, and whether it ends well."""
        if b"\r\n\r\n" not in request:
            return None, True
        head, body = request.split(b"\r\n\r\n", 1)
        lines = head.decode().split("\r\n")
        fields = dict(line.split(": ", 1) for line in lines[1:])
        if len(body) < int(fields.get("content-length", 0)):
            return None, True
        way, path, _ = lines[0].split(" ")
        self.requests.append((way, fields["host"], path))

        def page(b, more=""):
            return ("HTTP/1.1 200 OK\r\n%scontent-length: %d\r\n\r\n" % (more, len(b))).encode() + (b"" if way == "HEAD" else b)
        if place == DIRECTORY:
            return page(self.look_up(body), "content-type: application/dns-message\r\n"), True
        if path == "/echo":
            return page(body), True
        if path == "/long":
            return page(LONG), True
        if path == "/cut":
            return b"HTTP/1.1 200 OK\r\n\r\nhalf of it", False
        if path == "/moved":
            return b"HTTP/1.1 302 Found\r\nlocation: http://news.example/own\r\nset-cookie: a=b\r\ncontent-type: text/plain\xff\r\ncontent-length: 0\r\n\r\n", True
        if path == "/moved/far":
            return b"HTTP/1.1 308 Moved\r\nlocation: https://weather.example/" + b"a" * 913 + b"\r\ncontent-type: " + b"b" * 128 + b"\r\ncontent-length: 0\r\n\r\n", True
        if path == "/not/moved":
            return page(b"", "location: https://weather.example/\r\n"), True
        if path.startswith("/today"):
            return page((fields["host"] + path).encode(), "content-type: text/html; charset=utf-8\r\n"), True
        return page((fields["host"] + path).encode()), True

    def look_up(self, question):
        at, parts = 12, []
        while question[at]:
            parts.append(question[at + 1:at + 1 + question[at]].decode())
            at += question[at] + 1
        name = ".".join(parts)
        self.names.append(name)
        asked = question[12:at + 5]
        if name not in PLACES:
            return struct.pack(">HHHHHH", 0, 0x8183, 1, 0, 0, 0) + asked
        return struct.pack(">HHHHHH", 0, 0x8180, 1, 1, 0, 0) + asked + b"\xc0\x0c" + struct.pack(">HHIH", 28, 1, 60, 16) + PLACES[name]

    def hear(self, frame):
        if frame[:14] != ROUTER + CARD + IPV6 or frame[20] != 6 or frame[22:38] != OWN:
            self.wrong.append(frame[:54].hex())
            return
        place, body = frame[38:54], frame[54:54 + struct.unpack(">H", frame[18:20])[0]]
        port, to, number, answer, long, flags = struct.unpack(">HHIIBB", body[:14])
        if to != 443 or place not in list(PLACES.values()) + [DIRECTORY] or checksum(OWN, place, body):
            self.wrong.append(frame[:74].hex())
            return
        data = body[long >> 4 << 2:]
        if place == PLACES["shut.example"]:
            self.send(segment(place, OWN, (443, port), 0, number + 1, RST | ACK))
            return
        key = (place, port)
        if key not in self.lines:
            if not flags & SYN:
                return
            self.lines[key] = Line(self, place, port, number, self.contexts[place])
        self.lines[key].hear(number, answer, flags, data)

    def run(self):
        while not self.over:
            try:
                self.hear(self.socket.recv(4096))
            except socket.timeout:
                pass
            for line in self.lines.values():
                if not line.gone and (line.wait or line.ending) and time.time() > line.due:
                    line.sent = 0
                    line.push()


# ---- The image ----

def build(root, capstanc, board, tmp, point, programs=PROGRAMS, image="internet_image", image_files=()):
    """The kernel with its programs. A program is built with these files of lib, or with others by their whole path, without the .cap."""
    runtime = os.path.join(root, "lib", "native", "rt.cap")
    flags = ["--rt", runtime] + board.flags
    table = os.path.join(tmp, "table.cap")
    with open(table, "w") as f:
        f.write('''// Generated by tests/helm/internet.py.
export ByteInt network_date() { return %d; }
export List<NetRoot> network_roots() {
    List<NetRoot> r = new List<NetRoot>();
    r.push(new NetRoot{name: net_hex(bytes("300f310d300b06035504030c04526f6f74")), curve: 384, point: net_hex(bytes("%s")), until: 99991231235959});
    return r;
}
''' % (int(time.time()) + 60, point.hex()))

    def program(name):
        made = os.path.join(tmp, name + ".cap")
        more = [os.path.join(root, "lib", n + ".cap") for n in programs[name]] + ([table] if name == "network_stack" else [])
        return made, run(capstanc, "native", "--program", "-o", made, *flags, os.path.join(root, "kernel", name + ".cap"), *more)
    with ThreadPoolExecutor(4) as pool:
        built = list(pool.map(program, programs))
    kernel = os.path.join(tmp, "internet.elf")
    built.append((kernel, run(capstanc, "native", "--kernel", "-o", kernel, *flags, os.path.join(root, "kernel", image + ".cap"), *image_files, *[made for made, _ in built])))
    for name, (status, out) in built:
        if status != 0:
            sys.exit("building %s: %s" % (os.path.basename(name), out[-3000:]))
    return kernel


def start(board, kernel, tmp, contexts):
    serial, here, there = (os.path.join(tmp, n) for n in ("serial", "here", "there"))
    world = World(here, there, contexts)
    command = board.command + [
        "-monitor", "none", "-serial", "file:" + serial, "-kernel", kernel,
        "-netdev", "dgram,id=wire,local.type=unix,local.path=%s,remote.type=unix,remote.path=%s" % (there, here),
        "-device", "ne2k_pci,netdev=wire,addr=5,mac=" + ":".join("%02x" % b for b in CARD)]
    world.start()
    try:
        done = subprocess.run(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=LONGEST)
        trouble = done.stderr.decode("utf-8", "replace")
    except subprocess.TimeoutExpired:
        trouble = "it never ended"
    world.over = True
    world.join()
    world.socket.close()
    with open(serial, "rb") as f:
        return f.read().decode("utf-8", "replace").replace("\r", "") + trouble, world


def total(b):
    s = 0
    for v in b:
        s = (s * 31 + v) & 0xffffff
    return "200, %d bytes, sum %d" % (len(b), s)


def main():
    root, capstanc = sys.argv[1], sys.argv[2]
    board = Board("arm", *sys.argv[3:])
    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        point = authority(tmp, "ours")
        authority(tmp, "theirs")
        contexts = {DIRECTORY: site(tmp, "ours", "directory.example"), PLACES["weather.example"]: site(tmp, "ours", "weather.example"),
                    PLACES["news.example"]: site(tmp, "ours", "*.news.example,DNS:news.example"), PLACES["impostor.example"]: site(tmp, "ours", "weather.example"),
                    PLACES["stranger.example"]: site(tmp, "theirs", "stranger.example")}
        contexts.update({PLACES[host]: site(tmp, "ours", host) for host in ("www.parks.example", "one.example", "two.example")})
        kernel = build(root, capstanc, board, tmp, point)
        began = time.time()
        said, world = start(board, kernel, tmp, contexts)
        took = time.time() - began
    page = b"weather.example/today?place=here"
    for line in ["stack says network: ready", "user says page: " + total(page), "user says again: " + total(page),
                 "user says again is [text/html; charset=utf-8]", "user says again at []",
                 "user says moved: 302, 0 bytes, sum 0", "user says moved is no good", "user says moved at [http://news.example/own]",
                 "user says moved far: 308, 0 bytes, sum 0", "user says moved far is [%s]" % ("b" * 128), "user says moved far at no good", "user says not moved is []", "user says not moved at []",
                 "user says letter: " + total(bytes(i & 255 for i in range(5000))), "user says head: 200, 0 bytes, sum 0", "user says long: " + total(LONG),
                 "user says too long: nothing, longer than allowed", "user says another's certificate: nothing, a certificate for another name",
                 "user says cut short: nothing, cut short", "user says no such name: nothing, no such name",
                 "user says an address inside: nothing, no public address", "user says not on the list: not taken, 3",
                 "user says a path that is two lines: nothing, a request that cannot be sent", "user says user is done",
                 "other says other saw: 0", "other says other reached: 0", "other says other's spoiled requests taken: 0", "other says other's good one: 0",
                 "other says other's own page: 0, 200, 16", "other says other is done", "browser says browser reached: 0", "browser says browser's page: 0, 200, 23",
                 "desktop says desktop: 0 odd", "visitor says visit: one.example, 200, 17; more 0, left 3", "visitor says visit: two.example, 200, 17; more 0, left 3",
                 "internet image: done"]:
        if line not in said.split("\n"):
            problems.append("not said: " + line)
    visits = [line for line in said.split("\n") if line.startswith("visitor says")]
    if len(visits) != 4 or visits.count("visitor says visit: nothing; more 0, left 3") != 2:
        problems.append("the visitor's starts: %s" % visits)
    for what in ("an unknown authority", "a closed door"):
        if not re.search("^user says %s: nothing, " % what, said, re.M):
            problems.append("not refused: " + what)
    if [r for r in world.requests if r[1] == "news.example"] != [("GET", "news.example", "/own")]:
        problems.append("a move was followed")
    if world.wrong:
        problems.append("sent, and should not have been: " + ", ".join(world.wrong[:5]))
    if set(world.names) != {"weather.example", "news.example", "impostor.example", "stranger.example", "gone.example", "inside.example", "shut.example",
                            "www.parks.example", "one.example", "two.example"}:
        problems.append("the directory was asked for %s" % sorted(set(world.names)))
    if any(host in ("impostor.example", "stranger.example") for _, host, _ in world.requests):
        problems.append("a request went to a site that was not known")
    # A program's last name is remembered: six pages of one site in a row need one question, and each return to it after another one more.
    if world.names.count("weather.example") != 3:
        problems.append("the directory was asked for one name %d times" % world.names.count("weather.example"))
    if problems:
        print("\n".join(problems) + "\n" + said[-3000:] + "\n%s after %d s; %s" % (world.requests, took, world.names))
        return 1
    print("pages, a letter and an answer of %d bytes came right through TLS 1.3 in Schooner, with %d frames lost and %d wrong ones between; 8 requests that must fail gave a reason; "
          "sites off the list and requests that are none were refused; a visitor started afresh four times reached what was approved for each start; and nothing else left the machine (%d s; a TLS handshake took %.1f s here in the middle)" %
          (len(LONG), world.lost, world.odd, took, sorted(world.times)[len(world.times) // 2]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
