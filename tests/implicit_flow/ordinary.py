#!/usr/bin/env python3
"""Ordinary programs the rules on choices accept (IMPLICIT-FLOW-V0.1, R4 and R5), built and run.

Each program in tests/implicit_flow/ordinary/ chooses what it writes in a way that is no copy of its
input: by its own counters, once at the end of a loop, or among whole values from lib/std. This test
builds each one, runs it on fixed input and compares its output and exit status.

Usage: ordinary.py <capstanc> <repository root> <C compiler> [C flags]
"""
import os
import subprocess
import sys
import tempfile

# program -> runs of (standard input, exit status, standard output)
PROGRAMS = {
    "layout": [(b"", 0, b" x x x x x x x x x\n" * 10), (b"abc\n", 0, b" x x x x x x x x x\n" * 10),
               (b"abcdefg\n", 1, b" x x x x x x x x x\n" * 10 + b"too long\n\n")],
    "counters": [(b"", 0, b"==\n===\n====\n0\n1\n2\n3\n4\n")],
    "commands": [(b"help\na\nwhat\nquit\nhelp\n", 0,
                  b"commands: help, quit\ntab\\x09 chosen\nunknown command: what\nbye\n\n"),
                 (b"x\ny\n", 2, b"unknown command: x\nunknown command: y\nend\n\n\n")],
    "parts": [(b"a,12,a\n", 0, b"A\n12\nA\n"), (b"a,,a\n", 1, b"A\nempty part\n\n"), (b"7,x\ty\n", 2, b"7\nbad number: x\\x09y\n")],
    "pieces": [(b"wide\nx\ty\nend\nx\n", 0, b"row , ready\nrow , ready\nrow , wrong\n[x\\x09y][end]\n[x]\n")],
    "scans": [(b"a;b\tc;\n\nx\n", 0,
               b"field a field b\\x09c field  \n--+-\nfield  \n--+-\nfield x \n--+-\nlines: 3\n")],
    "csv_json_reports": [(b"one\nskip\ntwo,\"2\"\n", 0, b'name,size\n"one","7"\n"two,""2""","7"\n["one","two,\\"2\\""]\n')],
}


def main():
    compiler, root, cc, flags = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
    here = os.path.join(root, "tests", "implicit_flow", "ordinary")
    found = sorted(f[:-4] for f in os.listdir(here) if f.endswith(".cap"))
    errors = [] if found == sorted(PROGRAMS) else ["the programs are %s, not %s" % (found, sorted(PROGRAMS))]
    runs = 0
    with tempfile.TemporaryDirectory() as work:
        for name, cases in PROGRAMS.items():
            c, exe = os.path.join(work, name + ".c"), os.path.join(work, name)
            p = subprocess.run([compiler, "build", "--stdlib", os.path.join(root, "lib", "std"), "-o", c, os.path.join(here, name + ".cap")],
                               capture_output=True, text=True, errors="replace")
            if p.returncode == 0:
                p = subprocess.run([cc] + (flags or ["-O1", "-std=gnu11", "-w", "-I" + os.path.join(root, "runtime")]) + [c, "-o", exe],
                                   capture_output=True, text=True, errors="replace")
            if p.returncode != 0:
                errors.append("%s does not build: %s" % (name, (p.stdout + p.stderr)[:600]))
                continue
            for given, status, want in cases:
                runs += 1
                r = subprocess.run([exe], input=given, capture_output=True, timeout=60)
                if (r.returncode, r.stdout) != (status, want):
                    errors.append("%s on %r: status %d and output %r, not %d and %r" % (name, given, r.returncode, r.stdout, status, want))
    if errors:
        print("\n".join("FAIL " + e for e in errors))
        return 1
    print("implicit flow: %d ordinary programs that choose text are accepted and write what they should in %d runs" % (len(PROGRAMS), runs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
