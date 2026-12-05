#!/usr/bin/env python3
"""An approved path from key establishment to authenticated encryption.

    check.py CAPSTANC CC [CFLAGS...]

seachest_kem_encapsulate_aead gives the sender an AES-256-GCM key that never leaves the
module, made and counted by it, so sealing under it is approved (IG C.H), as with
seachest_aead_key_generate. seachest_kem_decapsulate_aead gives the receiver a key that
opens those seals and never seals: the sender holds the same key, and only one party's seals
can be counted. For each kind (ECDH P-256, ECDH P-384, ML-KEM-1024, hybrid):

- the sender's encapsulation and seal, and the receiver's decapsulation and open, are
  approved natively, and the plaintext comes back;
- the receiver's key cannot seal;
- other info, the byte-returning KEM with the same info (its own HKDF salt), a changed
  ciphertext byte, and another module handle give no key that opens the message.

Wrong lengths, an unknown kind and long info are refused. The program uses only the public
API, so it builds as an ordinary program (no --seachest-tests). In a C build, which is never
the validated module, every approved value is false and everything else is the same.
"""
import os, platform, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
APPROVED = ("encapsulate", "seal", "decapsulate")


def want(native):
    out = []
    t = "true" if native else "false"
    for k in ("p256", "p384", "mlkem", "hybrid"):
        out += ["%s-encapsulate %s" % (k, t), "%s-seal %s" % (k, t), "%s-decapsulate %s" % (k, t),
                "%s-open %s true" % (k, t), "%s-receiver-seal refused" % k, "%s-wrong-info refused" % k,
                "%s-bytes-key refused" % k, "%s-tampered refused" % k, "%s-other-handle refused" % k]
    return out + ["short-public-key refused", "unknown-kind refused", "long-info refused"]


def run(exe, expect, label):
    p = subprocess.run([exe], capture_output=True, text=True, timeout=900)
    got = p.stdout.splitlines()
    if p.returncode != 0 or got != expect:
        diff = [("want %r got %r" % (w, g)) for w, g in zip(expect, got + [""] * len(expect)) if w != g]
        print("FAIL %s build:\n  %s\n%s" % (label, "\n  ".join(diff[:12]), p.stderr[-400:]))
        return False
    return True


def main():
    capstanc, cc, flags = sys.argv[1], sys.argv[2], sys.argv[3:]
    api, prog = os.path.join(ROOT, "lib", "seachest", "api.cap"), os.path.join(HERE, "kem_aead.cap")
    native = platform.system() == "Linux" and platform.machine() in ("x86_64", "AMD64")
    with tempfile.TemporaryDirectory() as d:
        c, exe = os.path.join(d, "k.c"), os.path.join(d, "k")
        r = subprocess.run([capstanc, "build", "--strict", "-o", c, api, prog], capture_output=True, text=True)
        if r.returncode != 0:
            print("FAIL the KEM-AEAD program does not compile:\n" + (r.stdout + r.stderr)[-2000:])
            return 1
        subprocess.run([cc] + flags + [c, "-o", exe, "-lm"], check=True)
        if not run(exe, want(False), "C"):
            return 1
        if native:
            nexe = os.path.join(d, "n")
            r = subprocess.run([capstanc, "native", "-o", nexe, "--rt", os.path.join(ROOT, "lib", "native", "rt.cap"), api, prog],
                               capture_output=True, text=True)
            if r.returncode != 0:
                print("FAIL the KEM-AEAD program does not build natively:\n" + (r.stdout + r.stderr)[-2000:])
                return 1
            os.chmod(nexe, 0o700)
            if not run(nexe, want(True), "native"):
                return 1
    where = "C and native builds" if native else "C build (native not run: not Linux x86-64)"
    print("seachest kem-aead: for ECDH P-256 and P-384, ML-KEM-1024 and the hybrid, the sender's KEM-derived AES-256-GCM key seals approved and the receiver's opens and never seals; "
          "other info, the byte KEM's key, a changed ciphertext and another handle open nothing (%d cases; %s)" % (len(want(True)), where))
    return 0


if __name__ == "__main__":
    sys.exit(main())
