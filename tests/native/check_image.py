#!/usr/bin/env python3
"""Image vectors of tools/native_check.cap (interface I06 section 9.3: N07 to N14).

    check_image.py NATIVE-CHECK EMITTED-IMAGE ITS-SYMBOL-MAP

check_work.py makes a small image that the checker accepts. Here one thing at a time is changed in it,
and the checker must refuse the image with the message that names the change, or accept it where a
ceiling is met exactly. A refusal is status 1 with a message; a crash of the checker is a failure.
A real image from the native compiler ties the small one to the emitter: their headers differ only in
the entry and the sizes.
"""
import importlib.util
import os
import struct
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("check_work", ROOT / "tests/native/check_work.py")
check_work = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_work)
TEXT, DATA, FIXED = check_work.TEXT, check_work.DATA, check_work.constant("tools/native_check.cap", "DATA_FIXED")
LARGEST = 268435456
POINTS = 3                                    # safepoints of the small image
FUNCTION = 232 + POINTS + 4                   # where with_frame() puts a function in the file

# The header of a 251-byte code segment and 5,296 bytes of data, written out by hand (N14).
HEADER = bytes.fromhex(
    "7f454c4602010100 0000000000000000 0200 3e00 01000000 e800400000000000 4000000000000000 0000000000000000"
    "00000000 4000 3800 0300 4000 0000 0000"
    "01000000 05000000 0000000000000000 0000400000000000 0000400000000000 fb00000000000000 fb00000000000000 0010000000000000"
    "01000000 06000000 0010000000000000 0000001000000000 0000001000000000 b014000000000000 b014000000000000 0010000000000000"
    "51e57464 06000000 0000000000000000 0000000000000000 0000000000000000 0000000000000000 0000000000000000 0010000000000000")


def put(image, at, fmt, *values):
    out = bytearray(image)
    struct.pack_into("<" + fmt, out, at, *values)
    return bytes(out)


def grown(image, extra):
    """More data at the end, with both sizes of the data segment changed to match."""
    size = struct.unpack_from("<Q", image, 152)[0] + len(extra)
    return put(put(image, 152, "Q", size), 160, "Q", size) + extra


def with_frame(image, offsets, count=None):
    """One function whose descriptor, at the end of the data, lists offsets; and its map."""
    at = DATA + struct.unpack_from("<Q", image, 152)[0]
    body = struct.pack("<Q", len(offsets) if count is None else count) + struct.pack("<%dq" % len(offsets), *offsets)
    code = b"\x55\x48\x89\xe5\x68" + struct.pack("<I", at)
    image = grown(image, body)
    return image[:FUNCTION] + code + image[FUNCTION + len(code):], b"%016x f\n" % (TEXT + FUNCTION)


def cases(real):
    small = check_work.image(POINTS, 4, FIXED)
    first = struct.unpack_from("<Q", small, 128)[0]       # the data's offset in the file
    word = lambda at: struct.unpack_from("<Q", small, first + at)[0]
    table, roots = first + word(4816) - DATA, first + word(4808) - DATA
    record = first + struct.unpack_from("<Q", small, table + 8)[0] - DATA
    ok, no = 0, 1

    yield "the small image", small, None, ok, "ok: %d safepoints" % POINTS
    # N14
    if small[:232] != HEADER:
        raise SystemExit("the small image's header is not the one written out: " + small[:232].hex(" ", 8))
    entry, text, offset, data = (struct.unpack_from("<Q", real, at)[0] for at in (24, 96, 128, 152))
    want = HEADER
    for at, value in ((24, entry), (96, text), (104, text), (128, (text + 4095) // 4096 * 4096), (152, data), (160, data)):
        want = put(want, at, "Q", value)
    if real[:232] != want or offset + data != len(real):
        raise SystemExit("the emitted image's header is not the contract's: " + real[:232].hex(" ", 8))

    # N07, and N13's G01 and G02: no header byte is free but the entry's, which may be any place in the code.
    for size in range(232):
        yield "cut to %d bytes" % size, small[:size], None, no, "native_check: "
    for at in range(232):
        for mask in (0x01, 0x80, 0xFF):
            image = put(small, at, "B", small[at] ^ mask)
            place = struct.unpack_from("<Q", image, 24)[0]
            inside = TEXT + 232 <= place < TEXT + 251
            yield "header byte %d ^ %#x" % (at, mask), image, None, ok if 24 <= at < 32 and inside else no, ""
    for place, want in ((TEXT + 232, ok), (TEXT + 250, ok), (TEXT + 231, no), (TEXT + 251, no), (0, no), ((1 << 64) - 1, no)):
        yield "entry %#x" % place, put(small, 24, "Q", place), None, want, "" if want == ok else "entry point outside the code"

    # N08
    yield "executable data", put(small, 124, "I", 7), None, no, "data segment flags"
    yield "writable code", put(small, 68, "I", 7), None, no, "code segment flags"
    yield "data over the code", put(small, 128, "Q", 0), None, no, "data segment overlaps the code"
    yield "data off a page", put(small, 128, "Q", first + 8), None, no, "offset not page-aligned"

    # N13: G03 and G04
    yield "data one page later", put(small[:first] + bytes(4096) + small[first:], 128, "Q", first + 4096), None, no, "not at the first page after the code"
    for at in (251, first - 1):
        yield "padding byte %d" % at, put(small, at, "B", 1), None, no, "bytes between the code and the data are not zero"
    yield "a byte after the data", small + b"\0", None, no, "bytes after the data segment"
    yield "the last byte missing", small[:-1], None, no, "data segment outside the file"

    # N09
    for count in (LARGEST, 10000001, 1 << 59, (1 << 60) - 1, (1 << 63) - 1, 1 << 63, (1 << 64) - 1):
        yield "%d safepoints said" % count, put(small, first + 4824, "Q", count), None, no, "safepoint table outside the data"
        yield "%d roots said" % count, put(small, roots, "Q", count), None, no, "root table outside the data"
        yield "%d references said" % count, put(small, record, "Q", count), None, no, "record malformed"
    yield "no references", put(small, record, "Q", 0), None, no, "record malformed"
    second = struct.unpack_from("<Q", small, table + 16)[0]
    for place in (second - 1, second - 2):
        yield "safepoint order, %#x" % place, put(small, table + 16, "Q", place), None, no, "not strictly increasing"
    yield "a safepoint before the code", put(small, table, "Q", TEXT + 236), None, no, "return address outside the code"
    yield "a safepoint past the code", put(small, table + 32, "Q", TEXT + 252), None, no, "return address outside the code"
    yield "a safepoint after no call", put(small, 232, "B", 0x90), None, no, "does not follow a call"
    for name, at in (("table", 4816), ("root table", 4808), ("descriptor", 4840)):
        for value in (0, DATA - 8, DATA + len(small) - first, (1 << 64) - 8, 1 << 63):
            yield "%s at %#x" % (name, value), put(small, first + at, "Q", value), None, no, "outside the data segment"
    for value, want in ((DATA, ok), (DATA + 8, ok), (DATA + 4, no), (DATA - 8, no), (DATA + (1 << 32), no)):
        image = put(grown(small, struct.pack("<QQ", 1, value)), first + 4808, "Q", DATA + len(small) - first)
        yield "a root at %#x" % value, image, None, want, "" if want == ok else "is not an aligned data word"
    for count, want in ((1000000, ok), (1000001, no)):
        image = put(grown(small, struct.pack("<Q", count) + struct.pack("<Q", DATA) * count), first + 4808, "Q", DATA + len(small) - first)
        yield "%d roots" % count, image, None, want, "" if want == ok else "root table outside"
    yield "65536 references", check_work.image(1, 65536, FIXED), None, ok, ""
    yield "65537 references", check_work.image(1, 65537, FIXED), None, no, "record malformed"
    yield "10000000 safepoints", check_work.image(10000000, 1, FIXED), None, ok, "ok: 10000000 safepoints"
    yield "10000001 safepoints", check_work.image(10000001, 1, FIXED), None, no, "safepoint table outside"

    # N10: a load segment, a dynamic section, an interpreter, a note (Helm's kernel image has one), a TLS block.
    for kind in (0, 1, 2, 3, 4, 6, 7, 0x6474E550, 0x6474E552):
        yield "third header of type %#x" % kind, put(small, 176, "I", kind), None, no, "stack header type"

    # N11: the file is made as long as asked by its writer; the data segment fills it.
    for size, want in ((LARGEST, ok), (LARGEST + 1, 2)):
        image = put(put(small, 152, "Q", size - first), 160, "Q", size - first)
        yield "a file of %d bytes" % size, (image, size), None, want, "" if want == ok else "cannot read the executable"

    # N12
    for offset, want in ((-16, ok), (16, ok), (-1048576, ok), (1048576, ok), (8, no), (-8, no), (0, no), (17, no), (-17, no), (20, no),
                         (-1048584, no), (1048584, no), (-(1 << 63), no), ((1 << 63) - 1, no)):
        image, names = with_frame(small, [-24, offset])
        yield "frame offset %d" % offset, image, names, want, "1 function frames" if want == ok else "is neither a parameter nor a slot"
    image, names = with_frame(small, [])
    yield "an empty frame", image, names, ok, "1 function frames"
    for i in range(5):
        yield "prologue byte %d" % i, put(image, FUNCTION + i, "B", image[FUNCTION + i] ^ 1), names, no, "does not begin with the frame prologue"
    yield "a descriptor outside the data", put(image, FUNCTION + 5, "I", 0), names, no, "frame descriptor outside"
    frame, names = with_frame(small, [-16] * 65536)
    yield "65536 frame entries", frame, names, ok, ""
    frame, names = with_frame(small, [-16] * 65537)
    yield "65537 frame entries", frame, names, no, "frame descriptor outside"

    # N13: G09, the map
    place = b"%016x" % (TEXT + FUNCTION)
    yield "a map without a last line feed", image, place + b" f", ok, "1 function frames"
    yield "a map with a routine", image, place + b" f\n%016x rt:x\n" % (TEXT + 232), ok, "1 function frames"
    for name, line in (("no lines", b""), ("routines only", b"%016x rt:x\n" % (TEXT + 232))):
        yield "a map with " + name, image, line, no, "the symbol map names no function"
    for name, line in (("a capital", b"%016X f" % 0xABCDEF), ("fifteen digits", b"%015x f" % 1), ("seventeen digits", b"%017x f" % 1),
                       ("no name", place + b" "), ("no space", place + b"_f"), ("an empty line", b""), ("words", b"this is not a map at all"),
                       ("a number over 63 bits", b"ffffffffffffffff f"), ("the least such", b"8000000000000000 f")):
        yield "a map line with " + name, image, place + b" f\n" + line + b"\n" + place + b" f\n", no, "a line of the symbol map is not"
    yield "a function outside the code", image, b"7fffffffffffffff f\n", no, "does not begin with the frame prologue"


def main(checker, real, real_map):
    launch = [sys.executable, "-I", "-S", str(ROOT / "bin/capstan-launch"), checker]
    fails = []

    with tempfile.TemporaryDirectory(prefix="check-image-") as tmp, ThreadPoolExecutor(os.cpu_count()) as pool:
        def one(number, case):
            name, image, names, want, said = case
            at = Path(tmp) / str(number)
            size = None
            if isinstance(image, tuple):
                image, size = image
            at.write_bytes(image)
            if size is not None:
                os.truncate(at, size)
            command = launch + [str(at)]
            if names is not None:
                at.with_suffix(".map").write_bytes(names)
                command.append(str(at.with_suffix(".map")))
            r = subprocess.run(command, capture_output=True, text=True, timeout=300)
            at.unlink()
            if r.returncode != want or said not in r.stdout or r.stderr or not r.stdout:
                return "%s: want status %d and %r, got %d %r %r" % (name, want, said, r.returncode, r.stdout[:300], r.stderr[:300])
            return None

        r = subprocess.run(launch + [real, real_map], capture_output=True, text=True, timeout=300)
        if r.returncode:
            fails.append("the emitted image: %d %r %r" % (r.returncode, r.stdout, r.stderr))
        jobs = []
        for number, case in enumerate(cases(Path(real).read_bytes())):
            jobs.append(pool.submit(one, number, case))
            if len(case[1]) > 1 << 20:        # a large image: finish it before the next is made
                jobs[-1].result()
        fails += [job.result() for job in jobs if job.result()]
    if fails:
        print("%d of %d\n" % (len(fails), len(jobs)) + "\n".join(fails[:40]))
        return 1
    print("native_check: %d changed images and maps refused or accepted as the contract says" % len(jobs))
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    sys.exit(main(*sys.argv[1:]))
