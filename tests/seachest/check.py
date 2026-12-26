#!/usr/bin/env python3
"""Seachest's services agree with Python's hashlib.

    check.py CAPSTANC CC [CFLAGS...]

tests/seachest/services.cap is built with lib/seachest/api.cap and prints one line per
case: FIPS 180-4 examples, inputs from a generator (xorshift64*) that this script
repeats, refused inputs, a self-test forced to fail (the module must enter the error
state and stay there) and zeroisation. Every line must equal the expected line.

Stage 0 (bootstrap/capstan0.py) is not used: it does not parse `opaque`, which the
module boundary depends on, as lib/hol/kernel.cap does.
"""
import hashlib, os, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
M64 = (1 << 64) - 1
STATUS = "Seachest 0.3.0"
ERROR = "error error state: SHA-256 self-test failed"


class Gen:
    def __init__(self, s):
        self.s = s

    def next(self):
        x = self.s
        x ^= x >> 12
        x = (x ^ (x << 25)) & M64
        x ^= x >> 27
        self.s = x
        return ((x * 2685821657736338717) & M64) >> 33 & 0x7FFFFFFF

    def bytes(self, n):
        return bytes(self.next() & 0xFF for _ in range(n))


def expected():
    # A C build is not the validated module (it carries no sealed image for the integrity
    # test), so its results are never approved.
    sha = lambda b: hashlib.sha256(b).hexdigest() + " false"
    out = [f"status-open {STATUS} true []",
           "sha256-empty " + sha(b""), "sha256-abc " + sha(b"abc"),
           "sha256-448 " + sha(b"abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq"),
           "sha256-896 " + sha(b"abcdefghbcdefghicdefghijdefghijkefghijklfghijklmghijklmnhijklmnoijklmnopjklmnopqklmnopqrlmnopqrsmnopqrstnopqrstu")]
    g = Gen(88172645463325252)
    for n in range(140):
        out.append(f"sha256-{n} " + sha(g.bytes(n)))
    for _ in range(6):
        n = 200 + g.next() % 2000
        out.append(f"sha256-long-{n} " + sha(g.bytes(n)))
    out += ["refuse-256 error input is not a list of bytes",
            "refuse-negative error input is not a list of bytes",
            f"status-after-refusals {STATUS} true []",
            "self-test true",
            f"status-broken-before-use {STATUS} true [test handle: not approved]",
            "broken-first " + ERROR, "broken-again " + ERROR,
            f"status-broken {STATUS} false [error state: SHA-256 self-test failed]",
            "broken-self-test false", "broken-on-demand false",
            "broken-on-demand-then " + ERROR,
            "before-zeroise " + sha(b"abc"),
            "after-zeroise error zeroised",
            f"status-zeroised {STATUS} false [zeroised]",
            "zeroised-self-test false"]
    return out


# Programs that must not compile against the API: the module's state is out of a
# caller's reach, and a caller cannot ignore an error.
MUST_FAIL = {
    "read-state": ("void main() { SeachestModule m = seachest_open(); if (m.failed) { println(\"x\"); } }", "CAP-PRIVATE"),
    "write-state": ("void main() { SeachestModule m = seachest_open(); m.failed = false; }", "CAP-PRIVATE"),
    "forge-handle": ("void main() { SeachestModule m = new SeachestModule{failed: false, zeroised: false, reason: \"\", passed: 1, corrupt: 0}; println(seachest_status(m).name); }", "CAP-PRIVATE"),
    # Test services (CWE-489): a production program cannot open a handle whose DRBG it seeds itself
    # (every key, nonce and IV would be its choice), nor one that fails on purpose.
    "known-answer-handle": ("void main() { SeachestModule m = seachest_open_known_answer_test(new List<Tainted int>(), new List<Tainted int>()); println(seachest_status(m).name); }", "CWE-489"),
    "failure-handle": ("void main() { SeachestModule m = seachest_open_for_failure_test(0); println(seachest_status(m).name); }", "CWE-489"),
    # A route names its loader and handler without calling them; they run all the same, so the
    # module boundary applies: no route may serve one of Seachest's internals or test services.
    "route-handler-internal": ("struct Request { string user; int id; } struct HArgs { List<int> data; } public policy Anyone(List<int> data) { return true; } HArgs? load_h(Request r) { return new HArgs{data: new List<int>()}; } route GET \"/\" public policy Anyone load load_h handle sc_sha256;", "CWE-284"),
    "route-handler-test-service": ("struct Request { string user; int id; } struct HArgs { List<int> entropy; List<int> nonce; } public policy Anyone(List<int> entropy, List<int> nonce) { return true; } HArgs? load_h(Request r) { return new HArgs{entropy: new List<int>(), nonce: new List<int>()}; } route GET \"/\" public policy Anyone load load_h handle seachest_open_known_answer_test;", "CWE-489"),
    "ignore-error": ("void main() { SeachestModule m = seachest_open(); match (seachest_sha256(m, new List<Tainted int>())) { case Ok(d, a) { println(to_text(d.len()) + to_text(a)); } } }", "CWE-478"),
}


def main():
    capstanc, cc, flags = sys.argv[1], sys.argv[2], sys.argv[3:]
    api, prog = os.path.join(ROOT, "lib/seachest/api.cap"), os.path.join(ROOT, "tests/seachest/services.cap")
    want = expected()
    with tempfile.TemporaryDirectory() as d:
        c, exe = os.path.join(d, "s.c"), os.path.join(d, "s")
        built = subprocess.run([capstanc, "build", "--strict", "--seachest-tests", "-o", c, api, prog], capture_output=True, text=True)
        if built.returncode != 0:
            print("FAIL lib/seachest does not compile with --strict:\n" + (built.stdout + built.stderr)[-2000:])
            return 1
        subprocess.run([cc] + flags + [c, "-o", exe, "-lm"], check=True)
        for name, (src, code) in MUST_FAIL.items():
            bad_prog = os.path.join(d, name + ".cap")
            with open(bad_prog, "w") as f:
                f.write(src + "\n")
            p = subprocess.run([capstanc, "build", "--strict", "-o", os.path.join(d, name + ".c"), api, bad_prog], capture_output=True, text=True)
            if p.returncode == 0 or f"error[{code}]" not in p.stdout + p.stderr:
                print(f"FAIL {name}: a caller program must be rejected with error[{code}]:\n" + (p.stdout + p.stderr)[-800:])
                return 1
        for label, cmd in (("native", [exe]),):
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
            got = p.stdout.splitlines()
            if p.returncode != 0 or got != want:
                bad = next((f"{w!r} but got {g!r}" for g, w in zip(got, want) if g != w), f"{len(got)} lines, expected {len(want)}")
                print(f"FAIL {label}: exit {p.returncode}: expected {bad}\n{p.stderr[-500:]}")
                return 1
    print(f"seachest: {len(want)} service results agree with hashlib, "
          "including the error state after a failed self-test and zeroisation; "
          f"{len(MUST_FAIL)} programs that reach into the module or ignore an error are rejected")
    return 0


if __name__ == "__main__":
    sys.exit(main())
