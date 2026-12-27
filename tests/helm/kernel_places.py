#!/usr/bin/env python3
"""Where Schooner's kernel is, read from the emulated processor's own list of what is mapped.

At every start the kernel gives each of its parts a random place, and then has nothing else in its map: not
the place that it was loaded at, not its page tables, and no page that can be both written and run. The kernel
checks a copy of its tables before it starts a program (kernel/helm/home.cap), so the copy is compared here with
the tables that the processor uses.

A PC's list comes from QEMU itself. For an ARM board QEMU has none, so there this reads the tables from the board's
memory, after asking the processor through QEMU's debugger which tables it uses and how it is set.

Usage: kernel_places.py KERNEL [x86|arm [QEMU]]. KERNEL is the image of kernel/helm/main.cap, which halts when it is done.
It is started several times. Prints one line; exits with 0 if all of that holds, 1 if not.
"""
import os
import re
import socket
import struct
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board import Board  # noqa: E402

PAGE, BIG = 4096, 1 << 21
LOADED, GATES, WINDOW, DATA, STACK, HEAP = 0x400000, 0x1004000, 0x4000000, 0x10000000, 0x1F800000, 0x20000000
MEMORY = 1 << 30              # of the emulated machine
ARM_RAM = 1 << 30             # where the ARM board's memory begins; its parts are named by their place in it
ARM_DEVICES = 0x8000000 - ARM_RAM
ARM_TABLES, ARM_TABLE_PAGES, ARM_HOME = ARM_RAM + 0x1000000, 38, ARM_RAM + 0x1013000
# A kernel that runs programs gives them the larger part, so its window and its heap change places.
HOST_WINDOW, HOST_HEAP = HEAP, WINDOW
STARTS = 6
# The tables of the kernel's map, the one it starts from, and the copy that it checks, by their place in memory.
OWN_TABLES, OWN_START, OWN_BYTES = 0x1008000, 0x1013000, 30 * PAGE
OWN_COPY, HOST_COPY = WINDOW + 32 * PAGE, HOST_WINDOW + 32 * PAGE
ARM_BEFORE = ARM_RAM + 0x300000
# What firmware might leave behind: programs may read both clocks and the counters, use floating point and touch
# thread registers' numbers, a timer is running, and breakpoints are on. The kernel must put all of it right.
ARM_DIRT = ("d2800060 mov x0, #3; d518e100 msr cntkctl_el1, x0; d2a00600 mov x0, #0x300000; d5181040 msr cpacr_el1, x0; "
            "d28001e0 mov x0, #15; d51b9e00 msr pmuserenr_el0, x0; d2900000 mov x0, #0x8000; d5100240 msr mdscr_el1, x0; "
            "d51bd060 msr tpidrro_el0, x0; d51be300 msr cntv_tval_el0, x0; d2800020 mov x0, #1; d51be320 msr cntv_ctl_el0, x0; "
            "18000040 ldr w0, .+8; d61f0000 br x0")


def after_firmware(tmp, kernel):
    """What makes QEMU run ARM_DIRT before a kernel."""
    with open(kernel, "rb") as f:
        entry = f.read(32)[24:]
    before = os.path.join(tmp, "before")
    with open(before, "wb") as f:
        f.write(b"".join(int(one.split()[0], 16).to_bytes(4, "little") for one in ARM_DIRT.split("; ")) + entry)
    return ["-device", "loader,file=%s,addr=%#x,force-raw=on" % (before, ARM_BEFORE), "-device", "loader,addr=%#x,cpu-num=0" % ARM_BEFORE]


def mapped(board, kernel, said, seed=None, copied=OWN_COPY):
    """Start `kernel`, wait until it has said `said`, and return its map, {address: (memory, size, flags)}, and
    the processor's control registers, with COPY for whether the kernel's copy of its tables is what the processor uses. With a seed the processor's random numbers are the same each time, and so are the kernel's places."""
    with tempfile.TemporaryDirectory() as tmp:
        serial = os.path.join(tmp, "serial")
        debugger, tables = os.path.join(tmp, "debugger"), os.path.join(tmp, "tables")
        command = board.command + ["-serial", "file:" + serial, "-monitor", "stdio", "-kernel", kernel]
        ram = ARM_RAM if board.arm else 0
        own, copy = os.path.join(tmp, "own"), os.path.join(tmp, "copy")
        save = b"".join(b"pmemsave %#x %#x \"%s\"\n" % (ram + at, OWN_BYTES, name.encode()) for at, name in ((OWN_TABLES, own), (copied, copy)))
        ask = save + b"info registers\ninfo tlb\nquit\n"
        if board.arm:
            command += after_firmware(tmp, kernel) + ["-no-shutdown", "-chardev", "socket,path=%s,server=on,wait=off,id=debugger" % debugger, "-gdb", "chardev:debugger"]
            ask = save + b"pmemsave %#x %#x \"%s\"\nquit\n" % (ARM_TABLES, ARM_TABLE_PAGES * PAGE, tables.encode())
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
                registers = system_registers(debugger) if board.arm else {}
                out = run.communicate(ask, timeout=30)[0].decode("utf-8", "replace")
            except subprocess.TimeoutExpired:
                run.kill()
                raise
        with open(own, "rb") as f, open(copy, "rb") as g:
            same = own_words(board, f.read()) == own_words(board, g.read())
        if board.arm:
            with open(tables, "rb") as f:
                return arm_pages(struct.unpack("<%dQ" % (512 * ARM_TABLE_PAGES), f.read()), ARM_HOME, 4, 0, 0), {**registers, "COPY": same}
    pages = {}
    for line in out.replace("\r", "").split("\n"):
        m = re.fullmatch(r"([0-9a-f]{16}): ([0-9a-f]{16}) (\S{9})", line.strip())
        if m:
            pages[int(m.group(1), 16)] = (int(m.group(2), 16), BIG if m.group(3)[2] == "P" else PAGE, m.group(3))
    registers = {name: int(value, 16) for name, value in re.findall(r"\b(CR0|CR3|CR4|EFER)=([0-9a-f]+)", out)}
    return pages, {**registers, "COPY": same and registers.get("CR3") == OWN_START}


def own_words(board, tables):
    """The entries of some tables. A PC's processor marks in them what it has used and written, which is left out."""
    return [entry if board.arm else entry & ~0x60 for entry in struct.unpack("<%dQ" % (OWN_BYTES // 8), tables)]


def arm_pages(words, table, level, address, above):
    """What a table of an ARM board leads to, as `mapped` gives it. `above` is what the tables above forbid.
    The flags are X if the kernel cannot run it, U if programs can use it in any way, W if it can be written."""
    pages = {}
    for i in range(512):
        entry = words[(table - ARM_TABLES) // 8 + i]
        at = address + (i << (12 + 9 * (level - 1)))
        memory = entry & 0xFFFFFFFFF000
        if not entry & 1:
            continue
        if level > 1 and entry & 2:
            pages.update(arm_pages(words, memory, level - 1, at, above | entry >> 59 & 31))
            continue
        if level > 2 or (level == 1) != bool(entry & 2):
            raise ValueError("an entry of no known kind: %#x" % entry)
        used = bool(entry & 0x40 and not above & 4) or not entry >> 54 & 1 and not above & 2
        flags = ("X" if entry >> 53 & 1 or above & 1 else "-") + "-" * 6 + ("U" if used else "-") + ("-" if entry & 0x80 or above & 8 else "W")
        pages[at] = (memory - ARM_RAM, BIG if level == 2 else PAGE, flags)
    return pages


def system_registers(path):
    """The system registers of an emulated ARM processor, through QEMU's debugger."""
    with socket.socket(socket.AF_UNIX) as s:
        s.settimeout(30)
        s.connect(path)
        kept = b""

        def ask(what):
            nonlocal kept
            s.sendall(b"$%s#%02x" % (what, sum(what) % 256))
            while not re.search(rb"#[0-9a-f]{2}", kept):
                kept += s.recv(65536)
            answer, _, kept = kept.partition(b"$")[2].partition(b"#")
            kept = kept[2:]
            s.sendall(b"+")
            return answer

        def file(name):
            text = b""
            while True:
                part = ask(b"qXfer:features:read:%s:%x,ff0" % (name, len(text)))
                text += part[1:]
                if part[:1] != b"m":
                    return text.decode()
        ask(b"qSupported:qXfer:features:read+;xmlRegisters=aarch64")
        number = 0
        numbers = {}
        for name in re.findall(r'<xi:include href="([^"]+)"', file(b"target.xml")):
            for register in re.findall(r"<reg [^>]*>", file(name.encode())):
                given = re.search(r'regnum="(\d+)"', register)
                number = int(given.group(1)) if given else number
                numbers[re.search(r'name="([^"]+)"', register).group(1)] = number
                number += 1
        values = {}
        for name in ARM_SETTINGS:
            if name in numbers:
                values[name] = int.from_bytes(bytes.fromhex(ask(b"p%x" % numbers[name]).decode()), "little")
        s.sendall(b"$D#44")
        return values


# How the kernel has to have set an ARM processor, by QEMU's names: see arm_settings in compiler/native_schooner_arm.cap.
ARM_SETTINGS = {"TTBR0_EL1": ARM_HOME, "SCTLR": 0x3058181D, "TCR_EL1": 0x200803510, "MAIR_EL1": 0xFF00, "CPACR": 0, "CNTKCTL": 0, "MDSCR_EL1": 0}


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


def problems_of(board, parts, registers, code_bytes, data_bytes):
    """What is wrong with one start, as a list."""
    def up(n, size):
        return -(-n // size) * size
    want = {
        LOADED: (up(code_bytes, PAGE), False, True), DATA: (up(data_bytes, BIG), True, False),
        GATES: (PAGE, False, False), GATES + PAGE: (PAGE, True, False), GATES + 2 * PAGE: (PAGE, False, False), GATES + 3 * PAGE: (PAGE, True, False),
        STACK: (HEAP - STACK, True, False), WINDOW: (DATA - WINDOW, True, False), HEAP: (None, True, False),
    }
    if board.arm:
        for page in (GATES, GATES + 2 * PAGE, GATES + 3 * PAGE):
            del want[page]
        want[ARM_DEVICES] = (9 * BIG, True, False)
        wrong = ["%s is %s" % (name, registers.get(name)) for name, value in ARM_SETTINGS.items() if registers.get(name) != value]
    else:
        wrong = ["%s is off" % name for register, bit, name in PROTECTIONS if not registers.get(register, 0) >> bit & 1]
    if not registers["COPY"]:
        wrong.append("the tables that the kernel checks are not those that the processor uses")
    if set(parts) != set(want):
        wrong.append("mapped: %s, not %s" % (sorted(map(hex, parts)), sorted(map(hex, want))))
    for memory, (address, *has) in parts.items():
        size, *rights = want.get(memory, has)
        if has[1:] != rights or size not in (None, has[0]):
            wrong.append("memory %#x: %s, not %s" % (memory, has, [size] + rights))
        if memory + has[0] > MEMORY:
            wrong.append("memory %#x goes on beyond the machine's" % memory)
        if address < (2 << 30 if board.arm else 1 << 30):
            wrong.append("memory %#x is at %#x, where the kernel is loaded" % (memory, address))
        for other, (at, *_) in parts.items():
            if at == address + has[0] and not GATES <= memory < GATES + 3 * PAGE:
                wrong.append("nothing lies between %#x and %#x" % (memory, other))
    return wrong


def main():
    kernel = sys.argv[1]
    board = Board(*(sys.argv[2:] or ["x86"]))
    with open(kernel, "rb") as f:
        head = f.read(232)
    code_bytes, data_bytes = (struct.unpack_from("<Q", head, 64 + 56 * i + 40)[0] for i in range(2))
    with ThreadPoolExecutor(3) as pool:
        ran = list(pool.map(lambda _: mapped(board, kernel, b"Helm: halting"), range(STARTS)))
    starts = [places(pages) for pages, _ in ran]
    problems = [p for parts, (_, registers) in zip(starts, ran) for p in problems_of(board, parts, registers, code_bytes, data_bytes)]
    small = (LOADED, GATES + PAGE if board.arm else GATES)
    for memory in small + (WINDOW, DATA, STACK, HEAP) + ((ARM_DEVICES,) if board.arm else ()):
        at = [parts[memory][0] for parts in starts if memory in parts]
        if len(set(at)) != STARTS:
            problems.append("memory %#x was at the same place twice: %s" % (memory, sorted(map(hex, at))))
        # every table on the way there is entered at random: nine bits of the address each
        for bit in (39, 30, 21, 12):
            if (bit < 39 or memory not in small) and (bit > 12 or memory in small) and len({a >> bit & 511 for a in at}) < 2:
                problems.append("memory %#x: bits %d to %d of its place never change: %s" % (memory, bit, bit + 8, sorted(map(hex, at))))
        # and the parts do not move together
        apart = [parts[memory][0] - parts[LOADED][0] for parts in starts if memory in parts and LOADED in parts]
        if memory != LOADED and len(set(apart)) != STARTS:
            problems.append("memory %#x moves with the code" % memory)
    if problems:
        print("\n".join(problems))
        return 1
    print("%d starts, each part of the kernel at another place every time, nothing else mapped, no page both written and run, and the copy that the kernel checks is what the processor uses" % STARTS)
    return 0


if __name__ == "__main__":
    sys.exit(main())
