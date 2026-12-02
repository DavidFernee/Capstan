#!/usr/bin/env python3
"""Seachest timer probe: measure this machine's clock as the CPU-jitter noise source sees it.

    check.py CAPSTANC CC [CFLAGS...]

Builds tests/seachest/timer/timer.cap with --seachest-tests: natively on Linux x86-64
(the build intended for validation), with the C backend elsewhere. It reports:

- the clock's observed resolution (smallest positive delta between two reads);
- its quantum (the greatest common divisor of those deltas);
- how often two reads are equal.

For the jitter walk at 64 to 16,384 steps per sample, it also reports the median sample
time and how concentrated the sample values are.

This is a measurement, so it has no pass mark of its own. It fails only if the probe does
not build or run, or its output is malformed. CI logs keep the figures for each runner,
which are the data for calibrating the noise source to the timer (docs/seachest/ENTROPY.md;
#804). The entropy claims themselves are tested by the health tests and NIST's assessment.
"""
import os, platform, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
READS = re.compile(r"^reads (\d+) zero (\d+) min (\d+) gcd (\d+) distinct (\d+)$")
STEPS = re.compile(r"^steps (\d+) median (-?\d+) mcv (\d+) of (\d+) distinct (\d+)$")


def main():
    capstanc, cc, flags = sys.argv[1], sys.argv[2], sys.argv[3:]
    native = platform.system() == "Linux" and platform.machine() in ("x86_64", "AMD64")
    prog = os.path.join(HERE, "timer.cap")
    with tempfile.TemporaryDirectory() as d:
        exe = os.path.join(d, "timer")
        if native:
            r = subprocess.run([capstanc, "native", "--seachest-tests", "-o", exe, "--rt", os.path.join(ROOT, "lib", "native", "rt.cap"), prog],
                               capture_output=True, text=True)
        else:
            r = subprocess.run([capstanc, "build", "--strict", "--seachest-tests", "-o", exe + ".c", prog], capture_output=True, text=True)
            if r.returncode == 0:
                r = subprocess.run([cc] + flags + ["-I", os.path.join(ROOT, "runtime"), exe + ".c", "-o", exe, "-lm"], capture_output=True, text=True)
        if r.returncode != 0:
            print("FAIL the timer probe does not build:\n" + (r.stdout + r.stderr)[-2000:])
            return 1
        os.chmod(exe, 0o700)
        p = subprocess.run([exe], capture_output=True, text=True, timeout=600)
    lines = p.stdout.splitlines()
    if p.returncode != 0 or len(lines) != 10:
        print("FAIL the timer probe (exit %d): %s" % (p.returncode, (p.stdout + p.stderr)[-800:]))
        return 1
    m = READS.match(lines[0])
    rows = [STEPS.match(l) for l in lines[1:]]
    if not m or not all(rows):
        print("FAIL the timer probe's output is malformed:\n" + p.stdout[-800:])
        return 1
    n, zero, least, g, distinct = (int(v) for v in m.groups())
    sweep = "; ".join("%s steps %s ns mcv %s/%s (%s values)" % r.groups() for r in rows)
    print("seachest timer (%s %s, %s build): %d reads, %d equal, resolution %d ns, quantum %d ns, %d distinct deltas; jitter walk: %s"
          % (platform.system(), platform.machine(), "native" if native else "C", n, zero, least, g, distinct, sweep))
    return 0


if __name__ == "__main__":
    sys.exit(main())
