#!/usr/bin/env python3
"""Windows: a picture that one program draws and the desktop reads: python3 -I tests/helm/windows.py ROOT CAPSTANC [MACHINE [QEMU]]

This boots kernel/window_test_image.cap. By a plan it starts a desktop and five apps: one that draws six pictures, which the
desktop has to see whole and in order; one that writes past its window and one that would read another's, which are stopped, and
whose last pictures stay; one that floods the desktop and draws while it is read; and one that never asks for anything. Then 16
runs that go beyond a window or a list are stopped, and programs that no Capstan compiler writes try with one instruction
to write a window that is only looked at, to run one, and to read one that is another's. Last come seven ways to
start that are refused.
"""
import os
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board import Board, run  # noqa: E402
from isolation import ARM_END, END, arm_image, arm_stop, hostile_source, image  # noqa: E402

PROGRAMS = {"window_test_desktop": "window_test_desktop", "window_test_painter": "window_test_painter",
            "window_test_hostile": "window_test_hostile", "honest": "honest_program"}
STOPPED_TO_ASK = 48

# Each finds in r8, or x8, where a window is: name, code, what stops it, and how many words of the window it has written.
# "own" is its own window; for the others it is where the desktop has it. For the numbers see isolation.py.
HOSTILE = [("desktop writes a window", "498900" + END, "14 7", 0),
           ("desktop runs a window", "41ffe0", "14 21", 0),
           ("app own window written", "49c70005000000" + END, None, 1),
           ("app own window run", "41ffe0", "14 21", 0),
           ("app reads a window that is not in its map", "498b00" + END, "14 4", 0)]
HOSTILE_ARM = [("desktop writes a window", "f9000100 str x0, [x8]; " + ARM_END, "write closed", 0),
               ("desktop runs a window", "d61f0100 br x8", "run closed", 0),
               ("app own window written", "d28000a1 mov x1, #5; f9000101 str x1, [x8]; " + ARM_END, None, 1),
               ("app own window run", "d61f0100 br x8", "run closed", 0),
               ("app reads a window that is not in its map", "f9400101 ldr x1, [x8]; " + ARM_END, "read nowhere", 0)]

SAID = ["painter: 0 wrong", "desktop: 6 pictures, 0 wrong", "shown wrongly: 0 0 0", "bad looks stopped: 16",
        "refused, nobody looks: nobody looks at a window", "refused, two look: two programs look at windows",
        "refused, one badge: two windows have one badge", "refused, no badge: a window is without a badge",
        "refused, badge 17: a window is without a badge", "refused, a screen and a window: a program that has a window has the screen too",
        "refused, size: a window has no such size", "window image: done"]


def faults(board, status, said):
    lines = said.splitlines()
    wrong = [] if status == 0 else ["it ended with %s" % status]
    wrong += ["not said once: " + line for line in SAID if lines.count(line) != 1]
    for name, _, stop, words in HOSTILE_ARM if board.arm else HOSTILE:
        got = [line[len(name) + 2:].split(", words written: ") for line in lines if line.startswith(name + ": ")]
        if len(got) != 1:
            wrong.append("%s: said %d times" % (name, len(got)))
            continue
        why, number = map(int, got[0][0].split())
        ended = "asked" if why == STOPPED_TO_ASK else arm_stop(why, number) if board.arm else "%d %d" % (why, number)
        if ended != (stop or "asked") or int(got[0][1]) != words:
            wrong.append("%s: %s" % (name, got[0]))
    ends = [line.split()[1:] for line in lines if line.startswith("stopped: ")]
    # The one that writes past its window and the one that reads another's have been stopped, and nobody else.
    if len(ends) != 1 or [i for i, end in enumerate(ends[0]) if end != "-1"] != [2, 3]:
        wrong.append("stopped: %s" % ends)
    looks = [line for line in lines if line.startswith("looks: ")]
    if len(looks) != 1 or int(looks[0].split()[4]) < 20:
        wrong.append("the one that floods was hardly heard: %s" % looks)
    return wrong


def main():
    root, capstanc = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    board = Board(*(sys.argv[3:] or ["arm"]))
    runtime = os.path.join(root, "lib", "native", "rt.cap")
    with tempfile.TemporaryDirectory() as tmp:
        def built(out, sources, kind):
            status, said = run(capstanc, "native", kind, *board.flags, "-o", os.path.join(tmp, out), "--rt", runtime, *sources)
            if status != 0:
                raise RuntimeError("building %s: %s" % (out, said[-2000:]))
            return os.path.join(tmp, out)
        with ThreadPoolExecutor(3) as pool:
            programs = list(pool.map(lambda p: built(p[0] + ".cap", [os.path.join(root, "kernel", p[1] + ".cap")], "--program"), PROGRAMS.items()))
        hostiles = os.path.join(tmp, "hostile.cap")
        with open(hostiles, "w") as f:
            f.write(hostile_source([h[:2] for h in (HOSTILE_ARM if board.arm else HOSTILE)], arm_image if board.arm else image))
        kernel = built("kernel", [os.path.join(root, "kernel", "window_test_image.cap"), *programs, hostiles], "--kernel")
        status, said = board.start(kernel, "-icount", "shift=0,sleep=off")
    wrong = faults(board, status, said)
    if wrong:
        print("\n".join(wrong) + "\nthe kernel said:\n" + said[-4000:])
        return 1
    print("windows: a desktop saw six pictures of one app whole while two others were stopped, one flooded it and one never asked; 16 runs beyond a window or a list and %d programs of no compiler were kept in, and 7 ways to start refused"
          % (len(HOSTILE) - 1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
