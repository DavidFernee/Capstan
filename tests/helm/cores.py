#!/usr/bin/env python3
"""Start Schooner on two processor cores, each with a kernel and memory of its own (kernel/cores_test_image.cap).

Both must do their work at the same time and keep what they wrote in their own memory. A machine with fewer cores or
less memory than the image is for must start neither, and kernels that do not belong together must not be joined.

usage: cores.py ROOT CAPSTANC [QEMU]     Exit status: 0 all as it must be; 1 not. 64-bit ARM only, so far.
"""
import os
import re
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board import Board, run  # noqa: E402

CORES, GIB = 2, 1
LINE = r"^%s core: memory from page (\d+), (\d+) pages for programs\n%s core: worked from (\d+) to (\d+) ms\n%s core: (\d+) well, (\d+) badly; (\d+) marks lost$"
# More arguments for the board, the number it must end with, and what it must say.
STARTS = [
    (["-smp", "2", "-m", "2G"], 0, None),
    (["-smp", "1", "-m", "2G"], 2, "Helm: a core of this machine did not start; halted"),
    (["-smp", "2", "-m", "1G"], 4, "Helm: the board's description has no usable memory for the kernel; halted"),
]


def problem(said):
    """What is wrong with what two working cores said, or None."""
    found = []
    for name in ("first", "second"):
        m = re.search(LINE % (name, name, name), said, re.M)
        if not m:
            return "the %s core did not finish" % name
        found.append([int(n) for n in m.groups()])
    (at, pages, begun, over, well, badly, lost), (at2, pages2, begun2, over2, well2, badly2, lost2) = found
    if at2 != at + GIB * 262144 or pages != pages2 or at + 131072 + pages > at2:
        return "the parts of memory are not where they must be"
    if well < 1 or well2 < 1 or badly or badly2 or lost or lost2:
        return "a program ended badly, or memory was not kept"
    if max(begun, begun2) >= min(over, over2):
        return "the cores did not work at the same time"
    return None


def main():
    root, capstanc = sys.argv[1], sys.argv[2]
    board = Board("arm", *sys.argv[3:])
    here, runtime = os.path.join(root, "kernel"), os.path.join(root, "lib", "native", "rt.cap")
    join = [sys.executable, "-I", os.path.join(root, "scripts", "join-cores.py")]
    with tempfile.TemporaryDirectory() as tmp:
        def at(name):
            return os.path.join(tmp, name)

        def kernel(core):
            return run(capstanc, "native", "--kernel", *board.flags, "--core=%d/%d/%d" % (core, CORES, GIB), "-o", at("core%d" % core), "--rt", runtime,
                       os.path.join(here, "cores_test_image.cap"), at("honest.cap"))
        status, out = run(capstanc, "native", "--program", *board.flags, "-o", at("honest.cap"), "--rt", runtime, os.path.join(here, "honest_program.cap"))
        if status == 0:
            with ThreadPoolExecutor(CORES) as pool:
                status, out = max(pool.map(kernel, range(CORES)))
        if status == 0:
            status, out = run(*join, at("whole"), str(GIB), at("core0"), at("core1"))
        if status != 0:
            print("building: " + out[-2000:])
            return 1
        for wrong in (["core1", "core0"], ["core0", "core0"], ["core0", "honest.cap"]):
            if run(*join, at("wrong"), str(GIB), *map(at, wrong))[0] == 0:
                print("joined kernels that do not belong together: " + " and ".join(wrong))
                return 1
        with ThreadPoolExecutor(2) as pool:
            ran = list(pool.map(lambda start: board.start(at("whole"), *start[0]), STARTS))
    for (more, number, text), (status, said) in zip(STARTS, ran):
        wrong = problem(said) if text is None else ("it should have said: " + text if text not in said.split("\n") or "core:" in said else None)
        if status != number or wrong:
            print("%s: ended with %s; %s; the kernels said:\n%s" % (" ".join(more), status, wrong, said[-3000:]))
            return 1
    print("two cores work at the same time, each with its own kernel and memory; with one core or too little memory none starts")
    return 0


if __name__ == "__main__":
    sys.exit(main())
