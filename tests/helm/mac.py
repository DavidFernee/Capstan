#!/usr/bin/env python3
"""Schooner on the processor of an Apple Silicon Mac, in the virtual machine of tools/schooner_mac.

    mac.py pack ROOT CAPSTANC DIRECTORY     on Linux: build the boards and the kernels, and what is expected of them
    mac.py judge ROOT DIRECTORY             afterwards: say whether the Mac did as expected

Between the two, on_a_mac.zsh in that directory is run on the Mac. The kernels are those that arm.py starts on
QEMU: the first one, the robot, the hostile programs, and every program of tests/runtime and tests/accept that a kernel can
run, each compared with an ordinary executable. The hostile programs have to be told where the kernel is. So for
them alone the board's random numbers repeat, and QEMU, given the same numbers, says where each part will be.
"""
import glob
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arm  # noqa: E402
import isolation  # noqa: E402
import robot  # noqa: E402
from board import Board, run  # noqa: E402
from chance_arm import READY, firmware_for, qemu_command  # noqa: E402
from kernel_places import ARM_HOME, ARM_TABLE_PAGES, ARM_TABLES, PAGE, arm_pages, places  # noqa: E402

OFF = re.compile(r"Helm: off (\d{3})\n\Z")


def where(root, kernel, tmp):
    """Where the kernel's parts are when the numbers of firmware MODE 9 decide."""
    serial, tables = os.path.join(tmp, "serial"), os.path.join(tmp, "tables")
    command = qemu_command("qemu-system-aarch64", "cortex-a76", firmware_for(root, 9, kernel, tmp), kernel, serial, "stdio") + ["-no-shutdown"]
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as q:
        until = time.monotonic() + 100
        while not (os.path.exists(serial) and b"isolation: done" in open(serial, "rb").read()):
            if time.monotonic() > until or q.poll() is not None:
                q.kill()
                raise RuntimeError("the kernel did not finish on QEMU")
            time.sleep(0.1)
        q.communicate(b"pmemsave %#x %#x \"%s\"\nquit\n" % (ARM_TABLES, ARM_TABLE_PAGES * PAGE, tables.encode()), timeout=30)
    with open(tables, "rb") as f:
        words = struct.unpack("<%dQ" % (512 * ARM_TABLE_PAGES), f.read())
    return {part: place[0] for part, place in places(arm_pages(words, ARM_HOME, 4, 0, 0)).items()}


def pack(root, capstanc, to):
    kernels = os.path.join(to, "kernels")
    os.makedirs(kernels)
    board = Board("arm")
    for name, *more in (("board",), ("board-test", "test")):
        subprocess.run([os.path.join(root, "tools", "schooner_mac", "build.sh"), os.path.join(to, name), *more], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    shutil.copy(os.path.join(root, "tests", "helm", "on_a_mac.zsh"), to)
    wanted = {}
    with tempfile.TemporaryDirectory() as tmp:
        checks = arm.Checks(root, capstanc, None, tmp)
        first, wrong = checks.build(os.path.join(root, "kernel", "helm", "main.cap"), "first", "--kernel", "--arm64")
        if wrong:
            sys.exit(wrong)
        shutil.copy(first, os.path.join(kernels, "a_first"))
        shutil.copy(robot.build(root, capstanc, board, tmp), os.path.join(kernels, "robot"))
        at = where(root, isolation.build(root, capstanc, board, tmp, isolation.attacks(board, None)), tmp)
        shutil.copy(isolation.build(root, capstanc, board, tmp, isolation.attacks(board, at)), os.path.join(kernels, "isolation"))
        for name in arm.compared_programs(root):
            source, made = os.path.join(root, "tests", name), name.replace("/", "_")
            here, wrong = checks.build(source, made + ".here")
            there, wrong_there = checks.build(source, made + ".there", "--kernel", "--arm64")
            if wrong or wrong_there:
                continue            # arm.py says which of these are wrong to refuse
            os.chmod(here, 0o700)
            status, says = run(here)
            wanted[made] = [status, says]
            shutil.move(there, os.path.join(kernels, made))
    with open(os.path.join(to, "expected.json"), "w", encoding="utf-8") as f:
        json.dump({"places": {str(k): v for k, v in at.items()}, "programs": wanted}, f)
    print("%d kernels for a Mac" % len(glob.glob(os.path.join(kernels, "*"))))
    return 0


def judge(to):
    with open(os.path.join(to, "expected.json"), encoding="utf-8") as f:
        expected = json.load(f)
    problems = []

    def said_by(name):
        texts = []
        for end in (".txt", ".err"):
            with open(os.path.join(to, "out", name + end), encoding="utf-8", errors="replace") as f:
                texts.append(f.read().replace("\r", ""))
        last = OFF.search(texts[0])
        return int(last.group(1)) if last else None, OFF.sub("", texts[0]), texts[1]
    ended, said, err = said_by("a_first")
    if ended != 0 or READY not in said:
        problems.append("the first kernel ended with %s and said %r %s" % (ended, said[-300:], err))
    ended, said, err = said_by("robot")
    missing = [w for w in robot.WANTED if not re.search("^" + w + "$", said, re.M)]
    if ended != 0 or missing:
        problems.append("the robot ended with %s; not said: %s; it said:\n%s%s" % (ended, missing, said[-3000:], err))
    board = Board("arm")
    hostile = isolation.attacks(board, {int(k): v for k, v in expected["places"].items()})
    # This machine has no counters at all, so an attempt to read one is an instruction it does not know.
    hostile = [(*h, isolation.UNKNOWN) if h[0] == "counts the processor's cycles" else h for h in hostile]
    ended, said, err = said_by("isolation")
    wrong, runs = isolation.judge(board, hostile, ended, said)
    problems += wrong
    for name, (status, says) in expected["programs"].items():
        ended, said, err = said_by(name)
        if ended != status or sorted(said.split("\n")) != sorted(says.split("\n")):
            problems.append("%s: ended with %s and said %r %s, not %s and %r" % (name, ended, said[-300:], err, status, says[-300:]))
    if problems:
        print("\n".join(problems))
        return 1
    print("on a Mac's own processor: the first kernel, the robot, %d hostile programs kept in (the endless ones stopped after %s microseconds), and %d programs that end as they do on x86-64"
          % (len(hostile), " and ".join(map(str, runs)), len(expected["programs"])))
    return 0


if __name__ == "__main__":
    if sys.argv[1] == "pack":
        sys.exit(pack(os.path.abspath(sys.argv[2]), os.path.abspath(sys.argv[3]), os.path.abspath(sys.argv[4])))
    sys.exit(judge(os.path.abspath(sys.argv[3])))
