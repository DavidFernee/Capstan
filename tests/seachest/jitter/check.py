#!/usr/bin/env python3
"""Seachest's CPU-jitter noise source passes its health tests on this machine.

    check.py CAPSTANC CC [CFLAGS...]

Builds tests/seachest/jitter/health.cap with lib/seachest/api.cap (natively on Linux
x86-64, the validated module; with the C backend elsewhere) and checks:

- the min-entropy credited per sample is this platform's (David's decision of 14 December
  2026): H = 2 on macOS (Darwin, every architecture) and H = 3 elsewhere, with every value
  derived from it. platform.cap prints both tables, which must be exactly these:

      platform   H  repetition count  adaptive proportion (of 1,024)  samples per block
      macOS      2  11                325                             288
      elsewhere  3   8                182                             192

  The cutoffs and block sizes are recomputed here from SP 800-90B (section 4.4.1:
  1 + ceil(20 / H); section 4.4.2: 1 + CRITBINOM(1024, 2^-H, 1 - 2^-20), exactly, with
  rational arithmetic; and ceil(576 / H), so that a block always carries 576 credited bits).
  Each table's source must condition a block into SHA-512 of its samples, and refuse one
  sample fewer. The platform the program reports (seachest_darwin(), sc_entropy_h()) must
  match the one this check runs on, so the macOS runner of the main CI tests the macOS path;
  Every sc_entropy_new in lib/seachest/ must take sc_entropy_h(), and only selftest.cap may
  name the constants or call sc_entropy_h_for (comments and literals are ignored);
- the noise source's raw samples pass the module's own SP 800-90B start-up and continuous
  health tests at this platform's H, over 1,024 samples and 1,000 blocks (192 samples each
  at H = 3, 288 at H = 2), as seachest_open() uses them;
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
  with the module's reason. It never falls back to another source;
- calibration runs once per process: the first source keeps its walk length
  (seachest_jitter_steps), a second source reuses it, the kept value cannot be rewritten,
  and a value that is not a power of two from 1,024 to 65,536 stops the program (CWE-682).
  Natively, a value preset in the executable's data word is cleared at start-up, so it
  cannot set the walk length without calibrating;
- the gate for this source: OPENS fresh starts of the module (opens.cap, each a new
  process that calibrates, runs the start-up health test, seeds the DRBG and draws bytes)
  must all succeed on this machine's real clock. Under a simulated 100 ns clock each start
  must succeed or refuse cleanly ("the noise source refused to start"), never fail a health
  test.
"""
import hashlib, math, os, platform, re, subprocess, sys, tempfile
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))


def build(capstanc, cc, flags, files, exe, native, internals=False):
    # internals: the program reaches Seachest's internals (health.cap, capture.cap), which
    # only a build of Seachest's own tests may do (--seachest-tests). The fresh-starts gate
    # (opens.cap) uses only the public API and builds as an ordinary program would.
    t = ["--seachest-tests"] if internals else []
    if native:
        r = subprocess.run([capstanc, "native"] + t + ["-o", exe, "--rt", os.path.join(ROOT, "lib", "native", "rt.cap")] + files,
                           capture_output=True, text=True)
    else:
        r = subprocess.run([capstanc, "build", "--strict"] + t + ["-o", exe + ".c"] + files, capture_output=True, text=True)
        if r.returncode == 0:
            r = subprocess.run([cc] + flags + [exe + ".c", "-o", exe, "-lm"], capture_output=True, text=True)
    if r.returncode != 0:
        return (r.stdout + r.stderr)[-2000:]
    os.chmod(exe, 0o700)
    return ""


def field(head, name):
    return head[head.index(name) + 1] if name in head else "?"


JITTER_WORD = 4960   # compiler/native.cap ND_SEACHEST_JITTER
DATA_BASE = 0x10000000


def file_offset(image, vaddr):
    """The file offset of virtual address vaddr in a 64-bit ELF executable's PT_LOAD segments."""
    phoff = int.from_bytes(image[32:40], "little")
    size, count = int.from_bytes(image[54:56], "little"), int.from_bytes(image[56:58], "little")
    for i in range(count):
        ph = image[phoff + i * size: phoff + (i + 1) * size]
        if int.from_bytes(ph[0:4], "little") != 1:
            continue
        off, va, filesz = (int.from_bytes(ph[k:k + 8], "little") for k in (8, 16, 32))
        if va <= vaddr < va + filesz:
            return off + vaddr - va
    return -1


OPENS = 50


def fresh_starts(capstanc, cc, flags, native, api):
    """OPENS fresh starts, each a new process: all must succeed on the real clock; under a
    simulated 100 ns clock (Linux), each must succeed or refuse cleanly."""
    with tempfile.TemporaryDirectory() as d:
        exe = os.path.join(d, "opens")
        why = build(capstanc, cc, flags, [api, os.path.join(HERE, "opens.cap")], exe, native)
        if why:
            return "FAIL the fresh-start program does not build:\n" + why
        for i in range(OPENS):
            p = subprocess.run([exe], capture_output=True, text=True, timeout=600)
            if p.returncode != 0 or p.stdout.strip() != "ok 32":
                return "FAIL fresh start %d of %d did not succeed (exit %d): %s" % (i + 1, OPENS, p.returncode, (p.stdout + p.stderr)[-400:])
        simulated = "a simulated 100 ns clock not tried (needs LD_PRELOAD, Linux)"
        if platform.system() == "Linux":
            shim = os.path.join(d, "coarse_clock.so")
            r = subprocess.run([cc, "-shared", "-fPIC", "-O2", os.path.join(HERE, "coarse_clock.c"), "-o", shim, "-ldl"], capture_output=True, text=True)
            if r.returncode != 0:
                return "FAIL the coarse-clock shim does not build:\n" + (r.stdout + r.stderr)[-1000:]
            cexe = os.path.join(d, "opens_c")
            why = build(capstanc, cc, flags, [api, os.path.join(HERE, "opens.cap")], cexe, False)
            if why:
                return "FAIL the C fresh-start program does not build:\n" + why
            outcomes = {"ok": 0, "refused": 0}
            env = dict(os.environ, LD_PRELOAD=shim, SEACHEST_TEST_CLOCK_QUANTUM="100")
            for i in range(OPENS):
                p = subprocess.run([cexe], capture_output=True, text=True, timeout=600, env=env)
                out = p.stdout.strip()
                if p.returncode == 0 and out == "ok 32":
                    outcomes["ok"] += 1
                elif p.returncode == 0 and out.startswith("refused") and "the noise source refused to start" in out:
                    outcomes["refused"] += 1
                else:
                    return "FAIL under a 100 ns clock, fresh start %d must succeed or refuse cleanly, not fail a health test: %s" % (i + 1, (out + p.stderr)[-400:])
            simulated = "under a simulated 100 ns clock %d succeeded and %d refused cleanly" % (outcomes["ok"], outcomes["refused"])
        return "%d of %d fresh starts succeeded; %s" % (OPENS, OPENS, simulated)


def once_per_process(capstanc, cc, flags, native):
    """The kept calibration: reused, write-once, range-checked, cleared at start-up."""
    prog = [os.path.join(ROOT, "lib", "seachest", "jitter.cap"), os.path.join(HERE, "once.cap")]
    with tempfile.TemporaryDirectory() as d:
        exe = os.path.join(d, "once")
        if native:
            r = subprocess.run([capstanc, "native", "--seachest-tests", "-o", exe, "--rt", os.path.join(ROOT, "lib", "native", "rt.cap")] + prog,
                               capture_output=True, text=True)
        else:
            r = subprocess.run([capstanc, "build", "--strict", "--seachest-tests", "-o", exe + ".c"] + prog, capture_output=True, text=True)
            if r.returncode == 0:
                r = subprocess.run([cc] + flags + [exe + ".c", "-o", exe, "-lm"], capture_output=True, text=True)
        if r.returncode != 0:
            return "FAIL the once-per-process program does not build:\n" + (r.stdout + r.stderr)[-1500:]
        os.chmod(exe, 0o700)
        p = subprocess.run([exe], capture_output=True, text=True, timeout=600)
        lines = p.stdout.splitlines()
        got = dict((l.split()[0], l.split()[1:]) for l in lines if l.split())
        if p.returncode != 0 or got.get("start") != ["0"] or "first" not in got or "second" not in got or "rewrite" not in got:
            return "FAIL the once-per-process program (exit %d): %s" % (p.returncode, (p.stdout + p.stderr)[-500:])
        first, kept = got["first"][0], got["first"][2]
        if first == "0" or kept != first or got["second"] != [first] or got["rewrite"] != [first]:
            return "FAIL the first source's walk length must be kept, reused by the second and never rewritten: %s" % "; ".join(lines)
        q = subprocess.run([exe, "bad"], capture_output=True, text=True, timeout=60)
        if q.returncode == 0 or "bad accepted" in q.stdout or "CWE-682" not in q.stderr:
            return "FAIL seachest_jitter_steps(512) must stop the program (CWE-682), exit %d: %s" % (q.returncode, (q.stdout + q.stderr)[-300:])
        preset = "not applicable (C build)"
        if native:
            with open(exe, "rb") as f:
                image = bytearray(f.read())
            off = file_offset(image, DATA_BASE + JITTER_WORD)
            if off < 0:
                return "FAIL the noise source's data word is not in the executable's file image"
            image[off:off + 8] = (4096).to_bytes(8, "little")
            pre = os.path.join(d, "preset")
            with open(pre, "wb") as f:
                f.write(image)
            os.chmod(pre, 0o700)
            q = subprocess.run([pre], capture_output=True, text=True, timeout=600)
            if not q.stdout.startswith("start 0\n"):
                return "FAIL a calibration preset in the executable must be cleared at start-up: %s" % (q.stdout + q.stderr)[-300:]
            preset = "a preset in the executable is cleared"
        return "calibration kept for the process (%s steps, reused, write-once, 512 refused); %s" % (first, preset)


# The credited min-entropy per sample: H = 2 on macOS, 3 elsewhere (lib/seachest/selftest.cap).
H_DARWIN, H_OTHER = 2, 3


def rct_cutoff(h):
    """SP 800-90B section 4.4.1 at alpha = 2^-20: 1 + ceil(20 / H)."""
    return 1 + -(-20 // h)


def apt_cutoff(h, w=1024, alpha=Fraction(1, 2 ** 20)):
    """SP 800-90B section 4.4.2: 1 + CRITBINOM(W, 2^-H, 1 - alpha), exactly."""
    p, cdf = Fraction(1, 2 ** h), Fraction(0)
    for k in range(w + 1):
        cdf += math.comb(w, k) * p ** k * (1 - p) ** (w - k)
        if cdf >= 1 - alpha:
            return k + 1
    return 0


def per_block(h):
    """Samples conditioned per 64-byte block: 576 credited bits (512 + 64) at H bits each."""
    return -(-576 // h)


def code_only(text):
    """Capstan source with its comments and the contents of its string and character literals
    blanked, so that a name in a comment or a message is not mistaken for a use."""
    out, i, n = [], 0, len(text)
    while i < n:
        c = text[i]
        if text.startswith("//", i):
            while i < n and text[i] != "\n":
                i += 1
        elif text.startswith("/*", i):
            end = text.find("*/", i + 2)
            i = n if end < 0 else end + 2
            out.append(" ")
        elif c in "\"'":
            out.append(c)
            i += 1
            while i < n and text[i] != c and text[i] != "\n":
                i += 2 if text[i] == "\\" else 1
            out.append(c)
            i += 1
        else:
            out.append(c)
            i += 1
    return "".join(out)


def platform_table(capstanc, cc, flags, native, api):
    """Both platforms' parameters, and that this build uses the one for this platform."""
    darwin = platform.system() == "Darwin"
    # Every entropy source the module and its builtins set up takes this platform's H. Only
    # selftest.cap, which defines the table, names its constants or chooses a row of it
    # (sc_entropy_h_for); comments and literals are ignored.
    lib = os.path.join(ROOT, "lib", "seachest")
    for name in sorted(os.listdir(lib)):
        if not name.endswith(".cap"):
            continue
        with open(os.path.join(lib, name)) as f:
            text = code_only(f.read())
        uses = re.findall(r"\bsc_entropy_new\s*\(", text)
        good = re.findall(r"\bsc_entropy_new\s*\(\s*sc_entropy_h\s*\(\s*\)\s*\)", text)
        defined = len(re.findall(r"\bScEntropy\s+sc_entropy_new\s*\(", text))
        if len(uses) - defined != len(good):
            return "FAIL lib/seachest/%s sets up an entropy source with an H other than sc_entropy_h()" % name
        if name != "selftest.cap" and re.search(r"\b(SC_ENTROPY_H\w*|sc_entropy_h_for)\b", text):
            return "FAIL lib/seachest/%s names the H table directly; only sc_entropy_h() chooses the platform's H" % name
    want_tables = {0: (H_OTHER, 8, 182, 192), 1: (H_DARWIN, 11, 325, 288)}
    for d, (h, rct, apt, n) in want_tables.items():
        if (rct_cutoff(h), apt_cutoff(h), per_block(h)) != (rct, apt, n):
            return "FAIL SP 800-90B gives H = %d cutoffs %d and %d and %d samples per block, not %d, %d and %d" % (
                h, rct_cutoff(h), apt_cutoff(h), per_block(h), rct, apt, n)
    with tempfile.TemporaryDirectory() as d:
        exe = os.path.join(d, "platform")
        why = build(capstanc, cc, flags, [api, os.path.join(HERE, "platform.cap")], exe, native, internals=True)
        if why:
            return "FAIL the platform-table program does not build:\n" + why
        p = subprocess.run([exe], capture_output=True, text=True, timeout=600)
    lines = [l.split() for l in p.stdout.splitlines()]
    if p.returncode != 0 or len(lines) != 3:
        return "FAIL the platform-table program (exit %d): %s" % (p.returncode, (p.stdout + p.stderr)[-500:])
    here = ["platform", "1" if darwin else "0", "h", str(H_DARWIN if darwin else H_OTHER)]
    if lines[0] != here:
        return "FAIL on %s the program must report %s, not %s" % (platform.system(), " ".join(here), " ".join(lines[0]))
    for k, d in enumerate((0, 1)):
        h, rct, apt, n = want_tables[d]
        block = bytes((i * 37 + 11) & 255 for i in range(1024, 1024 + n))
        want = ["table", str(d), "h", str(h), "rct", str(rct), "apt", str(apt), "per-block", str(n), "short", "0", "block", hashlib.sha512(block).hexdigest()]
        if lines[k + 1] != want:
            return "FAIL the %s table must be %s, not %s" % ("macOS" if d else "non-macOS", " ".join(want), " ".join(lines[k + 1]))
    return ("credited H = %d on this platform (%s); tables H = 3 (cutoffs 8, 182; 192 samples per block) and "
            "H = 2 on macOS (cutoffs 11, 325; 288 samples per block) match SP 800-90B and condition a block into its SHA-512"
            % (H_DARWIN if darwin else H_OTHER, platform.system()))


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
        why = build(capstanc, cc, flags, [api, os.path.join(HERE, "health.cap")], exe, False, internals=True)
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
        why = build(capstanc, cc, flags, [api, os.path.join(HERE, "health.cap")], exe, native, internals=True)
        if why:
            print("FAIL health program does not build:\n" + why)
            return 1
        cap = os.path.join(d, "capture")
        why = build(capstanc, cc, flags, [os.path.join(ROOT, "lib", "seachest", "jitter.cap"), os.path.join(HERE, "capture.cap")], cap, native, internals=True)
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
    want_h = H_DARWIN if platform.system() == "Darwin" else H_OTHER
    want_head = [str(want_h), "rct", str(rct_cutoff(want_h)), "apt", str(apt_cutoff(want_h)), "per-block", str(per_block(want_h))]
    if head[1:8] != want_head:
        print("FAIL the health program must run at this platform's H = %d (%s): %s" % (want_h, " ".join(want_head), lines[0]))
        return 1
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
    table = platform_table(capstanc, cc, flags, native, api)
    if table.startswith("FAIL"):
        print(table)
        return 1
    gate = fresh_starts(capstanc, cc, flags, native, api)
    if gate.startswith("FAIL"):
        print(gate)
        return 1
    once = once_per_process(capstanc, cc, flags, native)
    if once.startswith("FAIL"):
        print(once)
        return 1
    coarse = coarse_clock(capstanc, cc, flags, api)
    if coarse.startswith("FAIL"):
        print(coarse)
        return 1
    build_name = "native" if native else "C"
    print("seachest jitter: %d raw samples pass the module's health tests at H = %d (cutoffs %s and %s); "
          "most-common-value estimate %.2f bits per sample; calibrated to quantum %s ns, %s steps; %s build; %s; %s"
          % (n, h, head[3], head[5], h_mcv, field(head, "quantum"), field(head, "steps"), build_name, table + "; " + once + "; " + gate, coarse))
    return 0


if __name__ == "__main__":
    sys.exit(main())
