#!/usr/bin/env python3
"""Seachest's error state is process-wide, in the C and (on Linux x86-64) native builds.

    check.py CAPSTANC CC [CFLAGS...]
"""
import os, platform, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
PROCESS = "error state: the module entered the error state elsewhere in this process"
WANT = [
    "early ok 32 false validated true",
    "local-fail error error state: SHA-256 self-test failed",
    "early-after-local ok 32 false validated true",
    "hash-after-local cap1$sha256$",
    "process-fail error error state: SHA-256 self-test failed",
    "early-after error " + PROCESS + " / false [" + PROCESS + "]",
    "late false [error state: the module is in the error state for this process] error error state: the module is in the error state for this process",
    "old-key error error state: the module is in the error state for this process",
]
STOP = "Seachest is in the error state for this process [CWE-1240 prevented]"


def check(label, exe):
    p = subprocess.run([exe], capture_output=True, text=True, timeout=300)
    # The program is a --seachest-tests build, so no result is approved in either build. What
    # a build of the validated module would report ("validated") is true only natively (a C
    # build has no sealed image).
    want = WANT if label == "native" else [w.replace("validated true", "validated false") for w in WANT]
    if p.returncode != 0 or p.stdout.splitlines() != want:
        return f"FAIL {label}: exit {p.returncode}\n{p.stdout}\n{p.stderr[-400:]}"
    q = subprocess.run([exe, "builtin"], capture_output=True, text=True, timeout=300)
    if q.returncode != 101 or STOP not in q.stderr or "builtin cap1" in q.stdout:
        return f"FAIL {label}: a hash builtin after a process-wide failure must stop the program (exit {q.returncode})\n{q.stderr[-400:]}"
    return ""


def main():
    capstanc, cc, flags = sys.argv[1], sys.argv[2], sys.argv[3:]
    api, prog = os.path.join(ROOT, "lib/seachest/api.cap"), os.path.join(HERE, "process_test.cap")
    builds = []
    with tempfile.TemporaryDirectory() as d:
        c, exe = os.path.join(d, "p.c"), os.path.join(d, "p")
        r = subprocess.run([capstanc, "build", "--strict", "--seachest-tests", "-o", c, api, prog], capture_output=True, text=True)
        if r.returncode != 0:
            print("FAIL build:\n" + (r.stdout + r.stderr)[-1500:])
            return 1
        subprocess.run([cc] + flags + [c, "-o", exe, "-lm"], check=True)
        err = check("C", exe)
        if err:
            print(err)
            return 1
        builds.append("C")
        if platform.system() == "Linux" and platform.machine() == "x86_64":
            nexe = os.path.join(d, "pn")
            r = subprocess.run([capstanc, "native", "--seachest-tests", "-o", nexe, "--rt", os.path.join(ROOT, "lib/native/rt.cap"), api, prog], capture_output=True, text=True)
            if r.returncode != 0:
                print("FAIL native build:\n" + (r.stdout + r.stderr)[-1500:])
                return 1
            os.chmod(nexe, 0o700)
            err = check("native", nexe)
            if err:
                print(err)
                return 1
            builds.append("native")
    print("seachest process: one handle's failure fails every handle, old keys and the hash builtins (the program stops); "
          "a test handle's own failure stays its own; in " + " and ".join(builds))
    return 0


if __name__ == "__main__":
    sys.exit(main())
