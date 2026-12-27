#!/usr/bin/env python3
"""A service that does not answer: python3 -I tests/helm/late.py ROOT CAPSTANC [MACHINE [QEMU]]

This boots kernel/late_image.cap: a service takes a question and leaves it for six and a half seconds, while three more programs wait to
ask. Each of the four has to be told after five seconds that no answer comes, and go on. The answer that comes at last has to
reach nobody, though its caller waits for the answer to another question by then. On ARM this is done again with two of the
four on another core.
"""
import os
import re
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board import Board, run  # noqa: E402

PROGRAMS = ["late_service", "late_asker"]
ASKERS = 4
DONE, CANCELLED = 0, 14
WAIT, MORE = 5000, 100          # milliseconds: `door_patience` of the door Display, and what the rounds of the two cores add at most


def fault(status, said):
    """What is wrong with a run, or nothing."""
    if status != 0 or "late image: done" not in said.splitlines():
        return "it ended with %s" % status
    if said.count("program 0: service: took 100, too late: %d" % CANCELLED) != 1 or "reached nobody" in said:
        return "the late answer reached somebody"
    for i in range(1, 1 + ASKERS):
        told = re.search(r"^program %d: asker: (\d+) after (\d+), then (\d+) with (\d+)$" % i, said, re.M)
        if not told:
            return "program %d waits for ever" % i
        first, waited, second, answer = map(int, told.groups())
        if first != CANCELLED or not WAIT <= waited <= WAIT + MORE:
            return "program %d was told %d after %d milliseconds" % (i, first, waited)
        if second != DONE or answer != 201:
            return "program %d got another answer than its own" % i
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
        kernel = [os.path.join(root, "kernel", "late_image.cap")] + [at(p + ".cap") for p in PROGRAMS]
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
    print("four programs waited for a service that does not answer, on %s: all were told, and none got an answer to another question" % " and then ".join(n + " core(s)" for n, _ in runs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
