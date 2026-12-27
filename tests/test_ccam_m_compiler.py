#!/usr/bin/env python3
"""The compiler as a CCAM v0.2-M program (migration plan, step 2.13; decision 16 and amendment 1, G2-15).

`make ccam-compiler` lowers the compiler's own program, pins the digest of the document in a validator,
and builds the driver tools/ccam_m_eval.cap with that validator. This checks:

1. The program lowers whole, as large as it is known to be, and with no more places than
   UNMARKED_CEILING where a value computed from input becomes a plain number (`unmark`). Only a reviewed
   change raises the ceiling (docs/architecture/CCAM-V02-LABEL-STEP.md, section 6).
2. Run in the evaluator, it does what the built compiler does with each of PROGRAMS and REFUSED: the same
   status, the same output and the same C, byte for byte; and for NATIVE the same x86-64 program, which its native code
   generator writes from that source and from the runtime. With CCAM_M_COMPILER_ALL=1 it does so with every program of
   tests/accept, tests/runtime and tests/reject that is one file (about a quarter of an hour on four cores).
3. The exemption belongs to that program alone: a validator without the pin refuses it, and the validator with the pin
   refuses the compiler with one more function.

A run holds 1.4 GiB, and one that writes native code 2.5 GB.

Run: python3 -I tests/test_ccam_m_compiler.py (after make ccam-compiler).
"""
import concurrent.futures
import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAUNCH = [sys.executable, "-I", "-S", os.path.join(ROOT, "bin", "capstan-launch")]
CAPSTANC = os.path.join(ROOT, "build", "capstanc")
DRIVER = os.path.join(ROOT, "build", "ccam_m_compiler")
UNPINNED = os.path.join(ROOT, "build", "ccam_m_eval")
MIN_FUNCTIONS = 1400
UNMARKED_CEILING = 31

PROGRAMS = ["tests/accept/contextual_output_sinks.cap", "tests/accept/opaque_enum_match.cap", "tests/accept/closures.cap",
            "tests/accept/bitwise.cap", "tests/accept/choice_open.cap", "tests/accept/map_get_then_set.cap", "tests/accept/generics.cap",
            "tests/accept/html_typed_url.cap", "tests/accept/json_text.cap", "tests/accept/run_args.cap"]
NATIVE = 'int main() { println("hello"); return 0; }\n'
REFUSED = [
    # Refused by the checker, and by the parser.
    "int f(Tainted s) { print(s); return 0; }\nint main() { return f(taint(\"x\")); }\n",
    "int main() { return (1; }\n",
]


def fail(msg):
    print("FAIL " + msg)
    sys.exit(1)


def sources():
    """The compiler's files, in the order of the build (SRC in the Makefile), as they are named there."""
    r = subprocess.run(["make", "-s", "-f", "Makefile", "--eval", "ccam-print-src:;@echo $(SRC)", "ccam-print-src"], cwd=ROOT,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=False)
    files = r.stdout.split()
    if r.returncode != 0 or "compiler/main.cap" not in files:
        fail("cannot read SRC from the Makefile: " + r.stderr[-500:])
    return files


def plain(text):
    """Bytes of the driver's output before escape_log()."""
    return re.sub(rb"\\\\|\\x[0-9a-f]{2}", lambda m: b"\\" if m.group(0) == b"\\\\" else bytes([int(m.group(0)[2:], 16)]), text)


def run(command, cwd=ROOT):
    r = subprocess.run(LAUNCH + command, cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)
    return r.returncode, r.stdout


def compare(item):
    """What differs between the compiler in the evaluator and the built one on `program`, or ""."""
    src, top, number, program = item
    name, make = "p.c", ["build"]
    if os.path.basename(program) == "native.cap":
        name, make = "p", ["native", "--rt", os.path.join(ROOT, "lib", "native", "rt.cap")]
    built = os.path.join(top, "built%d" % number)
    model = os.path.join(top, "model%d" % number)
    os.mkdir(built)
    os.mkdir(model)
    status, output = run([CAPSTANC] + make + ["-o", os.path.join(built, name), program])
    got_status, got = run([DRIVER] + src + ["--"] + make + ["-o", os.path.join(model, name), program])
    # The driver's report follows what the program printed, which ends no line of its own.
    files = re.findall(rb"@@ccam-file wrote [^\n]*/" + re.escape(name).encode() + rb"\n([^\n]*)\n", got)
    said = re.split(rb"@@ccam", got)[0]
    said = plain(said)
    want_c = b""
    if os.path.exists(os.path.join(built, name)):
        with open(os.path.join(built, name), "rb") as f:
            want_c = f.read()
    if ("\n@@ccam exit %d\n" % status).encode() not in b"\n" + got.split(b"\n@@ccam-file")[0] + b"\n" + got or got_status != status:
        return "%s: status %d, and %d in the evaluator: %r" % (program, status, got_status, got[-400:])
    if said.rstrip(b"\n") != output.rstrip(b"\n"):
        return "%s: prints %r, and %r in the evaluator" % (program, output[-600:], said[-600:])
    if len(files) != (1 if want_c else 0) or (files and plain(files[0]) != want_c):
        return "%s: what it writes differs (%d bytes, and %s in the evaluator)" % (program, len(want_c), [len(plain(x)) for x in files])
    if status == 0 and len(want_c) < 500:
        return "%s: nothing was written" % program
    return ""


def refused(item):
    """The unpinned validator on the compiler, or the pinned one on a compiler that differs."""
    driver, src, cwd = item
    status, output = run([driver] + src + ["--", "check", "x.cap"], cwd)
    if status != 3 or b"unmark_not_pinned" not in output:
        return "a program that is not the pinned one ends with %d, %r" % (status, output[-400:])
    return ""


def main():
    for f in (CAPSTANC, DRIVER, UNPINNED):
        if not os.path.exists(f):
            fail("missing " + f + " (run make ccam-compiler)")
    src = sources()
    with open(os.path.join(ROOT, "build", "ccam_compiler.pin.out"), encoding="utf-8") as f:
        said = re.search(r"^@@ccam-program ([0-9a-f]{64}) (\d+) (\d+) (\d+)$", f.read(), re.M)
    if not said:
        fail("the driver does not describe the compiler's program")
    functions, instructions, unmarked = (int(x) for x in said.groups()[1:])
    if functions < MIN_FUNCTIONS:
        fail("only %d functions of the compiler are in its program" % functions)
    if unmarked > UNMARKED_CEILING:
        fail("%d places of the compiler unmark a value of input's, above the reviewed %d" % (unmarked, UNMARKED_CEILING))
    top = tempfile.mkdtemp()
    try:
        programs = [os.path.join(ROOT, p) for p in PROGRAMS]
        if os.environ.get("CCAM_M_COMPILER_ALL") == "1":
            programs = [p for d in ("accept", "runtime", "reject") for p in sorted(glob.glob(os.path.join(ROOT, "tests", d, "*.cap")))
                        if not re.search(rb"^import", open(p, "rb").read(), re.M)]
        # The longest first.
        programs.insert(0, os.path.join(top, "native.cap"))
        with open(programs[0], "w", encoding="utf-8") as f:
            f.write(NATIVE)
        for i, text in enumerate(REFUSED):
            programs.append(os.path.join(top, "refused%d.cap" % i))
            with open(programs[-1], "w", encoding="utf-8") as f:
                f.write(text)
        # The compiler with one more function, in the one file that is not pinned by its content.
        moved = os.path.join(top, "moved")
        for f in src:
            os.makedirs(os.path.dirname(os.path.join(moved, f)), exist_ok=True)
            shutil.copy(os.path.join(ROOT, f), os.path.join(moved, f))
        with open(os.path.join(moved, "build", "privileged_table.cap"), "a", encoding="utf-8") as f:
            f.write("export int one_more(int n) { return n + 1; }\n")
        with concurrent.futures.ThreadPoolExecutor(max_workers=os.cpu_count() or 2) as pool:
            wrong = list(pool.map(refused, [(UNPINNED, src, ROOT), (DRIVER, src, moved)]))
            wrong += list(pool.map(compare, [(src, top, i, p) for i, p in enumerate(programs)]))
    finally:
        shutil.rmtree(top)
    wrong = [w for w in wrong if w]
    if wrong:
        fail("\n".join(wrong))
    print("pass  v0.2-M compiler (step 2.13): its %d functions (%d instructions) are one valid program, which gives the same C, "
          "messages and status as the built compiler for %d programs, and the same native program for one more" % (functions, instructions, len(programs) - 1))
    print("pass  v0.2-M compiler (G2-15): only that program may unmark what comes from input (%d places, at most %d), and one "
          "that differs is refused" % (unmarked, UNMARKED_CEILING))


if __name__ == "__main__":
    main()
