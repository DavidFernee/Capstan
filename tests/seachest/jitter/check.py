#!/usr/bin/env python3
"""Seachest's CPU-jitter noise source passes its health tests on this machine.

    check.py CAPSTANC CC [CFLAGS...]

Builds tests/seachest/jitter/health.cap with lib/seachest/api.cap (natively on Linux
x86-64, the validated module; with the C backend elsewhere) and checks:

- the noise source's raw samples pass the module's own SP 800-90B start-up and continuous
  health tests at the module's H, over 1,024 + 1,000 x 192 samples, as seachest_open()
  uses them;
- the samples' most-common-value min-entropy estimate (SP 800-90B §6.3.1, with its 99%
  upper bound on the probability) is at least H, a cheap guard against a regression such
  as a coarse clock. The full assessment is NIST's tool (docs/seachest/ENTROPY.md);
- the capture program builds, for that assessment.
"""
import math, os, platform, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))


def build(capstanc, cc, flags, files, exe, native):
    if native:
        r = subprocess.run([capstanc, "native", "-o", exe, "--rt", os.path.join(ROOT, "lib", "native", "rt.cap")] + files,
                           capture_output=True, text=True)
    else:
        r = subprocess.run([capstanc, "build", "--strict", "-o", exe + ".c"] + files, capture_output=True, text=True)
        if r.returncode == 0:
            r = subprocess.run([cc] + flags + [exe + ".c", "-o", exe, "-lm"], capture_output=True, text=True)
    if r.returncode != 0:
        return (r.stdout + r.stderr)[-2000:]
    os.chmod(exe, 0o700)
    return ""


def main():
    capstanc, cc, flags = sys.argv[1], sys.argv[2], sys.argv[3:]
    native = platform.system() == "Linux" and platform.machine() in ("x86_64", "AMD64")
    api = os.path.join(ROOT, "lib", "seachest", "api.cap")
    with tempfile.TemporaryDirectory() as d:
        exe = os.path.join(d, "health")
        why = build(capstanc, cc, flags, [api, os.path.join(HERE, "health.cap")], exe, native)
        if why:
            print("FAIL health program does not build:\n" + why)
            return 1
        cap = os.path.join(d, "capture")
        why = build(capstanc, cc, flags, [os.path.join(ROOT, "lib", "seachest", "jitter.cap"), os.path.join(HERE, "capture.cap")], cap, native)
        if why:
            print("FAIL capture program does not build:\n" + why)
            return 1
        p = subprocess.run([exe], input="1000\n", capture_output=True, text=True, timeout=600)
    lines = p.stdout.splitlines()
    if p.returncode != 0 or len(lines) != 3:
        print("FAIL health program (exit %d): %s" % (p.returncode, p.stdout[-500:] + p.stderr[-500:]))
        return 1
    head = lines[0].split()
    h = int(head[1])
    if not lines[1].startswith("health passed "):
        print("FAIL the noise source failed the module's health tests at H = %d: %s" % (h, lines[1]))
        return 1
    hist = [int(x) for x in lines[2].split()[1:]]
    n = sum(hist)
    p_hat = max(hist) / n
    p_u = min(1.0, p_hat + 2.576 * math.sqrt(p_hat * (1 - p_hat) / (n - 1)))
    h_mcv = -math.log2(p_u)
    if h_mcv < h:
        print("FAIL most-common-value estimate %.2f bits per sample is below the module's H = %d" % (h_mcv, h))
        return 1
    build_name = "native" if native else "C"
    print("seachest jitter: %d raw samples pass the module's health tests at H = %d (cutoffs %s and %s); "
          "most-common-value estimate %.2f bits per sample; %s build" % (n, h, head[3], head[5], h_mcv, build_name))
    return 0


if __name__ == "__main__":
    sys.exit(main())
