"""Refuse an executable, or a library it would load, that lacks ASLR or DEP.

Decisions 4 and 5 of 15 December 2026 (docs/architecture/DECISIONS-2026-12-15.md): "Capstan
cannot run without ASLR or DEP, nor any compiled programs", and "a library that has DEP
disabled can never be called by a Capstan executable". bin/capstan runs this on every
executable it links, before the executable is put where it was asked for or run; the program
itself checks again at start-up (runtime/capstan_platform.h, lib/native/rt.cap).

  python3 -I -S tools/aslr_dep_check.py [--native] FILE

ELF (Linux):
  - the file is position-independent: ET_DYN. With --native, the executable written by the
    native backend, which is static and not yet position-independent (see
    docs/NATIVE-BACKEND.md, "ASLR and DEP"): ET_EXEC is accepted, but it must have no
    PT_INTERP and no PT_DYNAMIC, so it loads nothing;
  - it has a PT_GNU_STACK without PF_X (a missing one means an executable stack to the
    loader) and no PT_LOAD both writable and executable;
  - every shared object it could load, and the loader itself, meets the same two DEP conditions. The libraries are found from
    the DT_NEEDED entries of the executable and, transitively, of each library, checking every
    file the loader could choose (needed_libraries), without running the loader or reading its
    text.
Mach-O (macOS):
  - the file is a 64-bit Mach-O executable with MH_PIE and without MH_ALLOW_STACK_EXECUTION,
    and no segment's initial or maximum protection is both writable and executable;
  - every library it names (LC_LOAD_DYLIB and its kin) that exists as a file meets the same
    DEP conditions. System libraries on macOS 11 and later exist only in the dyld shared
    cache, not as files; those are checked when the program starts.

Anything that cannot be read or parsed is refused (fail closed). Exit status 0 and no output
when the file passes; otherwise one line per finding on standard error and status 1.
"""
import os, struct, subprocess, sys

PT_LOAD, PT_DYNAMIC, PT_INTERP, PT_GNU_STACK = 1, 2, 3, 0x6474E551
PF_X, PF_W = 1, 2
ET_EXEC, ET_DYN = 2, 3

MH_MAGIC_64, FAT_MAGIC, FAT_MAGIC_64 = 0xFEEDFACF, 0xCAFEBABE, 0xCAFEBABF
MH_EXECUTE, MH_DYLIB = 2, 6
MH_PIE, MH_ALLOW_STACK_EXECUTION = 0x200000, 0x20000
LC_SEGMENT_64 = 0x19
LC_LOAD_DYLIB, LC_LOAD_WEAK_DYLIB, LC_REEXPORT_DYLIB, LC_LAZY_LOAD_DYLIB, LC_LOAD_UPWARD_DYLIB = (
    0xC, 0x80000018, 0x8000001F, 0x20, 0x80000023)
VM_PROT_WRITE, VM_PROT_EXECUTE = 2, 4


class Refused(Exception):
    pass


def read(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError as e:
        raise Refused("%s cannot be read (%s)" % (path, e.strerror))


def elf_phdrs(path, data):
    if len(data) < 64 or data[:4] != b"\x7fELF":
        raise Refused("%s is not an ELF file" % path)
    if data[4] != 2 or data[5] != 1:
        raise Refused("%s is not a 64-bit little-endian ELF file" % path)
    e_type, = struct.unpack_from("<H", data, 16)
    phoff, = struct.unpack_from("<Q", data, 32)
    phentsize, phnum = struct.unpack_from("<HH", data, 54)
    if phentsize != 56 or phnum == 0 or phoff + phnum * 56 > len(data):
        raise Refused("%s has program headers that cannot be parsed" % path)
    phdrs = []
    for i in range(phnum):
        p_type, p_flags = struct.unpack_from("<II", data, phoff + i * 56)
        phdrs.append((p_type, p_flags))
    return e_type, phdrs


def elf_dep(path, phdrs, what):
    """The DEP conditions for one ELF object."""
    found = []
    stacks = [f for t, f in phdrs if t == PT_GNU_STACK]
    if not stacks:
        found.append("%s %s has no PT_GNU_STACK, which the loader reads as a request for an executable stack" % (what, path))
    elif any(f & PF_X for f in stacks):
        found.append("%s %s asks for an executable stack (PT_GNU_STACK with PF_X)" % (what, path))
    if any(t == PT_LOAD and f & PF_W and f & PF_X for t, f in phdrs):
        found.append("%s %s has a segment that is both writable and executable" % (what, path))
    return found


def elf_interp(data, path):
    e_type, = struct.unpack_from("<H", data, 16)
    phoff, = struct.unpack_from("<Q", data, 32)
    phnum, = struct.unpack_from("<H", data, 56)
    for i in range(phnum):
        at = phoff + i * 56
        p_type, = struct.unpack_from("<I", data, at)
        if p_type == PT_INTERP:
            off, = struct.unpack_from("<Q", data, at + 8)
            size, = struct.unpack_from("<Q", data, at + 32)
            if off + size > len(data) or size == 0:
                raise Refused("%s has a PT_INTERP that cannot be parsed" % path)
            return data[off:off + size].rstrip(b"\0").decode("utf-8", "surrogateescape")
    return None


# The libraries an executable would load, found without running the loader and without reading
# any text it writes (review of #1161: a library path holding a newline could forge a line of
# `ld.so --list`, and GitHub's runners print an unexplained unnamed line). For every DT_NEEDED
# name of the executable and, transitively, of each library found, every file the loader could
# choose is checked: the name itself if it holds a slash; otherwise that name in each directory
# of the requesting object's DT_RPATH (with its loaders' DT_RPATH) or DT_RUNPATH ($ORIGIN
# expanded), every /etc/ld.so.cache entry for it, and the system directories with their
# glibc-hwcaps subdirectories. Libraries in /etc/ld.so.preload are checked too. A name that
# holds a control character, a name no candidate answers, an unknown $-token and an unreadable
# cache are refused. Checking every candidate, not only the one the loader picks, can only
# refuse more; the program checks what was actually loaded again when it starts.
_SYSTEM_DIRS = ("/lib/x86_64-linux-gnu", "/usr/lib/x86_64-linux-gnu", "/lib/aarch64-linux-gnu",
                "/usr/lib/aarch64-linux-gnu", "/lib64", "/usr/lib64", "/lib", "/usr/lib")
_HWCAPS = ("x86-64-v2", "x86-64-v3", "x86-64-v4")


def _control(text):
    return any(ord(c) < 32 or ord(c) == 127 for c in text)


def elf_dynamic(path, data):
    """(DT_NEEDED names, DT_RPATH entries, DT_RUNPATH entries) of an ELF file."""
    phoff, = struct.unpack_from("<Q", data, 32)
    phnum, = struct.unpack_from("<H", data, 56)
    loads, dyn = [], None
    for i in range(phnum):
        at = phoff + i * 56
        p_type, _, p_offset, p_vaddr, _, p_filesz = struct.unpack_from("<IIQQQQ", data, at)
        if p_type == PT_LOAD:
            loads.append((p_vaddr, p_offset, p_filesz))
        elif p_type == PT_DYNAMIC:
            dyn = (p_offset, p_filesz)
    if dyn is None:
        return [], [], []
    off, size = dyn
    if off + size > len(data):
        raise Refused("%s has a PT_DYNAMIC outside the file" % path)
    needed, rpath, runpath, strtab, strsz = [], [], [], None, None
    for at in range(off, off + size - 15, 16):
        tag, val = struct.unpack_from("<qQ", data, at)
        if tag == 0:
            break
        if tag == 1:
            needed.append(val)
        elif tag == 15:
            rpath.append(val)
        elif tag == 29:
            runpath.append(val)
        elif tag == 5:
            strtab = val
        elif tag == 10:
            strsz = val
    if not (needed or rpath or runpath):
        return [], [], []
    if strtab is None or strsz is None:
        raise Refused("%s has dynamic entries but no string table" % path)
    base = None
    for vaddr, offset, filesz in loads:
        if vaddr <= strtab < vaddr + filesz:
            base = offset + (strtab - vaddr)
    if base is None or base + strsz > len(data):
        raise Refused("%s has a string table outside its loaded segments" % path)

    def text(k):
        if k >= strsz:
            raise Refused("%s has a dynamic entry outside its string table" % path)
        end = data.index(b"\0", base + k, base + strsz)
        t = data[base + k:end].decode("utf-8", "surrogateescape")
        if _control(t):
            raise Refused("%s names a library or a search path with a control character: %r" % (path, t))
        return t
    names = [text(k) for k in needed]
    if any(not n for n in names):
        raise Refused("%s has a DT_NEEDED entry with an empty name" % path)
    return names, [t for k in rpath for t in text(k).split(":")], [t for k in runpath for t in text(k).split(":")]


def _expand(entry, obj):
    origin = os.path.dirname(os.path.realpath(obj))
    out = entry.replace("${ORIGIN}", origin).replace("$ORIGIN", origin)
    if "$" in out:
        raise Refused("%s has a search path with a token the check does not expand: %r" % (obj, entry))
    return out or "."


def ld_cache(path="/etc/ld.so.cache"):
    """name -> [paths] from glibc's cache (format glibc-ld.so.cache1.1); {} if there is none."""
    if not os.path.exists(path):
        return {}
    data = read(path)
    magic = b"glibc-ld.so.cache1.1"
    start = data.find(magic)
    if start < 0:
        raise Refused("%s is not in a format the check reads" % path)
    nlibs, _ = struct.unpack_from("<II", data, start + 20)
    first = start + 48
    if first + nlibs * 24 > len(data):
        raise Refused("%s cannot be parsed" % path)

    def string(off):
        at = start + off
        if not start <= at < len(data):
            raise Refused("%s cannot be parsed" % path)
        return data[at:data.index(b"\0", at)].decode("utf-8", "surrogateescape")
    cache = {}
    for k in range(nlibs):
        _, key, value = struct.unpack_from("<iII", data, first + 24 * k)
        cache.setdefault(string(key), []).append(string(value))
    return cache


def _same_kind(data, exe_data):
    return data[:4] == b"\x7fELF" and data[4] == exe_data[4] and data[18:20] == exe_data[18:20]


def needed_libraries(exe, exe_data):
    """Every file the loader could load for exe, its interpreter excluded."""
    cache = ld_cache()
    found, queue, seen = [], [], set()
    names, rpath, runpath = elf_dynamic(exe, exe_data)
    exe_rpath = [] if runpath else [_expand(e, exe) for e in rpath]
    queue = [(n, exe, rpath, runpath) for n in names]
    if os.path.exists("/etc/ld.so.preload"):
        for n in read("/etc/ld.so.preload").decode("utf-8", "surrogateescape").split():
            queue.append((n, exe, [], []))
    while queue:
        name, obj, o_rpath, o_runpath = queue.pop(0)
        if (name, obj) in seen:
            continue
        seen.add((name, obj))
        if "/" in name:
            candidates = [name if name.startswith("/") else os.path.join(os.path.dirname(obj), name)]
        else:
            dirs = []
            if not o_runpath:
                dirs += [_expand(e, obj) for e in o_rpath] + exe_rpath
            dirs += [_expand(e, obj) for e in o_runpath]
            for d in _SYSTEM_DIRS:
                dirs += [os.path.join(d, "glibc-hwcaps", h) for h in _HWCAPS] + [d]
            candidates = [os.path.join(d, name) for d in dirs] + cache.get(name, [])
        hits = []
        for c in candidates:
            if not os.path.isfile(c):
                continue
            data = read(c)
            if not _same_kind(data, exe_data):
                continue
            real = os.path.realpath(c)
            hits.append(c)
            if real in {os.path.realpath(f) for f in found}:
                continue
            found.append(c)
            n2, r2, u2 = elf_dynamic(c, data)
            queue += [(n, c, r2, u2) for n in n2]
        if not hits:
            raise Refused("%s needs %s, which is not found where the loader would look" % (exe, name))
    return found


def self_test():
    """The resolver refuses what it cannot check: a DT_NEEDED name or search path with a control
    character (the decoy of the review of #1161), and reads the system's loader cache."""
    import tempfile
    cache = ld_cache()
    if os.path.exists("/etc/ld.so.cache") and not cache:
        raise AssertionError("the loader cache was read as empty")
    refused = 0
    for bad in ("libq.so (0x1)\n\tlinux-vdso.so.1", "lib\x01.so", "lib\x7f.so"):
        strtab = b"\0" + bad.encode() + b"\0"
        # A minimal ELF64: one PT_LOAD over the whole file, one PT_DYNAMIC with DT_NEEDED,
        # DT_STRTAB and DT_STRSZ.
        ph_off, dyn_off, str_off = 64, 64 + 2 * 56, 64 + 2 * 56 + 4 * 16
        total = str_off + len(strtab)
        data = bytearray(total)
        data[:4] = b"\x7fELF"
        data[4], data[5] = 2, 1
        struct.pack_into("<HH", data, 16, ET_DYN, 62)
        struct.pack_into("<Q", data, 32, ph_off)
        struct.pack_into("<HH", data, 54, 56, 2)
        struct.pack_into("<IIQQQQQQ", data, ph_off, PT_LOAD, 5, 0, 0, 0, total, total, 4096)
        struct.pack_into("<IIQQQQQQ", data, ph_off + 56, PT_DYNAMIC, 6, dyn_off, dyn_off, dyn_off, 64, 64, 8)
        struct.pack_into("<qQqQqQqQ", data, dyn_off, 1, 1, 5, str_off, 10, len(strtab), 0, 0)
        data[str_off:] = strtab
        try:
            elf_dynamic("t", bytes(data))
        except Refused:
            refused += 1
            continue
        raise AssertionError("accepted a DT_NEEDED name %r" % bad)
    return ("aslr_dep_check: the library resolver reads the loader cache (%d names) and refuses %d DT_NEEDED "
            "names with a control character" % (len(cache), refused))


def check_elf(path, data, native):
    found = []
    e_type, phdrs = elf_phdrs(path, data)
    types = {t for t, _ in phdrs}
    if native:
        if e_type not in (ET_EXEC, ET_DYN):
            found.append("%s is not an executable" % path)
        if PT_INTERP in types or PT_DYNAMIC in types:
            found.append("%s is a native executable that would load libraries" % path)
    elif e_type != ET_DYN:
        found.append("%s is not position-independent (ELF type %s, not ET_DYN): it would not be randomised"
                     % (path, "ET_EXEC" if e_type == ET_EXEC else e_type))
    found += elf_dep(path, phdrs, "the executable")
    interp = None if native else elf_interp(data, path)
    if interp:
        objects = [interp] + needed_libraries(path, data)
        seen = set()
        for lib in objects:
            real = os.path.realpath(lib)
            if real in seen:
                continue
            seen.add(real)
            lib_data = read(lib)
            _, lib_phdrs = elf_phdrs(lib, lib_data)
            found += elf_dep(lib, lib_phdrs, "the library")
    return found


def macho_commands(path, data):
    if len(data) < 32:
        raise Refused("%s is not a Mach-O file" % path)
    magic, = struct.unpack_from("<I", data, 0)
    if magic != MH_MAGIC_64:
        if struct.unpack_from(">I", data, 0)[0] in (FAT_MAGIC, FAT_MAGIC_64):
            raise Refused("%s is a universal (fat) file; the driver links one architecture" % path)
        raise Refused("%s is not a 64-bit Mach-O file" % path)
    _, _, filetype, ncmds, sizeofcmds, flags, _ = struct.unpack_from("<iiIIIII", data, 4)
    cmds, at = [], 32
    for _ in range(ncmds):
        if at + 8 > len(data):
            raise Refused("%s has load commands that cannot be parsed" % path)
        cmd, size = struct.unpack_from("<II", data, at)
        if size < 8 or at + size > len(data):
            raise Refused("%s has load commands that cannot be parsed" % path)
        cmds.append((cmd, data[at:at + size]))
        at += size
    return filetype, flags, cmds


def macho_dep(path, flags, cmds, what):
    found = []
    if flags & MH_ALLOW_STACK_EXECUTION:
        found.append("%s %s asks for an executable stack (MH_ALLOW_STACK_EXECUTION)" % (what, path))
    for cmd, body in cmds:
        if cmd == LC_SEGMENT_64 and len(body) >= 72:
            name = body[8:24].rstrip(b"\0").decode(errors="replace")
            maxprot, initprot = struct.unpack_from("<ii", body, 56)
            wx = VM_PROT_WRITE | VM_PROT_EXECUTE
            if initprot & wx == wx or maxprot & wx == wx:
                found.append("%s %s has a segment (%s) that may be both writable and executable" % (what, path, name))
    return found


def check_macho(path, data):
    found = []
    filetype, flags, cmds = macho_commands(path, data)
    if filetype != MH_EXECUTE:
        found.append("%s is not a Mach-O executable" % path)
    if not flags & MH_PIE:
        found.append("%s is not position-independent (no MH_PIE): it would not be randomised" % path)
    found += macho_dep(path, flags, cmds, "the executable")
    for cmd, body in cmds:
        if cmd in (LC_LOAD_DYLIB, LC_LOAD_WEAK_DYLIB, LC_REEXPORT_DYLIB, LC_LAZY_LOAD_DYLIB, LC_LOAD_UPWARD_DYLIB):
            off, = struct.unpack_from("<I", body, 8)
            name = body[off:].split(b"\0", 1)[0].decode("utf-8", "surrogateescape")
            if name.startswith("@"):
                found.append("%s names a library relative to itself (%s), which cannot be checked" % (path, name))
                continue
            if not os.path.exists(name):
                continue          # in the dyld shared cache: checked by the program at start-up
            lib_data = read(name)
            try:
                _, lib_flags, lib_cmds = macho_commands(name, lib_data)
            except Refused as e:
                found.append(str(e))
                continue
            found += macho_dep(name, lib_flags, lib_cmds, "the library")
    return found


def main(argv):
    native = False
    if argv == ["--self-test"]:
        print(self_test())
        return 0
    if argv and argv[0] == "--native":
        native, argv = True, argv[1:]
    if len(argv) != 1:
        print("usage: aslr_dep_check.py [--native] FILE", file=sys.stderr)
        return 2
    path = argv[0]
    try:
        data = read(path)
        if data[:4] == b"\x7fELF":
            found = check_elf(path, data, native)
        elif native:
            found = ["%s is not an ELF file" % path]
        else:
            found = check_macho(path, data)
    except Refused as e:
        found = [str(e)]
    for f in found:
        print("capstan: refusing the executable: %s [ASLR and DEP are mandatory: decisions 4 and 5 of 15 December 2026]" % f,
              file=sys.stderr)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
