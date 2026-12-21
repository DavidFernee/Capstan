#!/usr/bin/env python3
"""The complete compiler output of every reject and diagnostics test, kept beside it.

Usage: tests/snapshots.py check [CAPSTANC]   compare each test's output with its .err file
       tests/snapshots.py write [CAPSTANC]   (re)write the .err files from the compiler's output

A test's `// expect:` line names the one message it is about; its .err file holds everything the
compiler prints for it, every error, warning and source excerpt, with the repository's path
removed. So a change that adds, drops or rewords any message, not only the expected one, fails
here: the full-output snapshots that rustc's ui tests keep, for the same reason. Write the files
only after reading the change in their diff: a snapshot records the output, it does not judge it.
"""

import glob
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIRS = ("tests/reject", "tests/diagnostics")
TEST_OPTIONS = ("--privileged-tests", "--seachest-tests")


def flags_of(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.startswith("// flags: "):
                return line[len("// flags: "):].split()
    return []


def compiler_for(capstanc, flags):
    # As tests/run.sh's cfor(): the test toolchain for a test option, which production refuses.
    return capstanc + "-test" if any(o in flags for o in TEST_OPTIONS) else capstanc


def output_of(capstanc, path, out_c, root=ROOT):
    """The compiler's output for one test, as its .err file holds it: run from the repository
    with the test's relative path, so the output names no machine path (a checkout path with
    non-ASCII bytes is printed escaped, so it could not be removed afterwards). Anything on
    stderr follows stdout, so a change that writes there differs too."""
    flags = flags_of(path)
    p = subprocess.run([os.path.abspath(compiler_for(capstanc, flags)), "build", "-o", out_c] + flags
                       + [os.path.relpath(path, root)],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=300, cwd=root)
    return p.returncode, (p.stdout + p.stderr).decode("utf-8", errors="replace")


def tests(root=ROOT):
    return sorted(f for d in DIRS for f in glob.glob(os.path.join(root, d, "*.cap")))


def main(argv):
    if len(argv) < 2 or argv[1] not in ("check", "write"):
        print(__doc__.strip(), file=sys.stderr)
        return 2
    capstanc = argv[2] if len(argv) > 2 else os.path.join(ROOT, "build/capstanc")
    bad, written = [], 0
    with tempfile.TemporaryDirectory() as d:
        out_c = os.path.join(d, "x.c")
        for f in tests():
            code, text = output_of(capstanc, f, out_c)
            rel = os.path.relpath(f, ROOT)
            snap = f[:-4] + ".err"
            if argv[1] == "write":
                if code == 1:
                    with open(snap, "w", encoding="utf-8") as g:
                        g.write(text)
                    written += 1
                else:
                    bad.append(f"{rel}: compiler exited {code}, so no snapshot was written")
                continue
            if not os.path.exists(snap):
                bad.append(f"{rel}: no {os.path.relpath(snap, ROOT)}")
                continue
            with open(snap, encoding="utf-8") as g:
                want = g.read()
            if text != want:
                first = next((i for i, (a, b) in enumerate(zip(want.splitlines(), text.splitlines())) if a != b),
                             min(len(want.splitlines()), len(text.splitlines())))
                got_line = text.splitlines()[first] if first < len(text.splitlines()) else "(output ends)"
                want_line = want.splitlines()[first] if first < len(want.splitlines()) else "(snapshot ends)"
                bad.append(f"{rel}: output differs from its snapshot at line {first + 1}:\n"
                           f"    expected: {want_line}\n    got:      {got_line}")
    # A snapshot with no test (one deleted or renamed) is stale: remove it, or rename it too.
    have = {f[:-4] for f in tests()}
    orphans = [f"{os.path.relpath(e, ROOT)}: no {os.path.relpath(e[:-4] + '.cap', ROOT)}"
               for d in DIRS for e in sorted(glob.glob(os.path.join(ROOT, d, "*.err"))) if e[:-4] not in have]
    for b in bad + orphans:
        print(b)
    extra = f"; {len(orphans)} .err file(s) with no test" if orphans else ""
    if argv[1] == "write":
        print(f"snapshots: wrote {written} .err files{extra}")
    else:
        print(f"snapshots: {len(tests()) - len(bad)} of {len(tests())} tests print exactly their .err file{extra}")
    return 1 if bad or orphans else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
