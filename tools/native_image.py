"""Is FILE an executable written by Capstan's native backend (`capstan native --x64`)?

  python3 -I -S tools/native_image.py FILE      status 0 if it is, 1 (with the reason) if not

`capstan debug` and `capstan profile` start a ready-built ET_EXEC file only if it is one, and
only then check it with tools/aslr_dep_check.py --native, which accepts ET_EXEC; anything else
is checked as a C-backend executable (static-pie), so a C program linked `-static -no-pie` is
refused before it starts rather than only by its own start-up check.

The native backend's image is recognised positively, by the exact layout compiler/native.cap
writes (until native executables become position-independent, decision 10): a 64-bit
little-endian x86-64 ET_EXEC with no section headers, exactly three program headers right after
the ELF header (a read-and-execute PT_LOAD of the image from offset 0 at 0x400000, a read-write
PT_LOAD at 0x10000000, and a read-write PT_GNU_STACK) and its entry point just past them, at
0x4000e8. tests/tools/debug_profile.py checks that a native executable passes and a
`-static -no-pie` C program does not.
"""
import struct
import sys

PT_LOAD, PT_GNU_STACK = 1, 0x6474E551
PF_X, PF_W, PF_R = 1, 2, 4


def why_not(data):
    if len(data) < 64 + 3 * 56 or data[:4] != b"\x7fELF" or data[4] != 2 or data[5] != 1:
        return "not a 64-bit little-endian ELF file"
    e_type, e_machine = struct.unpack_from("<HH", data, 16)
    e_entry, e_phoff, e_shoff = struct.unpack_from("<QQQ", data, 24)
    e_phentsize, e_phnum, e_shentsize, e_shnum = struct.unpack_from("<HHHH", data, 54)
    if e_type != 2 or e_machine != 62:
        return "not an x86-64 ET_EXEC file"
    if e_shoff != 0 or e_shnum != 0:
        return "it has section headers"
    if e_phoff != 64 or e_phentsize != 56 or e_phnum != 3:
        return "its program headers are not the native backend's three"
    if e_entry != 0x400000 + 64 + 3 * 56:
        return "its entry point is not just past its program headers"
    want = ((PT_LOAD, PF_R | PF_X, 0, 0x400000), (PT_LOAD, PF_R | PF_W, None, 0x10000000), (PT_GNU_STACK, PF_R | PF_W, 0, 0))
    for i, (p_type, p_flags, p_offset, p_vaddr) in enumerate(want):
        t, f, off, va = struct.unpack_from("<IIQQ", data, 64 + i * 56)
        if t != p_type or f != p_flags or va != p_vaddr or (p_offset is not None and off != p_offset):
            return "program header %d is not the native backend's" % i
    return None


def main(argv):
    if len(argv) != 1:
        print("usage: native_image.py FILE", file=sys.stderr)
        return 2
    try:
        with open(argv[0], "rb") as f:
            data = f.read(4096)
    except OSError as e:
        print("%s cannot be read (%s)" % (argv[0], e.strerror), file=sys.stderr)
        return 1
    reason = why_not(data)
    if reason:
        print("%s is not a Capstan native executable: %s" % (argv[0], reason), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
