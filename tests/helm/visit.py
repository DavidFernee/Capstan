#!/usr/bin/env python3
"""The window for one approved site at a time: python3 -I tests/helm/visit.py ROOT CAPSTANC [MACHINE [QEMU]]

This boots kernel/visit_image.cap. The desktop behaves as if somebody had taken it over: it may ask for a site to be approved,
and tries everything more. The approver has the person's screen for each of 8 sites, after a press each time and never without one.
Once its picture has shown for a second the person presses again, and only then can it start the visitor afresh, once, and approve the
site for that start. Each start has to come up at places of its own with nothing of the last one in its
memory, to be known to the network program by its count, and to reach its own site alone. Every other start is stopped for
doing what it may not, which must not stop the next. A program beside them keeps its memory as it was.
"""
import os
import re
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board import Board, run  # noqa: E402

PROGRAMS = ["visit_desktop", "visit_network", "visit_visitor", "visit_steady", "visit_approver"]
SAID = [r"desktop: 8 asked for, 0 odd, and 0 times it could do what it may not", r"approver: 8 approved, 1 without a press, 0 odd",
        r"person: 0 presses counted too early", r"network: 8 starts reached their own site, 0 odd questions, and \d+ before their start had its site",
        r"steady: 0 wrong", r"visitor: 8 places, 0 twice; last stopped by \d+",
        r"memory: 7 starts left something, and 0 words of it met another", r"late by \d+ at most", r"visit image: done"]
LONGEST = 80000                         # microseconds that one start may take, at one nanosecond for each instruction


def fault(status, said):
    """What is wrong with a run, or nothing."""
    lines = said.splitlines()
    missing = [line for line in SAID if len([said for said in lines if re.fullmatch(line, said)]) != 1]
    if status != 0 or missing:
        return "it ended with %s and did not say once: %s" % (status, missing)
    late = int(re.search(r"late by (\d+)", said).group(1))
    return "a start held the others up for %d us, more than %d" % (late, LONGEST) if late > LONGEST else ""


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
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(built, [(p + ".cap", [os.path.join(root, "kernel", p + ".cap")], ["--program"]) for p in PROGRAMS]))
        built(("kernel", [os.path.join(root, "kernel", "visit_image.cap")] + [at(p + ".cap") for p in PROGRAMS], ["--kernel"]))
        status, said = board.start(at("kernel"), "-icount", "shift=0,sleep=off")
        why = fault(status, said)
        if why:
            print("%s; the kernel said:\n%s" % (why, said[-3000:]))
            return 1
    late = re.search(r"late by (\d+)", said).group(1)
    print("8 starts of the visitor, each in clean memory at new places, and each reached the one site approved for it; which held the others up for %s us at most" % late)
    return 0


if __name__ == "__main__":
    sys.exit(main())
