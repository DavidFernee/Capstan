#!/usr/bin/env python3
"""Services that stop while others wait for them: python3 -I tests/helm/gone.py ROOT CAPSTANC [MACHINE [QEMU]]

This boots kernel/gone_image.cap: two services, one of which does something it may not and one of which ends, while one
program waits for the answer and others wait to ask. Each of the four that ask has to learn that the one it asked has gone,
be refused when it asks again, and run to its own end. On ARM this is done again with two of the four on another core.
"""
import os
import re
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board import Board, run  # noqa: E402

PROGRAMS = ["gone_service", "gone_asker"]
CANCELLED, NO_CAPABILITY = 14, 5
TOLD = "(%d|%d) then %d" % (CANCELLED, NO_CAPABILITY, NO_CAPABILITY)       # at first the one that had asked, or came too late


def fault(status, said):
    """What is wrong with a run, or nothing."""
    lines = said.splitlines()
    if status != 0 or "gone image: done" not in lines:
        return "it ended with %s" % status
    first = []
    for i in range(2, 6):
        told = re.search(r"^program %d: asker: %s, %s$" % (i, TOLD, TOLD), said, re.M)
        if not told:
            return "program %d did not learn that both had gone" % i
        first.append([int(n) for n in told.groups()])
    for k in range(2):
        if CANCELLED not in [f[k] for f in first]:          # each service stops while it owes an answer
            return "nobody waited for service %d when it stopped" % k
    ended = [line for line in lines if re.match(r"program \d ended: ", line)]
    if len(ended) != 6:
        return "%d of 6 programs ended" % len(ended)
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
        kernel = [os.path.join(root, "kernel", "gone_image.cap")] + [at(p + ".cap") for p in PROGRAMS]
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
    print("two services stopped while four programs waited for them, on %s: all four learnt it and went on" % " and then ".join(n + " core(s)" for n, _ in runs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
