#!/usr/bin/env python3
"""Capture raw samples from a candidate CPU-jitter noise source for NIST's SP 800-90B tool.

    collect.py CAPSTANC CC OUT_DIR WORDS STEPS [--sequential N] [--restarts R] [--per-restart S]

Builds tests/seachest/timer/capture.cap with --seachest-tests: natively on Linux x86-64 (the
build intended for validation), with the C backend elsewhere. Then it writes, one byte per
8-bit sample, as SP800-90B_EntropyAssessment reads them:

- OUT_DIR/sequential.bin: N consecutive samples from one walk (default 1,000,000; §3.1.1);
- OUT_DIR/restart.bin, if R > 0: R restarts (new processes) of S samples each, row by row
  (default 0; §3.1.4.1 uses 1,000 x 1,000);
- OUT_DIR/machine.txt: the platform, build and parameters.

The walk is WORDS 64-bit words (a power of two) at STEPS steps per sample. Used by
.github/workflows/seachest-entropy.yml to assess the candidate repairs on GitHub's runners.
"""
import os, platform, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))


def run(exe, words, steps, n):
    p = subprocess.run([exe], input="%d\n%d\n%d\n" % (words, steps, n), capture_output=True, text=True, timeout=7200)
    if p.returncode != 0:
        raise SystemExit("capture failed (exit %d): %s" % (p.returncode, (p.stdout + p.stderr)[-500:]))
    data = bytes.fromhex("".join(p.stdout.split()))
    if len(data) != n:
        raise SystemExit("capture gave %d samples, wanted %d" % (len(data), n))
    return data


def main(argv):
    if len(argv) < 6:
        print(__doc__)
        return 2
    capstanc, cc, out, words, steps = argv[1], argv[2], argv[3], int(argv[4]), int(argv[5])
    opts = {"--sequential": 1000000, "--restarts": 0, "--per-restart": 1000}
    rest = argv[6:]
    for i in range(0, len(rest), 2):
        opts[rest[i]] = int(rest[i + 1])
    os.makedirs(out, exist_ok=True)
    native = platform.system() == "Linux" and platform.machine() in ("x86_64", "AMD64")
    exe = os.path.join(out, "capture")
    prog = os.path.join(HERE, "capture.cap")
    if native:
        r = subprocess.run([capstanc, "native", "--seachest-tests", "-o", exe, "--rt", os.path.join(ROOT, "lib", "native", "rt.cap"), prog],
                           capture_output=True, text=True)
    else:
        r = subprocess.run([capstanc, "build", "--strict", "--seachest-tests", "-o", exe + ".c", prog], capture_output=True, text=True)
        if r.returncode == 0:
            r = subprocess.run([cc, "-O2", "-I", os.path.join(ROOT, "runtime"), exe + ".c", "-o", exe, "-lm"], capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit("capture program does not build:\n" + (r.stdout + r.stderr)[-2000:])
    os.chmod(exe, 0o700)
    seq = run(exe, words, steps, opts["--sequential"])
    with open(os.path.join(out, "sequential.bin"), "wb") as f:
        f.write(seq)
    if opts["--restarts"] > 0:
        with open(os.path.join(out, "restart.bin"), "wb") as f:
            for _ in range(opts["--restarts"]):
                f.write(run(exe, words, steps, opts["--per-restart"]))
    cpu = ""
    try:
        for line in open("/proc/cpuinfo", encoding="utf-8"):
            if line.startswith("model name"):
                cpu = line.split(":", 1)[1].strip()
                break
    except OSError:
        cpu = platform.processor()
    # The clock's smallest observed step, from the timer probe's first line (CPython's monotonic
    # clock is not the clock Seachest reads, so the probe is used rather than Python's).
    resolution = "unknown"
    try:
        probe = subprocess.run([sys.executable, "-I", os.path.join(HERE, "check.py"), capstanc, cc, "-I", os.path.join(ROOT, "runtime")],
                               capture_output=True, text=True, timeout=1800).stdout
    except subprocess.TimeoutExpired:
        probe = ""   # keep the samples: the clock is recorded as unknown
    m = re.search(r"smallest delta (\d+) ns, median read (\d+) ns, quantum (\d+) ns", probe)
    if m:
        resolution = "smallest step %s ns, read cost %s ns, quantum %s ns" % m.groups()
    with open(os.path.join(out, "machine.txt"), "w", encoding="utf-8") as f:
        f.write("%s %s, %s; %s build; %d words (%d KiB), %d steps; %d sequential, %d x %d restart samples; clock: %s\n"
                % (platform.system(), platform.machine(), cpu, "native" if native else "C", words, words * 8 // 1024, steps,
                   len(seq), opts["--restarts"], opts["--per-restart"], resolution))
    print(open(os.path.join(out, "machine.txt"), encoding="utf-8").read().strip())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
