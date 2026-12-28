#!/usr/bin/env python3
"""Compare the Lean compiler with Capstan's emitter and its x86-64 model with a processor.

    check_compiler_output.py [--count N] [--seed S] [--capstan-only | --hardware-only | --direct-only]
    check_compiler_output.py --write

The compiler theorem is about `compile` and the x86-64 model in CapstanVerification/Compiler. Two
things are outside it, and this script tests them on the fixed programs and N random ones:

* the emitter: `verification/ccam_native_x64.cap` gives the same assembly for each program;
* the model: a real processor ends each program at the same exit stub with the same `rax`.

It does the same for the direct backend and the theorem about program files, `Compiler/Direct`:

* the backend: `verification/ccam_direct_elf.cap` gives the same file, byte for byte;
* the machine: Linux and a real processor end each file with the same status and the same bytes on
  descriptor 3 as the Lean machine that decodes the file.

`--write` renews `verification/ccam_lean_compiler_tests.cap` and `ccam_lean_direct_tests.cap`, small
fixed sets of the tests that `tests/run.sh` runs without Lean, so that a change to an emitter alone is
noticed.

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
COMMITTED = {"capstan": ROOT / "verification/ccam_lean_compiler_tests.cap",
             "direct": ROOT / "verification/ccam_lean_direct_tests.cap"}
COMMITTED_ARGS = (3, 1)


def generate(*args):
    return subprocess.run(["lake", "env", "lean", "--run", "CompilerOutputCheck.lean", *map(str, args)],
                          cwd=LEAN, check=True, capture_output=True, text=True).stdout


def check_committed():
    ok = True
    for mode, path in COMMITTED.items():
        same = path.read_text() == generate(mode, *COMMITTED_ARGS)
        print(f"{path.name} is {'up to date' if same else 'out of date: run with --write'}")
        ok = ok and same
    return ok


def check_capstan(count, seed, mode="capstan", title="Lean compiler output", what="emitter: the assembly"):
    # Beside the emitter, because the test imports it by a relative name.
    fd, name = tempfile.mkstemp(suffix=".cap", prefix="lean_output_", dir=ROOT / "verification")
    try:
        with os.fdopen(fd, "w") as f:
            f.write(generate(mode, count, seed))
        run = subprocess.run([ROOT / "bin/capstan", "test", *FRONT, name], cwd=ROOT,
                             capture_output=True, text=True)
    finally:
        os.unlink(name)
    lines = (run.stdout + run.stderr).splitlines()
    passed = sum(f"pass  {title}" in line for line in lines)
    print(f"{what} of {passed} programs is the same")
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


def run_file(path):
    path.chmod(0o700)
    out = path.with_suffix(".out")
    # Descriptor 3 is the result file, as for bin/capstan-launch.
    run = subprocess.run(["bash", "-c", 'exec "$0" 3>"$1"', path, out], timeout=20)
    return f"{run.returncode} {out.read_bytes().hex()}"


def check_files(count, seed):
    with tempfile.TemporaryDirectory() as tmp:
        want = generate("direct-files", count, seed, tmp).splitlines()
        with concurrent.futures.ThreadPoolExecutor(os.cpu_count()) as pool:
            got = list(pool.map(run_file, [pathlib.Path(tmp) / str(n) for n in range(len(want))]))
    bad = [(n, w, g) for n, (w, g) in enumerate(zip(want, got)) if w != g]
    for n, w, g in bad[:10]:
        print(f"file {n}: the machine gives {w}, Linux {g}")
    print(f"program files: {len(want) - len(bad)} of {len(want)} end as the Lean machine says")
    return not bad and len(want) > 0


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--count", type=int, default=100)
    p.add_argument("--seed", type=int, default=1)
    only = p.add_mutually_exclusive_group()
    only.add_argument("--capstan-only", action="store_true")
    only.add_argument("--hardware-only", action="store_true")
    only.add_argument("--direct-only", action="store_true")
    only.add_argument("--write", action="store_true")
    a = p.parse_args()
    if a.write:
        for mode, path in COMMITTED.items():
            path.write_text(generate(mode, *COMMITTED_ARGS))
        return 0
    ok = check_committed()
    if not a.hardware_only and not a.direct_only:
        ok = check_capstan(a.count, a.seed) and ok
    if not a.hardware_only:
        ok = check_capstan(a.count, a.seed, "direct", "Lean direct output", "direct backend: the file or refusal") and ok
    if not a.capstan_only and not a.direct_only:
        ok = check_hardware(a.count, a.seed) and ok
    if not a.capstan_only:
        ok = check_files(a.count, a.seed) and ok
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
