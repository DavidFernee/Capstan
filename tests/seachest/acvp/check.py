#!/usr/bin/env python3
"""Seachest answers ACVP vector sets correctly, in the C and the native build.

    check.py CAPSTANC CC [CFLAGS...]

Builds tests/seachest/acvp/runner.cap with lib/seachest/api.cap, and runs
tools/seachest/acvp/acvp.py check over the vector sets in vectors/:

- vectors/nist: a subset of NIST's ACVP sample vector sets (usnistgov/ACVP-Server), cut
  by tools/seachest/acvp/trim.py to what Seachest answers;
- vectors/local: AES-256-GCM, PBKDF2 and P-256/P-384 ECDH sets, which NIST's sample draw
  lacks, written by tools/seachest/acvp/local_vectors.py with answers from
  pyca/cryptography.

Every set must have no failing test, and at least one test passed or (random answers
without pyca/cryptography) reported unchecked. Answers that depend on the
module's own randomness (ECDSA keys and signatures, GCM's IV, KAS AFT, hedged ML-DSA without
a replayed rnd) are checked with pyca/cryptography where it is installed and are otherwise
reported as unchecked, never as passed. On Linux CI runners (which have the library) an unchecked
answer fails the test, so a missing library cannot silently thin the evidence. The native build (Linux
x86-64) is the build intended for validation (nothing is validated yet); elsewhere only the
C build runs, with a note.
"""
import os, platform, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
ACVP = os.path.join(ROOT, "tools", "seachest", "acvp", "acvp.py")


def sets():
    out = []
    for kind in ("nist", "local"):
        d = os.path.join(HERE, "vectors", kind)
        out += [os.path.join(d, n) for n in sorted(os.listdir(d))]
    return out


def run_check(label, exe):
    r = subprocess.run([sys.executable, "-I", ACVP, "check", exe] + sets(), capture_output=True, text=True, timeout=1800)
    lines = [l for l in r.stdout.splitlines() if not l.startswith("    ")]
    total = 0
    for l in lines:
        m = re.match(r"(\S+)\s+(\d+) passed, (\d+) failed", l)
        if not m:
            continue
        passed, failed = int(m.group(2)), int(m.group(3))
        u = re.search(r"(\d+) random answer\(s\) not checked", l)
        if failed or passed + (int(u.group(1)) if u else 0) == 0:
            print(f"FAIL {label}: {l}\n" + r.stdout[-3000:] + r.stderr[-2000:])
            return None
        total += passed
    if r.returncode != 0 or total == 0:
        print(f"FAIL {label}: acvp.py exit {r.returncode}\n" + r.stdout[-3000:] + r.stderr[-2000:])
        return None
    unchecked = sum(int(n) for n in re.findall(r"(\d+) random answer\(s\) not checked", r.stdout))
    return total, unchecked


def main():
    capstanc, cc, flags = sys.argv[1], sys.argv[2], sys.argv[3:]
    api = os.path.join(ROOT, "lib", "seachest", "api.cap")
    prog = os.path.join(HERE, "runner.cap")
    with tempfile.TemporaryDirectory() as d:
        c = os.path.join(d, "runner.c")
        r = subprocess.run([capstanc, "build", "--strict", "--seachest-tests", "-o", c, api, prog], capture_output=True, text=True)
        if r.returncode != 0:
            print("FAIL runner does not compile:\n" + (r.stdout + r.stderr)[-2000:])
            return 1
        exe = os.path.join(d, "runner")
        subprocess.run([cc] + flags + [c, "-o", exe, "-lm"], check=True)
        results = {"C": run_check("C build", exe)}
        if results["C"] is None:
            return 1
        native = platform.system() == "Linux" and platform.machine() in ("x86_64", "AMD64")
        if native:
            nexe = os.path.join(d, "runner-native")
            r = subprocess.run([capstanc, "native", "--seachest-tests", "-o", nexe, "--rt", os.path.join(ROOT, "lib", "native", "rt.cap"), api, prog],
                               capture_output=True, text=True)
            if r.returncode != 0:
                print("FAIL native runner does not build:\n" + (r.stdout + r.stderr)[-2000:])
                return 1
            os.chmod(nexe, 0o700)
            results["native"] = run_check("native build", nexe)
            if results["native"] is None:
                return 1
    n = len(sets())
    if os.environ.get("GITHUB_ACTIONS") and platform.system() == "Linux" and any(v[1] for v in results.values()):
        print("FAIL random answers went unchecked in CI: install pyca/cryptography so that they are checked")
        return 1
    parts = ["%s %d passed%s" % (k, v[0], " (%d random answers unchecked: no pyca/cryptography)" % v[1] if v[1] else "")
             for k, v in results.items()]
    note = "" if native else "; native build not run (not Linux x86-64)"
    print("seachest ACVP: %d vector sets (NIST samples and local cross-checks), none failing: %s%s" % (n, ", ".join(parts), note))
    return 0


if __name__ == "__main__":
    sys.exit(main())
