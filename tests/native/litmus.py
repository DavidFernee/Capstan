#!/usr/bin/env python3
"""The order of memory accesses that native actors rely on, tried on this machine (concurrency step N4).

litmus.c has the tests and what each must never show. The locked instructions and mfence in it are the bytes of
lib/hol/x64atomic_tests.cap, which tests/native/atomic.py finds in what the compiler writes.
Then twice an instruction is taken away, and the outcome it rules out must show: a lock taken with a plain
store loses additions, and SB with nothing between the store and the load shows both old values. A machine
with one processor cannot show the second.

Usage: HOST_CC=cc litmus.py ROOT WORK [ROUNDS]
"""

import os
import platform
import re
import subprocess
import sys

MOV = "48890a"      # mov [rdx], rcx
NOP = "0f1f00"      # nop [rax]


def build(root, work, name, codes):
    out = os.path.join(work, name)
    flags = ["-D{}=\"{}\"".format(k, ",".join("0x" + v[i:i + 2] for i in range(0, len(v), 2))) for k, v in codes.items()]
    cc = os.environ.get("HOST_CC", "cc").split()
    r = subprocess.run([*cc, "-std=gnu11", "-O2", "-pthread", *flags, "-o", out, os.path.join(root, "tests", "native", "litmus.c")],
                       capture_output=True, text=True, check=False)
    if r.returncode:
        raise SystemExit(f"litmus.c does not build:\n{r.stderr[:2000]}")
    return out


def counts(path, rounds):
    r = subprocess.run([path, str(rounds)], capture_output=True, text=True, check=False, timeout=300)
    if r.returncode:
        raise SystemExit(f"litmus: status {r.returncode} {r.stderr[:300]}")
    return {k: int(v) for k, v in (line.split() for line in r.stdout.splitlines())}


def shows(path, rounds, name):
    """Whether what may happen does, in a few tries: on a busy computer the threads seldom run at once."""
    return any(counts(path, rounds)[name] for _ in range(20))


def main():
    root, work = sys.argv[1:3]
    rounds = int(sys.argv[3]) if len(sys.argv) > 3 else 1000000
    if platform.machine() != "x86_64":
        print("native memory order: not an x86-64 machine, nothing to try")
        return 0
    os.makedirs(work, exist_ok=True)
    with open(os.path.join(root, "lib", "hol", "x64atomic_tests.cap"), encoding="utf-8") as f:
        codes = dict(re.findall(r'^const string (\w+) = "([0-9a-f]+)";$', f.read(), re.M))
    exe = build(root, work, "litmus", codes)
    seen = counts(exe, rounds)
    wrong = {k: v for k, v in seen.items() if v and k != "SB"}
    if wrong:
        return f"outcomes that must never be: {wrong}"
    several = len(os.sched_getaffinity(0)) > 1
    if several:
        # A lock that is only looked at and then stored to, not taken in one step.
        if not shows(build(root, work, "weak", {**codes, "LOCK_CMPXCHG": MOV + "31c0"}), rounds, "lock"):
            return "a lock that lets two in at once loses no addition here, so this test shows nothing"
        bare = build(root, work, "bare", {**codes, "MFENCE": NOP})
        if not (seen["SB"] or shows(exe, rounds, "SB")) or not shows(bare, rounds, "SB+mfence"):
            return "a store and a later load never change places here, so this test shows nothing"
    print(f"native memory order: 8 tests, {rounds} rounds each, never what they forbid"
          + ("; without a lock or a fence, what they rule out shows" if several else " (one processor: no two threads at once)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
