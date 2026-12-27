#!/usr/bin/env python3
"""Schooner on an ARM processor without a random number instruction: its firmware must give the random numbers.

Starts the kernel above firmware_arm.S, which answers well or badly. The kernel must run where the answers are good,
and stop, saying why, where they are an error, nothing, or always the same.

Usage: chance_arm.py ROOT CAPSTANC [QEMU]. Prints one line; exits with 0 if all is well, 1 if not, 3 if a tool is
not installed.
"""
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board import run  # noqa: E402

READY = "Helm: self-tests passed"
NO_CHANCE = "Helm: this CPU gives no random numbers; halted"
# MODE of firmware_arm.S: whether the kernel may run
MODES = {0: True, 1: False, 2: False, 3: True, 4: False, 5: False, 6: False, 7: False, 8: False}
FIRMWARE_AT = 0x80000000        # past the 1 GiB of memory that the kernel uses
PROCESSORS = ("cortex-a76", "neoverse-n1")      # neither has the instruction


def firmware_for(root, mode, kernel, tmp):
    """firmware_arm.S, to start that kernel. Returns its path."""
    with open(kernel, "rb") as f:
        entry = struct.unpack_from("<Q", f.read(32), 24)[0]
    firmware = os.path.join(tmp, "firmware%d" % mode)
    subprocess.run(["clang", "--target=aarch64-none-elf", "-DMODE=%d" % mode, "-DENTRY=%#x" % entry, "-c", "-o", firmware + ".o",
                    os.path.join(root, "tests", "helm", "firmware_arm.S")], check=True)
    subprocess.run(["ld.lld", "--omagic", "-Ttext=%#x" % FIRMWARE_AT, "-o", firmware, firmware + ".o"], check=True)
    return firmware


def qemu_command(qemu, processor, firmware, kernel, serial, monitor):
    return [qemu, "-M", "virt,virtualization=on", "-cpu", processor, "-m", "1100M", "-no-reboot", "-display", "none", "-monitor", monitor,
            "-serial", "file:" + serial, "-kernel", firmware, "-device", "loader,file=" + kernel]


def start(qemu, processor, firmware, kernel, tmp):
    serial = os.path.join(tmp, "serial")
    try:
        subprocess.run(qemu_command(qemu, processor, firmware, kernel, serial, "none"), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
    except subprocess.TimeoutExpired:
        pass
    with open(serial, "rb") as f:
        said = f.read().decode("utf-8", "replace").replace("\r", "")
    last = re.search(r"Helm: off (\d{3})\n\Z", said)
    return (int(last.group(1)) if last else None), said


def main():
    root, capstanc = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    qemu = sys.argv[3] if len(sys.argv) > 3 else os.environ.get("QEMU_ARM") or "qemu-system-aarch64"
    missing = [t for t in (qemu, "clang", "ld.lld") if not shutil.which(t)]
    if missing:
        print(", ".join(missing) + " not installed")
        return 3
    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        kernel = os.path.join(tmp, "kernel")
        status, out = run(capstanc, "native", "--kernel", "--arm64", "-o", kernel, "--rt", os.path.join(root, "lib", "native", "rt.cap"),
                          os.path.join(root, "kernel", "helm", "main.cap"))
        if status != 0:
            print("building the kernel: " + out)
            return 1
        for mode, runs in MODES.items():
            firmware = firmware_for(root, mode, kernel, tmp)
            for processor in PROCESSORS:
                ended, said = start(qemu, processor, firmware, kernel, tmp)
                if runs and (ended != 0 or READY not in said) or not runs and (ended != 2 or NO_CHANCE not in said or READY in said):
                    problems.append("firmware %d, %s: ended with %s and said %r" % (mode, processor, ended, said[-300:]))
    if problems:
        print("\n".join(problems))
        return 1
    print("without the instruction, the kernel runs on its firmware's random numbers and stops at each of %d kinds of bad ones"
          % sum(not runs for runs in MODES.values()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
