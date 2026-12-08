#!/usr/bin/env python3
"""AES-256-CMAC (SP 800-38B) and AES-GMAC (SP 800-38D) through Seachest's public API.

    check.py CAPSTANC CC [CFLAGS...]

These are Capstan's MACs under the strict ASD list (CRYPTOGRAPHIC-ADMISSIBILITY §1.2). mac.cap
uses only the services, so it builds as an ordinary program. This checks:

- CMAC tags for messages of 0, 15, 16, 17, 32 and 1,000 bytes (both subkeys) against
  pyca/cryptography; verification of the right tag, and refusal of a changed tag or message;
  a 15-byte tag, a 31-byte key, a zeroised key and another handle's key are refused; a
  generated key's tags verify.
- GMAC: under a generated AEAD key the mac is IV || tag (28 bytes) and verifies, and a
  changed tag, IV or message does not; under an imported key the mac verifies with
  pyca/cryptography's AES-GCM (empty plaintext, the message as associated data) and is not
  approved, like sealing; the receiver's key from key establishment verifies the sender's
  GMAC but cannot make one.

Natively (the validated module) results under the module's keys are approved; in a C build
nothing is.
"""
import os, platform, subprocess, sys, tempfile
from cryptography.hazmat.primitives.cmac import CMAC
from cryptography.hazmat.primitives.ciphers import algorithms
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))


def counting(n, start):
    return bytes((start + 7 * i) & 0xFF for i in range(n))


def cmac(key, msg):
    c = CMAC(algorithms.AES(key))
    c.update(msg)
    return c.finalize().hex()


def want(native):
    t = "true" if native else "false"
    k = counting(32, 1)
    w = ["cmac-import " + t]
    for n in (0, 15, 16, 17, 32, 1000):
        w.append("cmac-%d %s %s" % (n, cmac(k, counting(n, 9)), t))
    w += ["cmac-verify true " + t, "cmac-verify-changed-tag false " + t, "cmac-verify-changed-message false " + t,
          "cmac-verify-short-tag error CMAC tag must be 16 bytes", "cmac-after-zeroise error key has been zeroised",
          "cmac-import-31 error CMAC key must be 32 bytes", "cmac-generated 16 %s %s true %s" % (t, t, t),
          "cmac-other-handle error the key belongs to another module handle",
          "gmac-generated 28 " + t, "gmac-verify true " + t, "gmac-verify-changed-tag false " + t,
          "gmac-verify-changed-iv false " + t, "gmac-verify-changed-message false " + t,
          "gmac-verify-short error GMAC must be 28 bytes: IV and tag",
          None,  # gmac-imported: checked with pyca below
          "gmac-receiver-makes error this key opens only: it came from seachest_kem_decapsulate_aead, and only its sender seals under it",
          "gmac-receiver-verifies true " + t]
    return w


def run(exe, native, label):
    p = subprocess.run([exe], capture_output=True, text=True, timeout=900)
    got = p.stdout.splitlines()
    expect = want(native)
    if p.returncode != 0 or len(got) != len(expect):
        return "FAIL %s build: exit %d, %d lines for %d\n%s\n%s" % (label, p.returncode, len(got), len(expect), "\n".join(got[-5:]), p.stderr[-400:])
    for w, g in zip(expect, got):
        if w is None:
            # gmac-imported <iv||tag hex> <approved>: never approved (an imported key), and the
            # tag must verify with pyca's AES-GCM over the message as associated data.
            parts = g.split()
            if len(parts) != 3 or parts[0] != "gmac-imported" or parts[2] != "false":
                return "FAIL %s build: %r" % (label, g)
            mac = bytes.fromhex(parts[1])
            try:
                AESGCM(counting(32, 2)).decrypt(mac[:12], mac[12:], counting(20, 1))
            except (InvalidTag, ValueError):
                return "FAIL %s build: the GMAC under an imported key does not verify with pyca: %r" % (label, g)
        elif g != w:
            return "FAIL %s build:\n  want %r\n  got  %r" % (label, w, g)
    return ""


def main():
    capstanc, cc, flags = sys.argv[1], sys.argv[2], sys.argv[3:]
    api, prog = os.path.join(ROOT, "lib", "seachest", "api.cap"), os.path.join(HERE, "mac.cap")
    native = platform.system() == "Linux" and platform.machine() in ("x86_64", "AMD64")
    with tempfile.TemporaryDirectory() as d:
        c, exe = os.path.join(d, "m.c"), os.path.join(d, "m")
        r = subprocess.run([capstanc, "build", "--strict", "-o", c, api, prog], capture_output=True, text=True)
        if r.returncode != 0:
            print("FAIL the MAC program does not compile:\n" + (r.stdout + r.stderr)[-2000:])
            return 1
        subprocess.run([cc] + flags + [c, "-o", exe, "-lm"], check=True)
        why = run(exe, False, "C")
        if not why and native:
            nexe = os.path.join(d, "n")
            r = subprocess.run([capstanc, "native", "-o", nexe, "--rt", os.path.join(ROOT, "lib", "native", "rt.cap"), api, prog],
                               capture_output=True, text=True)
            if r.returncode != 0:
                print("FAIL the MAC program does not build natively:\n" + (r.stdout + r.stderr)[-2000:])
                return 1
            os.chmod(nexe, 0o700)
            why = run(nexe, True, "native")
        if why:
            print(why)
            return 1
    where = "C and native builds" if native else "C build (native not run: not Linux x86-64)"
    print("seachest mac: AES-256-CMAC agrees with pyca/cryptography for 0..1,000-byte messages and refuses changed tags; "
          "AES-GMAC verifies with pyca's AES-GCM, counts with sealing and opens-only keys cannot make one (%d cases; %s)" % (len(want(True)), where))
    return 0


if __name__ == "__main__":
    sys.exit(main())
