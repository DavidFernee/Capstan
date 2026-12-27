#!/usr/bin/env python3
"""Schooner for the home on an emulated processor: twelve programs, each in memory of its own, run a simulated house
for one evening (kernel/house_image.cap says what goes wrong on purpose, and checks itself).

QEMU counts one nanosecond for each instruction (-icount), so what happens does not depend on how busy the test
machine is.

Usage: house.py ROOT CAPSTANC [x86|arm [QEMU]]. Prints one line; exits with 0 if the house did as it should, 1 if not.
"""
import os
import re
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board import Board, run  # noqa: E402

PROGRAMS = ["rules", "screen", "reader", "mate", "shop", "device", "camera"]
# What came of a finger: 0 it was done, 6 this person may not, 7 something had changed, 8 nothing was asked.
FINGERS = [(0, 0)] * 7 + [(0, 8), (1, 6), (0, 0), (0, 7), (0, 0), (0, 0), (2, 0)]
WANTED = [
    r"House: a plan was refused: a program is linked to a door its role may not use",
    r"House: program 1 says screen: orders 1 for 690 cents, front locked 1, back locked 0, living room light 40",
    r"House: program 3 says mate: did what it was asked yes; got through 0 times in \d{3,}",
    r"House: program 4 says shop: got through 0 times in \d{3,}",
    r"House: program 10 says camera: let in as something else 0 times; got through 0 times in \d{3,}",
    r"House: program 11 says .*list index out of bounds \[CWE-125 prevented\]",
    r"House: self-test passed \(.*\)",
]


def build(root, capstanc, board, tmp):
    """The house's kernel. Returns its path."""
    runtime = os.path.join(root, "lib", "native", "rt.cap")
    images = [os.path.join(tmp, "house_%s.cap" % name) for name in PROGRAMS]
    kernel = os.path.join(tmp, "house.elf")
    rules = [os.path.join(root, "lib", "home", name) for name in ("house.cap", "hub.cap")]

    def program(name, image):
        return run(capstanc, "native", "--program", *board.flags, "-o", image, "--rt", runtime, *rules, os.path.join(root, "kernel", "house_%s.cap" % name))
    with ThreadPoolExecutor(4) as pool:
        built = list(pool.map(program, PROGRAMS, images))
    built.append(run(capstanc, "native", "--kernel", *board.flags, "-o", kernel, "--rt", runtime, *rules, os.path.join(root, "kernel", "house_image.cap"), *images))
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
    fingers = [(int(a), int(b)) for a, b in re.findall(r"says reader: finger of (\d+) came to (\d+)", said)]
    if fingers != FINGERS:
        missing.append("the fingers: %s" % fingers)
    if status != 0 or missing:
        print("ended with %s; not said: %s; the kernel said:\n%s" % (status, missing, said[-4000:]))
        return 1
    print(re.search(r"House: self-test (passed .*)", said).group(1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
