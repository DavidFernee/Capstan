"""The two emulated boards that the tests in this directory start Schooner on: an x86-64 PC and a 64-bit ARM
board. Both say what they have to say on a serial port. A PC ends with a number that QEMU passes on; the ARM board
has no such device, so its kernel says the number itself, as its last line.
"""
import os
import re
import subprocess
import tempfile

COMMON = ["-m", "1G", "-no-reboot", "-display", "none"]


class Board:
    def __init__(self, name, qemu=None):
        self.arm = name == "arm"
        self.qemu = qemu or ("qemu-system-aarch64" if self.arm else "qemu-system-x86_64")
        self.flags = ["--arm64"] if self.arm else []            # for the compiler
        self.command = [self.qemu] + (["-M", "virt"] if self.arm else []) + ["-cpu", "max"] + COMMON

    def start(self, kernel, *more):
        """Run a kernel to its end. Returns the number it ended with, or None, and what it said."""
        with tempfile.TemporaryDirectory() as tmp:
            serial = os.path.join(tmp, "serial")
            command = self.command + ["-monitor", "none", "-serial", "file:" + serial, "-kernel", kernel] + list(more)
            if not self.arm:
                command += ["-device", "isa-debug-exit,iobase=0xf4,iosize=4"]
            status = subprocess.run(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=100).returncode
            with open(serial, "rb") as f:
                said = f.read().decode("utf-8", "replace").replace("\r", "")
        if not self.arm:
            return (status >> 1 if status & 1 else None), said
        last = re.search(r"Helm: off (\d{3})\n\Z", said)
        return (int(last.group(1)) if last and status == 0 else None), said


def run(*command):
    """A command's exit status and output."""
    done = subprocess.run(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=100)
    return done.returncode, done.stdout.decode("utf-8", "replace")
