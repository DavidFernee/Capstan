#!/usr/bin/env python3
"""Tests the work limit of tools/native_check.cap (I06 gap G11) and its data minimum (G12).

    check_work.py NATIVE-CHECK

The images are made here, field by field: every check but the one under test holds. One record of
65,536 stack positions is named by many safepoints, so a small file asks for any amount of work.
"""
import re
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEXT, DATA = 0x400000, 0x10000000


def constant(path, name):
    return int(re.search(r"^const int %s = (\d+);" % name, (ROOT / path).read_text(), re.M)[1])


def image(safepoints, positions, fixed, position=0):
    code = b"\xe8" * (safepoints + 16)
    text = 232 + len(code)
    table = fixed
    record = table + 16 * safepoints
    roots = record + 8 + 8 * positions
    data = bytearray(fixed)
    for i in range(safepoints):
        data += struct.pack("<QQ", TEXT + 232 + 5 + i, DATA + record)
    data += struct.pack("<Q", positions) + struct.pack("<Q", position) * positions + bytes(24)
    for offset, value in ((4808, DATA + roots), (4816, DATA + table), (4824, safepoints), (4840, DATA + roots + 8)):
        struct.pack_into("<Q", data, offset, value)
    at = (text + 4095) // 4096 * 4096
    header = struct.pack("<4sBBB9xHHIQQQIHHHHHH", b"\x7fELF", 2, 1, 1, 2, 62, 1, TEXT + 232, 64, 0, 0, 64, 56, 3, 64, 0, 0)
    header += struct.pack("<IIQQQQQQ", 1, 5, 0, TEXT, TEXT, text, text, 4096)
    header += struct.pack("<IIQQQQQQ", 1, 6, at, DATA, DATA, len(data), len(data), 4096)
    header += struct.pack("<IIQQQQQQ", 0x6474E551, 6, 0, 0, 0, 0, 0, 4096)
    return (header + code).ljust(at, b"\0") + data


def main():
    limit = constant("tools/native_check.cap", "MAX_WORK")
    fixed = constant("tools/native_check.cap", "DATA_FIXED")
    fails = []
    launch = [sys.executable, "-I", "-S", str(ROOT / "bin/capstan-launch")]
    if fixed != constant("compiler/native.cap", "ND_FIXED_END"):
        fails.append("the validator's data minimum is not the emitter's fixed area")
    per = 65536 + 1 + 2                       # one safepoint's words: its table entry and the record
    most = (limit - 1) // per
    slowest = 0
    with tempfile.TemporaryDirectory(prefix="check-work-") as tmp:
        for label, count, positions, position, size, want in (
                ("a small image", 3, 4, 0, fixed, (0, "ok: 3 safepoints, 0 function frames, 22 words read")),
                ("the most work allowed", most, 65536, 0, fixed, (0, "ok: %d safepoints, 0 function frames, %d words read" % (most, most * per + 1))),
                ("one safepoint more", most + 1, 65536, 0, fixed, (1, "take more work to check than the limit")),
                ("far more", 500000, 65536, 0, fixed, (1, "take more work to check than the limit")),
                ("millions of errors", 100, 65536, 65537, fixed, (1, "stack position out of range")),
                ("data shorter than the fixed area", 3, 4, 0, fixed - 200, (1, "data segment outside the file or too small"))):
            path = Path(tmp) / "image"
            path.write_bytes(image(count, positions, size, position))
            began = time.monotonic()
            got = subprocess.run(launch + [sys.argv[1], str(path)], capture_output=True, text=True, timeout=120)
            slowest = max(slowest, time.monotonic() - began)
            if got.returncode != want[0] or want[1] not in got.stdout or got.stdout.count("\n") > 20:
                fails.append("%s: want %r, got %d %r %r" % (label, want, got.returncode, got.stdout[:300], got.stderr[:200]))
    if fails:
        print("\n".join(fails))
        return 1
    print("native_check stops at %d words, the longest check took %.1f s" % (limit, slowest))
    return 0


if __name__ == "__main__":
    sys.exit(main())
