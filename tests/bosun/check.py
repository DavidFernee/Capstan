#!/usr/bin/env python3
"""Bosun's Locker, the transactional core (lib/bosun/locker.cap).

    check.py [CAPSTAN]          CAPSTAN defaults to bin/capstan

1. Runs the three test programs: behaviour, every interleaving of small transactions against the
   independent strict-serializability checker, and the log cut and damaged at every byte.
2. Checks that each program in reject/ does not compile, for the reason its first line gives:
   these are the misuses the module promises cannot be written. The error must be on a line of
   that program, so a fault in the library is never taken for the refusal.
"""
import concurrent.futures, glob, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BASE = [os.path.join(ROOT, p) for p in ("lib/seachest/api.cap", "lib/bosun/locker.cap", "tests/bosun/bank.cap")]
CHECKER = os.path.join(ROOT, "verification/bosuns_locker_history.cap")
PROGRAMS = [("locker_tests.cap", []), ("locker_history_tests.cap", [CHECKER]), ("locker_recovery_tests.cap", [])]
MIN_REJECTS = 18


def run(cmd):
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=900)
    return r.returncode, r.stdout


def test(capstan, name, extra):
    code, out = run([capstan, "test", "--strict", *BASE, *extra, os.path.join(HERE, name)])
    return "" if code == 0 and ", 0 failed" in out else f"{name}: status {code}\n{out}"


def reject(capstan, path):
    with open(path) as f:
        first = f.readline().strip()
    if not first.startswith("// expect: "):
        return f"{path}: no expectation"
    want = first[len("// expect: "):]
    code, out = run([capstan, "check", "--strict", *BASE, path])
    name = os.path.basename(path)
    if code == 0:
        return f"{name}: compiled, but {want} was expected"
    if any(name + ":" in line and "error" in line and want in line for line in out.splitlines()):
        return ""
    return f"{name}: {want} was expected\n{out}"


def main():
    capstan = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "bin/capstan")
    rejects = sorted(glob.glob(os.path.join(HERE, "reject", "*.cap")))
    if len(rejects) < MIN_REJECTS:
        sys.exit(f"only {len(rejects)} programs in reject/, at least {MIN_REJECTS} expected")
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        jobs = [pool.submit(test, capstan, n, x) for n, x in PROGRAMS]
        jobs += [pool.submit(reject, capstan, p) for p in rejects]
        bad = [m for m in (j.result() for j in jobs) if m]
    if bad:
        sys.exit("\n".join(bad))
    print(f"Bosun's Locker: {len(PROGRAMS)} test programs pass, {len(rejects)} misuses do not compile")


if __name__ == "__main__":
    main()
