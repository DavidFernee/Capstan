#!/usr/bin/env python3
"""Compare the Lean compiler with Capstan's emitter and its x86-64 model with a processor.

    check_compiler_output.py [--count N] [--seed S] [--capstan-only | --hardware-only]
    check_compiler_output.py --write

The compiler theorem is about `compile` and the x86-64 model in CapstanVerification/Compiler. Two
things are outside it, and this script tests them on the fixed programs and N random ones:

* the emitter: `verification/ccam_native_x64.cap` gives the same assembly for each program;
* the model: a real processor ends each program at the same exit stub with the same `rax`.

`--write` renews `verification/ccam_lean_compiler_tests.cap`, a small fixed set of the emitter tests
that `tests/run.sh` runs without Lean, so that a change to the emitter alone is noticed.

Run `lake build CapstanVerification` first. The hardware part needs Linux on x86-64, `as` and `ld`.
"""
import argparse
import concurrent.futures
import os
import pathlib
import struct
import subprocess
import sys
import tempfile

LEAN = pathlib.Path(__file__).resolve().parent
ROOT = LEAN.parent.parent
FRONT = ["compiler/ast.cap", "compiler/lexer.cap", "compiler/parser.cap", "compiler/checker.cap"]
COMMITTED = ROOT / "verification/ccam_lean_compiler_tests.cap"
COMMITTED_ARGS = (3, 1)


def generate(*args):
    return subprocess.run(["lake", "env", "lean", "--run", "CompilerOutputCheck.lean", *map(str, args)],
                          cwd=LEAN, check=True, capture_output=True, text=True).stdout


def check_committed():
    same = COMMITTED.read_text() == generate("capstan", *COMMITTED_ARGS)
    print(f"{COMMITTED.name} is {'up to date' if same else 'out of date: run with --write'}")
    return same


def check_capstan(count, seed):
    # Beside the emitter, because the test imports it by a relative name.
    fd, name = tempfile.mkstemp(suffix=".cap", prefix="lean_output_", dir=ROOT / "verification")
    try:
        with os.fdopen(fd, "w") as f:
            f.write(generate("capstan", count, seed))
        run = subprocess.run([ROOT / "bin/capstan", "test", *FRONT, name], cwd=ROOT,
                             capture_output=True, text=True)
    finally:
        os.unlink(name)
    lines = (run.stdout + run.stderr).splitlines()
    passed = sum("pass  Lean compiler output" in line for line in lines)
    print(f"emitter: the assembly of {passed} programs is the same")
    if run.returncode != 0 or passed == 0:
        print("\n".join(line for line in lines if "  pass  " not in line)[-3000:])
        return False
    return True


def run_one(source):
    exe = source.with_suffix("")
    subprocess.run(["as", "--64", source, "-o", f"{exe}.o"], check=True)
    subprocess.run(["ld", "-z", "noexecstack", "-o", exe, f"{exe}.o"], check=True)
    run = subprocess.run([exe], capture_output=True, timeout=20)
    if run.returncode != 0 or len(run.stdout) != 16:
        return f"exit {run.returncode}, {len(run.stdout)} bytes"
    return "%d %d" % struct.unpack("<QQ", run.stdout)


def check_hardware(count, seed):
    with tempfile.TemporaryDirectory() as tmp:
        want = generate("hardware", count, seed, tmp).splitlines()
        sources = [pathlib.Path(tmp) / f"{n}.s" for n in range(len(want))]
        with concurrent.futures.ThreadPoolExecutor(os.cpu_count()) as pool:
            got = list(pool.map(run_one, sources))
    bad = [(n, w, g) for n, (w, g) in enumerate(zip(want, got)) if w != g]
    for n, w, g in bad[:10]:
        print(f"program {n}: the model gives {w}, the processor {g}")
    ends = {k: sum(w.split()[0] == str(k) for w in want) for k in range(7)}
    print(f"hardware: {len(want) - len(bad)} of {len(want)} programs agree; "
          f"by exit stub (0 is a normal end): {ends}")
    return not bad and len(want) > 0


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--count", type=int, default=100)
    p.add_argument("--seed", type=int, default=1)
    only = p.add_mutually_exclusive_group()
    only.add_argument("--capstan-only", action="store_true")
    only.add_argument("--hardware-only", action="store_true")
    only.add_argument("--write", action="store_true")
    a = p.parse_args()
    if a.write:
        COMMITTED.write_text(generate("capstan", *COMMITTED_ARGS))
        return 0
    ok = check_committed()
    if not a.hardware_only:
        ok = check_capstan(a.count, a.seed) and ok
    if not a.capstan_only:
        ok = check_hardware(a.count, a.seed) and ok
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
