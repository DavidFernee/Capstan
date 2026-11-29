#!/usr/bin/env python3
"""strip_roots.py program output (records|frames) [symbols]

Fault injection for the collector's verification mode (CAPSTAN_GC_VERIFY): writes a copy
of a native executable with part of its root maps removed. "records" empties every
safepoint record (the references each call has pushed); "frames" empties the frame
descriptor of every Capstan function named in the symbol map (its reference slots). A
program run from the copy loses roots, and the tests require CAPSTAN_GC_VERIFY to make
that visible. The layout read here is the one tools/native_check.cap validates.
"""
import struct
import sys

TEXT = 0x400000
DATA = 0x10000000
D_SAFEPOINTS = 4816
D_NSAFEPOINTS = 4824


def main():
    src, out, how = sys.argv[1], sys.argv[2], sys.argv[3]
    b = bytearray(open(src, "rb").read())
    data_off = struct.unpack_from("<Q", b, 120 + 8)[0]

    def word(a):
        return struct.unpack_from("<Q", b, data_off + a - DATA)[0]

    def put(a, v):
        struct.pack_into("<Q", b, data_off + a - DATA, v)

    n = 0
    if how == "records":
        table, count = word(DATA + D_SAFEPOINTS), word(DATA + D_NSAFEPOINTS)
        for i in range(count):
            rec = word(table + 16 * i + 8)
            if word(rec):
                put(rec, 0)
                n += 1
    elif how == "frames":
        for line in open(sys.argv[4]):
            addr, name = line[:16], line[17:].strip()
            if name.startswith("rt:"):
                continue
            a = int(addr, 16) - TEXT
            # push rbp; mov rbp, rsp; push imm32 (the frame descriptor)
            if b[a:a + 5] != b"\x55\x48\x89\xe5\x68":
                continue
            desc = struct.unpack_from("<I", b, a + 5)[0]
            if word(desc):
                put(desc, 0)
                n += 1
    else:
        sys.exit("usage: strip_roots.py program output (records|frames) [symbols]")
    with open(out, "wb") as f:
        f.write(b)
    print("removed %d %s" % (n, how))
    return 0 if n > 0 else 1


if __name__ == "__main__":
    sys.exit(main())
