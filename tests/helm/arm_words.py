#!/usr/bin/env python3
"""Every 64-bit ARM instruction that Schooner's sources give as a number is the one that is written beside it.

The backend needs no assembler, so the kernel's own instructions are numbers in the compiler, and so are the hostile
programs of isolation.py. Each has its text next to it. This has an assembler turn the texts into numbers again.

Usage: arm_words.py ROOT. Prints one line; exits with 0 if all agree, 1 if not, 3 if there is no assembler.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import isolation  # noqa: E402
import kernel_places  # noqa: E402
import windows  # noqa: E402

SOURCES = ("native_arm.cap", "native_schooner_arm.cap", "native_schooner.cap", "native_mac.cap")
CALL = re.compile(r'\barm_code\(g, "([^"]*)"\);(?:.*?// (.*))?')


def written(root):
    """(number, text, where) of each instruction."""
    found = []
    for name in SOURCES:
        with open(os.path.join(root, "compiler", name), encoding="utf-8") as f:
            for n, line in enumerate(f, 1):
                calls = line.count("arm_code(g, \"")
                m = CALL.search(line)
                if calls:
                    if calls != 1 or not m or not re.fullmatch("[0-9a-f]{8}", m.group(1)) or not m.group(2):
                        raise ValueError("%s:%d: an instruction without its text: %s" % (name, n, line.strip()))
                    found.append((m.group(1), m.group(2).split(";")[0], "%s:%d" % (name, n)))
    at = {part: 0x123456789000 + 0x111111111000 * i for i, part in enumerate(isolation.PARTS + (isolation.ARM_DEVICES,))}
    for name, code, *_ in isolation.hostile_arm(at) + windows.HOSTILE_ARM:
        found += [tuple(one.split(None, 1)) + ("the program that " + name,) for one in code.split("; ")]
    return found + [tuple(one.split(None, 1)) + ("kernel_places.py",) for one in kernel_places.ARM_DIRT.split("; ")]


def main():
    if not (shutil.which("clang") and shutil.which("ld.lld")):
        print("clang and ld.lld are not installed")
        return 3
    found = written(sys.argv[1])
    with tempfile.TemporaryDirectory() as tmp:
        source, made = os.path.join(tmp, "a.s"), os.path.join(tmp, "a")
        with open(source, "w") as f:
            f.write(".arch armv9-a+rng\n" + "".join(text + "\n" for _, text, _ in found))
        subprocess.run(["clang", "--target=aarch64-none-elf", "-c", "-o", made + ".o", source], check=True)
        subprocess.run(["ld.lld", "--oformat=binary", "-Ttext=0", "-e", "0", "-o", made, made + ".o"], check=True)
        with open(made, "rb") as f:
            words = f.read()
    if len(words) != 4 * len(found):
        print("the assembler made %d bytes of %d instructions" % (len(words), len(found)))
        return 1
    wrong = ["%s: %s is %08x, not %s" % (where, text, word, number) for i, (number, text, where) in enumerate(found)
             for word in [int.from_bytes(words[4 * i:4 * i + 4], "little")] if number != "%08x" % word]
    if wrong:
        print("\n".join(wrong))
        return 1
    print("%d ARM instructions are what is written beside them" % len(found))
    return 0


sys.exit(main())
