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
  - every shared object it would load, as the dynamic loader resolves them
    (`LOADER --list FILE`, which maps the objects and runs none of their code), and the
    loader itself, meets the same two DEP conditions.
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


def loader_list(path, interp):
    """The shared objects the dynamic loader would load for path, as absolute paths."""
    try:
        r = subprocess.run([interp, "--list", os.path.abspath(path)], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           env={"PATH": "/usr/bin:/bin"}, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise Refused("the dynamic loader %s cannot list the libraries of %s (%s)" % (interp, path, e))
    if r.returncode != 0:
        raise Refused("the dynamic loader %s cannot list the libraries of %s: %s"
                      % (interp, path, r.stderr.decode(errors="replace").strip()[:300]))
    return parse_loader_list(r.stdout.decode("utf-8", "surrogateescape"), path)


# The lines `LOADER --list FILE` writes (glibc's rtld, as ldd shows them), parsed strictly:
#   NAME => /PATH (0xADDR)     a library the loader found
#   /PATH (0xADDR)             the loader itself, or a library named by path
#   NAME (0xADDR)              the kernel's vDSO, by its name: linux-vdso.so.1, linux-vdso64.so.1
#                              or linux-gate.so.1 (no file; checked at start-up through
#                              AT_SYSINFO_EHDR)
#   (0xADDR)                   the vDSO where the loader has no name for it (seen on GitHub's
#                              Ubuntu runners): at most one such line
# Anything else (a library not found, a relative path, an unknown form) is refused.
_ADDR = r"\(0x[0-9a-fA-F]+\)"
_VDSO_NAMES = ("linux-vdso.so.1", "linux-vdso64.so.1", "linux-gate.so.1")


def parse_loader_list(text, path):
    import re
    libs, unnamed = [], 0
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        m = re.fullmatch(r"(\S+) => (/\S(?:.*\S)?) " + _ADDR, line)
        if m:
            libs.append(m.group(2))
            continue
        m = re.fullmatch(r"(/\S(?:.*\S)?) " + _ADDR, line)
        if m:
            libs.append(m.group(1))
            continue
        m = re.fullmatch(r"(\S+) " + _ADDR, line)
        if m and m.group(1) in _VDSO_NAMES:
            continue
        if re.fullmatch(_ADDR, line):
            unnamed += 1
            if unnamed == 1:
                continue
        raise Refused("the dynamic loader's list of the libraries of %s has a line that cannot be parsed: %r" % (path, line))
    return libs


def self_test():
    """The parser on the forms the loader writes, and on lines it must refuse."""
    good = ("\tlinux-vdso.so.1 (0x00007ffd5e9f1000)\n"
            "\tlibc.so.6 => /lib/x86_64-linux-gnu/libc.so.6 (0x00007f4a3c400000)\n"
            "\t/lib64/ld-linux-x86-64.so.2 (0x00007f4a3c6a1000)\n")
    if parse_loader_list(good, "p") != ["/lib/x86_64-linux-gnu/libc.so.6", "/lib64/ld-linux-x86-64.so.2"]:
        raise AssertionError("the usual list is misread")
    if parse_loader_list("\t(0x00007debe0a2f000)\n\tlibm.so.6 => /usr/lib/libm.so.6 (0x1)\n", "p") != ["/usr/lib/libm.so.6"]:
        raise AssertionError("an unnamed vDSO line is misread")
    bad = ["\tlibfoo.so.1 => not found\n",
           "\tlibfoo.so.1 => libfoo.so.1 (0x1000)\n",
           "\tlibfoo.so.1 (0x1000)\n",
           "\tsomething unexpected\n",
           "\t(0x1000)\n\t(0x2000)\n",
           "\tlinux-vdso.so.1 => (0x1000) extra\n"]
    for text in bad:
        try:
            parse_loader_list(text, "p")
        except Refused:
            continue
        raise AssertionError("accepted %r" % text)
    return "aslr_dep_check: the loader's list parser accepts the vDSO, library and loader lines and refuses %d malformed lists" % len(bad)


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
        objects = [interp] + loader_list(path, interp)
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
