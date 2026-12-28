#!/usr/bin/env python3
"""The hash builtins agree with Python's hashlib, in the C and native builds.

    builtins_reference.py CAPSTANC CC WORKDIR [--native]

Since #791 both backends compile the builtins to the same Seachest source, so comparing the C
build with the native one checks one implementation against itself. This test compares each
build with an independent reference instead (hashlib, as stage 0 also uses), through the
builtins as a program calls them (tests/native/crypto.cap):

1. hash() of 230 generated lines (lengths 0 to 3,000) and of one million 'a's is
   "cap1$sha256$" + SHA-256 of the line; hash_verify() accepts it and rejects a changed line.
2. Each malformed record has a fixed expected outcome: hash_verify() is false for a text whose
   correct digest it holds (empty, truncated, extended, another or an unknown algorithm,
   upper-case hex, a missing or extra field, no tag), and true for the well-formed one.
"""
import hashlib, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
M64 = (1 << 64) - 1


# crypto.cap hashes each line as escape_json() gives it (hash() refuses input as it stands, since it
# may be a password), so the characters that would escape are not used: every length stays exact.
PLAIN = str.maketrans('"\\<>&', "QBLGA")


def gen_lines():
    s = 88172645463325252
    out = []
    for n in list(range(0, 200)) + [200 + 13 * i for i in range(30)]:
        line = []
        for _ in range(n):
            s ^= s >> 12
            s = (s ^ (s << 25)) & M64
            s ^= s >> 27
            line.append(chr(32 + ((s * 2685821657736338717) & M64) % 95))
        out.append("".join(line).translate(PLAIN))
    out.append("a" * 1000000)
    return out


def build(capstanc, cc, work, native):
    prog = [os.path.join(ROOT, "lib/std/text.cap"), os.path.join(ROOT, "tests/native/crypto.cap")]
    out = {}
    c = os.path.join(work, "ref.c")
    r = subprocess.run([capstanc, "build", "-o", c, *prog], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("FAIL C build: " + (r.stdout + r.stderr)[-600:])
    subprocess.run([cc, "-O2", "-std=gnu11", "-w", "-I", os.path.join(ROOT, "runtime"), c, "-o", os.path.join(work, "ref_c")], check=True)
    out["C"] = os.path.join(work, "ref_c")
    if native:
        exe = os.path.join(work, "ref_n")
        r = subprocess.run([capstanc, "native", "-o", exe, "--rt", os.path.join(ROOT, "lib/native/rt.cap"), *prog], capture_output=True, text=True)
        if r.returncode != 0:
            sys.exit("FAIL native build: " + (r.stdout + r.stderr)[-600:])
        os.chmod(exe, 0o700)
        out["native"] = exe
    return out


def call(exe, *args):
    # Decision 18: crypto.cap reaches the file it hashes only through the directory
    # bin/capstan-launch opens and passes.
    launch = [sys.executable, "-I", "-S", os.path.join(ROOT, "bin", "capstan-launch")]
    r = subprocess.run(launch + [exe, *args], capture_output=True, text=True, timeout=900)
    return r.stdout.strip() if r.returncode == 0 else f"status {r.returncode}"


def main():
    capstanc, cc, work = sys.argv[1:4]
    native = "--native" in sys.argv[4:]
    os.makedirs(work, exist_ok=True)
    exes = build(capstanc, cc, work, native)
    lines = gen_lines()
    path = os.path.join(work, "lines.txt")
    with open(path, "w") as f:
        f.write("\n".join(lines))
    want_hash = ["cap1$sha256$" + hashlib.sha256(l.encode()).hexdigest() + " true false" for l in lines]
    dk = hashlib.sha256(b"correct horse").hexdigest()
    good = "cap1$sha256$" + dk
    malformed = ["", "cap1$", "cap1$sha256$", good[:-1], good + "0", good + "$00", dk, "sha256$" + dk,
                 "cap1$sha256" + dk, "cap1$sha512$" + dk, "cap1$md5$" + dk, "cap2$sha256$" + dk,
                 "cap1$sha256$" + dk.upper(), "CAP1$SHA256$" + dk, "cap1$sha256$$" + dk, " " + good,
                 "cap1$sha256$" + hashlib.sha256(b"Correct horse").hexdigest()]
    failures = []
    for be, exe in exes.items():
        got = call(exe, "hash", path).splitlines()
        if got != want_hash:
            bad = next((i for i, (g, w) in enumerate(zip(got, want_hash)) if g != w), min(len(got), len(want_hash)))
            failures.append(f"{be} hash(): line {bad} (length {len(lines[bad]) if bad < len(lines) else '?'}) differs from hashlib")
        if call(exe, "verify", "correct horse", good) != "true":
            failures.append(f"{be}: a hashlib record does not verify")
        for m in malformed:
            got = call(exe, "verify", "correct horse", m)
            if got != "false":
                failures.append(f"{be}: malformed record {m[:60]!r} gave {got!r}, want 'false'")
    if failures:
        print("FAIL " + "\nFAIL ".join(failures))
        return 1
    print(f"builtins agree with hashlib in {' and '.join(exes)}: hash() of {len(lines)} lines up to one million 'a's, "
          f"a hashlib record verifies, {len(malformed)} malformed or wrong records each rejected")
    return 0


if __name__ == "__main__":
    sys.exit(main())
