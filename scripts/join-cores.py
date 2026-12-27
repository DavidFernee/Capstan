#!/usr/bin/env python3
"""Join the kernels of a machine's processor cores into one image (docs/schooner/RFC-schooner-cores.md).

Each core of a machine runs a whole kernel of its own, in a part of the memory that no other has. `capstanc native --kernel
--arm64 --core=K/N/GIB` makes the one for core K. The board loads the joined image as it would load one kernel, and starts
core 0, which has the firmware start the others.

usage: join-cores.py OUTPUT GIB KERNEL...    in the order of the cores
"""
import struct
import sys

HEADER, SEGMENT, LOAD = 64, 56, 1
MEMORY = 1 << 30                # where the board's memory begins
GIB = 1 << 30


def segments(image, name):
    """An image's entry, and what it loads: where, with which rights, how large in memory, and the bytes."""
    if image[:7] != b"\x7fELF\x02\x01\x01" or struct.unpack_from("<HH", image, 16) != (2, 183):
        raise ValueError("%s is no kernel for 64-bit ARM" % name)
    entry, first = struct.unpack_from("<QQ", image, 24)
    size, count = struct.unpack_from("<HH", image, 54)
    out = []
    for i in range(count):
        kind, rights, at, where, _, length, room, _ = struct.unpack_from("<IIQQQQQQ", image, first + i * size)
        if kind == LOAD:
            out.append((where, rights, room, image[at:at + length]))
    return entry, out


def join(images, names, gib):
    loads, entries = [], []
    for core, (image, name) in enumerate(zip(images, names)):
        entry, parts = segments(image, name)
        begin = MEMORY + core * gib * GIB
        for where, _, room, _ in parts:
            if where < begin or where + room > begin + gib * GIB:
                raise ValueError("%s is not the kernel of core %d with %d GiB for each" % (name, core, gib))
        loads += parts
        entries.append(entry - begin)
    if len(set(entries)) != 1:
        raise ValueError("the kernels do not begin at the same place in their images")
    head = struct.pack("<16sHHIQQQIHHHHHH", b"\x7fELF\x02\x01\x01", 2, 183, 1, MEMORY + entries[0], HEADER, 0, 0, HEADER, SEGMENT, len(loads), 64, 0, 0)
    at, table, body = (HEADER + SEGMENT * len(loads) + 4095) // 4096 * 4096, b"", b""
    begins = at
    for where, rights, room, data in loads:
        table += struct.pack("<IIQQQQQQ", LOAD, rights, at, where, where, len(data), room, 4096)
        body += data + bytes(-len(data) % 4096)
        at = begins + len(body)
    return (head + table).ljust(begins, b"\0") + body


def main():
    if len(sys.argv) < 5:
        sys.exit(__doc__)
    images = []
    for name in sys.argv[3:]:
        with open(name, "rb") as f:
            images.append(f.read())
    try:
        whole = join(images, sys.argv[3:], int(sys.argv[2]))
    except (ValueError, struct.error) as e:
        sys.exit("join-cores: %s" % e)
    with open(sys.argv[1], "wb") as f:
        f.write(whole)


if __name__ == "__main__":
    main()
