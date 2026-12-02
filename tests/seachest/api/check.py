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
    "read-aead-key": "void main() { SeachestModule m = seachest_open(); match (seachest_aead_key_generate(m)) { case Ok(k, a) { println(to_text(k.key.len()) + to_text(a)); } case Error(w) { println(w); } } }",
    "forge-mac-key": "void main() { SeachestMacKey k = new SeachestMacKey{alg: 256, key: new List<int>(), live: true, approved: true}; println(to_text(seachest_mac_key_import(seachest_open(), 256, new List<int>()) == seachest_mac_key_import(seachest_open(), 256, new List<int>()))); }",
    "read-drbg": "void main() { SeachestModule m = seachest_open(); println(to_text(sc_drbg_live(m.drbg))); }",
}


def main():
    capstanc, cc, flags = sys.argv[1], sys.argv[2], sys.argv[3:]
    api, prog = os.path.join(ROOT, "lib/seachest/api.cap"), os.path.join(HERE, "api_test.cap")
    with open(os.path.join(HERE, "expected.txt")) as f:
        want = f.read().splitlines()
    with tempfile.TemporaryDirectory() as d:
        c, exe = os.path.join(d, "a.c"), os.path.join(d, "a")
        built = subprocess.run([capstanc, "build", "--strict", "-o", c, api, prog], capture_output=True, text=True)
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
        for name, src in MUST_FAIL.items():
            bad_prog = os.path.join(d, name + ".cap")
            with open(bad_prog, "w") as f:
                f.write(src + "\n")
            q = subprocess.run([capstanc, "build", "--strict", "-o", os.path.join(d, name + ".c"), api, bad_prog], capture_output=True, text=True)
            if q.returncode == 0 or "error[CAP-PRIVATE]" not in q.stdout + q.stderr:
                print(f"FAIL {name}: a caller program must be rejected with error[CAP-PRIVATE]:\n" + (q.stdout + q.stderr)[-800:])
                return 1
    print(f"seachest api: {len(want)} service results match the independently checked expected output "
          f"(12 self-tests forced to fail, both PCTs, every algorithm and hybrid); {len(MUST_FAIL)} programs that reach into keys or the module are rejected")
    return 0


if __name__ == "__main__":
    sys.exit(main())
