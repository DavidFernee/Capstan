#!/usr/bin/env python3
"""tools/ccam_startup.py: the check of a wrapped image covers where the start-up check jumps (review
of #1208, H01), and an image is never wrapped twice (I06 vector N16).

A minimal image of the CCAM direct profile is built here (one read+execute PT_LOAD over the file at
0x400000, a non-executable stack, entry at the first code byte), wrapped, and verified; then the
jump's displacement is changed to land in the check itself, in the padding, after the image and
before the segment, and each is refused, as is wrapping the wrapped image again.
"""
import os
import struct
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import ccam_startup as cs  # noqa: E402

failures = []


def expect(name, ok):
    print(("  pass  " if ok else "  FAIL  ") + name)
    if not ok:
        failures.append(name)


def image(code):
    size = 64 + 2 * 56 + len(code)
    h = bytearray(64)
    h[:4] = b"\x7fELF"
    h[4], h[5], h[6] = 2, 1, 1
    struct.pack_into("<HHIQQQIHHHHHH", h, 16, 2, 62, 1, cs.BASE + 176, 64, 0, 0, 64, 56, 2, 64, 0, 0)
    load = struct.pack("<IIQQQQQQ", cs.PT_LOAD, 5, 0, cs.BASE, cs.BASE, size, size, 0x1000)
    stack = struct.pack("<IIQQQQQQ", cs.PT_GNU_STACK, 6, 0, 0, 0, 0, 0, 16)
    return bytes(h) + load + stack + code


def refused(data):
    try:
        cs.verify(data)
    except cs.Refused:
        return True
    return False


def main():
    code, jump = cs.load()
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "p")
        with open(path, "wb") as f:
            f.write(image(b"\x31\xc0\xc3"))          # xor eax, eax; ret (never run here)
        cs.wrap(path)
        data = bytearray(open(path, "rb").read())
        expect("a wrapped image verifies", not refused(bytes(data)))
        entry, = struct.unpack_from("<Q", data, 24)
        at = cs.entry_offset(bytes(data))
        base_disp, = struct.unpack_from("<i", data, at + jump)

        def with_target(target):
            d = bytearray(data)
            struct.pack_into("<i", d, at + jump, target - (entry + jump + 4))
            return bytes(d)

        expect("the jump lands on the program's first byte", entry + jump + 4 + base_disp == cs.BASE + 176)
        expect("a jump into the check itself is refused", refused(with_target(entry + 8)))
        expect("a jump past the end of the image is refused", refused(with_target(cs.BASE + len(data) + 16)))
        expect("a jump below the segment is refused", refused(with_target(cs.BASE - 16)))
        pad = (cs.BASE + 176 + 3)                    # the first padding byte after the program
        expect("a jump into the padding is refused", refused(with_target(pad)))
        try:
            cs.wrap(path)
            twice = False
        except cs.Refused:
            twice = True
        expect("a wrapped image is not wrapped again (N16)", twice)
        expect("the refused second wrap leaves the image unchanged", open(path, "rb").read() == bytes(data))
    if failures:
        sys.exit(1)
    print("ccam_startup verify: the start-up check's jump target and single wrapping are checked")


if __name__ == "__main__":
    main()
