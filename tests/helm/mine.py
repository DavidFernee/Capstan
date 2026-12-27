#!/usr/bin/env python3
"""Schooner for Robots, Mine Clearance, on an emulated processor: seven programs, each in memory of its own, take a
simulated robot through one find (kernel/mine_image.cap says what happens, and checks itself).

QEMU counts one nanosecond for each instruction (-icount), as in robot.py.

Usage: mine.py ROOT CAPSTANC [x86|arm [QEMU]]. Prints one line; exits with 0 if the robot did as it should, 1 if not.
"""
import os
import re
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board import Board, run  # noqa: E402

PROGRAMS = ["mine_gate", "mine_driver", "mine_sensors", "mine_person", "mine_controller", "robot_planner", "robot_network"]
WANTED = [
    r"Mine: a plan was refused: a program is linked to a door its role may not use",
    r"Mine: program 4 says met something at 60\d mm",
    r"Mine: program 0 says refused: it may only draw back from a find",
    r"Mine: program 4 says tried to dig on, and could not",
    r"Mine: program 0 says refused: the ground round a find is closed",
    r"Mine: program 4 says tried to come back, and could not",
    r"Mine: program 4 says handed over",
    r"Mine: program 3 says find 0 at 0, 60\d mm; touched 1; 80 mm wide, top 20 mm down",
    r"Mine: program 0 says refused: a find is waiting for people",
    r"Mine: program 0 says refused: somebody is near",
    r"Mine: program 3 says dealt with",
    r"Mine: program 3 says started again",
    r"Mine: program 4 says came back when a person had said so",
    r"Mine: self-test passed \(one find touched gently, left alone, handed to a person, and closed until the person said so\)",
]


def main():
    root, capstanc = sys.argv[1], sys.argv[2]
    board = Board(*(sys.argv[3:] or ["x86"]))
    runtime = os.path.join(root, "lib", "native", "rt.cap")
    with tempfile.TemporaryDirectory() as tmp:
        images = [os.path.join(tmp, "%s.cap" % name) for name in PROGRAMS]
        kernel = os.path.join(tmp, "mine.elf")

        def build(name, image):
            return run(capstanc, "native", "--program", *board.flags, "-o", image, "--rt", runtime, os.path.join(root, "kernel", "%s.cap" % name))
        with ThreadPoolExecutor(4) as pool:
            built = list(pool.map(build, PROGRAMS, images))
        built.append(run(capstanc, "native", "--kernel", *board.flags, "-o", kernel, "--rt", runtime, os.path.join(root, "kernel", "mine_image.cap"), *images))
        for status, out in built:
            if status != 0:
                print("building: " + out[-2000:])
                return 1
        status, said = board.start(kernel, "-icount", "shift=0,sleep=off")
    missing = [w for w in WANTED if not re.search("^" + w + "$", said, re.M)]
    if status != 0 or missing:
        print("ended with %s; not said: %s; the kernel said:\n%s" % (status, missing, said[-3000:]))
        return 1
    print(re.search(r"Mine: (touched with.*)", said).group(1))
    return 0


sys.exit(main())
