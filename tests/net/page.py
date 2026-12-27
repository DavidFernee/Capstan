"""Whole pages through lib/net/https.cap, from an HTTPS server run here on Python's ssl.

    python3 tests/net/page.py PAGE

PAGE is tests/net/page.cap built with the library and --net-ipv4 (a loopback address is all it may reach).
Needs Python's cryptography.
"""

import os
import random
import socket
import ssl
import subprocess
import sys
import tempfile
import threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cryptography.hazmat.primitives import serialization  # noqa: E402
from tls import HOST, NOW, Holder, pem  # noqa: E402


def serve(context, answer, shut):
    """One connection: hears a request, gives `answer` as it is, and closes as `shut` says."""
    s = socket.create_server(("127.0.0.1", 0))
    heard = []

    def one():
        line, _ = s.accept()
        try:
            t = context.wrap_socket(line, server_side=True)
            got = b""
            while b"\r\n\r\n" not in got:
                got += t.recv(65536)
            head, body = got.split(b"\r\n\r\n", 1)
            for h in head.split(b"\r\n"):
                if h.lower().startswith(b"content-length:"):
                    while len(body) < int(h.split(b":")[1]):
                        body += t.recv(65536)
            heard.append(head + b"\r\n\r\n" + body)
            t.sendall(answer)
            if shut == "well":
                try:
                    t.unwrap()
                except OSError:
                    pass
            t.close()
        except (OSError, ssl.SSLError):
            pass
        line.close()
        s.close()

    job = threading.Thread(target=one, daemon=True)
    job.start()
    return s.getsockname()[1], heard, job


def main():
    program = sys.argv[1]
    root = Holder("Root")
    good, other = Holder("ship", root, issues=False), Holder("ship", root, issues=False, names=["other.example.net"])
    contexts = []
    with tempfile.TemporaryDirectory() as d:
        for h in (good, other):
            certs, key = os.path.join(d, "c"), os.path.join(d, "k")
            open(certs, "wb").write(pem([h]))
            open(key, "wb").write(h.key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
            c = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            c.load_cert_chain(certs, key)
            c.set_ecdh_curve("secp384r1")
            contexts.append(c)
    _, curve, point, until = root.root()
    now = str(int(NOW.timestamp()))
    big = random.Random(3).randbytes(200000)
    pieces = b"".join(b"%x\r\n%s\r\n" % (len(big[i:i + 7777]), big[i:i + 7777]) for i in range(0, len(big), 7777)) + b"0\r\n\r\n"
    plain = b"HTTP/1.1 200 OK\r\nContent-Length: 5\r\n\r\nahoy\n"

    def ask(what, answer, want, body=b"", which=0, most=1048576, shut="well", said=b""):
        port, heard, job = serve(contexts[which], answer, shut)
        r = subprocess.run([program, f"127.0.0.1:{port}", now, HOST, "/log?day=1", str(int.from_bytes(curve, "big")), point.hex(),
                            str(int.from_bytes(until, "big")), str(most), said.decode()], capture_output=True, text=True, timeout=30)
        job.join(5)
        lines = r.stdout.split("\n")
        assert r.returncode == 0 and lines[0] == want, (what, r, "wanted", want)
        if not want.startswith("refused"):
            assert bytes(int(n) for n in lines[1].split()) == body, (what, len(body), lines[1][:80])
            head = heard[0].split(b"\r\n")
            assert head[0] == (b"POST" if said else b"GET") + b" /log?day=1 HTTP/1.1", head
            assert [h.split(b":", 1)[1].strip() for h in head if h.lower().startswith(b"host:")] == [HOST.encode()], head
            assert b"x-from: capstan" in head and heard[0].endswith(b"\r\n\r\n" + said), head
        print(f"  {what}: {want}")

    ask("a page", plain, "200", b"ahoy\n")
    ask("something sent", plain, "200", b"ahoy\n", said=b"a letter " * 3000)
    ask("200,000 bytes", b"HTTP/1.1 200 OK\r\nContent-Length: 200000\r\n\r\n" + big, "200", big)
    ask("200,000 bytes in pieces", b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n" + pieces, "200", big)
    ask("until the line closes", b"HTTP/1.1 404 Not Found\r\n\r\n" + big, "404", big)
    ask("more than was allowed", b"HTTP/1.1 200 OK\r\nContent-Length: 200000\r\n\r\n" + big, "refused: longer than allowed", most=199999)
    ask("cut short", b"HTTP/1.1 200 OK\r\nContent-Length: 9\r\n\r\nahoy\n", "refused: cut short")
    ask("cut short, and no goodbye", b"HTTP/1.1 200 OK\r\n\r\nahoy\n", "refused: cut short", shut="badly")
    ask("another site's certificate", plain, "refused: a certificate for another name", which=1)
    print("https.cap: 5 pages as sent, 4 wrong ones refused")


if __name__ == "__main__":
    main()
