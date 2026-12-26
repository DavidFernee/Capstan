#!/usr/bin/env python3
"""Schooner for robots on an emulated processor: eight programs, each in memory of its own, run an arm for a
second (kernel/robot_image.cap says what goes wrong on purpose, and checks itself).

QEMU counts one nanosecond for each instruction (-icount), so the clock and the timer that the kernel sees do
not depend on how busy the test machine is. It says what the kernel's work costs in instructions, not
how long a real processor takes.

Usage: robot.py ROOT CAPSTANC [QEMU]. Prints one line; exits with 0 if the robot did as it should, 1 if not.
"""
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

PROGRAMS = ["gate", "driver", "sensors", "reset", "lowerer", "controller", "planner", "network"]
WANTED = [
    r"Robot: a plan was refused: a program is linked to a door its role may not use",
    r"Robot: program 5 says controller: accepted 49\d refused 0",
    r"Robot: program 5 says .*list index out of bounds \[CWE-125 prevented\]",
    r"Robot: program 6 took .* cut off 1000 times",
    r"Robot: self-test passed \(timing kept, intruder contained, lowered and stopped safely\)",
]


def run(*command):
    done = subprocess.run(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=100)
    return done.returncode, done.stdout.decode("utf-8", "replace")


def main():
    root, capstanc = sys.argv[1], sys.argv[2]
    qemu = sys.argv[3] if len(sys.argv) > 3 else "qemu-system-x86_64"
    runtime = os.path.join(root, "lib", "native", "rt.cap")
    with tempfile.TemporaryDirectory() as tmp:
        images = [os.path.join(tmp, "robot_%s.cap" % name) for name in PROGRAMS]
        kernel = os.path.join(tmp, "robot.elf")

        def build(name, image):
            return run(capstanc, "native", "--program", "-o", image, "--rt", runtime, os.path.join(root, "kernel", "robot_%s.cap" % name))
        with ThreadPoolExecutor(4) as pool:
            built = list(pool.map(build, PROGRAMS, images))
        built.append(run(capstanc, "native", "--kernel", "-o", kernel, "--rt", runtime, os.path.join(root, "kernel", "robot_image.cap"), *images))
        for status, out in built:
            if status != 0:
                print("building: " + out[-2000:])
                return 1
        status, _ = run(qemu, "-cpu", "max", "-m", "1G", "-icount", "shift=0,sleep=off", "-no-reboot", "-display", "none", "-monitor", "none",
                        "-device", "isa-debug-exit,iobase=0xf4,iosize=4", "-serial", "file:" + os.path.join(tmp, "out"), "-kernel", kernel)
        with open(os.path.join(tmp, "out"), "rb") as f:
            said = f.read().decode("utf-8", "replace").replace("\r", "")
    missing = [w for w in WANTED if not re.search("^" + w + "$", said, re.M)]
    if status != 1 or missing:
        print("QEMU status %d; not said: %s; the kernel said:\n%s" % (status, missing, said[-3000:]))
        return 1
    print(re.search(r"Robot: (controller crashed.*)", said).group(1))
    return 0


sys.exit(main())
