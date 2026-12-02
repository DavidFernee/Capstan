#!/usr/bin/env python3
"""Seachest's integrity test (design §6.1, stage L6), on the native backend.

    check.py CAPSTANC CC [CFLAGS...]

The native backend emits Seachest's functions as one contiguous block and seals its
SHA-256 into the executable. This builds integrity_test.cap natively and checks:
- unchanged, the integrity test passes and the module serves;
- with one byte changed inside a Seachest function the test never calls before the
  integrity test runs (sc_mldsa_verify_mu, located with --map), the module enters the
  error state and refuses every service, and hash() stops the program;
- the C build reports the test as not applicable (it carries no sealed block).
Skipped, with a note, where the native backend does not run (not Linux x86-64).
"""
import os, platform, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
TEXT_BASE = 0x400000
FAILED = "error state: integrity test failed: Seachest's code does not match the digest sealed when it was built"
NOT_APPLICABLE = "not applicable: a C build carries no sealed code block (only the native executable is the validated module)"


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=300)


def main():
    capstanc, cc, flags = sys.argv[1], sys.argv[2], sys.argv[3:]
    api, prog = os.path.join(ROOT, "lib/seachest/api.cap"), os.path.join(HERE, "integrity_test.cap")
    with tempfile.TemporaryDirectory() as d:
        c, cexe = os.path.join(d, "i.c"), os.path.join(d, "ic")
        r = run([capstanc, "build", "--strict", "-o", c, api, prog])
        if r.returncode != 0:
            print("FAIL C build:\n" + (r.stdout + r.stderr)[-1500:])
            return 1
        subprocess.run([cc] + flags + [c, "-o", cexe, "-lm"], check=True)
        p = run([cexe])
        if p.returncode != 0 or p.stdout.splitlines()[:3] != ["integrity " + NOT_APPLICABLE, "operational true []", "digest ok 32 false"]:
            print(f"FAIL C build: integrity must be not applicable and the module must serve:\n{p.stdout}{p.stderr[-300:]}")
            return 1
        if not (platform.system() == "Linux" and platform.machine() == "x86_64"):
            print("seachest integrity: C build reports not applicable; native checks skipped (not Linux x86-64)")
            return 0
        exe, mp = os.path.join(d, "in"), os.path.join(d, "in.map")
        r = run([capstanc, "native", "-o", exe, "--rt", os.path.join(ROOT, "lib/native/rt.cap"), "--map", mp, api, prog])
        if r.returncode != 0:
            print("FAIL native build:\n" + (r.stdout + r.stderr)[-1500:])
            return 1
        os.chmod(exe, 0o700)
        p = run([exe])
        want = ["integrity verified", "operational true []", "digest ok 32 true"]
        if p.returncode != 0 or p.stdout.splitlines() != want:
            print(f"FAIL native build: unchanged, the integrity test must pass:\n{p.stdout}{p.stderr[-300:]}")
            return 1
        addr = None
        with open(mp) as f:
            for line in f:
                h, _, name = line.strip().partition(" ")
                if name == "sc_mldsa_verify_mu":
                    addr = int(h, 16)
        if addr is None:
            print("FAIL the symbol map has no sc_mldsa_verify_mu")
            return 1
        with open(exe, "rb") as f:
            image = bytearray(f.read())
        off = addr - TEXT_BASE + 16
        image[off] ^= 0x01
        bad = os.path.join(d, "in_bad")
        with open(bad, "wb") as f:
            f.write(image)
        os.chmod(bad, 0o700)
        p = run([bad])
        want = ["integrity failed", f"operational false [{FAILED}]", f"digest error {FAILED}"]
        if p.returncode != 0 or p.stdout.splitlines() != want:
            print(f"FAIL native build with one byte changed: the module must enter the error state:\n{p.stdout}{p.stderr[-300:]}")
            return 1
        q = run([bad, "builtin"])
        if q.returncode != 101 or "Seachest is in the error state for this process" not in q.stderr:
            print(f"FAIL with one byte changed, hash() must stop the program (exit {q.returncode}):\n{q.stderr[-300:]}")
            return 1
        # hash() alone in a changed build: the builtins run the integrity test themselves.
        prog2 = os.path.join(d, "h.cap")
        with open(prog2, "w") as f:
            f.write('void main() { println(hash("x")); }\n')
        exe2, mp2 = os.path.join(d, "h"), os.path.join(d, "h.map")
        r = run([capstanc, "native", "-o", exe2, "--rt", os.path.join(ROOT, "lib/native/rt.cap"), "--map", mp2, prog2])
        if r.returncode != 0:
            print("FAIL native build of a hash() program:\n" + (r.stdout + r.stderr)[-800:])
            return 1
        os.chmod(exe2, 0o700)
        if run([exe2]).returncode != 0:
            print("FAIL an unchanged hash() program must run")
            return 1
        addr2 = None
        with open(mp2) as f:
            for line in f:
                h, _, name = line.strip().partition(" ")
                if name == "seachest_builtin_needs_rehash":
                    addr2 = int(h, 16)
        with open(exe2, "rb") as f:
            image = bytearray(f.read())
        image[addr2 - TEXT_BASE + 16] ^= 0x01
        with open(exe2 + "_bad", "wb") as f:
            f.write(image)
        os.chmod(exe2 + "_bad", 0o700)
        q = run([exe2 + "_bad"])
        if q.returncode != 101 or "Seachest integrity test failed" not in q.stderr:
            print(f"FAIL a hash() program with one byte of Seachest changed must stop (exit {q.returncode}):\n{q.stderr[-300:]}")
            return 1
    print("seachest integrity: native builds seal Seachest's code; one changed byte puts the module in the error state and stops the builtins; the C build reports not applicable")
    return 0


if __name__ == "__main__":
    sys.exit(main())
