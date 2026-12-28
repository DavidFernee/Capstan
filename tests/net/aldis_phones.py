#!/usr/bin/env python3
"""Two phones, start to finish: Aldis over a real network with a hostile server between.

Builds tests/net/aldis_phone.cap with production Seachest and all of lib/aldis/, from the C
backend and (Linux x86-64) the native backend, and runs it twice at once, as Alice and as Bob:
separate processes with nothing in common but this script, which is the server. Bob invites Alice
(P1), they meet (P4), exchange texts (P5), and hold a call (P8) whose sound goes over UDP.

  honest signalling   the server relays every message. It drops one media frame each way, repeats
                      one, swaps two and sends one damaged copy: each phone hears the other's 49
                      remaining pieces once each and refuses the other two frames. Nothing the phones say, and
                      neither the invitation nor a public key of either, appears in anything the server carried, and no two media frames start alike.
  changed Accept      the server changes one byte of Bob's Accept: Alice's phone refuses it and
                      sends no sound.
  a stranger          the server changes one byte of Alice's first message, so it was not made under Bob's
                      invitation: Bob's phone shows nothing and sends nothing.
  replayed Offer      the server sends Alice's Offer to Bob again in place of her next message:
                      Bob's phone refuses it and does not ring twice.

Usage: aldis_phones.py capstanc cc [cflags...]    capstanc is the test toolchain's, only for the
raw network receive (--privileged-tests); --seachest-tests is not given.
"""
import os, platform, socket, struct, subprocess, sys, tempfile, threading

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ALDIS = ["bytes", "encoding", "schedule", "agree", "validate", "prekeys", "contact_state", "invitation", "handshake", "ratchet", "contacts", "call_state", "call"]
FRAMES = 50
SAID = [b"Coffee", b"Call me", b"heard you", b"at ten", b"speaking", b"piece"]
HAPPY = {
    "alice": ["alice read: Yes. Call me?", "alice heard 49 pieces and refused 2", "alice read: I heard you", "alice's call is over",
              "alice read: See you at ten", "alice done"],
    "bob": ["bob read: Coffee at ten?", "bob's phone rings", "bob heard 49 pieces and refused 2", "bob's call is over", "bob done"],
}
# The messages of the conversation in the order they are sent, by who sends them.
PARCEL, KNOCK, REPLY, OFFER, ACCEPT, HEARD, END, LAST = range(8)


def ipv6_loopback():
    try:
        with socket.socket(socket.AF_INET6, socket.SOCK_STREAM) as s:
            s.bind(("::1", 0))
        return True
    except OSError:
        return False


# IPv6 where the kernel has it, as Capstan's network does; otherwise the IPv4 variant of the
# program, checked in because the raw receive belongs to texts pinned by content.
SIX = ipv6_loopback()
FAMILY, HOST = (socket.AF_INET6, "::1") if SIX else (socket.AF_INET, "127.0.0.1")
PHONE = "tests/net/aldis_phone.cap" if SIX else "tests/net/aldis_phone_ipv4.cap"
FILES = ["lib/seachest/api.cap"] + ["lib/aldis/%s.cap" % f for f in ALDIS] + [PHONE]
FAMILY_FLAGS = [] if SIX else ["--net-ipv4"]


def ipv4_variant(text):
    return text.replace("host_tcp(signalling, ", "host_tcp4(signalling, ").replace("host_udp(relay, ", "host_udp4(relay, ")


def run(cmd):
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)


def build(capstanc, cc, cflags, tmp):
    c, exe = os.path.join(tmp, "phone.c"), os.path.join(tmp, "phone")
    r = run([capstanc, "build", "--strict", "--privileged-tests"] + FAMILY_FLAGS + ["-o", c] + FILES)
    if r.returncode != 0:
        sys.exit("FAIL aldis_phone does not compile:\n" + (r.stdout + r.stderr)[-3000:])
    r = run([cc] + cflags + ([] if SIX else ["-DCAPSTAN_NET_IPV4=1"]) + ["-I", os.path.join(ROOT, "runtime"), c, "-o", exe, "-lm"])
    if r.returncode != 0:
        sys.exit("FAIL C compiler:\n" + r.stderr[-3000:])
    built = [("C", exe)]
    if platform.system() == "Linux" and platform.machine() == "x86_64":
        native = exe + "-native"
        r = run([capstanc, "native", "--privileged-tests"] + FAMILY_FLAGS + ["-o", native, "--rt", "lib/native/rt.cap"] + FILES)
        if r.returncode != 0:
            sys.exit("FAIL the native backend did not build aldis_phone:\n" + (r.stdout + r.stderr)[-3000:])
        os.chmod(native, 0o700)
        built.append(("native", native))
    return built


class Server:
    """Relays between the two phones, does what the scenario says, and keeps all it carried."""

    def __init__(self, scenario):
        self.scenario = scenario
        self.messages, self.media = [], {"alice": [], "bob": []}
        self.conns, self.udp, self.where, self.waiting = {}, {}, {}, {"alice": [], "bob": []}
        self.lock = threading.Lock()
        self.listeners = {}
        for name in ("alice", "bob"):
            ls = socket.socket(FAMILY, socket.SOCK_STREAM)
            ls.bind((HOST, 0))
            ls.listen(1)
            ls.settimeout(120)                              # a phone that cannot start is a failure, not a wait
            u = socket.socket(FAMILY, socket.SOCK_DGRAM)
            u.bind((HOST, 0))
            self.listeners[name], self.udp[name] = ls, u
        for name in ("alice", "bob"):
            threading.Thread(target=self.carry_media, args=(name,), daemon=True).start()

    def addresses(self, name):
        return [("[::1]:%d" if SIX else "127.0.0.1:%d") % s.getsockname()[1] for s in (self.listeners[name], self.udp[name])]

    def invitation(self):
        """Bob's invitation, which Bob shows Alice: this script carries it as a person would. The server never sees it."""
        self.conns["bob"] = self.listeners["bob"].accept()[0]
        return self.read("bob", struct.unpack(">I", self.read("bob", 4))[0])

    def signalling(self):
        self.conns["alice"] = self.listeners["alice"].accept()[0]
        threads = [threading.Thread(target=self.pump, args=pair, daemon=True) for pair in (("alice", "bob"), ("bob", "alice"))]
        for t in threads:
            t.start()

    def pump(self, source, target):
        order = {"alice": [KNOCK, OFFER, END], "bob": [PARCEL, REPLY, ACCEPT, HEARD, LAST]}[source]
        try:
            for which in order:
                body = self.read(source, struct.unpack(">I", self.read(source, 4))[0])
                with self.lock:
                    self.messages.append(body)
                if self.scenario == "changed" and which == ACCEPT:
                    body = body[:-20] + bytes([body[-20] ^ 1]) + body[-19:]
                if self.scenario == "stranger" and which == KNOCK:
                    body = body[:-20] + bytes([body[-20] ^ 1]) + body[-19:]
                if self.scenario == "replayed" and which == OFFER:
                    offer = body
                if self.scenario == "replayed" and which == END:
                    body = offer
                self.conns[target].sendall(struct.pack(">I", len(body)) + body)
        except (OSError, EOFError):
            pass

    def read(self, name, n):
        out = b""
        while len(out) < n:
            part = self.conns[name].recv(n - len(out))
            if not part:
                raise EOFError
            out += part
        return out

    def carry_media(self, source):
        target = "bob" if source == "alice" else "alice"
        held = None
        n = 0
        while True:
            try:
                packet, address = self.udp[source].recvfrom(65535)
            except OSError:
                return
            with self.lock:
                self.media[source].append(packet)
                self.where[source] = address
                late, self.waiting[source] = self.waiting[source], []
            for p in late:
                self.udp[source].sendto(p, address)
            send = [packet]
            if n == 3:
                send = []                                   # lost
            elif n == 5:
                send = [packet, packet]                     # repeated
            elif n == 7:
                held, send = packet, []
            elif n == 8:
                send = [packet, held]                       # out of order
            elif n == 9:
                send = [packet[:-1] + bytes([packet[-1] ^ 1]), packet]      # a damaged copy first
            n += 1
            with self.lock:
                address = self.where.get(target)
                if address is None:
                    self.waiting[target] += send
                    continue
            for p in send:
                self.udp[target].sendto(p, address)

    def close(self):
        for s in list(self.listeners.values()) + list(self.udp.values()) + list(self.conns.values()):
            s.close()


def phones(exe, scenario):
    server = Server(scenario)
    procs, out = {}, {}
    try:
        def start(n, *more):
            procs[n] = subprocess.Popen([exe, n] + server.addresses(n) + list(more), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

        start("bob")
        server.code = server.invitation()
        threading.Thread(target=server.signalling, daemon=True).start()
        start("alice", server.code.hex())
        # In the attacks one phone refuses and stops; the other, left waiting, is ended below.
        for n in {"honest": ("alice", "bob"), "changed": ("alice",), "stranger": ("bob",), "replayed": ("bob",)}[scenario]:
            out[n] = procs[n].communicate(timeout=300)[0].splitlines()
    finally:
        for p in procs.values():
            if p.poll() is None:
                p.kill()
                p.communicate()
        server.close()
    return server, out, {n: p.returncode for n, p in procs.items()}


def check(what, exe):
    server, out, code = phones(exe, "honest")
    if out != HAPPY or any(code.values()):
        return "FAIL %s: honest server: %r (exit %r)" % (what, out, code)
    if len(server.messages) != 8 or any(len(m) != FRAMES for m in server.media.values()):
        return "FAIL %s: %d messages and %r media frames" % (what, len(server.messages), {n: len(m) for n, m in server.media.items()})
    carried = server.messages + server.media["alice"] + server.media["bob"]
    for word in SAID:
        if any(word in c for c in carried):
            return "FAIL %s: the server saw %r" % (what, word)
    # The invitation's secret and the inviter's fingerprint, and the start of any encoded IKsig or bundle.
    secret, fingerprint = server.code[52:84], server.code[-48:]
    for hidden in (secret, fingerprint, b"\x20\x00\x00\x0a\x80", b"Aldis-v1-P4"):
        if any(hidden in c for c in carried):
            return "FAIL %s: the server saw part of the invitation, or a public key" % what
    # A frame is its kind, then an SFrame header (key id, number), then the sealed media.
    headers = [m[:12] for m in server.media["alice"] + server.media["bob"]]
    if len(set(headers)) != len(headers):
        return "FAIL %s: two media frames have the same key id and number" % what
    server, out, code = phones(exe, "changed")
    if code["alice"] == 0 or not out["alice"][-1].startswith("stopped: P5: ") or server.media["alice"]:
        return "FAIL %s: a changed Accept: %r, %d frames sent" % (what, out["alice"], len(server.media["alice"]))
    server, out, code = phones(exe, "stranger")
    if code["bob"] == 0 or out["bob"] != ["stopped: nobody"] or len(server.messages) != 2:
        return "FAIL %s: a stranger's first message: %r, %d messages" % (what, out["bob"], len(server.messages))
    server, out, code = phones(exe, "replayed")
    if code["bob"] == 0 or not out["bob"][-1].startswith("stopped: P5: ") or out["bob"].count("bob's phone rings") != 1:
        return "FAIL %s: a replayed Offer: %r" % (what, out["bob"])
    return None


def main():
    capstanc, cc, cflags = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3:]
    if platform.system() != "Linux":
        print("aldis phones: Linux only; skipped")
        return 0
    with open(os.path.join(ROOT, "tests/net/aldis_phone.cap")) as f:
        want = ipv4_variant(f.read())
    with open(os.path.join(ROOT, "tests/net/aldis_phone_ipv4.cap")) as f:
        if f.read() != want:
            print("FAIL tests/net/aldis_phone_ipv4.cap is not aldis_phone.cap with host_tcp4 and host_udp4: regenerate it")
            return 1
    with tempfile.TemporaryDirectory() as tmp:
        built = build(capstanc, cc, cflags, tmp)
        for what, exe in built:
            bad = check(what, exe)
            if bad:
                print(bad)
                return 1
    print("aldis phones (%s, %s): two processes meet, exchange texts and hold a call through a server that drops, repeats, reorders "
          "and damages media: each hears all that arrived, once; the server sees nothing said and no public key; a stranger is nothing; a changed Accept and a replayed "
          "Offer are refused" % (" and ".join(w for w, _ in built), "IPv6" if SIX else "IPv4: this kernel has no IPv6"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
