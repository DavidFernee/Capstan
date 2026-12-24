#!/usr/bin/env python3
"""Set a scene pack out for sending: the same numbers, each as its difference from the one before, with like bytes laid
together, so that gzip leaves about a third of what it otherwise would. Nothing is lost: web/k7_web.c puts it back, and the
pack is then examined like any other. Usage: shrink.py IN.k7 > OUT, or --check IN.k7..."""
import struct, sys
import numpy as np
MAGIC = 0x5A50374B  # "K7PZ"

def zig(d, bits):
    d = d.astype(f"<i{bits // 8}"); return ((d << 1) ^ (d >> (bits - 1))).astype(f"<u{bits // 8}")

def planes(z):
    a = np.frombuffer(z.tobytes(), np.uint8).reshape(len(z), -1); return a.T.tobytes()

def meshes(b):
    h = struct.unpack("<16I", b[:64]); at = 64 + h[4] * 96
    return at + 48 * h[3], [struct.unpack_from("<4I", b, at + 48 * i) for i in range(h[3])]

def shrink(b):
    top, ms = meshes(b); out = [struct.pack("<4I", MAGIC, 1, len(b), top), b[:top]]
    for nv, ni, vo, io in ms:
        v = np.frombuffer(b, "<i4", nv * 6, vo).reshape(nv, 6).astype(np.int64); u = v & 0xFFFFFFFF
        out += [planes(zig(np.diff(v[:, c], prepend=0) , 32)) for c in range(3)]
        out += [planes(zig(np.diff((u[:, c] >> s) & 0xFFFF, prepend=0), 16)) for c in (3, 4) for s in (0, 16)]
        out.append(planes(u[:, 5].astype("<u4")))
        x = np.frombuffer(b, "<u2", ni, io).astype(np.int64)
        seen = np.maximum.accumulate(np.concatenate([[-1], x]))[:-1] + 1  # the next one never used before
        out.append(planes((seen - x).astype("<u2")))
    return b"".join(out)

def whole(z):
    """The way back, written apart from the C so that one checks the other."""
    magic, one, n, top = struct.unpack("<4I", z[:16]); assert magic == MAGIC and one == 1
    b = bytearray(n); b[:top] = z[16:16 + top]; at = 16 + top
    def take(count, width):
        nonlocal at
        a = np.frombuffer(z, np.uint8, count * width, at).reshape(width, count).T.copy(); at += count * width
        return a.reshape(-1).view(f"<u{width}").astype(np.int64)
    for nv, ni, vo, io in meshes(bytes(b))[1]:
        f = np.empty((nv, 6), np.int64); un = lambda z: (z >> 1) ^ -(z & 1)
        for c in range(3): f[:, c] = np.cumsum(un(take(nv, 4))) & 0xFFFFFFFF
        for c in (3, 4): f[:, c] = (np.cumsum(un(take(nv, 2))) & 0xFFFF) | (np.cumsum(un(take(nv, 2))) & 0xFFFF) << 16
        f[:, 5] = take(nv, 4); b[vo:vo + nv * 24] = f.astype("<u4").tobytes()
        d = take(ni, 2); x = np.empty(ni, np.int64); seen = 0
        for i, k in enumerate(d.tolist()):
            x[i] = (seen - k) & 0xFFFF; seen += k == 0
        b[io:io + ni * 2] = x.astype("<u2").tobytes()
    assert at == len(z); return bytes(b)

if __name__ == "__main__":
    if sys.argv[1] == "--check":
        for f in sys.argv[2:]:
            b = open(f, "rb").read()
            if whole(shrink(b)) != b: sys.exit(f"FAIL: {f} does not come back whole")
        print(f"PASS: {len(sys.argv) - 2} packs come back whole, to the byte")
    else: sys.stdout.buffer.write(shrink(open(sys.argv[1], "rb").read()))
