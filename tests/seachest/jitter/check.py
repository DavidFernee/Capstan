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
- the capture program builds, for that assessment;
- calibration, on Linux, against timers this machine does not have: a C build of the
  health program runs with coarse_clock.c preloaded (a test-only clock_gettime shim that
  no product build can reach). A 2 ns clock must be measured as quantum 2, then calibrated,
  and must pass the health tests. On a 100 ns clock the source must find that quantum, then
  either calibrate and pass the health tests or refuse to start cleanly: whether 100 ns
  ticks carry enough jitter depends on the machine, but a random health-test failure is
  never acceptable. A 2 ms clock and a frozen clock must make the source refuse to start,
  with the module's reason. It never falls back to another source.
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


def field(head, name):
    return head[head.index(name) + 1] if name in head else "?"


def coarse_clock(capstanc, cc, flags, api):
    """Calibration against simulated clocks (Linux, C build, LD_PRELOAD shim)."""
    if platform.system() != "Linux":
        return "coarse-clock calibration tests need LD_PRELOAD (Linux): not run here"
    with tempfile.TemporaryDirectory() as d:
        shim = os.path.join(d, "coarse_clock.so")
        r = subprocess.run([cc, "-shared", "-fPIC", "-O2", os.path.join(HERE, "coarse_clock.c"), "-o", shim, "-ldl"], capture_output=True, text=True)
        if r.returncode != 0:
            return "FAIL the coarse-clock shim does not build:\n" + (r.stdout + r.stderr)[-1000:]
        exe = os.path.join(d, "health_c")
        why = build(capstanc, cc, flags, [api, os.path.join(HERE, "health.cap")], exe, False)
        if why:
            return "FAIL C health program does not build:\n" + why
        out = {}
        for quantum in ("2", "100", "2000000", "0"):
            env = dict(os.environ, LD_PRELOAD=shim, SEACHEST_TEST_CLOCK_QUANTUM=quantum)
            p = subprocess.run([exe], input="64\n", capture_output=True, text=True, timeout=600, env=env)
            lines = p.stdout.splitlines()
            if p.returncode != 0 or len(lines) != 3:
                return "FAIL health program under a %s ns clock (exit %d): %s" % (quantum, p.returncode, (p.stdout + p.stderr)[-500:])
            out[quantum] = (lines[0].split(), lines[1])
        refused = "health failed the noise source refused to start"
        head2ns, result2ns = out["2"]
        if field(head2ns, "quantum") != "2" or field(head2ns, "steps") == "0" or not result2ns.startswith("health passed "):
            return "FAIL a 2 ns clock must be measured as quantum 2, calibrated, and pass the health tests: %s; %s" % (" ".join(head2ns), result2ns)
        head, result = out["100"]
        usable = field(head, "steps") != "0" and result.startswith("health passed ")
        declined = field(head, "steps") == "0" and result.startswith(refused)
        if field(head, "quantum") != "100" or not (usable or declined):
            return "FAIL a 100 ns clock must be measured as quantum 100, then calibrated and pass, or refused: %s; %s" % (" ".join(head), result)
        for quantum, what in (("2000000", "a 2 ms clock"), ("0", "a frozen clock")):
            head2, result2 = out[quantum]
            if field(head2, "steps") != "0" or not result2.startswith(refused):
                return "FAIL %s must make the noise source refuse to start (steps 0): %s; %s" % (what, " ".join(head2), result2)
        hundred = "calibrated to %s steps and passed" % field(head, "steps") if usable else "refused cleanly"
        return ("simulated clocks: 2 ns measured, calibrated to %s steps and passed; 100 ns measured as quantum 100 and %s; 2 ms and frozen refused"
                % (field(head2ns, "steps"), hundred))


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
    coarse = coarse_clock(capstanc, cc, flags, api)
    if coarse.startswith("FAIL"):
        print(coarse)
        return 1
    build_name = "native" if native else "C"
    print("seachest jitter: %d raw samples pass the module's health tests at H = %d (cutoffs %s and %s); "
          "most-common-value estimate %.2f bits per sample; calibrated to quantum %s ns, %s steps; %s build; %s"
          % (n, h, head[3], head[5], h_mcv, field(head, "quantum"), field(head, "steps"), build_name, coarse))
    return 0


if __name__ == "__main__":
    sys.exit(main())
