#!/usr/bin/env python3
"""Where Schooner's kernel is, read from the emulated processor's own list of what is mapped.

At every start the kernel gives each of its parts a random place, and then has nothing else in its map: not
the place that it was loaded at, not its page tables, and no page that can be both written and run.

Usage: kernel_places.py KERNEL [QEMU]. KERNEL is the image of kernel/helm/main.cap, which halts when it is done.
It is started several times. Prints one line; exits with 0 if all of that holds, 1 if not.
"""
import os
import re
import struct
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

PAGE, BIG = 4096, 1 << 21
LOADED, GATES, WINDOW, DATA, STACK, HEAP = 0x400000, 0x1004000, 0x4000000, 0x10000000, 0x1F800000, 0x20000000
MEMORY = 1 << 30              # of the emulated machine
STARTS = 6


def mapped(qemu, kernel, said, seed=None):
    """Start `kernel`, wait until it has said `said`, and return its map, {address: (memory, size, flags)}, and
    the processor's control registers. With a seed the processor's random numbers are the same each time, and so are the kernel's places."""
    with tempfile.TemporaryDirectory() as tmp:
        serial = os.path.join(tmp, "serial")
        command = [qemu, "-cpu", "max", "-m", "1G", "-no-reboot", "-display", "none", "-serial", "file:" + serial, "-monitor", "stdio", "-kernel", kernel]
        if seed is not None:
            command += ["-seed", str(seed)]
        with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT) as run:
            until = time.monotonic() + 60
            heard = b""
            while said not in heard:
                if time.monotonic() > until or run.poll() is not None:
                    run.kill()
                    raise RuntimeError("the kernel did not say %r, but: %r" % (said, heard[-300:]))
                time.sleep(0.1)
                if os.path.exists(serial):
                    with open(serial, "rb") as f:
                        heard = f.read()
            try:
                out = run.communicate(b"info registers\ninfo tlb\nquit\n", timeout=30)[0].decode("utf-8", "replace")
            except subprocess.TimeoutExpired:
                run.kill()
                raise
    pages = {}
    for line in out.replace("\r", "").split("\n"):
        m = re.fullmatch(r"([0-9a-f]{16}): ([0-9a-f]{16}) (\S{9})", line.strip())
        if m:
            pages[int(m.group(1), 16)] = (int(m.group(2), 16), BIG if m.group(3)[2] == "P" else PAGE, m.group(3))
    return pages, {name: int(value, 16) for name, value in re.findall(r"\b(CR0|CR4|EFER)=([0-9a-f]+)", out)}


def places(pages):
    """The parts of a map: {the memory each begins at: (address, bytes, may it be written, may it be run)}."""
    parts = {}
    last = None
    for address in sorted(pages):
        memory, size, flags = pages[address]
        rights = (flags.endswith("W"), not flags.startswith("X"))
        if last is not None and address == sum(parts[last][:2]) and memory == last + parts[last][1] and rights == parts[last][2:]:
            parts[last] = (parts[last][0], parts[last][1] + size) + rights
        else:
            last = memory
            if last in parts:
                raise ValueError("memory %#x is mapped twice" % memory)
            parts[last] = (address, size) + rights
    return parts


# Code that cannot be written even by the kernel; the kernel kept off programs' pages; no clock for programs,
# and no word of where the gates are; and pages that are never run.
PROTECTIONS = (("CR0", 16, "write protection"), ("CR4", 2, "TSD"), ("CR4", 11, "UMIP"), ("CR4", 20, "SMEP"), ("CR4", 21, "SMAP"), ("EFER", 11, "no-execute"))


def problems_of(parts, registers, code_bytes, data_bytes):
    """What is wrong with one start, as a list."""
    def up(n, size):
        return -(-n // size) * size
    want = {
        LOADED: (up(code_bytes, PAGE), False, True), DATA: (up(data_bytes, BIG), True, False),
        GATES: (PAGE, False, False), GATES + PAGE: (PAGE, True, False), GATES + 2 * PAGE: (PAGE, False, False), GATES + 3 * PAGE: (PAGE, True, False),
        STACK: (HEAP - STACK, True, False), WINDOW: (DATA - WINDOW, True, False), HEAP: (None, True, False),
    }
    wrong = ["%s is off" % name for register, bit, name in PROTECTIONS if not registers.get(register, 0) >> bit & 1]
    if set(parts) != set(want):
        wrong.append("mapped: %s, not %s" % (sorted(map(hex, parts)), sorted(map(hex, want))))
    for memory, (address, *has) in parts.items():
        size, *rights = want.get(memory, has)
        if has[1:] != rights or size not in (None, has[0]):
            wrong.append("memory %#x: %s, not %s" % (memory, has, [size] + rights))
        if memory + has[0] > MEMORY:
            wrong.append("memory %#x goes on beyond the machine's" % memory)
        if address < 1 << 30:
            wrong.append("memory %#x is at %#x, where the kernel is loaded" % (memory, address))
        for other, (at, *_) in parts.items():
            if at == address + has[0] and not GATES <= memory < GATES + 3 * PAGE:
                wrong.append("nothing lies between %#x and %#x" % (memory, other))
    return wrong


def main():
    kernel = sys.argv[1]
    qemu = sys.argv[2] if len(sys.argv) > 2 else "qemu-system-x86_64"
    with open(kernel, "rb") as f:
        head = f.read(232)
    code_bytes, data_bytes = (struct.unpack_from("<Q", head, 64 + 56 * i + 40)[0] for i in range(2))
    with ThreadPoolExecutor(3) as pool:
        ran = list(pool.map(lambda _: mapped(qemu, kernel, b"Helm: halting"), range(STARTS)))
    starts = [places(pages) for pages, _ in ran]
    problems = [p for parts, (_, registers) in zip(starts, ran) for p in problems_of(parts, registers, code_bytes, data_bytes)]
    for memory in (LOADED, GATES, WINDOW, DATA, STACK, HEAP):
        at = [parts[memory][0] for parts in starts if memory in parts]
        if len(set(at)) != STARTS:
            problems.append("memory %#x was at the same place twice: %s" % (memory, sorted(map(hex, at))))
        # every table on the way there is entered at random: nine bits of the address each
        for bit in (39, 30, 21, 12):
            if (bit < 39 or memory not in (LOADED, GATES)) and (bit > 12 or memory in (LOADED, GATES)) and len({a >> bit & 511 for a in at}) < 2:
                problems.append("memory %#x: bits %d to %d of its place never change: %s" % (memory, bit, bit + 8, sorted(map(hex, at))))
        # and the parts do not move together
        apart = [parts[memory][0] - parts[LOADED][0] for parts in starts if memory in parts and LOADED in parts]
        if memory != LOADED and len(set(apart)) != STARTS:
            problems.append("memory %#x moves with the code" % memory)
    if problems:
        print("\n".join(problems))
        return 1
    print("%d starts, each part of the kernel at another place every time, nothing else mapped, and no page both written and run" % STARTS)
    return 0


if __name__ == "__main__":
    sys.exit(main())
