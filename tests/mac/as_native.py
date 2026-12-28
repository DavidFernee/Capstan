#!/usr/bin/env python3
"""Runs a test of native programs with programs for a Mac: whatever the test builds with `capstanc native -o OUT` is built
with --macos, and OUT is a script that runs it in the stand-in for macOS (loader.c). The test itself does not know.

Usage: as_native.py ROOT TEST [ARGUMENT...], where an argument CAPSTANC=path stands for such a compiler, and
WORK for a new folder. Ends as the
test does, or with 3 if the emulator or the C compiler for it is not installed.
"""
import os
import shutil
import subprocess
import sys
import tempfile

GCC, QEMU = "aarch64-linux-gnu-gcc", "qemu-aarch64"


def compile_for_mac(root, loader, compiler, args):
    if args[:1] != ["native"] or "-o" not in args:
        os.execv(compiler, [compiler, *args])
    out = args[args.index("-o") + 1]
    runtime = args[args.index("--rt") + 1]
    for name in ("rt_mac.cap", "rt_mac_window.cap"):
        beside = os.path.join(os.path.dirname(runtime), name)
        if not os.path.exists(beside):                          # a runtime that the test has changed
            shutil.copy(os.path.join(root, "lib", "native", name), beside)
    args = [out + ".mac" if i and args[i - 1] == "-o" else a for i, a in enumerate(args)]
    status = subprocess.run([compiler, "native", "--macos", *args[1:]], check=False).returncode
    if status == 0:
        with open(out, "w", encoding="utf-8") as f:
            f.write(f'#!/bin/sh\nexec {QEMU} "{loader}" "{os.path.abspath(out)}.mac" "$@"\n')
            f.write("\n" * max(0, os.path.getsize(out + ".mac") - f.tell()))       # as large as the program, which some tests look at
    return status


def main():
    if sys.argv[1] == "--compile":
        return compile_for_mac(*sys.argv[2:5], sys.argv[5:])
    root = os.path.abspath(sys.argv[1])
    if not shutil.which(GCC) or not shutil.which(QEMU):
        print(f"{GCC} or {QEMU} is not installed")
        return 3
    with tempfile.TemporaryDirectory() as tmp:
        loader = os.path.join(tmp, "loader")
        subprocess.run([GCC, "-O1", "-static", "-pthread", "-o", loader, os.path.join(root, "tests/mac/loader.c")], check=True)
        args = []
        for i, a in enumerate(sys.argv[3:]):
            if a.startswith("CAPSTANC="):
                script = os.path.join(tmp, f"capstanc{i}")
                with open(script, "w", encoding="utf-8") as f:
                    f.write(f'#!/bin/sh\nexec "{sys.executable}" -I "{os.path.abspath(__file__)}" --compile "{root}" "{loader}" "{os.path.abspath(a[9:])}" "$@"\n')
                os.chmod(script, 0o700)
                a = script
            args.append(tmp if a == "WORK" else a)
        return subprocess.run([sys.executable, os.path.join(root, sys.argv[2]), *args], check=False).returncode


if __name__ == "__main__":
    sys.exit(main())
