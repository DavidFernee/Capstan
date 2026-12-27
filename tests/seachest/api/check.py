#!/usr/bin/env python3
"""Seachest's public API end to end: every service, the error state and the key handles.

    check.py CAPSTANC CC [CFLAGS...]

Builds api_test.cap with lib/seachest/api.cap, runs it, and requires its output to equal
expected.txt line for line. gen_expected.py wrote expected.txt after checking every line
independently (hashlib, hmac and the `cryptography` package: every signature verified,
the AEAD output decrypted), so any change in behaviour fails here. Also checks that a
caller cannot read or forge a key handle.
"""
import os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))

MUST_FAIL = {
    "read-signing-key": "void main() { SeachestModule m = seachest_open(); match (seachest_signing_key_generate(m, SEACHEST_SIG_HYBRID)) { case Ok(k, a) { println(to_text(k.ec_d.len()) + to_text(a)); } case Error(w) { println(w); } } }",
    "read-kem-key": "void main() { SeachestModule m = seachest_open(); match (seachest_kem_key_generate(m, SEACHEST_KEM_HYBRID)) { case Ok(k, a) { println(to_text(k.pq_dk.len()) + to_text(a)); } case Error(w) { println(w); } } }",
    "read-wrap-key": "void main() { SeachestModule m = seachest_open(); match (seachest_wrap_key_generate(m)) { case Ok(k, a) { println(to_text(k.key.len()) + to_text(a)); } case Error(w) { println(w); } } }",
    "read-aead-key": "void main() { SeachestModule m = seachest_open(); match (seachest_aead_key_generate(m)) { case Ok(k, a) { println(to_text(k.key.len()) + to_text(a)); } case Error(w) { println(w); } } }",
    "forge-mac-key": "void main() { SeachestMacKey k = new SeachestMacKey{alg: 256, key: new List<Tainted int>(), live: true, approved: true}; println(to_text(seachest_mac_key_import(seachest_open(), 256, new List<Tainted int>()) == seachest_mac_key_import(seachest_open(), 256, new List<Tainted int>()))); }",
    "read-drbg": "void main() { SeachestModule m = seachest_open(); println(to_text(sc_drbg_live(m.drbg))); }",
}

# Programs that reach past the API into Seachest's internals (design §2.3): a private
# helper of api.cap, an internal function, an internal constant, a builtin's
# implementation. The guard applies to programs outside lib/seachest/ and tests/seachest/,
# so these are compiled from a temporary directory.
MUST_FAIL_BOUNDARY = {
    "private-helper": ("void main() { SeachestModule m = seachest_open(); println(to_text(seachest_draw(m, 16).len())); }", "CAP-PRIVATE"),
    "private-raw-sign": ("void main() { println(to_text(seachest_hybrid_sig_label().len())); }", "CAP-PRIVATE"),
    "internal-gcm-iv": ("void main() { List<Tainted int> k = new List<Tainted int>(); println(to_text(sc_aes256_encrypt(k, k).len())); }", "CWE-284"),
    # Key wrapping of caller bytes is internal: unwrapping a module key's blob as bytes would
    # read the key.
    "internal-kw-unwrap": ("void main() { List<Tainted int> k = new List<Tainted int>(); match (sc_kw_unwrap(k, false, k)) { case Ok(b) { println(to_text(b.len())); } case Fail(w) { println(w); } } }", "CWE-284"),
    "internal-drbg": ("void main() { List<Tainted int> e = new List<Tainted int>(); println(to_text(sc_drbg_live(sc_drbg_instantiate(e, e, e)))); }", "CWE-284"),
    "internal-constant": ("void main() { println(to_text(SC_ENTROPY_H)); }", "CWE-284"),
    # The failure-test service can put the whole process in the error state: only a build
    # of Seachest's own tests (--seachest-tests) may call it (third audit, L-5).
    "failure-test-service": ("void main() { SeachestModule m = seachest_open_for_failure_test(1); println(seachest_status(m).reason); }", "CWE-489"),
    # So may the indicators that say what a validated build would report: an application
    # reads the approved values the services return, which a test build never sets.
    "approved-for-test": ("void main() { println(to_text(seachest_approved_for_test(seachest_open()))); }", "CWE-489"),
    "builtins-approved-for-test": ("void main() { println(to_text(seachest_builtins_approved_for_test())); }", "CWE-489"),
    # Whether the program is a test build is Seachest's to ask (it becomes a constant).
    "test-build": ("void main() { println(to_text(seachest_test_build())); }", "CWE-284"),
}


def main():
    capstanc, cc, flags = sys.argv[1], sys.argv[2], sys.argv[3:]
    api, prog = os.path.join(ROOT, "lib/seachest/api.cap"), os.path.join(HERE, "api_test.cap")
    with open(os.path.join(HERE, "expected.txt")) as f:
        want = f.read().splitlines()
    with tempfile.TemporaryDirectory() as d:
        c, exe = os.path.join(d, "a.c"), os.path.join(d, "a")
        built = subprocess.run([capstanc, "build", "--strict", "--seachest-tests", "-o", c, api, prog], capture_output=True, text=True)
        if built.returncode != 0:
            print("FAIL lib/seachest/api.cap does not compile with --strict:\n" + (built.stdout + built.stderr)[-2000:])
            return 1
        subprocess.run([cc] + flags + [c, "-o", exe, "-lm"], check=True)
        p = subprocess.run([exe], capture_output=True, text=True, timeout=600)
        got = p.stdout.splitlines()
        if p.returncode != 0 or got != want:
            bad = next((f"{w[:160]!r} but got {g[:160]!r}" for g, w in zip(got, want) if g != w), f"{len(got)} lines, expected {len(want)}")
            print(f"FAIL seachest api: exit {p.returncode}: expected {bad}\n{p.stderr[-500:]}")
            return 1
        for name, (src, code) in MUST_FAIL_BOUNDARY.items():
            bad_prog = os.path.join(d, name + ".cap")
            with open(bad_prog, "w") as f:
                f.write(src + "\n")
            q = subprocess.run([capstanc, "build", "--strict", "-o", os.path.join(d, name + ".c"), api, bad_prog], capture_output=True, text=True)
            if q.returncode == 0 or f"error[{code}]" not in q.stdout + q.stderr:
                print(f"FAIL {name}: a program outside Seachest must be rejected with error[{code}]:\n" + (q.stdout + q.stderr)[-800:])
                return 1
        for name, src in MUST_FAIL.items():
            bad_prog = os.path.join(d, name + ".cap")
            with open(bad_prog, "w") as f:
                f.write(src + "\n")
            q = subprocess.run([capstanc, "build", "--strict", "-o", os.path.join(d, name + ".c"), api, bad_prog], capture_output=True, text=True)
            if q.returncode == 0 or "error[CAP-PRIVATE]" not in q.stdout + q.stderr:
                print(f"FAIL {name}: a caller program must be rejected with error[CAP-PRIVATE]:\n" + (q.stdout + q.stderr)[-800:])
                return 1
    print(f"seachest api: {len(want)} service results match the independently checked expected output "
          f"({sum(w.startswith('cast-fail-') for w in want)} self-tests forced to fail, both PCTs, every algorithm and hybrid, key wrapping); {len(MUST_FAIL)} programs that reach into keys or the module and {len(MUST_FAIL_BOUNDARY)} that reach past the API are rejected")
    return 0


if __name__ == "__main__":
    sys.exit(main())
