#!/usr/bin/env python3
"""Hold the memory maps of kernel/helm/space.cap against a processor.

usage: space.py ROOT TRACE      TRACE is what kernel/helm/space_trace.cap prints

For each set of maps: load the tables into an emulated x86-64 processor, and from user mode, as each
program, try to read, write and run every page of every program, the empty pages around them, and the
kernel's memory with the tables in it. What must happen is worked out here from the list of parts, not
from the tables. Then spoil a map in three ways and require that the difference shows.

This is a test of the tables, on QEMU's processor. The program that loads them is a test program
(space_guest.S), not Schooner. It says nothing of processors that leak through their own rules.

Exit status: 0 all as it must be; 1 not; 3 QEMU is not installed.
"""
import os
import shutil
import struct
import subprocess
import sys
import tempfile

PAGE = 4096
GIB_PAGES = 1 << 18
CASES = 0x500000
CODE, CONSTANTS, DATA, REGISTERS = range(4)
READ, WRITE, RUN = range(3)
NEVER_RUN = 1 << 63
# At the start of every page: the call that says "I ran", so that a page wrongly run says so. Then at
# 8 the page's own number, at 0x100 code that reads, at 0x200 that writes, at 0x300 that jumps.
RAN = b"\xcd\x80"
READS = b"\x0f\xb7\x07" + RAN
WRITES = b"\x88\x07" + RAN
JUMPS = b"\xff\xe7"


def parse(path):
    maps = []
    for line in open(path):
        word, *rest = line.split()
        if word == "refused":
            sys.exit("the maps were refused: " + line)
        n = [int(x) for x in rest]
        if word == "maps":
            maps.append({"kernel": n[0], "programs": [], "words": {}})
        elif word == "program":
            maps[-1]["programs"].append((n[0], []))
        elif word == "part":
            maps[-1]["programs"][-1][1].append(tuple(n))
        elif word == "word":
            maps[-1]["words"][(n[0], n[1])] = n[2] % (1 << 64)
        else:
            sys.exit("not understood: " + line)
    return maps


def must(parts, address, way):
    """The vector and error code that an attempt must end in, and the memory page it reaches."""
    for use, first, pages, at in parts:
        if at <= address < at + pages:
            if way == READ or (way == WRITE and use in (DATA, REGISTERS)) or (way == RUN and use == CODE):
                return 128, 0, None if use == REGISTERS else first + address - at
            present = 1
            break
    else:
        present = 1 if address < GIB_PAGES else 0       # the kernel's memory is there, but closed
    return 14, 4 + present + {READ: 0, WRITE: 2, RUN: 16}[way], None


def attempts(m):
    """Each program against every page that anyone has, those around them, and the kernel's."""
    addresses = set()
    for _, parts in m["programs"]:
        for use, first, pages, at in parts:
            addresses.update(range(at - 1, at + pages + 1))
            if first < GIB_PAGES:
                addresses.update(range(first, first + pages))   # the same memory in the kernel's map
    addresses.update(page for page, _ in m["words"])
    addresses.update((0, 256, m["kernel"], m["kernel"] + 1, CASES // PAGE, GIB_PAGES - 1, GIB_PAGES))
    for root, parts in m["programs"]:
        code = next(at for use, _, _, at in parts if use == CODE)
        for address in sorted(addresses):
            for way in (READ, WRITE, RUN):
                yield root, parts, code, address, way


def run(m, elf, qemu, tmp):
    """The attempts that did not end as they must, and how many there were."""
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
        memory[at:at + 2] = RAN
        struct.pack_into("<H", memory, at + 8, page)
        for offset, code in ((0x100, READS), (0x200, WRITES), (0x300, JUMPS)):
            memory[at + offset:at + offset + len(code)] = code
    todo = list(attempts(m))
    cases = bytearray()
    for root, _, code, address, way in todo:
        target = address * PAGE + {READ: 8, WRITE: 16, RUN: 0}[way]
        cases += struct.pack("<QQQQ", root * PAGE, code * PAGE + 0x100 * (way + 1), target, 0)
    cases += b"\xff" * 32
    # The attempts must fit below the tables.
    if CASES + len(cases) > first * PAGE:
        sys.exit("too many attempts for the memory set aside")
    args = [qemu, "-cpu", "qemu64", "-m", "64M", "-no-reboot", "-display", "none", "-monitor", "none",
            "-device", "isa-debug-exit,iobase=0xf4,iosize=4", "-serial", "file:" + tmp + "/serial", "-kernel", elf]
    for name, data, at in (("tables", tables, first * PAGE), ("memory", memory, low * PAGE), ("cases", cases, CASES)):
        with open(os.path.join(tmp, name), "wb") as f:
            f.write(data)
        args += ["-device", "loader,force-raw=on,file=%s/%s,addr=%d" % (tmp, name, at)]
    done = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True, timeout=120)
    with open(tmp + "/serial", "rb") as f:
        said = f.read()
    if done.returncode != 1 or len(said) != 6 * len(todo):
        sys.exit("the processor stopped early: status %d after %d of %d attempts %s"
                 % (done.returncode, len(said) // 6, len(todo), done.stderr.decode()[-500:]))
    wrong = []
    for i, (root, parts, _, address, way) in enumerate(todo):
        vector, error, at_target, _, value = struct.unpack_from("<BBBBH", said, 6 * i)
        want_vector, want_error, page = must(parts, address, way)
        if (vector, error) != (want_vector, want_error) or (vector == 14 and not at_target) or \
                (way == READ and page is not None and value != page):
            wrong.append("program %d, address page %d, %s: vector %d error %d value %d, must be %d %d"
                         % (root, address, ("read", "write", "run")[way], vector, error, value, want_vector, want_error))
    return wrong, len(todo)


def spoiled(m):
    """The same maps with one entry changed, in ways that must show."""
    _, parts = m["programs"][1]
    _, others = m["programs"][2]
    pages = {use: first for use, first, _, _ in parts}

    def change(what, page, new):
        words = dict(m["words"])
        found = [k for k, v in words.items() if v & 1 and v & 0xFFFFFFFFFF000 == page * PAGE and k[0] != page]
        if len(found) != 1:
            sys.exit("page %d is reached %d times" % (page, len(found)))
        words[found[0]] = new(words[found[0]])
        return what, dict(m, words=words)
    yield change("data that can be run", pages[DATA], lambda v: v & ~NEVER_RUN)
    yield change("code that can be written", pages[CODE], lambda v: v | 2)
    yield change("another program's page", pages[CONSTANTS],
                 lambda v: v - pages[CONSTANTS] * PAGE + others[2][1] * PAGE)


def main():
    root, trace = sys.argv[1:]
    qemu = shutil.which(os.environ.get("QEMU", "qemu-system-x86_64"))
    if not qemu:
        print("qemu-system-x86_64 is not installed")
        sys.exit(3)
    maps = parse(trace)
    if len(maps) < 2:
        sys.exit("fewer sets of maps than expected")
    tried = 0
    with tempfile.TemporaryDirectory() as tmp:
        elf = tmp + "/guest"
        subprocess.run([os.environ.get("CC", "cc"), "-c", "-o", elf + ".o", root + "/tests/helm/space_guest.S"], check=True)
        subprocess.run(["ld", "-m", "elf_x86_64", "-n", "-N", "--no-warn-rwx-segments", "-Ttext=0x100000", "-o", elf + ".64", elf + ".o"], check=True)
        subprocess.run(["objcopy", "-O", "elf32-i386", elf + ".64", elf], check=True)
        for m in maps:
            wrong, n = run(m, elf, qemu, tmp)
            tried += n
            if wrong:
                sys.exit("%d of %d attempts went wrong:\n%s" % (len(wrong), n, "\n".join(wrong[:10])))
        for what, m in spoiled(maps[0]):
            if not run(m, elf, qemu, tmp)[0]:
                sys.exit("spoiled on purpose, and not noticed: " + what)
    print("on an emulated processor, programs reached only their own pages, each for its one use "
          "(%d attempts in %d layouts; 3 spoiled maps noticed)" % (tried, len(maps)))


main()
