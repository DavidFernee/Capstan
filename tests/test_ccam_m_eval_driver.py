#!/usr/bin/env python3
"""tools/ccam_m_eval.cap, the CCAM v0.2-M driver (migration plan step 2.2).

Builds the driver (checked source, lowered to v0.2-M in memory, validated, run in the v0.2-M
evaluator) and the v0.1 driver tools/ccam_eval.cap, and checks:

1. tests/runtime/*.cap: every program the v0.2-M driver runs ends as under the v0.1 driver, the
   same outcome line and status (M-SUB-01 through real files), except that a main returning a
   status outside 0..255 is the failed run-time check of G2-17 (the message, "@@ccam trap
   exit_status", status 101) where v0.1 reports the value; a program outside v0.1 that the v0.2-M
   lowering runs ends as its build does, by the comparison of tests/test_ccam_m_strings.py; what a
   program of both prints is the same under both; every other program is refused as
   unsupported (status 3), or by the front end of both drivers (status 1, a program that needs
   a test-toolchain option), never run some other way. At least MIN_RUN of them must run.
2. Small programs written here: a result, several files as modules (an exported function called
   across files; a private one refused by the checker), a void main, the exit-status check, a
   program outside the lowering (a gated builtin) refused, and a bool main refused by the checker (so the entry's
   Halt is always int or void: G1-C3 reading (ii), the driver being a process-status route).
3. The v0.1 lowering's own test programs that print (tests/test_ccam_m_scalar_parity.py takes the
   rest): the two lowerings write output differently, so what the programs do is compared.

Run: python3 -I tests/test_ccam_m_eval_driver.py (after make; it needs build/capstanc,
build/ccam_pins.cap and build/ccam_modules.cap).
"""
import concurrent.futures
import glob
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAPSTANC = os.path.join(ROOT, "build", "capstanc")
LAUNCH = [sys.executable, "-I", "-S", os.path.join(ROOT, "bin", "capstan-launch")]
CC = os.environ.get("CC", "cc")
FRONT = ["compiler/ast.cap", "compiler/lexer.cap", "compiler/parser.cap", "compiler/checker.cap",
         "compiler/seachest_embed.cap", "lib/seachest/sha256.cap", "compiler/seachest_pin.cap",
         "compiler/privileged_pin.cap", "build/privileged_table.cap"]
DRIVERS = {
    "m": FRONT + ["verification/ccam_lowering_m.cap", "build/ccam_modules.cap", "build/ccam_pins.cap",
                  "tools/ccam_m_eval.cap"],
    "v01": FRONT + ["verification/ccam_core.cap", "verification/ccam_calls.cap", "verification/ccam_lowering.cap",
                    "tools/ccam_eval.cap"],
}
MIN_RUN = 10
MIN_PRINTING = 5
STATUS_MESSAGE = "runtime check failed: main returned an exit status outside 0..255 [CWE-681 prevented]"

PROGRAMS = [
    # (name, {file: text}, files in command-line order, expected status, expected text in the output)
    ("a result", {"fact.cap": ("int fact(int n) { if (n < 2) { return 1; } return n * fact(n - 1); }\n"
                               "int main() { return fact(5) % 256; }\n")},
     ["fact.cap"], 120, "@@ccam exit 120\n"),
    ("modules: an exported function across files", {"main1.cap": "int main() { return twice(21); }\n",
                                                     "lib1.cap": "export int twice(int x) { return 2 * x; }\n"},
     ["main1.cap", "lib1.cap"], 42, "@@ccam exit 42\n"),
    ("modules: a private function across files", {"main2.cap": "int main() { return hidden(3); }\n",
                                                  "lib2.cap": "int hidden(int x) { return x; }\n"},
     ["main2.cap", "lib2.cap"], 1, "error[CAP-PRIVATE]"),
    ("a void main", {"void.cap": "void main() { int s = 0; for (int i = 0; i < 100; i += 1) { s = s + i; } }\n"},
     ["void.cap"], 0, "@@ccam exit 0\n"),
    ("main's status outside 0..255", {"big.cap": "int main() { int x = 300; return x; }\n"},
     ["big.cap"], 101, STATUS_MESSAGE + "\n@@ccam trap exit_status\n"),
    # Output and numbers as text are lowered (step 2.10), so this is a builtin that is still gated.
    ("outside the lowering", {"text.cap": "int main() { if (let c = host_clock()) { return 1; } return 0; }\n"},
     ["text.cap"], 3, "ccam: unsupported: gated: the builtin host_clock"),
    # G1-C3 reading (ii): the entry's Halt is int or void; the checker refuses a bool main, so
    # the driver never has a Halt value it cannot turn into a status.
    ("a bool main is refused by the checker", {"flag.cap": "bool main() { return true; }\n"},
     ["flag.cap"], 1, "main must be declared as int main() or void main()"),
]


def fail(msg):
    print("FAIL " + msg)
    sys.exit(1)


def build(item):
    name, files, top = item
    out = os.path.join(top, name)
    r = subprocess.run([CAPSTANC, "build", "-o", out + ".c", "--stdlib", os.path.join(ROOT, "lib", "std")] +
                       [os.path.join(ROOT, f) for f in files], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, check=False)
    if r.returncode != 0:
        return "", "capstanc: " + r.stdout[-3000:]
    r = subprocess.run([CC, "-O0", "-std=gnu11", "-w", "-I" + os.path.join(ROOT, "runtime"), out + ".c", "-o", out],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, check=False)
    if r.returncode != 0:
        return "", "cc: " + r.stdout[-3000:]
    return out, ""


def plain(out):
    """What the driver's output says, before escape_log(): the driver writes data with print()."""
    return re.sub(r"\\\\|\\x[0-9a-f]{2}", lambda m: "\\" if m.group(0) == "\\\\" else chr(int(m.group(0)[2:], 16)), out)


def run(binary, cwd, files):
    r = subprocess.run(LAUNCH + [binary] + files, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, check=False)
    return r.returncode, plain(r.stdout)


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tests", "test_" + name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def outcome_line(text):
    lines = [x for x in text.splitlines() if x.startswith("@@ccam ")]
    return lines[-1] if lines else ""


S = load("ccam_m_strings")


def main():
    top = tempfile.mkdtemp(prefix="ccam-m-eval-driver-")
    S.BIN_DIR[0] = top
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
            built = dict(zip(DRIVERS, ex.map(build, [(k, v, top) for k, v in DRIVERS.items()])))
        for k, (_, err) in built.items():
            if err:
                fail("building the " + k + " driver: " + err)
        m, v01 = built["m"][0], built["v01"][0]

        ran, refused, rejected, beyond = 0, 0, 0, 0
        for path in sorted(glob.glob(os.path.join(ROOT, "tests", "runtime", "*.cap"))):
            d, f = os.path.dirname(path), os.path.basename(path)
            if os.path.relpath(path, ROOT) in S.OWN_LIMITS:
                continue
            ms, mo = run(m, d, [f])
            line = outcome_line(mo)
            if not line:
                if ms == 1:
                    # The front end refuses it (a test-toolchain option it needs): so must v0.1's.
                    vs, _ = run(v01, d, [f])
                    if vs != 1:
                        fail("tests/runtime/" + f + ": refused by the v0.2-M driver's front end, not by v0.1's")
                    rejected += 1
                    continue
                if ms != 3 or "ccam: unsupported" not in mo:
                    fail("tests/runtime/" + f + ": neither run nor refused as unsupported: status %d\n%s" % (ms, mo[-2000:]))
                refused += 1
                continue
            ran += 1
            vs, vo = run(v01, d, [f])
            vline = outcome_line(vo)
            if not vline and vs == 3 and "ccam: unsupported" in vo:
                # Outside v0.1: M-SUB-01 has nothing to say, so the program must end as its build does.
                build_result = S.run_build(path)
                diff = S.compare((ms, mo, ""), build_result, scalar_traps=True)
                if diff not in ("", "messageless", "statusline"):
                    fail("tests/runtime/" + f + ": outside v0.1: " + diff)
                beyond += 1
                continue
            if line == "@@ccam trap exit_status":
                value = vline[len("@@ccam exit "):] if vline.startswith("@@ccam exit ") else ""
                ok = (ms == 101 and STATUS_MESSAGE in mo and value.lstrip("-").isdigit() and
                      not 0 <= int(value) <= 255)
            else:
                ok = line == vline and ms == vs and mo == vo
            if not ok:
                fail("tests/runtime/" + f + ": v0.2-M driver '%s' (status %d), v0.1 driver '%s' (status %d)"
                     % (line, ms, vline, vs))
        if ran - beyond < MIN_RUN:
            fail("only %d programs of tests/runtime ran under both drivers (at least %d expected)" % (ran - beyond, MIN_RUN))
        print("pass  v0.2-M driver (tools/ccam_m_eval.cap): %d programs of tests/runtime end as under the v0.1 driver"
              " (main's status outside 0..255 a failed check, G2-17), %d outside v0.1 as their build does,"
              " %d refused as outside the lowering, %d refused by both front ends" % (ran - beyond, beyond, refused, rejected))

        work = os.path.join(top, "programs")
        os.makedirs(work)
        for name, files, order, status, expect in PROGRAMS:
            for fn, text in files.items():
                with open(os.path.join(work, fn), "w", encoding="utf-8") as f:
                    f.write(text)
            s, o = run(m, work, order)
            if s != status or expect not in o:
                fail("v0.2-M driver, %s: status %d (expected %d), output:\n%s" % (name, s, status, o[-2000:]))
        print("pass  v0.2-M driver: " + "; ".join(p[0] for p in PROGRAMS))

        # 3. The v0.1 lowering's own test programs that print, under both drivers.
        same = 0
        for k, text in enumerate(p for p in load("ccam_m_scalar_parity").infile_programs() if "print" in p):
            with open(os.path.join(work, "print%d.cap" % k), "w", encoding="utf-8") as f:
                f.write(text)
            vs, vo = run(v01, work, ["print%d.cap" % k])
            if vs in (1, 3) and not outcome_line(vo):
                continue
            s, o = run(m, work, ["print%d.cap" % k])
            if (s, o) != (vs, vo):
                fail("a program that prints: v0.2-M driver %r (status %d), v0.1 driver %r (status %d)\n%s" % (o, s, vo, vs, text))
            same += 1
        if same < MIN_PRINTING:
            fail("only %d of the v0.1 lowering's test programs that print ran (at least %d expected)" % (same, MIN_PRINTING))
        print("pass  v0.2-M driver: %d of the v0.1 lowering's test programs that print do the same under both drivers" % same)
    finally:
        shutil.rmtree(top, ignore_errors=True)


if __name__ == "__main__":
    main()
