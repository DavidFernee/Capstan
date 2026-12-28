#!/usr/bin/env python3
"""Actors in programs for a Mac, without a Mac: `capstanc native --macos`.

Every tests/actors/run_*.cap runs in a stand-in for macOS (loader.c) and is judged as tests/native/actors.py judges
native programs on x86-64: with one worker and with 2, 4 and 16, with the runtime's own law checks and with a collection
at every allocation; and with the same seed its trace is that of the x86-64 program. Then macOS gives no thread, or no
queue for waking a worker, and the worker there is does everything.
The faults that tests/native/actors.py puts into the runtime are in the part that both have.

The emulated processor may keep an order of memory accesses that Apple's does not: tests/mac/litmus.py is for that.

Usage: actors.py ROOT CAPSTANC [PROGRAM...]. Prints one line; exits with 0 if all is well, 1 if not, 3 if the emulator
or the C compiler for it is not installed.
"""
import concurrent.futures
import glob
import os
import resource
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.abspath(sys.argv[1])
sys.path.insert(0, os.path.join(ROOT, "tests", "native"))
sys.path.insert(1, os.path.join(ROOT, "tests", "mac"))
import actors                                                                           # noqa: E402
import mac                                                                              # noqa: E402  (what a file for a Mac must be)
import running                                                                          # noqa: E402

GCC, QEMU = "aarch64-linux-gnu-gcc", "qemu-aarch64"
SEEDS = range(1, 5)
RUNTIME = os.path.join(ROOT, "lib", "native", "rt.cap")


def build(compiler, source, out, fault=""):
    """A script that runs the program in the stand-in, beside which it is; or what went wrong."""
    status, text = running.run([compiler, "native", "--macos", "-o", out + ".mac", "--rt", RUNTIME, "--stdlib", running.STDLIB, source])
    if status:
        return text or "no program"
    wrong = mac.file_problem(out + ".mac")
    if wrong:
        return "its file: " + wrong
    with open(out, "w", encoding="utf-8") as f:
        f.write(f'#!/bin/sh\nMAC_FAULT={fault} exec {QEMU} "{os.path.dirname(out)}/loader" "{out}.mac" "$@"\n')
    os.chmod(out, 0o700)
    return ""


def main():
    resource.setrlimit(resource.RLIMIT_CORE, (1, 1))
    compiler, only = os.path.abspath(sys.argv[2]), sys.argv[3:]
    if not shutil.which(GCC) or not shutil.which(QEMU):
        print(f"{GCC} or {QEMU} is not installed")
        return 3
    paths = {os.path.basename(p)[:-len(".cap")]: p for p in sorted(glob.glob(os.path.join(ROOT, "tests", "actors", "run_*.cap")))}
    if only:
        paths = {n: p for n, p in paths.items() if n in only}
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([GCC, "-O1", "-static", "-pthread", "-o", os.path.join(tmp, "loader"), os.path.join(ROOT, "tests/mac/loader.c")], check=True)

        def program(name):
            ours, theirs = os.path.join(tmp, name), os.path.join(tmp, name + ".x86")
            error = build(compiler, paths[name], ours) or actors.build_native(compiler, RUNTIME, paths[name], theirs)
            if error:
                return f"{name}: does not build\n{error}"
            try:
                found = actors.check(name, paths[name], ours, theirs, SEEDS)
                for fault in ("nothread", "noqueue"):
                    if found or name in running.ORDERED:
                        break
                    build(compiler, paths[name], ours, fault)
                    given, want = running.standard_input(paths[name]), running.expected(paths[name])
                    status, out, left = running.run_with([ours], {"CAPSTAN_WORKERS": "4"}, given)
                    if status != want[0] or want[1] not in out or left != running.leaves(paths[name]):
                        found = f"{name} with MAC_FAULT={fault}: status {status}, expected {want}, and leaves {left}\n{out[-2000:]}"
                return found
            except subprocess.TimeoutExpired as e:
                return f"{name}: does not end: {e}"

        with concurrent.futures.ThreadPoolExecutor(os.cpu_count()) as pool:
            failures = [f for f in pool.map(program, paths) if f]
    if failures:
        print("\n".join(failures))
        return 1
    print(f"actors on a Mac: {len(paths)} programs do what they do on x86-64, with 1, 2, 4 and 16 workers and {len(SEEDS)} orders of handlers each")
    return 0


if __name__ == "__main__":
    sys.exit(main())
