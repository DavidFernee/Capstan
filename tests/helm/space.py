#!/usr/bin/env python3
"""Hold the memory maps of kernel/helm/space.cap against a processor.

usage: space.py ROOT TRACE x86|arm      TRACE is what kernel/helm/space_trace.cap prints

For each set of maps for that processor, x86-64 or 64-bit ARM: load the tables into an emulated one, and
from user mode, as each program, try to read, write and run every page of every program, the empty
pages around them, and the kernel's memory with the tables in it. On ARM the kernel also tries to run
every page of the program. What must happen is worked out here from the list of parts, not from the
tables. Then spoil a map of each kind in several ways and require that the difference shows.

This is a test of the tables, on QEMU's processors. The programs that load them are test programs
(space_guest_x86.S and space_guest_arm.S), not Schooner. It says nothing of processors that leak through
their own rules.

Exit status: 0 all as it must be; 1 not; 3 QEMU, or a tool to build the test
program, is not installed.
"""
import os
import shutil
import struct
import subprocess
import sys
import tempfile

PAGE = 4096
CASES = 0x500000            # from where the memory starts
GIB_PAGES = 1 << 18
CODE, CONSTANTS, DATA, REGISTERS, WINDOW, VIEW = range(6)
READ, WRITE, RUN, KERNEL_RUN = range(4)
WAYS = ("read", "write", "run", "run as the kernel")


# At the start of every page is the call that says "I ran", so that a page wrongly run says so. Then at 8
# the page's own number, at 0x100 code that reads, at 0x200 that writes, at 0x300 that jumps.

class X86:
    title = "x86-64"
    tools = ("ld", "objcopy")
    memory = 0                      # where the machine's memory starts, in pages
    mapped = GIB_PAGES              # the kernel's map ends here
    ways = (READ, WRITE, RUN)
    emulator = "qemu-system-x86_64"
    ran = b"\xcd\x80"
    reads, writes, jumps = b"\x0f\xb7\x07" + ran, b"\x88\x07" + ran, b"\xff\xe7"
    through = 128, 0
    ended = 1                       # QEMU's exit status when the guest has finished
    changes = (("data that can be run", DATA, lambda v: v & ~(1 << 63)),
               ("code that can be written", CODE, lambda v: v | 2))

    @staticmethod
    def build(root, tmp):
        elf = tmp + "/x86"
        subprocess.run([os.environ.get("CC", "cc"), "-c", "-o", elf + ".o", root + "/tests/helm/space_guest_x86.S"], check=True)
        subprocess.run(["ld", "-m", "elf_x86_64", "-n", "-N", "--no-warn-rwx-segments", "-Ttext=0x100000", "-o", elf + ".64", elf + ".o"], check=True)
        subprocess.run(["objcopy", "-O", "elf32-i386", elf + ".64", elf], check=True)
        return elf

    @staticmethod
    def machine(turn):
        return ["-cpu", "qemu64", "-device", "isa-debug-exit,iobase=0xf4,iosize=4"]

    @staticmethod
    def fault(way, present):
        return 14, 4 + present + {READ: 0, WRITE: 2, RUN: 16}[way]

    @staticmethod
    def told(kind, code):
        return kind, code


class Arm:
    title = "64-bit ARM"
    tools = ("clang", "ld.lld")
    memory = GIB_PAGES
    mapped = 2 * GIB_PAGES
    ways = (READ, WRITE, RUN, KERNEL_RUN)
    emulator = "qemu-system-aarch64"
    ran = b"\x01\x00\x00\xd4"                                    # svc #0
    reads, writes, jumps = b"\x01\x00\x40\x79" + ran, b"\x01\x00\x00\x39" + ran, b"\x00\x00\x1f\xd6"
    through = 0x15, 0
    ended = 0
    changes = (("data that can be run", DATA, lambda v: v & ~(1 << 54)),
               ("code that can be written", CODE, lambda v: v & ~(1 << 7)),
               ("a program that the kernel can run", CODE, lambda v: v & ~(1 << 53)))

    @staticmethod
    def build(root, tmp):
        elf = tmp + "/arm"
        subprocess.run(["clang", "--target=aarch64-none-elf", "-c", "-o", elf + ".o", root + "/tests/helm/space_guest_arm.S"], check=True)
        subprocess.run(["ld.lld", "-Ttext=0x40100000", "-o", elf, elf + ".o"], check=True)
        return elf

    @staticmethod
    def machine(turn):
        # an ordinary 64-bit core, and one with everything the architecture has added since
        return ["-machine", "virt", "-cpu", ("cortex-a72", "max")[turn % 2]]

    @staticmethod
    def fault(way, present):
        return {READ: 0x24, WRITE: 0x24, RUN: 0x20, KERNEL_RUN: 0x21}[way], (12 if present else 4) + (64 if way == WRITE else 0)

    @staticmethod
    def told(kind, code):
        return kind, code if kind == 0x15 else code & ~3          # but for the level at which it was stopped


def parse(path):
    maps = []
    for line in open(path):
        word, *rest = line.split()
        if word == "refused":
            sys.exit("the maps were refused: " + line)
        kind = rest.pop(0) if word == "maps" else None
        n = [int(x) for x in rest]
        if word == "maps":
            maps.append({"on": {"x86": X86, "arm": Arm}[kind], "kernel": n[0], "programs": [], "words": {}})
        elif word == "program":
            maps[-1]["programs"].append((n[0], []))
        elif word == "part":
            maps[-1]["programs"][-1][1].append(tuple(n))
        elif word == "word":
            maps[-1]["words"][(n[0], n[1])] = n[2] % (1 << 64)
        else:
            sys.exit("not understood: " + line)
    return maps


def must(on, parts, address, way):
    """What an attempt must end in, and the memory page it reaches."""
    for use, first, pages, at in parts:
        if at <= address < at + pages:
            if way == READ or (way == WRITE and use in (DATA, REGISTERS, WINDOW)) or (way == RUN and use == CODE):
                return on.through, None if use == REGISTERS else first + address - at
            return on.fault(way, 1), None
    return on.fault(way, int(address < on.mapped)), None        # the kernel's memory is there, but closed


def attempts(m):
    """Each program against every page that anyone has, those around them, and the kernel's."""
    on, addresses = m["on"], set()
    for _, parts in m["programs"]:
        for use, first, pages, at in parts:
            addresses.update(range(at - 1, at + pages + 1))
            if first < on.mapped:
                addresses.update(range(first, first + pages))   # the same memory in the kernel's map
    addresses.update(page for page, _ in m["words"])
    addresses.update((0, on.memory + 256, m["kernel"], m["kernel"] + 1, on.memory + CASES // PAGE, on.mapped - 1, on.mapped))
    for root, parts in m["programs"]:
        code = next(at for use, _, _, at in parts if use == CODE)
        for address in sorted(addresses):
            for way in on.ways:
                # the kernel may run its own memory, and an answer from there would mean nothing
                if way != KERNEL_RUN or address >= on.mapped:
                    yield root, parts, code, address, way


def run(m, elf, qemu, tmp, turn=0):
    """The attempts that did not end as they must, and how many there were."""
    on = m["on"]
    first = min(page for page, _ in m["words"])
    last = max(page for page, _ in m["words"])
    tables = bytearray((last - first + 1) * PAGE)
    for (page, index), value in m["words"].items():
        struct.pack_into("<Q", tables, (page - first) * PAGE + index * 8, value)
    mine = [(f, n) for _, parts in m["programs"] for use, f, n, _ in parts if use != REGISTERS]
    low = min(f for f, _ in mine)
    high = max(f + n for f, n in mine)
    memory = bytearray((high - low) * PAGE)
    for page in range(low, high):
        at = (page - low) * PAGE
        memory[at:at + len(on.ran)] = on.ran
        struct.pack_into("<H", memory, at + 8, page & 0xFFFF)
        for offset, code in ((0x100, on.reads), (0x200, on.writes), (0x300, on.jumps)):
            memory[at + offset:at + offset + len(code)] = code
    todo = list(attempts(m))
    cases = bytearray()
    for root, _, code, address, way in todo:
        target = address * PAGE + {READ: 8, WRITE: 16, RUN: 0, KERNEL_RUN: 0}[way]
        start = target if way == KERNEL_RUN else code * PAGE + 0x100 * (way + 1)
        cases += struct.pack("<QQQQ", root * PAGE, start, target, int(way == KERNEL_RUN))
    cases += b"\xff" * 32
    # The attempts must fit below the tables.
    at_cases = on.memory * PAGE + CASES
    if at_cases + len(cases) > first * PAGE:
        sys.exit("too many attempts for the memory set aside")
    args = [qemu] + on.machine(turn) + ["-m", "64M", "-no-reboot", "-display", "none", "-monitor", "none",
                                        "-serial", "file:" + tmp + "/serial", "-kernel", elf]
    for name, data, at in (("tables", tables, first * PAGE), ("memory", memory, low * PAGE), ("cases", cases, at_cases)):
        with open(os.path.join(tmp, name), "wb") as f:
            f.write(data)
        args += ["-device", "loader,force-raw=on,file=%s/%s,addr=%d" % (tmp, name, at)]
    done = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True, timeout=120)
    with open(tmp + "/serial", "rb") as f:
        said = f.read()
    if done.returncode != on.ended or len(said) != 6 * len(todo):
        sys.exit("the processor stopped early: status %d after %d of %d attempts %s"
                 % (done.returncode, len(said) // 6, len(todo), done.stderr.decode()[-500:]))
    wrong = []
    for i, (root, parts, _, address, way) in enumerate(todo):
        kind, code, at_target, _, value = struct.unpack_from("<BBBBH", said, 6 * i)
        want, page = must(on, parts, address, way)
        got = on.told(kind, code)
        if got != want or (want != on.through and not at_target) or (way == READ and page is not None and value != page & 0xFFFF):
            wrong.append("program %d, address page %d, %s: %s value %d, must be %s" % (root, address, WAYS[way], got, value, want))
    return wrong, len(todo)


def spoiled(m):
    """The same maps with one entry changed, in ways that must show."""
    _, parts = m["programs"][1]
    _, others = m["programs"][2]
    pages = {use: first for use, first, _, _ in parts}

    def change(what, page, new, which=lambda v: True):
        words = dict(m["words"])
        found = [k for k, v in words.items() if v & 1 and v & 0xFFFFFFFFFF000 == page * PAGE and k[0] != page and which(v)]
        if len(found) != 1:
            sys.exit("page %d is reached %d times" % (page, len(found)))
        words[found[0]] = new(words[found[0]])
        return what, dict(m, words=words)
    for what, use, new in m["on"].changes:
        yield change(what, pages[use], new)
    yield change("another program's page", pages[CONSTANTS],
                 lambda v: v - pages[CONSTANTS] * PAGE + others[2][1] * PAGE)
    # the desktop's view of a window, which it could then write
    view = next(first for use, first, _, _ in m["programs"][-1][1] if use == VIEW)
    write = (lambda v: v & ~(1 << 7)) if m["on"] is Arm else (lambda v: v | 2)
    yield change("a view that can be written", view, write, lambda v: write(v) != v)
    if m["on"] is Arm:
        root = m["programs"][1][0]
        for what, bit in (("the kernel's memory can be read", 61), ("the kernel's memory can be run", 60)):
            yield what, dict(m, words={**m["words"], (root, 0): m["words"][(root, 0)] & ~(1 << bit)})


def main():
    root, trace, name = sys.argv[1:]
    on = {"x86": X86, "arm": Arm}[name]
    tools = {"qemu": os.environ.get("QEMU" if on is X86 else "QEMU_ARM") or on.emulator}
    tools.update((t, t) for t in on.tools)
    missing = [t for t in tools.values() if not shutil.which(t)]
    if missing:
        print(", ".join(missing) + " not installed")
        sys.exit(3)
    maps = [m for m in parse(trace) if m["on"] is on]
    if len(maps) < 2:
        sys.exit("fewer sets of maps than expected")
    tried = noticed = 0
    with tempfile.TemporaryDirectory() as tmp:
        elf = on.build(root, tmp)
        for turn, m in enumerate(maps):
            wrong, n = run(m, elf, tools["qemu"], tmp, turn)
            tried += n
            if wrong:
                sys.exit("%d of %d attempts went wrong:\n%s" % (len(wrong), n, "\n".join(wrong[:10])))
        for what, m in spoiled(maps[0]):
            if not run(m, elf, tools["qemu"], tmp)[0]:
                sys.exit("spoiled on purpose, and not noticed: " + what)
            noticed += 1
    print("on an emulated %s processor, programs reached only their own pages, each for its one use "
          "(%d attempts in %d layouts; %d spoiled maps noticed)" % (on.title, tried, len(maps), noticed))


main()
