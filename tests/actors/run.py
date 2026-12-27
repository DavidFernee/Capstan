#!/usr/bin/env python3
"""Actors (concurrency A8 to A11): what `capstanc check` accepts and refuses.

Usage: tests/actors/run.py CAPSTANC [CASE.cap ...]

Every case beside this file is one program. A `// expect:` line gives text its errors must
contain, and then `build` and `test` must refuse it too. A case without one must be accepted with no
output at all; both backends build it if it has a Main (running.py and tests/native/actors.py run the
ones named run_*), and it is refused for the Helm kernel, which cannot run actors yet. replay.cap is
not a program on its own.
"""

import glob
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
STDLIB = os.path.join(os.path.dirname(os.path.dirname(HERE)), "lib", "std")
NATIVE_RUNTIME = os.path.join(os.path.dirname(os.path.dirname(HERE)), "lib", "native", "rt.cap")


def run(compiler, args):
    p = subprocess.run([compiler, *args], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       text=True, timeout=120, check=False)
    return p.returncode, p.stdout


def expected(path):
    with open(path, encoding="utf-8") as f:
        first = f.readline()
    return first[len("// expect: "):].rstrip("\n") if first.startswith("// expect: ") else None


def built(compiler, path, out):
    """What is wrong with how the backends treat an accepted program."""
    name = os.path.basename(path)
    with open(path, encoding="utf-8") as f:
        has_main = "\nactor struct Main " in f.read()
    failures = []
    for how in (["build", "--stdlib", STDLIB], ["native", "--rt", NATIVE_RUNTIME, "--stdlib", STDLIB],
                ["native", "--macos", "--rt", NATIVE_RUNTIME, "--stdlib", STDLIB]):
        status, text = run(compiler, [*how, path, "-o", out])
        if has_main and (status != 0 or text or not os.path.exists(out)):
            failures.append(f"{name}: {how[0]} does not build it\n{text}")
        if not has_main and (status != 1 or "program has no main() function" not in text):
            failures.append(f"{name}: {how[0]} did not ask for a Main\n{text}")
        if os.path.exists(out):
            os.remove(out)
    for flags, what in ((["--kernel"], "Schooner"), (["--program"], "Schooner"),
                        (["--kernel", "--arm64"], "a 64-bit ARM processor"), (["--program", "--arm64"], "a 64-bit ARM processor")):
        image = os.path.join(os.path.dirname(out), "actors_image.cap") if "--program" in flags else out
        status, text = run(compiler, ["native", *flags, "--rt", NATIVE_RUNTIME, "--stdlib", STDLIB, path, "-o", image])
        if status != 1 or os.path.exists(image) or f"cannot be built for {what} yet" not in text:
            failures.append(f"{name}: it was not refused for {what} with {flags}\n{text}")
    return failures


def main():
    compiler = sys.argv[1]
    cases = sys.argv[2:] or sorted(p for p in glob.glob(os.path.join(HERE, "*.cap"))
                                    if os.path.basename(p) != "replay.cap")
    failures = []
    refused = 0
    with tempfile.TemporaryDirectory() as tmp:
        out_c = os.path.join(tmp, "out.c")
        for path in cases:
            name = os.path.basename(path)
            want = expected(path)
            status, text = run(compiler, ["check", "--stdlib", STDLIB, path])
            if want is None:
                if status != 0 or text:
                    failures.append(f"{name}: should be accepted\n{text}")
            else:
                refused += 1
                errors = [line for line in text.splitlines() if ": error" in line]
                if status != 1 or not any(want in line for line in errors):
                    failures.append(f"{name}: expected an error containing {want!r}\n{text}")
            if want is None:
                failures += built(compiler, path, out_c)
                continue
            for command in ("build", "test"):
                status, text = run(compiler, [command, path, "-o", out_c])
                if status != 1 or os.path.exists(out_c):
                    failures.append(f"{name}: {command} did not refuse it\n{text}")
                    if os.path.exists(out_c):
                        os.remove(out_c)
    if failures:
        print("\n".join(failures))
        return 1
    print(f"actors: {len(cases) - refused} program(s) accepted, {refused} refused with the expected "
          f"error")
    return 0


if __name__ == "__main__":
    sys.exit(main())
