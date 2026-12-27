#!/usr/bin/env python3
"""Schooner for robots on an emulated processor: eight programs, each in memory of its own, run an arm for a
second (kernel/robot_image.cap says what goes wrong on purpose, and checks itself).

QEMU counts one nanosecond for each instruction (-icount), so the clock and the timer that the kernel sees do
not depend on how busy the test machine is. It says what the kernel's work costs in instructions, not
how long a real processor takes.

Usage: robot.py ROOT CAPSTANC [x86|arm [QEMU]]. Prints one line; exits with 0 if the robot did as it should, 1 if not.
"""
import os
import re
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board import Board, run  # noqa: E402

PROGRAMS = ["gate", "driver", "sensors", "reset", "lowerer", "controller", "planner", "network"]
WANTED = [
    r"Robot: a plan was refused: a program is linked to a door its role may not use",
    r"Robot: program 5 says controller: accepted 49\d refused 0",
    r"Robot: program 5 says .*list index out of bounds \[CWE-125 prevented\]",
    r"Robot: program 6 took .* cut off 1000 times",
    r"Robot: self-test passed \(timing kept, intruder contained, lowered and stopped safely\)",
]


def build(root, capstanc, board, tmp):
    """The robot's kernel. Returns its path."""
    runtime = os.path.join(root, "lib", "native", "rt.cap")
    images = [os.path.join(tmp, "robot_%s.cap" % name) for name in PROGRAMS]
    kernel = os.path.join(tmp, "robot.elf")

    def program(name, image):
        return run(capstanc, "native", "--program", *board.flags, "-o", image, "--rt", runtime, os.path.join(root, "kernel", "robot_%s.cap" % name))
    with ThreadPoolExecutor(4) as pool:
        built = list(pool.map(program, PROGRAMS, images))
    built.append(run(capstanc, "native", "--kernel", *board.flags, "-o", kernel, "--rt", runtime, os.path.join(root, "kernel", "robot_image.cap"), *images))
    for status, out in built:
        if status != 0:
            sys.exit("building: " + out[-2000:])
    return kernel


def main():
    root, capstanc = sys.argv[1], sys.argv[2]
    board = Board(*(sys.argv[3:] or ["x86"]))
    with tempfile.TemporaryDirectory() as tmp:
        kernel = build(root, capstanc, board, tmp)
        status, said = board.start(kernel, "-icount", "shift=0,sleep=off")
    missing = [w for w in WANTED if not re.search("^" + w + "$", said, re.M)]
    if status != 0 or missing:
        print("ended with %s; not said: %s; the kernel said:\n%s" % (status, missing, said[-3000:]))
        return 1
    print(re.search(r"Robot: (controller crashed.*)", said).group(1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
