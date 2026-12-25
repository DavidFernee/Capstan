#!/usr/bin/env python3
"""Actor declarations (concurrency A9): what `capstanc check` accepts and refuses.

Usage: tests/actors/run.py CAPSTANC [CASE.cap ...]

Every case beside this file is one program. A `// expect:` line gives text its errors must
contain; a case without one must be accepted with no output at all. Whatever `check` says, `build`
and `test` must refuse the program, because no runtime can run an actor yet.
"""

import glob
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def run(compiler, args):
    p = subprocess.run([compiler, *args], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       text=True, timeout=120, check=False)
    return p.returncode, p.stdout


def expected(path):
    with open(path, encoding="utf-8") as f:
        first = f.readline()
    return first[len("// expect: "):].rstrip("\n") if first.startswith("// expect: ") else None


def main():
    compiler = sys.argv[1]
    cases = sys.argv[2:] or sorted(glob.glob(os.path.join(HERE, "*.cap")))
    failures = []
    refused = 0
    with tempfile.TemporaryDirectory() as tmp:
        out_c = os.path.join(tmp, "out.c")
        for path in cases:
            name = os.path.basename(path)
            want = expected(path)
            status, text = run(compiler, ["check", path])
            if want is None:
                if status != 0 or text:
                    failures.append(f"{name}: should be accepted\n{text}")
            else:
                refused += 1
                errors = [line for line in text.splitlines() if ": error" in line]
                if status != 1 or not any(want in line for line in errors):
                    failures.append(f"{name}: expected an error containing {want!r}\n{text}")
            for command in ("build", "test"):
                status, text = run(compiler, [command, path, "-o", out_c])
                if status != 1 or os.path.exists(out_c):
                    failures.append(f"{name}: {command} did not refuse a program with an actor\n{text}")
                elif want is None and "can be checked but not built" not in text:
                    failures.append(f"{name}: {command} refused it for another reason\n{text}")
    if failures:
        print("\n".join(failures))
        return 1
    print(f"actors: {len(cases) - refused} program(s) accepted, {refused} refused with the expected "
          f"error, and none built")
    return 0


if __name__ == "__main__":
    sys.exit(main())
