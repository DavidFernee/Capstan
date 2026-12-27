"""Every direct call and jump in a native executable goes to an instruction (I06 N03).

    rel32_boundaries.py EMITTED-IMAGE...

The compiler writes calls and jumps as 32-bit distances and patches them when the code is complete.
Here objdump, which shares nothing with the compiler, decodes the whole code segment from its first
byte, and every call and jump must go to the start of an instruction that objdump found. The code of
these images holds no data, so reading it from end to end is sound; an instruction that cannot be
decoded is reported too. Last, one call is moved past its function's one-byte `push rbp` and one byte
into the next instruction: the check must report it.
"""

import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

LINE = re.compile(r"^\s*([0-9a-f]+):\t(\S+)(?:\s+(?:0x)?([0-9a-f]+)$)?")


def faults(code, base):
    """The number of calls and jumps decoded, the faults, and the field of one five-byte call."""
    with tempfile.TemporaryDirectory(prefix="capstan-rel32-") as directory:
        raw = Path(directory) / "code"
        raw.write_bytes(code)
        listing = subprocess.run(
            ["objdump", "-D", "-b", "binary", "-m", "i386:x86-64", "--no-show-raw-insn",
             f"--adjust-vma={base:#x}", str(raw)],
            check=True, capture_output=True, text=True).stdout
    starts, branches, found, call = set(), [], [], None
    for line in listing.splitlines():
        match = LINE.match(line)
        if not match:
            continue
        at, name, target = int(match[1], 16), match[2], match[3]
        starts.add(at)
        if name == "(bad)":
            found.append(f"{at:#x} is no instruction")
        if target and (name.startswith("j") or name == "call"):
            branches.append((at, int(target, 16)))
            if name == "call" and code[at - base] == 0xE8:
                call = at - base + 1
    found += [f"{at:#x} goes to {to:#x}, inside an instruction or outside the code"
              for at, to in branches if to not in starts]
    return len(branches), found, call


def main(images):
    total = 0
    for name in images:
        image = Path(name).read_bytes()
        offset, address = struct.unpack_from("<QQ", image, 64 + 8)
        size, = struct.unpack_from("<Q", image, 64 + 32)
        entry, = struct.unpack_from("<Q", image, 24)
        # The code follows the headers, inside the first segment.
        start = 64 + 56 * struct.unpack_from("<H", image, 56)[0]
        if offset != 0 or not address + start <= entry < address + size:
            sys.exit(f"{name}: not the layout expected")
        code = bytearray(image[start:size])
        count, found, call = faults(code, address + start)
        if found or count < 10 or call is None:
            sys.exit(f"{name}: {count} calls and jumps; " + "; ".join(found[:5]))
        total += count
    target, = struct.unpack_from("<i", code, call)
    struct.pack_into("<i", code, call, target + 2)
    if len(faults(code, address + start)[1]) != 1:
        sys.exit("a call moved into an instruction was not reported")
    print(f"rel32: all {total} direct calls and jumps in {len(images)} executables go to an instruction")


if __name__ == "__main__":
    main(sys.argv[1:])
