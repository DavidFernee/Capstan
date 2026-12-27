"""TLS conversations by lib/net, with servers run here, and with everything that can be wrong.

    python3 tests/net/tls.py TALK [GOPEER]

TALK is tests/net/talk.cap built with the library. The other side is OpenSSL's, and for the key exchange
with ML-KEM-1024 Go's (GOPEER is tests/net/peer/tls built with Go). Needs Python's cryptography.
"""

import datetime
import os
import random
import socket
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from calls import Parts, num  # noqa: E402
from cryptography import x509  # noqa: E402
from cryptography.hazmat.primitives import hashes, serialization  # noqa: E402
from cryptography.hazmat.primitives.asymmetric import ec, rsa  # noqa: E402
from cryptography.x509.oid import ExtendedKeyUsageOID as Use, NameOID  # noqa: E402

HOST = "ship.example.net"
NOW = datetime.datetime(2026, 12, 27, 12, 0, 0)
DAY = datetime.timedelta(days=1)
P256, P384 = ec.SECP256R1, ec.SECP384R1


class Holder:
    """A name and a key, and the certificate that ties them together."""

    def __init__(self, name, by=None, curve=P384, key=None, issues=True, start=NOW - DAY, end=NOW + 30 * DAY, names=(HOST,), below=None,
                 purposes=(Use.SERVER_AUTH,), uses=True, more=(), digest=None, kind=True, version=None):
        self.key = key or ec.generate_private_key(curve())
        self.name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, name)])
        by = by or self
        b = (x509.CertificateBuilder().subject_name(self.name).issuer_name(by.name).public_key(self.key.public_key())
             .serial_number(x509.random_serial_number()).not_valid_before(start).not_valid_after(end))
        if kind:
            b = b.add_extension(x509.BasicConstraints(ca=issues, path_length=below if issues else None), critical=True)
        if uses:
            b = b.add_extension(x509.KeyUsage(not issues, False, False, False, False, issues, issues, False, False), critical=True)
        if purposes:
            b = b.add_extension(x509.ExtendedKeyUsage(purposes), critical=False)
        if not issues and names:
            b = b.add_extension(x509.SubjectAlternativeName([x509.DNSName(n) for n in names]), critical=False)
        for e, must in more:
            b = b.add_extension(e, critical=must)
        if isinstance(by.key, rsa.RSAPrivateKey):
            digest = hashes.SHA256()
        self.cert = b.sign(by.key, digest or (hashes.SHA256() if by.key.curve.name == "secp256r1" else hashes.SHA384()))

    def root(self):
        p = self.key.public_key().public_numbers()
        n = self.key.curve.key_size // 8
        until = int(self.cert.not_valid_after_utc.strftime("%Y%m%d%H%M%S"))
        return self.name.public_bytes(), num(n * 8), p.x.to_bytes(n, "big") + p.y.to_bytes(n, "big"), num(until)


def pem(chain):
    return b"".join(c.cert.public_bytes(serialization.Encoding.PEM) for c in chain)


class Server:
    def __init__(self, chain, extra=(), go=None):
        self.d = tempfile.TemporaryDirectory()
        certs, key = os.path.join(self.d.name, "c.pem"), os.path.join(self.d.name, "k.pem")
        rest = os.path.join(self.d.name, "rest.pem")
        open(certs, "wb").write(pem(chain))
        open(rest, "wb").write(pem(chain[1:]))
        open(key, "wb").write(chain[0].key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
        if go:
            self.p = subprocess.Popen([go, certs, key, *extra], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            self.port = int(self.p.stdout.readline().decode().rsplit(":", 1)[1])
        else:
            with socket.create_server(("127.0.0.1", 0)) as s:
                self.port = s.getsockname()[1]
            cmd = ["openssl", "s_server", "-accept", f"127.0.0.1:{self.port}", "-cert", certs, *(("-cert_chain", rest) if chain[1:] else ()), "-key", key, "-rev", "-quiet",
                   "-alpn", "http/1.1", *(extra or ("-tls1_3", "-curves", "P-384"))]
            self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def join(self):
        for _ in range(200):
            try:
                return socket.create_connection(("127.0.0.1", self.port))
            except OSError:
                time.sleep(0.02)
        raise SystemExit("the server did not start")

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.p.kill()
        self.p.wait()
        self.d.cleanup()


def talk(program, roots, line, say=b"hello\n", want=None, now=NOW, host=HOST, spoil=None, pieces=None):
    """One conversation. Gives what was heard and why it ended ("" when it ended as it should)."""
    t = Parts(program)
    for r in roots:
        t("R", *(r if isinstance(r, tuple) else r.root()))
    t("O", host.encode(), num(int(now.strftime("%Y%m%d%H%M%S"))))
    heard, said, count, over = b"", 0, 0, time.time() + 20
    while time.time() < over:
        out = t("X")
        if out and out[0]:
            try:
                line.sendall(out[0])
            except OSError:
                pass
        s = t("W")
        if s[1]:
            break
        if s[0] and said < len(say):
            if t("Y", say[said:said + 16384]) == [1]:
                said += 16384
            continue
        heard += t("T")[0]
        if s[0] and want is not None and len(heard) >= want:
            want = None
            t("E")
            continue
        try:
            b = line.recv(pieces or 65536)
        except OSError:
            b = b""
        if not b:
            t("C")
            continue
        if spoil:
            b = spoil(count, b)
        count += len(b)
        t("A", b)
    heard += t("T")[0]
    s = t("W")
    t.p.kill()
    line.close()
    assert s[1] == 1, "it never ended"
    assert heard == b"" or s[0] == 0
    return heard, " ".join(str(w) for w in s[3:])


def main():
    program, go = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None
    root = Holder("Root")
    small = Holder("Small root", curve=P256)
    middle = Holder("Middle", root, below=0)
    leaf = Holder("ship", middle, curve=P256, issues=False)
    good = [leaf, middle]
    hello, olleh = b"hello\n", b"olleh\n"

    def try_one(what, chain, want, roots=(root, small), extra=(), **more):
        with Server(chain, extra) as s:
            heard, why = talk(program, roots, s.join(), hello, len(olleh), **more)
        assert why == want and heard == (olleh if want == "" else b""), (what, heard, why, "wanted", want)
        print(f"  {what}: {why or 'heard'}")

    print("Right:")
    try_one("P-384, three certificates", good, "")
    try_one("a byte at a time", good, "", pieces=1)
    try_one("P-256", good, "", extra=("-tls1_3", "-curves", "P-256"))
    try_one("a P-256 root, straight", [Holder("x", small, issues=False)], "")
    try_one("a star for the first part", [Holder("x", root, issues=False, names=["other.org", "*.example.net"])], "")
    try_one("the root sent too", good + [root], "")
    if go:
        for group in ("4589", "24", "23"):
            say = random.Random(5).randbytes(300000)
            with Server(good, (group,), go) as s:
                began = time.time()
                heard, why = talk(program, [root], s.join(), say, len(say))
            assert heard == say and why == "", (group, len(heard), why)
            print(f"  Go, group {group}: 300,000 bytes there and back in {time.time() - began:.1f} s")

    print("Wrong:")
    try_one("nobody trusted", good, "no one trusted stands behind it", roots=(small,))
    imposter = Holder("Root")
    try_one("a root's name, another's key", [Holder("x", imposter, issues=False)], "no one trusted stands behind it")
    try_one("another machine", [Holder("x", root, issues=False, names=["boat.example.net"])], "a certificate for another name")
    try_one("a star that stands for two parts", [Holder("x", root, issues=False, names=["*.net"])], "a certificate for another name")
    try_one("a name only in the title", [Holder(HOST, root, issues=False, names=())], "a certificate for another name")
    try_one("too late", good, "a certificate out of its time", now=NOW + 40 * DAY)
    try_one("too early", good, "a certificate out of its time", now=NOW - 40 * DAY)
    try_one("no date", good, "the date is not known", now=datetime.datetime(1970, 1, 1))
    try_one("a leaf that signs others", [Holder("x", leaf, issues=False), leaf, middle], "a certificate from one who may not give any")
    deep = Holder("Deep", middle)
    try_one("deeper than allowed", [Holder("x", deep, issues=False), deep, middle], "a certificate from one who may not give any")
    try_one("the middle one left out", [leaf], "no one trusted stands behind it")
    try_one("for mail, not servers", [Holder("x", root, issues=False, purposes=[Use.EMAIL_PROTECTION])], "a certificate for something else")
    try_one("no purpose given", [Holder("x", root, issues=False, purposes=())], "a certificate for something else")
    try_one("one that may issue", [Holder("x", root, issues=True, more=[(x509.SubjectAlternativeName([x509.DNSName(HOST)]), False)])], "a certificate for something else")
    odd = x509.UnrecognizedExtension(x509.ObjectIdentifier("1.2.3.4"), b"\x05\x00")
    try_one("a part that must be understood", [Holder("x", root, issues=False, more=[(odd, True)])], "a certificate with a part not understood")
    try_one("a part that need not be", [Holder("x", root, issues=False, more=[(odd, False)])], "")
    limited = Holder("Limited", root, more=[(x509.NameConstraints([x509.DNSName("example.org")], None), True)])
    try_one("an issuer limited to other names", [Holder("x", limited, issues=False), limited], "a certificate with a part not understood")
    try_one("P-384 with SHA-256", [Holder("x", root, issues=False, digest=hashes.SHA256())], "not a certificate")
    try_one("TLS 1.2 only", good, "refused by the other side", extra=("-tls1_2",))
    try_one("another way to agree a key", good, "refused by the other side", extra=("-tls1_3", "-curves", "X25519"))
    try_one("another cipher", good, "refused by the other side", extra=("-tls1_3", "-ciphersuites", "TLS_CHACHA20_POLY1305_SHA256"))
    try_one("it asks who we are", good, "a message out of place", extra=("-tls1_3", "-curves", "P-384", "-verify", "1"))

    print("Changed on the way:")
    rng, seen = random.Random(2), {}
    with Server(good) as s:
        whole = [0]
        talk(program, [root], s.join(), hello, len(olleh), spoil=lambda at, b: whole.__setitem__(0, at + len(b)) or b)
        for _ in range(60):
            where, bit = rng.randrange(whole[0] - 30), 1 << rng.randrange(8)

            def spoil(at, b):
                if at <= where < at + len(b):
                    b = bytearray(b)
                    b[where - at] ^= bit
                return bytes(b)
            line = s.join()
            line.settimeout(0.5)
            heard, why = talk(program, [root], line, hello, len(olleh), spoil=spoil)
            assert why != "" or where > whole[0] - 60, (where, why)
            assert heard in (b"", olleh), heard
            seen[why] = seen.get(why, 0) + 1
    print("  60 conversations with one bit changed, none believed:", seen)
    with Server(good) as s:
        line = s.join()
        heard, why = talk(program, [root], line, hello, None, spoil=lambda at, b: (line.shutdown(socket.SHUT_RD), b)[1] if at > 1500 else b)
        assert why == "cut short", why
    print("  a line that closes early:", why)


if __name__ == "__main__":
    main()
