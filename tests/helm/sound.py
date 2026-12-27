#!/usr/bin/env python3
"""Sound: python3 -I tests/helm/sound.py ROOT CAPSTANC [arm [QEMU]]

This boots kernel/sound_image.cap on QEMU's ARM board with a sound chip, and QEMU writes down all that the chip plays. The tests
know the tune, so they compare every moment of it: two programs play at the same time and are mixed, nothing is missing or
repeated, and before and after it there is silence.
  - A program without a door to the sound program can neither play nor learn how far the sound is, and is stopped at the first
    word that it writes.
  - A sound program that is stopped while it is loud falls silent, though the chip goes on reading its pages.
  - A board without a sound chip, or a plan for it, is refused.
"""
import os
import re
import struct
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board import Board, run  # noqa: E402

MOMENTS, NOTE = 72000, 6000                 # kernel/sound_test_tune.cap
TUNE, BASS = [262, 330, 392, 523, 392, 330], [131, 98]
CHIP = ["-device", "intel-hda", "-device", "hda-output,audiodev=wav"]
SAID = ["player: all given", "bass: all given", "stranger: play -1, played -1", "program 0: -1", "sound image: done"]


def cut(a, b):
    """Division as Capstan does it: towards zero."""
    return -(-a // b) if a < 0 else a // b


def moment(hertz, i):
    phase = i * hertz * 65536 // 48000 % 65536
    phase = min(phase, 65536 - phase)
    return cut(cut((phase - 16384) * (NOTE - i % NOTE), NOTE) * 5, 8)


def tune():
    """What each of the two programs plays, as pairs for the left and the right."""
    first = [moment(TUNE[i // NOTE % 6], i) for i in range(MOMENTS)]
    return [(m, cut(m, 2)) for m in first], [(0, moment(BASS[i // NOTE // 2 % 2], i)) for i in range(MOMENTS)]


def heard(path):
    data = open(path, "rb").read()
    at = data.index(b"data") + 8
    data = data[at:at + (len(data) - at) // 4 * 4]
    return list(struct.iter_unpack("<hh", data))


def compare(sound):
    """What is wrong with what was heard, or nothing."""
    first, second = tune()
    loud = [i for i, m in enumerate(sound) if m != (0, 0)]
    if not loud:
        return "nothing was heard"
    sound = sound[loud[0] - 4800:] if loud[0] > 4800 else [(0, 0)] * (4800 - loud[0]) + sound
    # the left has the tune alone, and the right what is left of the bass when the tune is taken away
    starts = next((s for s in range(4700, 4900) if [m[0] for m in sound[s:s + 3000]] == [m[0] for m in first[:3000]]), None)
    if starts is None:
        return "the tune does not begin as it should: %s" % sound[4800:4810]
    left = [m[0] for m in sound]
    wrong = next((i for i in range(MOMENTS) if left[starts + i] != first[i][0]), None)
    if wrong is not None:
        return "the tune is wrong from moment %d on" % wrong
    right = [m[1] for m in sound]
    for i in range(MOMENTS):
        right[starts + i] -= first[i][1]
    begins = next((s for s in range(max(0, starts - 24000), starts + 24000) if right[s:s + 3000] == [m[1] for m in second[:3000]]), None)
    if begins is None:
        return "the bass does not begin as it should"
    wrong = next((i for i in range(MOMENTS) if right[begins + i] != second[i][1]), None)
    if wrong is not None:
        return "the bass is wrong from moment %d on" % wrong
    if any(left[starts + MOMENTS:]) or any(right[begins + MOMENTS:]) or any(left[:starts]) or any(right[:begins]):
        return "it is not silent before and after"
    return ""


def main():
    root, capstanc = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    board = Board(sys.argv[3] if len(sys.argv) > 3 else "arm", *sys.argv[4:])
    runtime = os.path.join(root, "lib", "native", "rt.cap")
    keep = os.environ.get("KEEP_SOUND")
    with tempfile.TemporaryDirectory() as tmp:
        def built(job):
            name, sources, kind = job
            status, out = run(capstanc, "native", kind, *board.flags, "-o", os.path.join(tmp, name), "--rt", runtime, *sources)
            if status != 0:
                raise RuntimeError("building %s: %s" % (name, out[-2000:]))

        def source(name):
            return os.path.join(root, "kernel", name + ".cap")
        parts = [("sound_part.cap", [source("sound_program")], "--program"), ("breaks/sound_part.cap", [source("sound_test_breaks")], "--program")]
        parts += [("sound_test_%s.cap" % p, [source("sound_test_" + p)], "--program") for p in ("player", "bass", "stranger")]
        os.mkdir(os.path.join(tmp, "breaks"))
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(built, parts))
            others = [os.path.join(tmp, p[0]) for p in parts[2:]]
            list(pool.map(built, [("plays", [source("sound_image"), os.path.join(tmp, parts[0][0])] + others, "--kernel"),
                                  ("breaks/kernel", [source("sound_image"), os.path.join(tmp, parts[1][0])] + others, "--kernel")]))

        def start(kernel, *more):
            path = os.path.join(tmp, kernel.replace("/", "_") + ".wav")
            status, said = board.start(os.path.join(tmp, kernel), "-icount", "shift=0,sleep=off", "-audiodev", "wav,id=wav,out.frequency=48000,path=" + path, *more)
            return status, said, path
        status, said, path = start("plays", *CHIP)
        missing = [line for line in SAID if said.splitlines().count(line) != 1]
        if status != 0 or missing or not re.search(r"^program 3: (?!-1$)\d+$", said, re.M):
            print("it ended with %s and did not say once: %s; the kernel said:\n%s" % (status, missing, said[-3000:]))
            return 1
        if keep:
            os.system("cp %s %s" % (path, keep))
        why = compare(heard(path))
        if why:
            print(why + "; the kernel said:\n" + said[-2000:])
            return 1
        status, said, path = start("breaks/kernel", *CHIP)
        sound = heard(path)
        loud = [i for i, m in enumerate(sound) if m != (0, 0)]
        if status != 0 or "breaks: now" not in said or "breaks: still there" in said or not loud or len(sound) - loud[-1] < 48000:
            print("a sound program that was stopped: %s, loud from %s to %s of %d; the kernel said:\n%s" % (status, loud[:1], loud[-1:], len(sound), said[-2000:]))
            return 1
        status, said, path = start("plays")
        if status != 1 or "the board has no sound chip" not in said:
            print("a board without a sound chip: %s; the kernel said:\n%s" % (status, said[-2000:]))
            return 1
    print("two programs played at once, and every one of %d moments came out right, with silence before and after; one that may not play does not; "
          "a sound program that is stopped falls silent; a board without a sound chip is refused" % (2 * MOMENTS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
