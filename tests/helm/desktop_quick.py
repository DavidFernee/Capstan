#!/usr/bin/env python3
"""Schooner's desktop on a slow machine: does every press show something at once, and is what is shown right?

usage: desktop_quick.py ROOT CAPSTANC DESIGN [WORK]
    DESIGN   examples/shroud/schooner
    WORK     a directory to keep what is built and said in; a temporary one if not given
Exit status: 0 all as it must be; 1 not; 2 it could not be tried.

Two kernels run in QEMU, without a graphics chip:
  - desktop_quick_image.cap presses and types at known times, and holds the desktop to its limits. The emulated
    processor does one instruction in each nanosecond, so the times are the same on every machine that runs this. That is
    about six times slower than one core of the machine this was written on, and far slower than any Mac.
  - desktop_same_image.cap compares what is shown after each of 32 rounds of presses with the same screen drawn slowly.
"""
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

SLOW = ["-icount", "shift=0,sleep=off"]
KERNELS = (("desktop_quick_image", "desktop_program", SLOW, "quick: yes\n"),
           ("desktop_same_image", "desktop_same_program", [], "same: yes\n"))
MOST = 900                                  # seconds


def tried(root, capstanc, design, work, image, program, more, due):
    kernel, said = os.path.join(work, image), os.path.join(work, image + ".said")
    built = subprocess.run(["sh", os.path.join(root, "tools/schooner_mac/desktop.sh"), capstanc, design,
                            os.path.join(root, "assets/branding/Aldis-Tableau.png"), "1", kernel, image, program],
                           capture_output=True, text=True)
    if built.returncode != 0:
        return False, "building: " + (built.stdout + built.stderr)[-2000:]
    open(said, "w").close()
    try:
        subprocess.run(["qemu-system-aarch64", "-M", "virt", "-cpu", "max", "-m", "1G", "-no-reboot", "-display", "none",
                        "-monitor", "none", "-serial", "file:" + said, *more, "-kernel", kernel],
                       capture_output=True, timeout=MOST)
    except subprocess.TimeoutExpired:
        pass
    with open(said, errors="replace") as f:
        text = f.read()
    return due in text, text


def main():
    root, capstanc, design = (os.path.abspath(p) for p in sys.argv[1:4])
    if not os.path.isdir(os.path.join(design, "pilot")):
        print("there is no design at " + design)
        return 2
    with tempfile.TemporaryDirectory() as tmp:
        work = sys.argv[4] if len(sys.argv) > 4 else tmp
        with ThreadPoolExecutor(2) as pool:
            ran = list(pool.map(lambda k: tried(root, capstanc, design, work, *k), KERNELS))
    for right, text in ran:
        if not right:
            print(text[-6000:])
    if not all(right for right, _ in ran):
        return 1
    print("every press shows something in time on a slow processor, and what is shown is what a slow drawing gives")
    return 0


if __name__ == "__main__":
    sys.exit(main())
