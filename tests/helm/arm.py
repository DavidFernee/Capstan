#!/usr/bin/env python3
"""Schooner on an emulated 64-bit ARM board: what boot.sh checks on an x86-64 PC, and the ARM backend itself.

The backend is held against the one for x86-64: every program of tests/runtime and tests/accept that
a kernel can run is compiled as an ordinary executable and as a kernel for ARM, and both must say the same and end
with the same number. Each program of tests/runtime breaks one rule of the language or comes just short of
it, so this also says that every check is there.

Usage: arm.py ROOT CAPSTANC [QEMU]. Prints one line; exits with 0 if all is well, 1 if not, 3 if QEMU or the
assembler that checks the instructions is not installed.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board import Board, run  # noqa: E402

READY = "Helm: self-tests passed (arithmetic, strings, lists, maps, collector)"
NO_CHANCE = "Helm: this CPU gives no random numbers; halted"
NO_MEMORY = "Helm: the board's description has no usable memory for the kernel; halted"
HEAP = "memory limit exceeded (raise it with CAPSTAN_MAX_HEAP) [CWE-400 prevented]"
# source, more for QEMU, the number it must end with, what it must say, what it must not say
CASES = [
    ("kernel/helm/main.cap", [], 0, READY, "CWE"),
    ("kernel/helm/main.cap", ["-cpu", "neoverse-n2"], 0, READY, "CWE"),
    ("kernel/helm/main.cap", ["-cpu", "cortex-a76"], 2, NO_CHANCE, "self-tests"),
    ("kernel/helm/main.cap", ["-cpu", "cortex-a53"], 2, NO_CHANCE, "self-tests"),
    ("kernel/helm/main.cap", ["-m", "512M"], 4, NO_MEMORY, "self-tests"),
    ("tests/helm/overflow.cap", [], 101, "integer overflow in * [CWE-190 prevented]", "NOT caught"),
    ("tests/helm/recursion.cap", [], 101, "stack overflow, recursion too deep [CWE-674 prevented]", "NOT caught"),
    ("tests/helm/large_frame.cap", [], 0, "sum 293564100\nsum -293564100\ndone", "CWE"),
    ("tests/helm/bigheap.cap", [], 0, "Helm: holding 100 MiB", "CWE"),
    ("tests/helm/bigheap.cap", ["-m", "640M"], 101, HEAP, "holding"),
]
# Not compared: one that fills whatever memory it may have, which takes an ordinary executable far longer than a small
# board; those that write files; and those that only the compiler's own modules may be (csource_).
LEFT_OUT = re.compile(r"heap_limit\.cap|html_\w+\.cap|csource_\w+\.cap")
# A kernel cannot use Seachest, and some accepted programs have no main; so many are left at the least.
AT_LEAST = 215


class Checks:
    def __init__(self, root, capstanc, qemu, tmp):
        self.root, self.capstanc, self.tmp = root, capstanc, tmp
        self.compared = []
        self.board = Board("arm", qemu)
        self.runtime = os.path.join(root, "lib", "native", "rt.cap")

    def build(self, source, name, *flags):
        made = os.path.join(self.tmp, name)
        status, out = run(self.capstanc, "native", *flags, "-o", made, "--rt", self.runtime, source)
        return made, (out if status != 0 else "")

    def case(self, i):
        source, more, number, wanted, unwanted = CASES[i]
        kernel, wrong = self.build(os.path.join(self.root, source), "case%d" % i, "--kernel", "--arm64")
        if wrong:
            return "building %s: %s" % (source, wrong)
        ended, said = self.board.start(kernel, *more)
        if ended != number or wanted not in said or unwanted in said:
            return "%s %s: ended with %s, not %d, and said %r" % (source, " ".join(more), ended, number, said[-400:])
        return ""

    def level(self):
        """A board that starts at another level is not one this kernel knows. It says so and stays on."""
        kernel, wrong = self.build(os.path.join(self.root, "kernel/helm/main.cap"), "level", "--kernel", "--arm64")
        serial = os.path.join(self.tmp, "level.serial")
        try:
            subprocess.run(self.board.command + ["-M", "virt,virtualization=on", "-monitor", "none", "-serial", "file:" + serial, "-kernel", kernel],
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
        except subprocess.TimeoutExpired:
            pass
        with open(serial, encoding="utf-8") as f:
            said = f.read()
        if wrong or said != "Helm: the board did not start at the kernel's level (EL1); halted\nHelm: off 002\n":
            return "a board that starts at EL2: " + wrong + repr(said)
        return ""

    def places(self):
        kernel, wrong = self.build(os.path.join(self.root, "kernel/helm/main.cap"), "places", "--kernel", "--arm64")
        return wrong or self.script("kernel_places.py", kernel, "arm", self.board.qemu)

    def script(self, name, *args):
        status, out = run(sys.executable, "-I", os.path.join(self.root, "tests", "helm", name), *args)
        return "" if status == 0 else "%s: %s" % (name, out[-3000:])

    def same(self, name):
        """The program does on ARM what it does here."""
        source = os.path.join(self.root, "tests", name)
        made = name.replace("/", "_")
        here, wrong = self.build(source, made + ".here")
        there, wrong_there = self.build(source, made + ".there", "--kernel", "--arm64")
        if wrong and wrong_there or "programs cannot use Seachest yet" in wrong_there:
            return ""
        if wrong or wrong_there:
            return "building %s: %s" % (name, wrong or wrong_there)
        os.chmod(here, 0o700)
        status, says = run(here)
        ended, said = self.board.start(there)
        said = re.sub(r"Helm: off \d{3}\n\Z", "", said)
        os.remove(here)
        os.remove(there)
        self.compared.append(name)
        # what a check says goes round the buffer that println fills, so the order may differ
        if ended != status or sorted(said.split("\n")) != sorted(says.split("\n")):
            return "%s: here it ended with %d and said %r; on ARM with %s and %r" % (name, status, says[-300:], ended, said[-300:])
        return ""


def compared_programs(root):
    return [d + "/" + f for d in ("runtime", "accept") for f in sorted(os.listdir(os.path.join(root, "tests", d)))
            if f.endswith(".cap") and not LEFT_OUT.fullmatch(f)]


def main():
    root, capstanc = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    qemu = sys.argv[3] if len(sys.argv) > 3 else os.environ.get("QEMU_ARM") or "qemu-system-aarch64"
    missing = [t for t in (qemu, "clang", "ld.lld") if not shutil.which(t)]
    if missing:
        print(", ".join(missing) + " not installed")
        return 3
    programs = compared_programs(root)
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(4) as pool:
        c = Checks(root, capstanc, qemu, tmp)
        work = [pool.submit(c.script, "arm_words.py", root), pool.submit(c.script, "robot.py", root, capstanc, "arm", qemu),
                pool.submit(c.script, "isolation.py", root, capstanc, "arm", qemu), pool.submit(c.places), pool.submit(c.level),
                pool.submit(c.script, "chance_arm.py", root, capstanc, qemu)]
        work += [pool.submit(c.case, i) for i in range(len(CASES))]
        work += [pool.submit(c.same, p) for p in programs]
        problems = [p for p in (w.result() for w in work) if p]
    if len(c.compared) < AT_LEAST:
        problems.append("only %d programs were compared" % len(c.compared))
    if problems:
        print("\n".join(problems[:20]))
        return 1
    print("Schooner on 64-bit ARM: the kernel at random places, the robot, the hostile programs and %d refusals and limits, "
          "and %d programs that end as they do on x86-64" % (len(CASES) + 1, len(c.compared)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
