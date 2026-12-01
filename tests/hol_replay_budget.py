#!/usr/bin/env python3
"""Run a replay test file and enforce its resource budget (RFC D5, §22.7 P-INFRA-02).

usage: hol_replay_budget.py CAPSTAN TESTFILE MAX_GB MAX_MINUTES

Runs `CAPSTAN test TESTFILE`, measures wall time and the peak resident memory of the processes
it starts, and fails if the tests fail or either budget is exceeded. Prints one line with the
figures, then the test output's own summary lines.
"""
import platform
import resource
import subprocess
import sys
import time


def main():
    capstan, test, max_gb, max_min = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
    t0 = time.time()
    try:
        p = subprocess.run([capstan, "test", test], capture_output=True, text=True, timeout=max_min * 60)
        rc, out = p.returncode, p.stdout + p.stderr
    except subprocess.TimeoutExpired as e:
        rc, out = -1, (e.stdout or b"").decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
    minutes = (time.time() - t0) / 60
    peak = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    # ru_maxrss is in kilobytes on Linux and bytes on macOS
    gb = peak / 2**30 if platform.system() == "Darwin" else peak / 2**20
    summary = [l for l in out.splitlines() if l.startswith("replay ") or "test(s)" in l or "rejected" in l or "FAIL" in l or "failed" in l]
    print("%.1f min (budget %.0f), peak %.2f GB (budget %.1f)" % (minutes, max_min, gb, max_gb))
    for line in summary[-12:]:
        print(line)
    if rc == -1:
        print("over the time budget")
        return 1
    if rc != 0:
        return 1
    if gb > max_gb:
        print("over the memory budget")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
