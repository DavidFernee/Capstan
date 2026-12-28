#!/usr/bin/env python3
"""tools/ccam_startup.py: the check of a wrapped image covers where the start-up check jumps (review
of #1208, H01), and an image is never wrapped twice (I06 vector N16).

A minimal image of the CCAM direct profile is built here (one read+execute PT_LOAD over the file at
0x400000, a non-executable stack, entry at the first code byte), wrapped, and verified; then the
jump's displacement is changed to land in the check itself, in the padding, after the image and
before the segment, and each is refused, as is wrapping the wrapped image again. Then every other
part of the published form is changed (N27), and the one size ceiling is tried at its exact value (N15).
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


def refused(data, emitted=None):
    try:
        cs.verify(data, emitted)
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

        # N27: the published form is the emitter's image, int3 to a multiple of 16, the check, no more.
        size = 176 + 3
        expect("a wrapped image verifies against the emitter's length", not refused(bytes(data), size))
        accepted = [k for k in range(len(code)) if not jump <= k < jump + 4
                    and not refused(bytes(data[:at + k]) + bytes([data[at + k] ^ 1]) + bytes(data[at + k + 1:]))]
        expect("a changed byte anywhere in the check is refused (N27)", accepted == [])
        expect("a jump to the program's second byte is refused (N27)", refused(with_target(cs.BASE + 177)))
        accepted = []
        for k in range(size, at):
            d = bytearray(data)
            d[k] = 0x90
            if not refused(bytes(d), size):
                accepted.append(k)
        expect("a padding byte that is not int3 is refused (N27)", accepted == [])
        expect("another length for the emitter's image is refused (N27)",
               refused(bytes(data), size - 1) and refused(bytes(data), at + 1) and refused(bytes(data), size - 16))

        def resized(d):
            struct.pack_into("<QQ", d, 64 + 32, len(d), len(d))
            return bytes(d)

        expect("a byte after the check is refused (N27)", refused(resized(data + b"\0")) and refused(bytes(data) + b"\0"))
        one_late = bytearray(data[:at]) + b"\xCC" + data[at:]
        struct.pack_into("<Q", one_late, 24, entry + 1)
        struct.pack_into("<i", one_late, at + 1 + jump, base_disp - 1)
        expect("a check that is not on a multiple of 16 is refused (N27)", refused(resized(one_late)))

        # The aggregate route's images have the code on the second page, with zeros before it.
        for filler, name in ((b"\0", "accepted"), (b"\x90", "refused when the bytes before are not zeros")):
            paged = bytearray(image(filler * (4096 - 176) + b"\x31\xc0\xc3"))
            struct.pack_into("<Q", paged, 24, cs.BASE + 4096)
            with open(path, "wb") as f:
                f.write(paged)
            cs.wrap(path)
            expect("a program on the second page is " + name,
                   refused(open(path, "rb").read()) == (filler != b"\0"))

        # N15: one ceiling, for wrap and verify alike.
        for length, name in ((1048576, "the largest"), (1048577, "one byte more")):
            with open(path, "wb") as f:
                f.write(image(b"\x90" * length))
            before = open(path, "rb").read()
            try:
                cs.wrap(path)
                wrapped = True
            except cs.Refused:
                wrapped = False
            after = open(path, "rb").read()
            if length == 1048576:
                expect("the largest emitter's image is wrapped, at 1,052,678 bytes, and verifies (N15)",
                       wrapped and len(before) == 1048752 and len(after) == 1052678 and not refused(after, len(before)))
            else:
                expect("one byte more is refused by wrap and left as it was (N15)", not wrapped and after == before)
        # The same check put by hand on an image one byte too long, as wrap would have.
        big = bytearray(before)
        while len(big) % 16:
            big.append(0xCC)
        at = len(big)
        big += code
        struct.pack_into("<i", big, at + jump, 176 - (at + jump + 4))
        struct.pack_into("<Q", big, 24, cs.BASE + at)
        expect("one byte more is refused by verify too (N15)", refused(resized(big)))
    if failures:
        sys.exit(1)
    print("ccam_startup verify: the start-up check's jump target, single wrapping, exact place and size are checked")


if __name__ == "__main__":
    main()
