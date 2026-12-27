#!/usr/bin/env python3
"""Start Schooner with one program that has a screen and one that has none (kernel/screen_test_image.cap).

usage: screen.py ROOT CAPSTANC x86|arm [QEMU]     Exit status: 0 all as it must be; 1 not.
"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board import Board, run  # noqa: E402


def main():
    root, capstanc = sys.argv[1], sys.argv[2]
    board = Board(*sys.argv[3:])
    here, runtime = os.path.join(root, "kernel"), os.path.join(root, "lib", "native", "rt.cap")
    with tempfile.TemporaryDirectory() as tmp:
        image, kernel = os.path.join(tmp, "screen_test_program.cap"), os.path.join(tmp, "kernel")
        for command in (["--program", *board.flags, "-o", image, "--rt", runtime, os.path.join(here, "screen_test_program.cap")],
                        ["--kernel", *board.flags, "-o", kernel, "--rt", runtime, os.path.join(here, "screen_test_image.cap"), image]):
            status, out = run(capstanc, "native", *command)
            if status != 0:
                print("building: " + out[-2000:])
                return 1
        status, said = board.start(kernel)
    if status != 0 or "screen: passed\n" not in said:
        print("ended with %s; the kernel said:\n%s" % (status, said[-3000:]))
        return 1
    print("a program draws on its own screen and nowhere else, in memory larger than others have")
    return 0


if __name__ == "__main__":
    sys.exit(main())
