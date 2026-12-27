#!/usr/bin/env python3
"""Collect raw samples from Seachest's CPU-jitter noise source for an SP 800-90B assessment.

    collect.py CAPSTANC CC OUT_DIR [--sequential N] [--restarts R] [--per-restart S]

Builds tests/seachest/jitter/capture.cap with lib/seachest/jitter.cap and --seachest-tests
(CAPSTANC is the test compiler, build/capstanc-test): natively on Linux x86-64, the build
intended for validation, and with the C backend and CC elsewhere, with the flags bin/capstan
uses (C_FLAGS below), as a program on that platform is built. The capture samples through the module's own code (sc_jitter_open,
sc_jitter_take), so the source assessed is the one that ships: the 64 MiB walk
(SC_JITTER_WORDS), calibrated in each process, after a fresh clock read and a discarded
sample. Then it writes, one byte per 8-bit sample, as NIST's SP800-90B_EntropyAssessment
reads them:

- OUT_DIR/sequential.bin: N consecutive samples from one source, in one continuous take
  (default 1,000,000: SP 800-90B §3.1.1). Production instead takes 1,024 samples for the
  start-up test and then one block at a time (192 samples at H = 3, 288 at H = 2), each take
  after a fresh clock read and a discarded sample;
- OUT_DIR/restart.bin: R restarts of S samples each, each restart a new process, so a new
  source from power-up, calibrating afresh (default 1,000 x 1,000, row by row: SP 800-90B
  §3.1.4.1);
- OUT_DIR/machine.txt: the platform, the build, and the calibration each process chose (the
  clock's quantum and the walk's steps per sample), so that an assessment records which walk
  length it covers.

Each run's samples are held in memory and printed only after collection ends, so output
does not disturb the timing being sampled. A source that refuses to start (steps 0) stops
the collection with that reason: it is a finding, not data.
"""
import collections, os, platform, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))


def run(exe, n):
    """n samples from a fresh process, and its calibration (quantum, steps)."""
    p = subprocess.run([exe], input="%d\n" % n, capture_output=True, text=True, timeout=3600)
    if p.returncode != 0:
        raise SystemExit("capture failed (exit %d): %s" % (p.returncode, p.stderr[-500:]))
    lines = p.stdout.split()
    if len(lines) < 3 or lines[-3] != "profile":
        raise SystemExit("capture gave no calibration profile: %s" % p.stdout[-300:])
    quantum, steps = int(lines[-2]), int(lines[-1])
    if steps == 0:
        raise SystemExit("the noise source refused to start (quantum %d ns): the module would fail closed here" % quantum)
    data = bytes.fromhex("".join(lines[:-3]))
    if len(data) != n:
        raise SystemExit("capture gave %d samples, wanted %d" % (len(data), n))
    return data, (quantum, steps)


# A C build is linked as bin/capstan links it, by tools/capstan-cc with bin/capstan's CFLAGS, so the
# capture's timing matches a program built as it ships (the script adds the stack protector,
# position-independent code and no sibling-call optimisation, which all change the code the walk
# runs), and the program runs at all: one linked any other way refuses to (static-pie against musl
# on Linux, the hardened runtime on macOS). The C compiler given names the compiler under it (CC).
# CAPSTAN_TEST_LINK (tests/coverage.py) names a linker that itself goes through tools/capstan-cc.
CAPSTAN_LINK = os.environ.get("CAPSTAN_TEST_LINK") or os.path.join(ROOT, "tools", "capstan-cc")
C_FLAGS = ["-O2", "-std=gnu11", "-w"]


def build(capstanc, cc, out):
    native = platform.system() == "Linux" and platform.machine() in ("x86_64", "AMD64")
    exe = os.path.join(out, "capture")
    prog = [os.path.join(ROOT, "lib", "seachest", "jitter.cap"), os.path.join(HERE, "capture.cap")]
    if native:
        r = subprocess.run([capstanc, "native", "--seachest-tests", "-o", exe, "--rt", os.path.join(ROOT, "lib", "native", "rt.cap")] + prog,
                           capture_output=True, text=True)
    else:
        r = subprocess.run([capstanc, "build", "--strict", "--seachest-tests", "-o", exe + ".c"] + prog, capture_output=True, text=True)
        if r.returncode == 0:
            r = subprocess.run([CAPSTAN_LINK] + C_FLAGS + ["-I" + os.path.join(ROOT, "runtime"), exe + ".c", "-o", exe, "-lm"],
                               capture_output=True, text=True, env=dict(os.environ, CC=cc, CAPSTAN_CC=cc))
    if r.returncode != 0:
        raise SystemExit("capture program does not build:\n" + (r.stdout + r.stderr)[-2000:])
    os.chmod(exe, 0o700)
    return exe, native


def cpu_name():
    try:
        for line in open("/proc/cpuinfo", encoding="utf-8"):
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    if platform.system() == "Darwin":
        r = subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout.strip()
    return platform.processor() or "unknown CPU"


def main(argv):
    if len(argv) < 4:
        print(__doc__)
        return 2
    capstanc, cc, out = argv[1], argv[2], argv[3]
    opts = {"--sequential": 1000000, "--restarts": 1000, "--per-restart": 1000}
    rest = argv[4:]
    for i in range(0, len(rest), 2):
        opts[rest[i]] = int(rest[i + 1])
    os.makedirs(out, exist_ok=True)
    exe, native = build(capstanc, cc, out)
    seq, seq_cal = run(exe, opts["--sequential"])
    with open(os.path.join(out, "sequential.bin"), "wb") as f:
        f.write(seq)
    restarts = collections.Counter()
    with open(os.path.join(out, "restart.bin"), "wb") as f:
        for _ in range(opts["--restarts"]):
            data, cal = run(exe, opts["--per-restart"])
            restarts[cal] += 1
            f.write(data)
    chosen = ", ".join("%d x (quantum %d ns, %d steps)" % (k, q, s) for (q, s), k in sorted(restarts.items()))
    with open(os.path.join(out, "machine.txt"), "w", encoding="utf-8") as f:
        f.write("%s %s, %s; %s build; shipped walk (lib/seachest/jitter.cap, SC_JITTER_WORDS); %d sequential samples "
                "(quantum %d ns, %d steps), %d x %d restart samples; restart calibrations: %s\n"
                % (platform.system(), platform.machine(), cpu_name(), "native" if native else "C", len(seq), seq_cal[0], seq_cal[1],
                   opts["--restarts"], opts["--per-restart"], chosen or "none"))
    print(open(os.path.join(out, "machine.txt"), encoding="utf-8").read().strip())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
