#!/usr/bin/env python3
"""Programs on two processor cores that ask each other: python3 -I tests/helm/across.py ROOT CAPSTANC [QEMU]

This builds kernel/across_image.cap for each of two cores and boots both as one image on the ARM board.
  - An honest program on each core asks the service of its own core and that of the other, with messages of many sizes,
    and gets every word back as it must be, under the name that the plan gives it.
  - A hostile one reaches only the service that its plan names, under its own name, or none.
  - No program misses a deadline.
  - Two kernels that start different plans, or the plan of a machine with another number of cores, start nothing.
"""
import os
import re
import shutil
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board import Board, run  # noqa: E402

CORES, GIB = 2, 1
PROGRAMS = ["across_service", "across_asker", "across_hostile"]
MACHINE = ["-smp", "2", "-m", "2G"]
SAID = [r"^program 2: 24 right, 0 wrong$", r"^program 3: 24 right, 0 wrong$",
        r"^hostile: 1 answered 6 as 4, 30 sent, 0 odd$", r"^hostile: 0 answered, 0 sent, 0 odd$",
        r"^program 2 ended: ", r"^program 3 ended: ", r"^program 5 ended: ",
        r"^core 0: 0 missed, late by \d+ at most$", r"^core 1: 0 missed, late by \d+ at most$", r"^across image: done$"]


def main():
    root, capstanc = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    board = Board("arm", *sys.argv[3:])
    runtime = os.path.join(root, "lib", "native", "rt.cap")
    with tempfile.TemporaryDirectory() as tmp:
        def at(name):
            return os.path.join(tmp, name)

        def built(name, kernels, *more):
            status, out = run(capstanc, "native", *more, *board.flags, "-o", at(name), "--rt", runtime, *kernels)
            if status != 0:
                raise RuntimeError("building %s: %s" % (name, out[-2000:]))
        # The same kernel, but for one number in its plan.
        other = at("kernel")
        shutil.copytree(os.path.join(root, "kernel"), other)
        shutil.copytree(os.path.join(root, "lib"), at("lib"))
        with open(os.path.join(other, "across_image.cap"), "r+") as f:
            text = f.read()
            changed = text.replace("PLANNING_TIME = 5000;", "PLANNING_TIME = 5001;")
            assert changed != text
            f.seek(0)
            f.write(changed)
            f.truncate()
        images = [at(p + ".cap") for p in PROGRAMS]
        ours = [os.path.join(root, "kernel", "across_image.cap")] + images
        theirs = [os.path.join(other, "across_image.cap")] + images
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(lambda p: built(p + ".cap", [os.path.join(root, "kernel", p + ".cap")], "--program"), PROGRAMS))
            list(pool.map(lambda j: built(j[0], j[1], "--kernel", *j[2]), [
                ("core0", ours, ["--core=0/2/1"]), ("core1", ours, ["--core=1/2/1"]), ("other1", theirs, ["--core=1/2/1"]), ("alone", ours, [])]))
        for whole, second in (("whole", "core1"), ("mixed", "other1")):
            status, out = run(sys.executable, "-I", os.path.join(root, "scripts", "join-cores.py"), at(whole), str(GIB), at("core0"), at(second))
            if status != 0:
                print("joining: " + out)
                return 1
        with ThreadPoolExecutor(2) as pool:
            (status, said), (mixed, why), (alone, few) = pool.map(lambda k: board.start(at(k), *MACHINE), ["whole", "mixed", "alone"])
    missing = [line for line in SAID if len(re.findall(line, said, re.M)) != 1]
    if status != 0 or missing:
        print("ended with %s; not said once: %s; the kernels said:\n%s" % (status, missing, said[-3000:]))
        return 1
    if mixed != 1 or len(re.findall(r"^core \d: 6 programs did not start: another core has another plan$", why, re.M)) != 2:
        print("two plans started, or were refused for another reason (%s):\n%s" % (mixed, why[-2000:]))
        return 1
    if alone != 1 or "programs did not start: the plan is for another number of cores" not in few:
        print("a plan for two cores started on one, or was refused for another reason (%s):\n%s" % (alone, few[-2000:]))
        return 1
    late = [int(n) for n in re.findall(r"late by (\d+)", said)]
    print("programs on two cores ask each other: every answer right, each under its own name, hostile ones kept in, no deadline missed, late by %d us at most; "
          "two kernels with different plans start nothing" % max(late))
    return 0


if __name__ == "__main__":
    sys.exit(main())
