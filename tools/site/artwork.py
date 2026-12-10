"""Reproducible small PNG crops of the repository's original brand artwork.

The source is a fixed 1536 x 1024, eight-bit RGB, non-interlaced PNG.
Only the two original illustrations are extracted. No external libraries,
network, or newly generated imagery are used.
"""
import struct
import zlib
from pathlib import Path

SIGNATURE = b"\x89PNG\r\n\x1a\n"


def chunk(kind, data):
    return (struct.pack(">I", len(data)) + kind + data
            + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff))


def paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p-a), abs(p-b), abs(p-c)
    return a if pa <= pb and pa <= pc else b if pb <= pc else c


def top_rows(path):
    data = Path(path).read_bytes()
    if data[:8] != SIGNATURE:
        raise ValueError("brand artwork is not a PNG")
    pos, parts, header = 8, [], None
    while pos + 12 <= len(data):
        size = struct.unpack_from(">I", data, pos)[0]
        kind = data[pos+4:pos+8]
        end = pos + 8 + size
        if end + 4 > len(data):
            raise ValueError("truncated brand artwork chunk")
        payload = data[pos+8:end]
        if zlib.crc32(kind + payload) & 0xffffffff != struct.unpack_from(">I", data, end)[0]:
            raise ValueError("invalid brand artwork chunk checksum")
        if kind == b"IHDR":
            header = struct.unpack(">IIBBBBB", payload)
        elif kind == b"IDAT":
            parts.append(payload)
        elif kind == b"IEND":
            break
        pos = end + 4
    if header != (1536, 1024, 8, 2, 0, 0, 0):
        raise ValueError("brand artwork format changed: review crop coordinates")
    stride = 1536 * 3
    size = (stride + 1) * 1024
    decoder = zlib.decompressobj()
    raw = decoder.decompress(b"".join(parts), size + 1)
    if len(raw) != size or not decoder.eof or decoder.unused_data:
        raise ValueError("unexpected decoded brand artwork length")
    previous = bytearray(stride)
    rows = []
    for y in range(202):
        offset = y * (stride + 1)
        mode = raw[offset]
        row = bytearray(raw[offset+1:offset+1+stride])
        if mode > 4:
            raise ValueError("invalid PNG row filter")
        if mode:
            for i in range(stride):
                a = row[i-3] if i >= 3 else 0
                b = previous[i]
                c = previous[i-3] if i >= 3 else 0
                delta = a if mode == 1 else b if mode == 2 else (a+b)//2 if mode == 3 else paeth(a,b,c)
                row[i] = (row[i] + delta) & 255
        rows.append(row)
        previous = row
    return rows


def write_crops(source, directory):
    rows = top_rows(source)
    for name, x, width, height in (
            ("capstan-mark.png", 0, 295, 200),
            ("schooner.png", 1230, 306, 202)):
        # Sub filtering keeps the derived images small without changing their pixels.
        filtered = []
        for row in rows[:height]:
            pixels = row[x*3:(x+width)*3]
            filtered.append(b"\x01" + bytes((v - (pixels[i-3] if i >= 3 else 0)) & 255
                                             for i, v in enumerate(pixels)))
        header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
        Path(directory, name).write_bytes(SIGNATURE + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(b"".join(filtered), 9)) + chunk(b"IEND", b""))
