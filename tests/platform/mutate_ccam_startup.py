"""Every check of the CCAM routes' start-up code has a test that fails without it.

Each line of runtime/capstan_startup_x64.s marked "# check:" is one check's decision. This
removes one such line at a time from a copy of the source, links tests/platform/test_ccam_startup.c
with the copy, and requires the harness to fail; with the unchanged source it must pass.

Usage: python3 -I tests/platform/mutate_ccam_startup.py ROOT CC WORKDIR
"""
import os, platform, shutil, subprocess, sys

ROOT, CC, WORK = sys.argv[1:4]
SOURCE = os.path.join(ROOT, "runtime", "capstan_startup_x64.s")
HARNESS = os.path.join(ROOT, "tests", "platform", "test_ccam_startup.c")


def run(source, d):
    exe = os.path.join(d, "harness")
    b = subprocess.run([CC, "-O1", "-std=gnu11", "-w", HARNESS, source, "-o", exe], capture_output=True, text=True)
    if b.returncode != 0:
        return None, b.stderr[-400:]
    r = subprocess.run([exe], capture_output=True, text=True, timeout=60)
    return r.returncode, r.stdout + r.stderr


def main():
    if not sys.platform.startswith("linux") or platform.machine() != "x86_64":
        print("CCAM start-up check mutations: skipped (Linux x86-64 only)")
        return 0
    shutil.rmtree(WORK, ignore_errors=True)
    os.makedirs(WORK)
    code, out = run(SOURCE, WORK)
    if code != 0:
        print("FAIL the harness does not pass with the unchanged source: %s" % out[-400:])
        return 1
    lines = open(SOURCE).read().split("\n")
    marked = [i for i, l in enumerate(lines) if "# check:" in l and not l.lstrip().startswith("#")]
    fails = []
    for k, i in enumerate(marked):
        d = os.path.join(WORK, "m%d" % k)
        os.makedirs(d)
        copy = os.path.join(d, "capstan_startup_x64.s")
        with open(copy, "w") as f:
            f.write("\n".join(lines[:i] + lines[i + 1:]))
        code, out = run(copy, d)
        name = lines[i].split("# check:", 1)[1].strip()
        if code is None:
            fails.append("%s: the mutated source does not build: %s" % (name, out))
        elif code == 0:
            fails.append("%s: removing it leaves tests/platform/test_ccam_startup.c passing" % name)
    for f in fails:
        print("FAIL " + f)
    if fails or len(marked) < 14:
        if len(marked) < 14:
            print("FAIL only %d checks are marked" % len(marked))
        return 1
    print("CCAM start-up check mutations: each of %d checks, removed, makes tests/platform/test_ccam_startup.c fail" % len(marked))
    return 0


sys.exit(main())
