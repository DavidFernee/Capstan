#!/usr/bin/env python3
"""Collect raw samples from Seachest's CPU-jitter noise source for an SP 800-90B assessment.

    collect.py CAPTURE_EXE OUT_DIR [--sequential N] [--restarts R] [--per-restart S]

CAPTURE_EXE is tests/seachest/jitter/capture.cap built with lib/seachest/jitter.cap
(natively, for the validated module):

    build/capstanc native -o capture --rt lib/native/rt.cap lib/seachest/jitter.cap tests/seachest/jitter/capture.cap

Writes, one byte per 8-bit sample, as NIST's SP800-90B_EntropyAssessment reads them:

- OUT_DIR/sequential.bin: N consecutive samples from one source (default 1,000,000:
  SP 800-90B §3.1.1);
- OUT_DIR/restart.bin: R restarts of S samples each, each restart a new process, so a new
  source from power-up (default 1,000 x 1,000, row by row: SP 800-90B §3.1.4.1).

Each run's samples are held in memory and printed only after collection ends, so output
does not disturb the timing being sampled.
"""
import os, subprocess, sys


def run(exe, n):
    p = subprocess.run([exe], input="%d\n" % n, capture_output=True, text=True, timeout=3600)
    if p.returncode != 0:
        raise SystemExit("capture failed (exit %d): %s" % (p.returncode, p.stderr[-500:]))
    data = bytes.fromhex("".join(p.stdout.split()))
    if len(data) != n:
        raise SystemExit("capture gave %d samples, wanted %d" % (len(data), n))
    return data


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    exe, out = argv[1], argv[2]
    opts = {"--sequential": 1000000, "--restarts": 1000, "--per-restart": 1000}
    rest = argv[3:]
    for i in range(0, len(rest), 2):
        opts[rest[i]] = int(rest[i + 1])
    os.makedirs(out, exist_ok=True)
    seq = run(exe, opts["--sequential"])
    with open(os.path.join(out, "sequential.bin"), "wb") as f:
        f.write(seq)
    with open(os.path.join(out, "restart.bin"), "wb") as f:
        for _ in range(opts["--restarts"]):
            f.write(run(exe, opts["--per-restart"]))
    print("wrote %d sequential samples and %d x %d restart samples to %s"
          % (len(seq), opts["--restarts"], opts["--per-restart"], out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
