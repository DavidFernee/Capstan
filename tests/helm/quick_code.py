#!/usr/bin/env python3
"""Made-up programs that must end the same on x86-64 and as programs for Schooner on a 64-bit ARM board.

Programs for that board keep variables in registers, and have the bodies of small functions in place of their calls
(compiler/native_arm.cap). tests/mac/made_up.py makes programs that are aimed at those; here each is an ordinary executable,
and a program that a kernel starts in memory of its own and stops every tenth of a second. A quarter of them collect
at every allocation, and never use again what was freed.

Usage: quick_code.py ROOT CAPSTANC [QEMU [FIRST [COUNT]]]. Prints one line; exits with 0 if all is well, 1 if not.
"""
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "mac")]
from board import Board, run  # noqa: E402
from made_up import Maker  # noqa: E402
from seachest import source  # noqa: E402

COUNT = 64
AT_ONCE = 16                                # programs in one kernel: each boot takes some seconds
FINDS = "string? rt_env(string name) {\n"


def image(root, capstanc, folder, runtime, every_time, seed):
    """What the program says and ends with on x86-64, and its image for Schooner."""
    path = os.path.join(folder, f"p{seed}")
    with open(path + ".cap", "w", encoding="utf-8") as f:
        f.write(Maker(seed).program())
    for out, rt, *flags in ((path + ".x86", runtime), (path + "_image.cap", every_time if seed % 4 == 0 else runtime, "--program", "--arm64")):
        status, said = run(capstanc, "native", *flags, "-o", out, "--rt", rt, path + ".cap")
        if status != 0:
            sys.exit(f"program {seed} is not built {flags}: {said[-400:]}")
    os.chmod(path + ".x86", 0o700)
    with open(path + "_image.cap", encoding="utf-8") as f:
        text = re.search(r'return "([0-9a-f]+)"', f.read()).group(1)
    done = subprocess.run([path + ".x86"], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
    return (done.returncode, done.stdout + done.stderr), [int(text[i:i + 16], 16) for i in range(0, len(text), 16)]


def boot(root, capstanc, folder, runtime, board, some):
    """What each of some programs says, by its number."""
    path = os.path.join(folder, f"kernel{some[0][0]}")
    with open(path + ".cap", "w", encoding="utf-8") as f:
        f.write(source([(f"p{seed}", words) for seed, (_, words) in some]))
    status, said = run(capstanc, "native", "--kernel", *board.flags, "-o", path, "--rt", runtime, os.path.join(root, "kernel/sealed_image.cap"), path + ".cap")
    if status != 0:
        sys.exit("building a kernel: " + said[-1000:])
    status, said = board.start(path)
    lines = {seed: [] for seed, _ in some}
    for line in said.split("\n"):
        if of := re.match(r"p(\d+)(?: says |: )(.*)", line):
            lines[int(of.group(1))].append(of.group(2))
    return lines


def main():
    root, capstanc = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    board = Board("arm", *sys.argv[3:4])
    first, count = int((sys.argv[4:5] or [1])[0]), int((sys.argv[5:6] or [COUNT])[0])
    runtime = os.path.join(root, "lib", "native", "rt.cap")
    wrong, stopped, lines = [], 0, 0
    with tempfile.TemporaryDirectory() as folder, ThreadPoolExecutor(os.cpu_count()) as pool:
        # A program for Schooner has no environment to say this in.
        every_time = os.path.join(folder, "rt.cap")
        with open(runtime, encoding="utf-8") as f:
            text = f.read()
        if text.count(FINDS) != 1:
            sys.exit("lib/native/rt.cap: rt_env is not where it was")
        with open(every_time, "w", encoding="utf-8") as f:
            f.write(text.replace(FINDS, FINDS + '    if (name == "CAPSTAN_GC_STRESS" || name == "CAPSTAN_GC_VERIFY") { return "1"; }\n'))
        seeds = range(first, first + count)
        made = list(zip(seeds, pool.map(lambda seed: image(root, capstanc, folder, runtime, every_time, seed), seeds)))
        parts = [made[i:i + AT_ONCE] for i in range(0, count, AT_ONCE)]
        for part, got in zip(parts, pool.map(lambda some: boot(root, capstanc, folder, runtime, board, some), parts)):
            for seed, ((status, said), _) in part:
                want = [line for line in said.split("\n") if line] + [f"ended {status}"]
                stopped += status != 0
                lines += len(want)
                if got[seed] != want:
                    at = next((i for i, (a, b) in enumerate(zip(got[seed], want)) if a != b), min(len(got[seed]), len(want)))
                    wrong.append(f"program {seed} differs in line {at + 1}: x86-64 {want[at:at + 2]}, Schooner {got[seed][at:at + 2]}")
    if not wrong and count >= COUNT and (stopped == 0 or stopped > count // 2):
        wrong.append(f"{stopped} of {count} programs stopped on a check")
    if wrong:
        print("\n".join(wrong) + "\nquick_code.py ROOT CAPSTANC qemu-system-aarch64 NUMBER 1 runs one of them again")
        return 1
    print(f"made-up programs: {count} end the same in Schooner on ARM as on x86-64, {stopped} of them stopped by a check, with {lines} lines said")
    return 0


if __name__ == "__main__":
    sys.exit(main())
