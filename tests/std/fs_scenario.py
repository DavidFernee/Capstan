#!/usr/bin/env python3
"""std/fs through Path, Result and ?, on the C backend and (Linux x86-64) the native backend.

Usage: python3 -I tests/std/fs_scenario.py ROOT
"""
import os, subprocess, sys, tempfile

WANT = ["copy: ok 5", "copy-missing: not found", "create: ok 3", "create-again: already exists",
        "make: ok 0", "remove: ok 0", "remove-dir: not a regular file", "list: 2",
        "list-top: over the limit", "read-small: over the limit",
        "read-closed: the directory capability is closed"]

def main():
    root = os.path.abspath(sys.argv[1])
    cc = os.path.join(root, "build", "capstanc")
    srcs = [os.path.join(root, "lib", "std", m + ".cap") for m in ("core", "path", "fs")] + \
           [os.path.join(root, "tests", "std", "fs_scenario.cap")]
    with tempfile.TemporaryDirectory() as tmp:
        tmp = os.path.realpath(tmp)
        builds = []
        c = os.path.join(tmp, "s.c"); exe = os.path.join(tmp, "s")
        subprocess.run([cc, "build", "--strict", "-o", c] + srcs, check=True)
        subprocess.run([os.environ.get("CC", "cc"), "-O2", "-std=gnu11", "-w", "-I" + os.path.join(root, "runtime"), c, "-o", exe], check=True)
        builds.append(("C backend", exe))
        if os.uname().machine == "x86_64":
            nexe = exe + "-n"
            subprocess.run([cc, "native", "--strict", "--rt", os.path.join(root, "lib", "native", "rt.cap"), "-o", nexe] + srcs, check=True)
            os.chmod(nexe, 0o700)
            builds.append(("native backend", nexe))
        for name, prog in builds:
            top = os.path.join(tmp, "root-" + name.split()[0]); os.makedirs(os.path.join(top, "notes"))
            with open(os.path.join(top, "notes", "today.txt"), "w") as f: f.write("hello")
            got = subprocess.run([prog, top], capture_output=True, text=True, timeout=60)
            lines = got.stdout.splitlines()
            if lines != WANT or got.returncode != 0:
                print("FAIL %s:\n  want %r\n  got  %r\n%s" % (name, WANT, lines, got.stderr[-400:]))
                sys.exit(1)
            if open(os.path.join(top, "notes", "copy.txt")).read() != "hello":
                print("FAIL %s: the copy's content is wrong" % name); sys.exit(1)
            print("pass  std/fs through Path, Result and ? (%s): %d results and the files on disk as expected" % (name, len(WANT)))

if __name__ == "__main__":
    main()
