#!/usr/bin/env python3
"""Seachest timer probe: measure this machine's clock as the CPU-jitter noise source sees it.

    check.py CAPSTANC CC [CFLAGS...]

Builds tests/seachest/timer/timer.cap with --seachest-tests: natively on Linux x86-64
(the build intended for validation), with the C backend elsewhere. It reports:

- the machine: OS, processor, kernel clock source and whether it runs under a hypervisor
  (Linux);
- the clock: its observed resolution, the median cost of one read, its quantum (the
  greatest common divisor of the deltas) and how often two reads are equal;
- the jitter walk at 64 to 16,384 steps per sample, 4,096 samples each: the median sample
  time and, for two sample definitions (nanoseconds & 255, and clock quanta & 255), a
  most-common-value min-entropy estimate (SP 800-90B §6.3.1, 99% upper bound), the
  number of distinct values, the longest run of identical samples and the number of runs
  of 8 or more (what the repetition count test at H = 3 trips on).

It also runs variants.cap, the candidate repairs to the noise source: the walk over a 64 KiB,
2 MiB or 16 MiB working set at 64 to 4,096 steps, with each sample as the low 8 bits of the
time difference or all its bytes folded by XOR, reporting the same figures.

This is a measurement, so it has no pass mark of its own. It fails only if the probe does
not build or run, its output is malformed, or its copy of the walk no longer matches
lib/seachest/jitter.cap. CI logs keep the figures for each runner, which are the data for
calibrating the noise source to the timer (#804). The entropy claims themselves are tested
by the health tests and NIST's assessment.
"""
import math, os, platform, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
READS = re.compile(r"^reads (\d+) zero (\d+) min (\d+) median (-?\d+) gcd (\d+) distinct (\d+)$")
VARIANT = re.compile(r"^set (\d+) steps (\d+) median (-?\d+) low (\d+) (\d+) (\d+) (\d+) fold (\d+) (\d+) (\d+) (\d+)$")
STEPS = re.compile(r"^steps (\d+) median (-?\d+) ns (\d+) (\d+) (\d+) (\d+) tick (\d+) (\d+) (\d+) (\d+)$")
SAMPLES = 4096
# The walk's defining lines, which timer.cap copies from lib/seachest/jitter.cap.
WALK = ["wrapping_add(wrapping_mul(x, 6364136223846793005), 1442695040888963407)",
        "(x >>> 40) & (", "] ^ (x & 0xFFFF)", "(i * 2654435761) & 0xFFFF"]


def read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def machine():
    parts = [platform.system(), platform.machine()]
    if platform.system() == "Linux":
        info = read("/proc/cpuinfo")
        cpu = re.search(r"^model name\s*:\s*(.+)$", info, re.MULTILINE)
        if cpu:
            parts.append(cpu.group(1).strip())
        flags = re.search(r"^flags\s*:\s*(.+)$", info, re.MULTILINE)
        parts.append("hypervisor" if flags and "hypervisor" in flags.group(1).split() else "no hypervisor flag")
        src = read("/sys/devices/system/clocksource/clocksource0/current_clocksource").strip()
        if src:
            parts.append("clocksource " + src)
    return ", ".join(parts)


def h_mcv(mcv, n):
    p = mcv / n
    pu = min(1.0, p + 2.576 * math.sqrt(p * (1 - p) / (n - 1)))
    return -math.log2(pu)


def build_run(capstanc, cc, flags, native, prog, d, name):
    exe = os.path.join(d, name)
    if native:
        r = subprocess.run([capstanc, "native", "--seachest-tests", "-o", exe, "--rt", os.path.join(ROOT, "lib", "native", "rt.cap"), prog],
                           capture_output=True, text=True)
    else:
        r = subprocess.run([capstanc, "build", "--strict", "--seachest-tests", "-o", exe + ".c", prog], capture_output=True, text=True)
        if r.returncode == 0:
            r = subprocess.run([cc] + flags + ["-I", os.path.join(ROOT, "runtime"), exe + ".c", "-o", exe, "-lm"], capture_output=True, text=True)
    if r.returncode != 0:
        return None, (r.stdout + r.stderr)[-2000:]
    os.chmod(exe, 0o700)
    return subprocess.run([exe], capture_output=True, text=True, timeout=900), ""


def run_variants(capstanc, cc, flags, native):
    with tempfile.TemporaryDirectory() as d:
        p, why = build_run(capstanc, cc, flags, native, os.path.join(HERE, "variants.cap"), d, "variants")
    if p is None:
        return "FAIL the variants probe does not build:\n" + why
    rows = [VARIANT.match(l) for l in p.stdout.splitlines()]
    if p.returncode != 0 or len(rows) != 12 or not all(rows):
        return "FAIL the variants probe (exit %d): %s" % (p.returncode, (p.stdout + p.stderr)[-800:])
    lines = []
    for row in rows:
        v = [int(x) for x in row.groups()]
        lines.append("%d KiB, %d steps, %d ns: low H %.2f, %d values, longest run %d, %d runs of 8+ | fold H %.2f, %d values, longest run %d, %d runs of 8+"
                     % (v[0] * 8 // 1024, v[1], v[2], h_mcv(v[3], SAMPLES), v[4], v[5], v[6], h_mcv(v[7], SAMPLES), v[8], v[9], v[10]))
    return "\n    ".join(lines)


def main():
    capstanc, cc, flags = sys.argv[1], sys.argv[2], sys.argv[3:]
    native = platform.system() == "Linux" and platform.machine() in ("x86_64", "AMD64")
    prog = os.path.join(HERE, "timer.cap")
    jitter = read(os.path.join(ROOT, "lib", "seachest", "jitter.cap"))
    probe = read(prog)
    # The pin applies once the noise source is in the tree (#804); the probe's own copy is
    # checked either way.
    drift = [w for w in WALK if w not in probe or (jitter and w not in jitter)]
    if drift:
        print("FAIL the timer probe's walk no longer matches lib/seachest/jitter.cap: " + "; ".join(drift))
        return 1
    variants = run_variants(capstanc, cc, flags, native)
    if variants.startswith("FAIL"):
        print(variants)
        return 1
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
        p = subprocess.run([exe], capture_output=True, text=True, timeout=900)
    lines = p.stdout.splitlines()
    if p.returncode != 0 or len(lines) != 10:
        print("FAIL the timer probe (exit %d): %s" % (p.returncode, (p.stdout + p.stderr)[-800:]))
        return 1
    m = READS.match(lines[0])
    rows = [STEPS.match(l) for l in lines[1:]]
    if not m or not all(rows):
        print("FAIL the timer probe's output is malformed:\n" + p.stdout[-800:])
        return 1
    n, zero, least, med, g, distinct = (int(v) for v in m.groups())
    sweep = []
    for row in rows:
        v = [int(x) for x in row.groups()]
        sweep.append("%d steps %d ns: ns H %.2f, %d values, longest run %d, %d runs of 8+ | tick H %.2f, %d values, longest run %d, %d runs of 8+"
                     % (v[0], v[1], h_mcv(v[2], SAMPLES), v[3], v[4], v[5], h_mcv(v[6], SAMPLES), v[7], v[8], v[9]))
    print("seachest timer (%s; %s build): %d reads, %d equal, smallest delta %d ns, median read %d ns, quantum %d ns, %d distinct deltas; "
          "jitter walk, %d samples per step count:\n    %s\n  candidate repairs (working set, steps; low 8 bits | folded bytes):\n    %s"
          % (machine(), "native" if native else "C", n, zero, least, med, g, distinct, SAMPLES, "\n    ".join(sweep), variants))
    return 0


if __name__ == "__main__":
    sys.exit(main())
