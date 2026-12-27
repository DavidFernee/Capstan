#!/usr/bin/env python3
"""Programs on two processor cores that ask each other: python3 -I tests/helm/across.py ROOT CAPSTANC [QEMU]

This builds kernel/across_image.cap for each of two cores and boots both as one image on the ARM board.
  - An honest program on each core asks the service of its own core and that of the other, with messages of many sizes,
    and gets every word back as it must be, under the name that the plan gives it.
  - A hostile one reaches only the service that its plan names, under its own name, or none.
  - No program misses a deadline.
  - The same with one of the services alone on a third core, so that each core sees questions that are not for it.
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
THREE = ["-smp", "3", "-m", "3G"]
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

        def but_for(name, was, now):
            """The same kernel, but for one number in its plan."""
            here = at(name)
            shutil.copytree(os.path.join(root, "kernel"), os.path.join(here, "kernel"))
            os.symlink(os.path.join(root, "lib"), os.path.join(here, "lib"))
            image = os.path.join(here, "kernel", "across_image.cap")
            with open(image, encoding="utf-8") as f:
                text = f.read()
            assert text.count(was) == 1
            with open(image, "w", encoding="utf-8") as f:
                f.write(text.replace(was, now))
            return [image] + images
        images = [at(p + ".cap") for p in PROGRAMS]
        ours = [os.path.join(root, "kernel", "across_image.cap")] + images
        theirs = but_for("other", "PLANNING_TIME = 5000;", "PLANNING_TIME = 5001;")
        three = but_for("third", "NETWORK_CORE = 1;", "NETWORK_CORE = 2;")
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(lambda p: built(p + ".cap", [os.path.join(root, "kernel", p + ".cap")], "--program"), PROGRAMS))
            list(pool.map(lambda j: built(j[0], j[1], "--kernel", *j[2]), [
                ("core0", ours, ["--core=0/2/1"]), ("core1", ours, ["--core=1/2/1"]), ("other1", theirs, ["--core=1/2/1"]), ("alone", ours, []),
                ("three0", three, ["--core=0/3/1"]), ("three1", three, ["--core=1/3/1"]), ("three2", three, ["--core=2/3/1"])]))
        for whole, parts in (("whole", ["core0", "core1"]), ("mixed", ["core0", "other1"]), ("three", ["three0", "three1", "three2"])):
            status, out = run(sys.executable, "-I", os.path.join(root, "scripts", "join-cores.py"), at(whole), str(GIB), *map(at, parts))
            if status != 0:
                print("joining: " + out)
                return 1
        with ThreadPoolExecutor(2) as pool:
            (status, said), (mixed, why), (alone, few), (third, more) = pool.map(lambda k: board.start(at(k), *(THREE if k == "three" else MACHINE)), ["whole", "mixed", "alone", "three"])
    for ended, text, wanted in ((status, said, SAID), (third, more, SAID + [r"^core 2: 0 missed, late by \d+ at most$"])):
        missing = [line for line in wanted if len(re.findall(line, text, re.M)) != 1]
        if ended != 0 or missing:
            print("ended with %s; not said once: %s; the kernels said:\n%s" % (ended, missing, text[-3000:]))
            return 1
    if mixed != 1 or len(re.findall(r"^core \d: 6 programs did not start: another core has another plan$", why, re.M)) != 2:
        print("two plans started, or were refused for another reason (%s):\n%s" % (mixed, why[-2000:]))
        return 1
    if alone != 1 or "programs did not start: the plan is for another number of cores" not in few:
        print("a plan for two cores started on one, or was refused for another reason (%s):\n%s" % (alone, few[-2000:]))
        return 1
    late = [int(n) for n in re.findall(r"late by (\d+)", said + more)]
    print("programs on two cores, and on three, ask each other: every answer right, each under its own name, hostile ones kept in, no deadline missed, late by %d us at most; "
          "two kernels with different plans start nothing" % max(late))
    return 0


if __name__ == "__main__":
    sys.exit(main())
