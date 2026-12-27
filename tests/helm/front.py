#!/usr/bin/env python3
"""Start Schooner with a desktop and two apps that never rest (kernel/front_test_image.cap), and see who gets how much time.

The app that the desktop brings forward must get the front time on top of its own, the other must keep its own, and only
the desktop may change who is in front, once for each press. When the app in front ends, nobody gets its place.

QEMU counts one nanosecond for each instruction (-icount), as in robot.py, so a busy host changes nothing.

usage: front.py ROOT CAPSTANC x86|arm [QEMU]     Exit status: 0 all as it must be; 1 not.
"""
import os
import re
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board import Board, run  # noqa: E402

PROGRAMS = ("desktop", "app", "last")
OWN, FRONT = 1000, 5000         # microseconds of a round, as the plan has them
MUST_SAY = ("program 0 says before a press: 6", "program 1 says by itself: 6", "program 2 says by itself: 6",
            "program 0 says app 2: 7 0 6", "program 0 says app 3: 7 0 6", "missed: 0", "front image: done")


def main():
    root, capstanc = sys.argv[1], sys.argv[2]
    board = Board(*sys.argv[3:])
    here, runtime = os.path.join(root, "kernel"), os.path.join(root, "lib", "native", "rt.cap")
    with tempfile.TemporaryDirectory() as tmp:
        def build(name):
            image = os.path.join(tmp, "front_test_%s.cap" % name)
            return image, run(capstanc, "native", "--program", *board.flags, "-o", image, "--rt", runtime, os.path.join(here, "front_test_%s.cap" % name))
        with ThreadPoolExecutor(3) as pool:
            built = list(pool.map(build, PROGRAMS))
        kernel = os.path.join(tmp, "kernel")
        built.append((kernel, run(capstanc, "native", "--kernel", *board.flags, "-o", kernel, "--rt", runtime,
                                  os.path.join(here, "front_test_image.cap"), *[image for image, _ in built])))
        for _, (status, out) in built:
            if status != 0:
                print("building: " + out[-2000:])
                return 1
        status, said = board.start(kernel, "-icount", "shift=0,sleep=off")
    lines = said.split("\n")
    problems = ["not said: " + line for line in MUST_SAY if line not in lines]
    got = [tuple(int(n) for n in m) for m in re.findall(r"^phase \d: (\d+) (\d+)$", said, re.M)]
    # what each app may have in each phase; the kernel's own work for it is taken out of that
    must = [(OWN, OWN), (OWN + FRONT, OWN), (OWN, OWN + FRONT), (OWN, 0)]
    if len(got) != len(must) or any(not want * 9 // 10 <= n <= want for g, m in zip(got, must) for n, want in zip(g, m)):
        problems.append("the apps had %s microseconds of each round, and must have at most %s and nine tenths of it" % (got, must))
    if status != 0 or problems:
        print("ended with %s; %s; the kernel said:\n%s" % (status, "; ".join(problems), said[-3000:]))
        return 1
    print("the app in front had %d and %d microseconds of a round of 10,000 and the other %d and %d; only a press changed that" %
          (got[1][0], got[2][1], got[1][1], got[2][0]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
