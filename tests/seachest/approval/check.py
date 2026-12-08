#!/usr/bin/env python3
"""Seachest's approved-service indicator tracks what was validated.

    check.py CAPSTANC CC [CFLAGS...]

Found by the third independent audit (docs/seachest/README.md):
- M-2: HKDF and PBKDF2 results are approved only within the parameters registered for CAVP
  testing (tools/seachest/acvp/registration.json);
- M-3: AES-GCM sealing is approved only under a key the module generated, whose 2^32
  invocations it counts; sealing under an imported key works but is not approved;
- L-2: a zeroised handle reports neither approved mode nor random bytes available;
- key wrapping (AES-256 KW) is approved, and an AES-GCM key unwrapped from a blob counts as
  imported: it opens with approval, but its seals are not approved.

In the native build (the validated module, Linux x86-64) the values must be as WANT; in a C
build, which is never the validated module, every value must be false. So must they be in a
native build compiled with --seachest-tests, which can reach the module's internals and test
services and so is never the validated module either (the program uses only the services, so
it builds both ways).
"""
import os, platform, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
WANT = ["hkdf-ikm-27 false", "hkdf-ikm-28 true", "hkdf-ikm-8192 true", "hkdf-ikm-8193 false",
        "hkdf-output-256 true", "hkdf-output-257 false",
        "kdf-secret-27 false", "kdf-secret-28 true", "kdf-secret-8192 true", "kdf-secret-8193 false",
        "kdf-output-256 true", "kdf-output-257 false",
        "pbkdf2-password-7 false", "pbkdf2-password-8 true", "pbkdf2-password-129 false", "pbkdf2-output-513 false",
        "pbkdf2-salt-512 true", "pbkdf2-salt-513 false",
        "pbkdf2-iter-600000-out-32 true", "pbkdf2-iter-37500-out-33 true", "pbkdf2-iter-37501-out-33 false",
        "pbkdf2-iter-37500-out-64 true", "pbkdf2-iter-37501-out-64 false",
        "pbkdf2-sha512-iter-37501-out-64 false", "pbkdf2-sha512-iter-600000-out-64 false",
        "kem-256-encapsulate true", "kem-256-decapsulate true",
        "kem-257-encapsulate false", "kem-257-decapsulate false",
        "gcm-seal-generated-key true", "gcm-seal-imported-key false", "gcm-open-imported-key true",
        "kw-key-generate true", "kw-wrap true", "kw-unwrap true", "kw-unwrapped-gcm-seal false", "kw-unwrapped-gcm-open true",
        "status-open true true", "status-zeroised false false"]


def as_c(lines):
    out = []
    for l in lines:
        name, *vals = l.split()
        if name == "status-open":
            vals = ["false", "true"]
        elif name == "status-zeroised":
            vals = ["false", "false"]
        else:
            vals = ["false"]
        out.append(" ".join([name] + vals))
    return out


def run(exe, want, label):
    p = subprocess.run([exe], capture_output=True, text=True, timeout=600)
    got = p.stdout.splitlines()
    if p.returncode != 0 or got != want:
        print("FAIL %s build: expected\n  %s\ngot\n  %s" % (label, "\n  ".join(want), "\n  ".join(got) + p.stderr[-300:]))
        return False
    return True


def main():
    capstanc, cc, flags = sys.argv[1], sys.argv[2], sys.argv[3:]
    api, prog = os.path.join(ROOT, "lib", "seachest", "api.cap"), os.path.join(HERE, "approval.cap")
    native = platform.system() == "Linux" and platform.machine() in ("x86_64", "AMD64")
    with tempfile.TemporaryDirectory() as d:
        c, exe = os.path.join(d, "a.c"), os.path.join(d, "a")
        r = subprocess.run([capstanc, "build", "--strict", "-o", c, api, prog], capture_output=True, text=True)
        if r.returncode != 0:
            print("FAIL approval program does not compile:\n" + (r.stdout + r.stderr)[-2000:])
            return 1
        subprocess.run([cc] + flags + [c, "-o", exe, "-lm"], check=True)
        if not run(exe, as_c(WANT), "C"):
            return 1
        if native:
            nexe = os.path.join(d, "n")
            r = subprocess.run([capstanc, "native", "-o", nexe, "--rt", os.path.join(ROOT, "lib", "native", "rt.cap"), api, prog],
                               capture_output=True, text=True)
            if r.returncode != 0:
                print("FAIL approval program does not build natively:\n" + (r.stdout + r.stderr)[-2000:])
                return 1
            os.chmod(nexe, 0o700)
            if not run(nexe, WANT, "native"):
                return 1
            texe = os.path.join(d, "t")
            r = subprocess.run([capstanc, "native", "--seachest-tests", "-o", texe, "--rt", os.path.join(ROOT, "lib", "native", "rt.cap"), api, prog],
                               capture_output=True, text=True)
            if r.returncode != 0:
                print("FAIL approval program does not build natively with --seachest-tests:\n" + (r.stdout + r.stderr)[-2000:])
                return 1
            os.chmod(texe, 0o700)
            if not run(texe, as_c(WANT), "native --seachest-tests"):
                return 1
    where = "C and native builds; every value false in a --seachest-tests build" if native else "C build (native not run: not Linux x86-64)"
    print("seachest approval: the indicator is false outside the registered one-step KDF, HKDF and PBKDF2 ranges, for sealing under an imported key, and on a zeroised handle (%d cases; %s)" % (len(WANT), where))
    return 0


if __name__ == "__main__":
    sys.exit(main())
