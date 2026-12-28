#!/usr/bin/env python3
"""Windows between processor cores: python3 -I tests/helm/windows_cores.py ROOT CAPSTANC [QEMU]

This builds kernel/window_cores_image.cap for each of two cores and boots both as one image on the ARM board. The desktop runs on
the first core, with one app that floods it. On the second run the app that draws six pictures, which the desktop has to see whole and
in order; one that writes past its window and one that would read another's, which are stopped, and whose last pictures stay; and
one that never asks, which the desktop brings forward: it must get the second core's front time. Then a program that no
Capstan compiler writes stands in the desktop's place, and tries to write a window in the other core's memory, and to run it.
"""
import os
import re
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board import Board, run  # noqa: E402
from isolation import arm_image, arm_stop, hostile_source  # noqa: E402
from windows import HOSTILE_ARM, PROGRAMS  # noqa: E402

GIB = 1
OWN, FRONT = 1000, 3000         # microseconds of a round, as the plan has them
TRIES = HOSTILE_ARM[:2]         # the desktop writes a window, and runs one
SAID = ["painter: 0 wrong", "desktop: brought forward 0", "desktop: 6 pictures, 0 wrong", "shown wrongly: 0 0 0", "drawn wrongly: 0 0 0", "the front slots are its own",
        "stopped on the first core: -1 -1", "window cores image: done"]


def faults(status, said):
    lines = said.splitlines()
    wrong = [] if status == 0 else ["it ended with %s" % status]
    wrong += ["not said once: " + line for line in SAID if lines.count(line) != 1]
    for name, _, stop, _ in TRIES:
        got = re.findall(r"^%s: (\d+) (\d+), " % re.escape(name), said, re.M)
        if len(got) != 1 or arm_stop(*map(int, got[0])) != stop:
            wrong.append("%s: %s" % (name, got))
    ends = re.findall(r"^stopped on the second core: (\S+) (\S+) (\S+) (\S+)$", said, re.M)
    if len(ends) != 1 or [end != "-1" for end in ends[0]] != [False, True, True, False]:
        wrong.append("stopped: %s" % ends)
    # What it had is by the clock of the computer that this runs on, which lets an emulated core stand still now and then: only too little is wrong.
    front = re.findall(r"^in front: (\d+)$", said, re.M)
    if len(front) != 1 or int(front[0]) < (OWN + FRONT) * 8 // 10:
        wrong.append("the app in front had %s microseconds of a round" % front)
    return wrong


def main():
    root, capstanc = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    board = Board("arm", *sys.argv[3:])
    runtime = os.path.join(root, "lib", "native", "rt.cap")
    with tempfile.TemporaryDirectory() as tmp:
        def built(out, sources, *kind):
            status, said = run(capstanc, "native", *kind, *board.flags, "-o", os.path.join(tmp, out), "--rt", runtime, *sources)
            if status != 0:
                raise RuntimeError("building %s: %s" % (out, said[-2000:]))
            return os.path.join(tmp, out)
        with ThreadPoolExecutor(3) as pool:
            programs = list(pool.map(lambda p: built(p + ".cap", [os.path.join(root, "kernel", p + ".cap")], "--program"), [p for p in PROGRAMS if p != "honest"]))
            hostiles = os.path.join(tmp, "hostile.cap")
            with open(hostiles, "w") as f:
                f.write(hostile_source([h[:2] for h in TRIES], arm_image))
            sources = [os.path.join(root, "kernel", "window_cores_image.cap"), *programs, hostiles]
            kernels = list(pool.map(lambda core: built("core%d" % core, sources, "--kernel", "--core=%d/2/%d" % (core, GIB)), range(2)))
        whole = os.path.join(tmp, "whole")
        status, said = run(sys.executable, "-I", os.path.join(root, "scripts", "join-cores.py"), whole, str(GIB), *kernels)
        if status != 0:
            print("joining: " + said)
            return 1
        status, said = board.start(whole, "-smp", "2", "-m", "2G")
    wrong = faults(status, said)
    if wrong:
        print("\n".join(wrong) + "\nthe kernels said:\n" + said[-4000:])
        return 1
    print("windows between cores: a desktop saw six pictures of an app on another core whole, could neither write nor run its window, and gave the front time there to the app that it brought forward")
    return 0


if __name__ == "__main__":
    sys.exit(main())
