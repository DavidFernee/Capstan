#!/usr/bin/env python3
"""Programs that are stopped and started again: python3 -I tests/helm/again.py ROOT CAPSTANC [MACHINE [QEMU]]

This boots kernel/again_image.cap. A service with two spares does what it may not at every fourth question; so does a program
with two spares that asks another service. Each start has to begin with nothing of the last one, at places of its own, and to
be told apart by whoever it talks to; and after the last spare the program has gone for good. On ARM this is done again
with the programs that ask on another core.
"""
import os
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board import Board, run  # noqa: E402

PROGRAMS = ["again_service", "again_witness", "again_asker", "again_faulty"]
SAID = ["program 2: asker: 0.1 0.2 0.3 lost 1.1 1.2 1.3 lost 2.1 2.2 2.3 lost gone", "program 1: witness: 3.0 3.1 3.2",
        "program 0 stopped for good, 0 spares left, at 3 places", "program 3 stopped for good, 0 spares left, at 3 places",
        "program 1 ended", "program 2 ended", "again image: done"]


def fault(status, said):
    """What is wrong with a run, or nothing."""
    lines = said.splitlines()
    missing = [line for line in SAID if lines.count(line) != 1]
    if status != 0 or missing:
        return "it ended with %s and did not say once: %s" % (status, missing)
    return ""


def main():
    root, capstanc = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    machine = sys.argv[3] if len(sys.argv) > 3 else "arm"
    board = Board(machine, *sys.argv[4:])
    runtime = os.path.join(root, "lib", "native", "rt.cap")
    with tempfile.TemporaryDirectory() as tmp:
        def at(name):
            return os.path.join(tmp, name)

        def built(job):
            name, sources, more = job
            status, out = run(capstanc, "native", *more, *board.flags, "-o", at(name), "--rt", runtime, *sources)
            if status != 0:
                raise RuntimeError("building %s: %s" % (name, out[-2000:]))
        kernel = [os.path.join(root, "kernel", "again_image.cap")] + [at(p + ".cap") for p in PROGRAMS]
        jobs = [("one", kernel, ["--kernel"])]
        runs = [("one", [])]
        if machine == "arm":
            jobs += [("core0", kernel, ["--kernel", "--core=0/2/1"]), ("core1", kernel, ["--kernel", "--core=1/2/1"])]
            runs.append(("two", ["-smp", "2", "-m", "2G"]))
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(built, [(p + ".cap", [os.path.join(root, "kernel", p + ".cap")], ["--program"]) for p in PROGRAMS]))
            list(pool.map(built, jobs))
        if machine == "arm":
            status, out = run(sys.executable, "-I", os.path.join(root, "scripts", "join-cores.py"), at("two"), "1", at("core0"), at("core1"))
            if status != 0:
                print("joining: " + out)
                return 1
        for name, more in runs:
            status, said = board.start(at(name), *more)
            why = fault(status, said)
            if why:
                print("%s core(s): %s; the kernel said:\n%s" % (name, why, said[-3000:]))
                return 1
    print("two programs were stopped three times each and went on twice, each time afresh and in another place, on %s; whoever they talked to could tell the starts "
          "apart" % " and then ".join(n + " core(s)" for n, _ in runs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
