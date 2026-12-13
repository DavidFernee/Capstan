#!/usr/bin/env python3
"""Stage L2: CTR_DRBG (AES-256, derivation function) and the SP 800-90B health tests.

    check.py CAPSTANC CC [CFLAGS...]

l2.cap is built with lib/seachest/drbg.cap and entropy.cap. This script writes one
command per line to its standard input and compares every output line:

- vectors/ctrdrbg.json: NIST ACVP ctrDRBG, AES-256 with the derivation function, both
  groups (prediction resistance with a reseed before each generate; and an explicit reseed
  without it);
- sequences checked against RefDrbg below, a direct Python transcription of
  SP 800-90A §10.2.1 and §10.3.2 over pyca/cryptography's AES (gen_vectors.py checks it
  against every ACVP vector first):
  empty and maximal inputs, request sizes 1..65,536 bytes, reseeds, prediction
  resistance, the reseed interval, uninstantiation and every refused input;
- the health tests: the cutoffs are recomputed here exactly from SP 800-90B's formulae,
  and streams that are good, stuck, biased, exactly at and just under each cutoff,
  too short, out of range, or used before the start-up test are run through both the
  module and the Python model below; conditioned output is checked against hashlib.
"""
import hashlib, hmac, json, os, random, subprocess, sys, tempfile
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from fractions import Fraction
from math import comb

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.dirname(HERE))
from katfile import write_kat  # requests as program text (IMPLICIT-FLOW-V0.1 decision 19)
LIB = os.path.join(ROOT, "lib/seachest")
INTERVAL = 1048576
MAX_INPUT = 4096


def h(b):
    return b.hex() if b else "-"


# CTR_DRBG's three uses of the block cipher, each as the AES mode it is (no ECB):
# BCC is CBC-MAC (§10.3.3); the derivation function's output chain X, E(X), E(E(X)), ... is
# CBC over zero blocks with X as the IV; and Update and Generate encrypt V+1, V+2, ... with a
# 128-bit counter, which is CTR mode's keystream.
def cbc_mac(key, data):
    e = Cipher(algorithms.AES(key), modes.CBC(bytes(16))).encryptor()
    return (e.update(data) + e.finalize())[-16:]


def cbc_chain(key, x, nbytes):
    blocks = (nbytes + 15) // 16
    e = Cipher(algorithms.AES(key), modes.CBC(x)).encryptor()
    return e.update(bytes(16 * blocks)) + e.finalize()


def ctr_keystream(key, counter, nbytes):
    """E(key, counter), E(key, counter + 1), ... (mod 2^128), nbytes of it."""
    blocks = (nbytes + 15) // 16
    e = Cipher(algorithms.AES(key), modes.CTR(counter)).encryptor()
    return (e.update(bytes(16 * blocks)) + e.finalize())[:nbytes]


def block_cipher_df(inp, nbytes=48):
    """Block_Cipher_df, SP 800-90A Rev. 1 §10.3.2, with AES-256."""
    s = len(inp).to_bytes(4, "big") + nbytes.to_bytes(4, "big") + inp + b"\x80"
    while len(s) % 16:
        s += b"\x00"
    k, temp, i = bytes(range(32)), b"", 0
    while len(temp) < 48:
        temp += cbc_mac(k, i.to_bytes(4, "big") + bytes(12) + s)
        i += 1
    return cbc_chain(temp[:32], temp[32:48], nbytes)[:nbytes]


class RefDrbg:
    """CTR_DRBG with AES-256 and the derivation function, SP 800-90A Rev. 1 §10.2.1, with the
    module's bounds, over pyca/cryptography's AES."""

    def __init__(self, entropy, nonce, perso, interval=INTERVAL):
        self.live = (32 <= len(entropy) <= MAX_INPUT and 16 <= len(nonce) <= MAX_INPUT
                     and len(perso) <= MAX_INPUT and 1 <= interval <= INTERVAL)
        self.key, self.v, self.counter, self.interval = bytes(32), bytes(16), 0, interval
        if self.live:
            self.update(block_cipher_df(entropy + nonce + perso))
            self.counter = 1

    def next_block(self):
        self.v = ((int.from_bytes(self.v, "big") + 1) % (1 << 128)).to_bytes(16, "big")
        return ctr_keystream(self.key, self.v, 16)

    def update(self, provided):
        temp = b"".join(self.next_block() for _ in range(3))
        temp = bytes(x ^ y for x, y in zip(temp, provided))
        self.key, self.v = temp[:32], temp[32:]

    def reseed(self, entropy, addl):
        if not self.live or not 32 <= len(entropy) <= MAX_INPUT or len(addl) > MAX_INPUT:
            return False
        self.update(block_cipher_df(entropy + addl))
        self.counter = 1
        return True

    def generate(self, n, addl, pr=False, pr_entropy=b""):
        if not self.live:
            return "error DRBG not instantiated"
        if not 1 <= n <= 65536:
            return "error request outside 1..65536 bytes"
        if len(addl) > MAX_INPUT:
            return "error additional input too long"
        if pr:
            if not self.reseed(pr_entropy, addl):
                return "error prediction-resistance entropy outside bounds"
            addl = b""
        if self.counter > self.interval:
            return "reseed-required"
        folded = bytes(48)
        if addl:
            folded = block_cipher_df(addl)
            self.update(folded)
        out = b""
        while len(out) < n:
            out += self.next_block()
        self.update(folded)
        self.counter += 1
        return out[:n].hex()


def acvp_run(t, pr):
    """Run one ACVP ctrDRBG case through RefDrbg; return the second generate's output."""
    d = RefDrbg(bytes.fromhex(t["entropyInput"]), bytes.fromhex(t["nonce"]), bytes.fromhex(t["persoString"]))
    n = len(t["returnedBits"]) // 2
    out = None
    for o in t["otherInput"]:
        e, a = bytes.fromhex(o["entropyInput"]), bytes.fromhex(o["additionalInput"])
        if o["intendedUse"].lower() == "reseed":
            assert d.reseed(e, a)
        else:
            out = d.generate(n, a, pr, e)
    return out


def apt_cutoff(hbits, w=1024, alpha=Fraction(1, 2 ** 20)):
    """1 + CRITBINOM(W, 2^-H, 1 - alpha), exactly (SP 800-90B §4.4.2)."""
    p = Fraction(1, 2 ** hbits)
    cdf, k = Fraction(0), 0
    while True:
        cdf += comb(w, k) * p ** k * (1 - p) ** (w - k)
        if cdf >= 1 - alpha:
            return 1 + k
        k += 1


def rct_cutoff(hbits):
    """1 + ceil(-log2(alpha) / H) with alpha = 2^-20 (SP 800-90B §4.4.1)."""
    return 1 + -(-20 // hbits)


class RefHealth:
    """SP 800-90B §4.4 repetition count and adaptive proportion tests, written plainly."""

    def __init__(self, hbits):
        self.h = hbits
        self.ok_h = 1 <= hbits <= 8
        self.rc = rct_cutoff(hbits) if self.ok_h else 0
        self.ac = apt_cutoff(hbits) if self.ok_h else 0
        self.reason = "" if self.ok_h else "assumed min-entropy outside 1..8 bits per sample"
        self.a = self.b = None
        self.wa, self.wb, self.seen = None, 0, 0
        self.started = False

    def feed(self, x):
        flags = []
        if not 0 <= x <= 255:
            flags.append("noise sample outside 0..255")
        if x == self.a:
            self.b += 1
        else:
            self.a, self.b = x, 1
        if self.b >= self.rc:
            flags.append("repetition count test failed")
        if self.seen == 0:
            self.wa, self.wb = x, 1
        elif x == self.wa:
            self.wb += 1
        if self.wb >= self.ac:
            flags.append("adaptive proportion test failed")
        self.seen = (self.seen + 1) % 1024
        if flags and not self.reason:
            order = ["repetition count test failed", "adaptive proportion test failed", "noise sample outside 0..255"]
            self.reason = min(flags, key=order.index)

    def failed(self):
        return self.reason != ""

    def tail(self):
        return " " + self.reason if self.failed() else ""

    def startup(self, samples):
        if self.failed():
            return "false" + self.tail()
        if not 1024 <= len(samples) <= 1048576:
            self.reason = "start-up test needs 1024 to 1048576 samples"
            return "false" + self.tail()
        # Feed all, as the module does; the first failure names the reason.
        for x in samples:
            self.feed(x)
        self.started = not self.failed()
        return ("true" if self.started else "false") + self.tail()

    def condition(self, samples):
        if not self.started or self.failed():
            return "-" + self.tail()
        if len(samples) * self.h < 576 or len(samples) > 1048576:
            return "-"
        for x in samples:
            self.feed(x)
        if self.failed():
            return "-" + self.tail()
        return hashlib.sha512(bytes(samples)).hexdigest()


class Plan:
    def __init__(self):
        self.cmds, self.want, self.tally = [], [], {}

    def add(self, kind, cmd, want):
        self.cmds.append(cmd)
        self.want.append((kind, want))
        self.tally[kind] = self.tally.get(kind, 0) + 1


def lower_hex(x):
    """ACVP writes hex in upper case; l2.cap reads lower case."""
    if isinstance(x, dict):
        return {k: lower_hex(v) for k, v in x.items()}
    if isinstance(x, list):
        return [lower_hex(v) for v in x]
    return x.lower() if isinstance(x, str) else x


def plan_acvp(p):
    with open(os.path.join(HERE, "vectors", "ctrdrbg.json")) as f:
        doc = json.load(f)
    for case in doc["cases"]:
        pr, t = case["pr"], lower_hex(case["test"])
        kind = "ACVP ctrDRBG AES-256 " + ("with prediction resistance" if pr else "with reseed")
        n = len(t["returnedBits"]) // 2
        ref = RefDrbg(bytes.fromhex(t["entropyInput"]), bytes.fromhex(t["nonce"]), bytes.fromhex(t["persoString"]))
        p.add(kind + " (instantiate)", f"inst {t['entropyInput']} {t['nonce']} {t['persoString'] or '-'}", "live true")
        outs = []
        for o in t["otherInput"]:
            e, a = o["entropyInput"] or "-", o["additionalInput"] or "-"
            eb, ab = bytes.fromhex(o["entropyInput"]), bytes.fromhex(o["additionalInput"])
            if o["intendedUse"].lower() == "reseed":
                p.add(kind + " (reseed)", f"reseed {e} {a}", str(ref.reseed(eb, ab)).lower())
            else:
                outs.append((f"gen {n} {a} {1 if pr else 0} {e}", ref.generate(n, ab, pr, eb)))
        # ACVP checks only the second generate; the first is checked against RefDrbg.
        p.add(kind + " (first generate, against RefDrbg)", outs[0][0], outs[0][1])
        assert outs[1][1] == t["returnedBits"].lower()
        p.add(kind, outs[1][0], t["returnedBits"].lower())


def plan_sequences(p):
    rng = random.Random(90)
    rb = lambda n: bytes(rng.randrange(256) for _ in range(n))
    script = []   # (kind, cmd, ref-action)

    def inst(kind, e, nn, ps, interval=None):
        nonlocal ref
        ref = RefDrbg(e, nn, ps, interval if interval is not None else INTERVAL)
        cmd = f"inst {h(e)} {h(nn)} {h(ps)}" if interval is None else f"insti {h(e)} {h(nn)} {h(ps)} {interval}"
        p.add(kind, cmd, "live " + str(ref.live).lower())

    def gen(kind, n, a=b"", pr=False, e=b""):
        p.add(kind, f"gen {n} {h(a)} {1 if pr else 0} {h(e)}", ref.generate(n, a, pr, e))

    def reseed(kind, e, a=b""):
        p.add(kind, f"reseed {h(e)} {h(a)}", str(ref.reseed(e, a)).lower())

    ref = None
    # Empty personalisation and additional input; request sizes around the 16-byte block and
    # the four blocks the module enciphers at a time.
    inst("DRBG sequence", rb(32), rb(16), b"")
    for n in (1, 15, 16, 17, 47, 48, 49, 63, 64, 65, 128, 1000, 65536):
        gen("DRBG sequence", n)
    gen("DRBG sequence", 32, rb(1))
    reseed("DRBG sequence", rb(48))
    gen("DRBG sequence", 64, rb(MAX_INPUT))
    gen("DRBG sequence", 64, b"", True, rb(32))
    gen("DRBG sequence", 64, rb(20), True, rb(64))
    # Inputs at their upper bounds.
    inst("DRBG sequence", rb(MAX_INPUT), rb(MAX_INPUT), rb(MAX_INPUT))
    gen("DRBG sequence", 100, rb(7))
    reseed("DRBG sequence", rb(MAX_INPUT), rb(MAX_INPUT))
    gen("DRBG sequence", 100)
    # The reseed interval: 3 requests, then ReseedRequired until a reseed; prediction
    # resistance reseeds by itself.
    inst("DRBG reseed interval", rb(32), rb(16), rb(5), 3)
    for _ in range(3):
        gen("DRBG reseed interval", 16)
    gen("DRBG reseed interval", 16)
    gen("DRBG reseed interval", 16, rb(3))
    reseed("DRBG reseed interval", rb(32))
    gen("DRBG reseed interval", 16)
    for _ in range(3):
        gen("DRBG reseed interval", 16)
    gen("DRBG reseed interval", 16, b"", True, rb(32))
    # Refused inputs.
    k = "DRBG refuses an out-of-range input"
    for e, nn, ps, iv in ((rb(31), rb(16), b"", None), (rb(32), rb(15), b"", None),
                          (rb(MAX_INPUT + 1), rb(16), b"", None), (rb(32), rb(MAX_INPUT + 1), b"", None),
                          (rb(32), rb(16), rb(MAX_INPUT + 1), None), (rb(32), rb(16), b"", 0),
                          (rb(32), rb(16), b"", INTERVAL + 1)):
        inst(k, e, nn, ps, iv)
        gen(k, 16)
        reseed(k, rb(32))
    inst("DRBG sequence", rb(32), rb(16), b"")
    gen(k, 0)
    gen(k, 65537)
    gen(k, 16, rb(MAX_INPUT + 1))
    reseed(k, rb(31))
    reseed(k, rb(32), rb(MAX_INPUT + 1))
    gen(k, 16, b"", True, rb(31))
    gen("DRBG sequence", 16)
    # Uninstantiate wipes the state; nothing works afterwards.
    p.add("DRBG uninstantiate", "uninst", "wiped true live false")
    ref.live = False
    gen("DRBG uninstantiate", 16)
    reseed("DRBG uninstantiate", rb(32))
    gen("DRBG uninstantiate", 16, b"", True, rb(32))


def plan_health(p):
    rng = random.Random(800)
    uniform = lambda n: [rng.randrange(256) for _ in range(n)]
    for hb in range(0, 10):
        want = f"rct {rct_cutoff(hb) if 1 <= hb <= 8 else 0} apt {apt_cutoff(hb) if 1 <= hb <= 8 else 0} failed {str(not 1 <= hb <= 8).lower()}"
        p.add("health-test cutoffs (recomputed exactly)", f"ent {hb}", want)

    def run(kind, hb, steps):
        ref = RefHealth(hb)
        p.add(kind, f"ent {hb}", f"rct {ref.rc} apt {ref.ac} failed {str(ref.failed()).lower()}")
        for op, samples, bad in steps:
            hx = bytes(samples).hex() if samples else "-"
            if op == "startup":
                if bad:
                    ref_samples = samples + [256]
                    p.add(kind, f"startup {hx} bad", ref.startup(ref_samples))
                else:
                    p.add(kind, f"startup {hx}", ref.startup(samples))
            else:
                p.add(kind, f"cond {hx}", ref.condition(samples))
        return ref

    def no_runs(xs):
        """Break every repeat (so only the APT can fire)."""
        out = []
        for x in xs:
            if out and x == out[-1]:
                x = (x + 1) % 256
            out.append(x)
        return out

    # Good sources pass, at H = 8 (uniform bytes) and H = 4 (uniform nibbles), H = 1.
    r = run("health: good source passes", 8, [("startup", uniform(1024), False), ("cond", uniform(72), False), ("cond", uniform(500), False)])
    assert not r.failed()
    nib = lambda n: [rng.randrange(16) for _ in range(n)]
    r = run("health: good source passes", 4, [("startup", nib(2048), False), ("cond", nib(144), False)])
    assert not r.failed()
    bits = lambda n: [rng.randrange(2) * 255 for _ in range(n)]
    r = run("health: good source passes", 1, [("startup", bits(1024), False), ("cond", bits(576), False), ("cond", bits(1000), False)])
    assert not r.failed()
    p.add("health: samples needed for conditioning", "need", "576")
    # Stuck sources fail the repetition count test, at start-up or later.
    r = run("health: stuck source fails (RCT)", 8, [("startup", [0x42] * 1024, False), ("cond", uniform(100), False)])
    assert r.reason == "repetition count test failed"
    for hb in (8, 4, 2):
        c = rct_cutoff(hb)
        good = no_runs(uniform(1024)) if hb == 8 else no_runs([rng.randrange(2 ** hb) for _ in range(1024)])
        under = no_runs(uniform(400))
        under[50:50 + c - 1] = [under[49] ^ 1] * (c - 1)
        r = run(f"health: run of C-1 repeats passes (H={hb})", hb, [("startup", good, False), ("cond", under, False)])
        assert not r.failed()
        at = no_runs(uniform(400))
        at[50:50 + c] = [at[49] ^ 1] * c
        r = run(f"health: run of C repeats fails (RCT, H={hb})", hb, [("startup", good, False), ("cond", at, False), ("cond", uniform(200), False)])
        assert r.reason == "repetition count test failed", (hb, r.reason, r.started)
    # Biased sources fail the adaptive proportion test, without any repeat run.
    for hb in (8, 6):
        c = apt_cutoff(hb)
        window = no_runs(uniform(1024))
        a = window[0]
        window = [x if x != a else (a + 1) % 256 for x in window]
        window[0] = a
        under = list(window)
        for i in range(1, c - 1):
            under[i * 8] = a
        under = no_runs_keep(under, a)
        at = list(window)
        for i in range(1, c):
            at[i * 8] = a
        at = no_runs_keep(at, a)
        assert under.count(a) == c - 1 and at.count(a) == c
        r = run(f"health: window with C-1 matches passes (H={hb})", hb, [("startup", under, False)])
        assert not r.failed()
        r = run(f"health: window with C matches fails (APT, H={hb})", hb, [("startup", at, False), ("cond", uniform(100), False)])
        assert r.reason == "adaptive proportion test failed", r.reason
    biased = no_runs([7 if rng.random() < 0.25 else rng.randrange(256) for _ in range(16384)])
    r = run("health: biased source fails (APT)", 8, [("startup", biased, False)])
    assert r.reason == "adaptive proportion test failed"
    # Misuse.
    run("health: conditioning before start-up refused", 8, [("cond", uniform(100), False)])
    r = run("health: start-up needs 1024 samples", 8, [("startup", uniform(1023), False), ("startup", uniform(1024), False)])
    assert r.failed()
    run("health: too few samples to condition", 8, [("startup", uniform(1024), False), ("cond", uniform(71), False), ("cond", uniform(72), False)])
    r = run("health: out-of-range sample fails", 8, [("startup", uniform(1024), True), ("cond", uniform(100), False)])
    assert r.reason == "noise sample outside 0..255"
    run("health: unsupported H fails", 0, [("startup", uniform(1024), False)])
    run("health: unsupported H fails", 9, [("cond", uniform(1024), False)])


def no_runs_keep(xs, a):
    """Break repeats without touching value a (shift the other sample)."""
    out = list(xs)
    for i in range(1, len(out)):
        if out[i] == out[i - 1]:
            j = i if out[i] != a else i - 1
            out[j] = (out[j] + 1) % 256
            if out[j] == a:
                out[j] = (out[j] + 1) % 256
    return out


def main():
    capstanc, cc, flags = sys.argv[1], sys.argv[2], sys.argv[3:]
    p = Plan()
    plan_acvp(p)
    plan_sequences(p)
    plan_health(p)
    srcs = [os.path.join(LIB, n) for n in ("drbg.cap", "entropy.cap")] + [os.path.join(HERE, "l2.cap")]
    with tempfile.TemporaryDirectory() as d:
        c, exe = os.path.join(d, "l2.c"), os.path.join(d, "l2")
        srcs.append(os.path.join(d, "kat.cap"))
        write_kat(srcs[-1], p.cmds)
        built = subprocess.run([capstanc, "build", "--strict", "--seachest-tests", "-o", c] + srcs, capture_output=True, text=True)
        if built.returncode != 0:
            print("FAIL stage L2 does not compile with --strict:\n" + (built.stdout + built.stderr)[-2000:])
            return 1
        subprocess.run([cc] + flags + [c, "-o", exe, "-lm"], check=True)
        r = subprocess.run([exe], capture_output=True, text=True, timeout=900)
    if r.returncode != 0:
        print(f"FAIL l2 exited {r.returncode}: {r.stderr[-800:]}")
        return 1
    got = r.stdout.splitlines()
    if len(got) != len(p.cmds):
        print(f"FAIL {len(got)} output lines for {len(p.cmds)} commands")
        return 1
    for cmd, (kind, want), g in zip(p.cmds, p.want, got):
        if g != want:
            print(f"FAIL {kind}: {cmd[:160]}\n  expected {want[:200]!r}\n  got      {g[:200]!r}")
            return 1
    for kind in sorted(p.tally):
        print(f"  {p.tally[kind]:5d}  {kind}")
    print(f"seachest L2: {len(p.cmds)} cases pass (CTR_DRBG AES-256 with ACVP vectors, reseed, "
          "prediction resistance and bounds; SP 800-90B health tests on good, stuck and biased sources)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
