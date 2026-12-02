#!/usr/bin/env python3
"""Seachest's secret-dependent code takes the same time whatever the secret.

    check.py CAPSTANC CC [CFLAGS...]                  (CI: a quick run)
    check.py CAPSTANC CC [CFLAGS...] --samples N      (evidence: a long run, with a report)

Builds tests/seachest/timing/timing.cap (natively on Linux x86-64, the build intended for
validation; with the C backend elsewhere) and applies dudect's test to each operation: Welch's t-test
between the timings of the two input classes, on all samples and on samples cropped at the
50th, 75th, 90th, 95th and 99th percentiles (which removes interrupts and other outliers),
taking the largest |t|. dudect reads |t| > 4.5 as evidence of a leak and |t| > 10 as a
definite one. The report also gives, per operation, the smallest shift in mean time that
would have reached |t| = 4.5 in this run: a quiet result says only that no leak of at
least that size was seen.

- The positive control (an early-exit comparison) must show |t| > 10, or the measurement
  is too coarse to mean anything and the check fails.
- Any Seachest operation with |t| > 10 fails the check. Between 4.5 and 10 is reported,
  not failed: on a shared machine that range is within measurement noise for short runs.
  The evidence run (--samples 100000 or more, on a quiet machine) is what the Security
  Policy cites.
"""
import math, os, platform, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
CONTROL = "control-leaky-equal"
CROPS = [None, 50, 75, 90, 95, 99]


def welch(a, b):
    na, nb = len(a), len(b)
    if na < 10 or nb < 10:
        return 0.0
    ma, mb = sum(a) / na, sum(b) / nb
    va = sum((x - ma) ** 2 for x in a) / (na - 1)
    vb = sum((x - mb) ** 2 for x in b) / (nb - 1)
    den = math.sqrt(va / na + vb / nb)
    return 0.0 if den == 0 else (ma - mb) / den


def detectable(samples):
    """The smallest shift in mean time between the classes that would give |t| = 4.5 at the
    best of the crops: how large a leak this run could have seen, in nanoseconds."""
    pooled = sorted(t for _c, t in samples)
    best = None
    for p in CROPS:
        cut = pooled[min(len(pooled) - 1, len(pooled) * p // 100)] if p else None
        a = [t for c, t in samples if c == 0 and (cut is None or t <= cut)]
        b = [t for c, t in samples if c == 1 and (cut is None or t <= cut)]
        if len(a) < 10 or len(b) < 10:
            continue
        ma, mb = sum(a) / len(a), sum(b) / len(b)
        va = sum((x - ma) ** 2 for x in a) / (len(a) - 1)
        vb = sum((x - mb) ** 2 for x in b) / (len(b) - 1)
        d = 4.5 * math.sqrt(va / len(a) + vb / len(b))
        best = d if best is None else min(best, d)
    return best or 0.0


def max_t(samples):
    pooled = sorted(t for _c, t in samples)
    worst = 0.0
    for p in CROPS:
        cut = pooled[min(len(pooled) - 1, len(pooled) * p // 100)] if p else None
        a = [t for c, t in samples if c == 0 and (cut is None or t <= cut)]
        b = [t for c, t in samples if c == 1 and (cut is None or t <= cut)]
        worst = max(worst, abs(welch(a, b)))
    return worst


def main():
    argv = sys.argv[1:]
    samples = 1500
    if "--samples" in argv:
        i = argv.index("--samples")
        samples = int(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    capstanc, cc, flags = argv[0], argv[1], argv[2:]
    api = os.path.join(ROOT, "lib", "seachest", "api.cap")
    prog = os.path.join(HERE, "timing.cap")
    native = platform.system() == "Linux" and platform.machine() in ("x86_64", "AMD64")
    with tempfile.TemporaryDirectory() as d:
        exe = os.path.join(d, "timing")
        if native:
            r = subprocess.run([capstanc, "native", "--seachest-tests", "-o", exe, "--rt", os.path.join(ROOT, "lib", "native", "rt.cap"), api, prog],
                               capture_output=True, text=True)
        else:
            r = subprocess.run([capstanc, "build", "--strict", "--seachest-tests", "-o", exe + ".c", api, prog], capture_output=True, text=True)
            if r.returncode == 0:
                r = subprocess.run([cc] + flags + [exe + ".c", "-o", exe, "-lm"], capture_output=True, text=True)
        if r.returncode != 0:
            print("FAIL timing program does not build:\n" + (r.stdout + r.stderr)[-2000:])
            return 1
        os.chmod(exe, 0o700)
        p = subprocess.run([exe], input="%d\n" % samples, capture_output=True, text=True, timeout=7200)
    if p.returncode != 0 or not p.stdout.rstrip().splitlines()[-1].startswith("done "):
        print("FAIL timing program (exit %d):\n%s" % (p.returncode, p.stdout[-1000:] + p.stderr[-1000:]))
        return 1
    ops = {}
    for line in p.stdout.splitlines()[:-1]:
        name, cls, ns = line.split()
        ops.setdefault(name, []).append((int(cls), int(ns)))
    report = []
    bad, noted = [], []
    for name, s in ops.items():
        t = max_t(s)
        med = sorted(x for _c, x in s)[len(s) // 2]
        report.append("  %-24s n=%-7d median %9d ns  max|t| %6.2f  detectable %9.0f ns" % (name, len(s), med, t, detectable(s)))
        if name == CONTROL:
            if t <= 10:
                bad.append("the positive control shows |t| = %.2f, not > 10: the measurement cannot see a leak" % t)
        elif t > 10:
            bad.append("%s: |t| = %.2f > 10, a timing leak" % (name, t))
        elif t > 4.5:
            noted.append("%s: |t| = %.2f (between 4.5 and 10; rerun longer on a quiet machine)" % (name, t))
    build = "native" if native else "C"
    if "--samples" in sys.argv:
        print("Seachest timing (%s build, %d samples per fast operation):" % (build, samples))
        print("\n".join(report))
    if bad:
        print("FAIL seachest timing:\n  " + "\n  ".join(bad) + "\n" + "\n".join(report))
        return 1
    tail = ("; note: " + "; ".join(noted)) if noted else ""
    worst = max(max_t(s) for n, s in ops.items() if n != CONTROL)
    print("seachest timing: %d operations, largest |t| %.2f (control %.1f), %s build%s"
          % (len(ops) - 1, worst, max_t(ops[CONTROL]), build, tail))
    return 0


if __name__ == "__main__":
    sys.exit(main())
