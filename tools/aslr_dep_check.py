"""Refuse an executable, or a library it would load, that lacks ASLR or DEP.

Decisions 4 and 5 of 15 December 2026 (docs/architecture/DECISIONS-2026-12-15.md): "Capstan
cannot run without ASLR or DEP, nor any compiled programs", and "a library that has DEP
disabled can never be called by a Capstan executable". bin/capstan runs this on every
executable it links, before the executable is put where it was asked for or run; the program
itself checks again at start-up (runtime/capstan_platform.h, lib/native/rt.cap).

  python3 -I -S tools/aslr_dep_check.py [--native | --ccam | --debug-build] FILE

ELF (Linux):
  - the file is static-pie: ET_DYN with a PT_DYNAMIC whose DT_FLAGS_1 has DF_1_PIE, and no
    PT_INTERP and no DT_NEEDED, so no dynamic loader starts it and no library is loaded into it
    (decision 9: nothing, LD_PRELOAD and LD_AUDIT included, runs before its start-up check). With
    --native, the executable written by the native backend, which is static and not yet
    position-independent (spec Annex E.1.2): ET_EXEC is accepted, but it must have no PT_INTERP
    and no PT_DYNAMIC. With --ccam, an executable of the CCAM routes (`capstan native` without
    --x64, and --direct): as --native, and its entry point must be the ASLR and DEP start-up
    check of runtime/capstan_startup_x64.s (decision 17; tools/ccam_startup.py verify);
  - it has a PT_GNU_STACK without PF_X (a missing one means an executable stack to the
    loader) and no PT_LOAD both writable and executable.
Mach-O (macOS):
  - the file is a 64-bit Mach-O executable with MH_PIE and without MH_ALLOW_STACK_EXECUTION,
    no segment's initial or maximum protection is both writable and executable, and its code
    signature has the hardened-runtime flag (CS_RUNTIME, `codesign -o runtime`), under which
    dyld ignores DYLD_INSERT_LIBRARIES (decision 9);
  - its code signature grants no entitlement: an entitlement can switch protections of the
    hardened runtime off again (com.apple.security.cs.allow-unsigned-executable-memory,
    cs.disable-executable-page-protection, cs.allow-dyld-environment-variables with
    cs.disable-library-validation, ...). The one exception is
    com.apple.security.get-task-allow, which lets a debugger attach, and only with
    --debug-build: bin/capstan passes that for the build `capstan debug` makes on macOS, and
    for nothing else (decision 15). Both the XML and the DER entitlement blobs are read; one
    that cannot be read is refused;
  - every library it names (LC_LOAD_DYLIB and its kin) that exists as a file meets the same
    DEP conditions. System libraries on macOS 11 and later exist only in the dyld shared
    cache, not as files; those are checked when the program starts.
Every refusal says how to fix it (decision 12).

Anything that cannot be read or parsed is refused (fail closed). Exit status 0 and no output
when the file passes; otherwise one line per finding on standard error and status 1.
"""
import os, struct, sys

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
LC_CODE_SIGNATURE = 0x1D
CS_RUNTIME = 0x10000
CSSLOT_ENTITLEMENTS, CSSLOT_DER_ENTITLEMENTS = 5, 7
GET_TASK_ALLOW = "com.apple.security.get-task-allow"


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
        found.append("%s %s has no PT_GNU_STACK, which the loader reads as a request for an executable stack; "
                     "to fix it, link it with -Wl,-z,noexecstack" % (what, path))
    elif any(f & PF_X for f in stacks):
        found.append("%s %s asks for an executable stack (PT_GNU_STACK with PF_X); to fix it, link it without "
                     "-z execstack" % (what, path))
    if any(t == PT_LOAD and f & PF_W and f & PF_X for t, f in phdrs):
        found.append("%s %s has a segment that is both writable and executable; to fix it, link it without "
                     "-N, --omagic or a linker script that merges code and data" % (what, path))
    return found


DF_1_PIE = 0x08000000
DT_NEEDED, DT_FLAGS_1 = 1, 0x6FFFFFFB


def elf_dynamic(path, data):
    """(number of DT_NEEDED entries, DT_FLAGS_1) of an ELF file; (0, 0) without PT_DYNAMIC."""
    phoff, = struct.unpack_from("<Q", data, 32)
    phnum, = struct.unpack_from("<H", data, 56)
    dyn = None
    for i in range(phnum):
        at = phoff + i * 56
        p_type, _, p_offset, _, _, p_filesz = struct.unpack_from("<IIQQQQ", data, at)
        if p_type == PT_DYNAMIC:
            dyn = (p_offset, p_filesz)
    if dyn is None:
        return 0, 0
    off, size = dyn
    if off + size > len(data):
        raise Refused("%s has a PT_DYNAMIC outside the file" % path)
    needed, flags1 = 0, 0
    for at in range(off, off + size - 15, 16):
        tag, val = struct.unpack_from("<qQ", data, at)
        if tag == 0:
            break
        if tag == DT_NEEDED:
            needed += 1
        elif tag == DT_FLAGS_1:
            flags1 = val
    return needed, flags1


def self_test():
    """The checks of an ELF executable's linking and of a Mach-O code signature, on files built
    here: a static-pie executable passes; one with PT_INTERP, with DT_NEEDED, or without
    DF_1_PIE is refused; a code signature without the hardened-runtime flag, in its primary
    code directory or in any alternate one, is refused."""
    def elf(interp, needed, flags1):
        ph_off, dyn_off = 64, 64 + 4 * 56
        total = dyn_off + 4 * 16
        data = bytearray(total)
        data[:4] = b"\x7fELF"
        data[4], data[5] = 2, 1
        struct.pack_into("<HH", data, 16, ET_DYN, 62)
        struct.pack_into("<Q", data, 32, ph_off)
        struct.pack_into("<HH", data, 54, 56, 4)
        struct.pack_into("<IIQQQQQQ", data, ph_off, PT_LOAD, 5, 0, 0, 0, total, total, 4096)
        struct.pack_into("<IIQQQQQQ", data, ph_off + 56, PT_DYNAMIC, 6, dyn_off, dyn_off, dyn_off, 64, 64, 8)
        struct.pack_into("<IIQQQQQQ", data, ph_off + 112, PT_GNU_STACK, 6, 0, 0, 0, 0, 0, 16)
        struct.pack_into("<IIQQQQQQ", data, ph_off + 168, PT_INTERP if interp else 0, 4, 0, 0, 0, 1, 1, 1)
        dyn = [(DT_FLAGS_1, flags1)] + ([(DT_NEEDED, 1)] if needed else []) + [(0, 0)]
        for k, (t, v) in enumerate(dyn):
            struct.pack_into("<qQ", data, dyn_off + 16 * k, t, v)
        return bytes(data)
    cases = [(elf(False, False, DF_1_PIE), 0), (elf(True, False, DF_1_PIE), 1), (elf(False, True, DF_1_PIE), 1),
             (elf(False, False, 0), 1)]
    for data, refusals in cases:
        found = check_elf("t", data, False)
        if bool(found) != bool(refusals):
            raise AssertionError("an ELF case gave %r" % found)

    def signature(*directories):
        """A SuperBlob with a CodeDirectory for each (slot, flags)."""
        head = 12 + 8 * len(directories)
        index, body = b"", b""
        for slot, flags in directories:
            cd = bytearray(44)
            struct.pack_into(">IIII", cd, 0, 0xFADE0C02, len(cd), 0x20400, flags)
            index += struct.pack(">II", slot, head + len(body))
            body += bytes(cd)
        return struct.pack(">III", 0xFADE0CC0, head + len(body), len(directories)) + index + body
    if not macho_hardened(signature((0, CS_RUNTIME)), "t") or macho_hardened(signature((0, 0)), "t"):
        raise AssertionError("the hardened-runtime flag is misread")
    if not macho_hardened(signature((0, CS_RUNTIME), (0x1000, CS_RUNTIME)), "t"):
        raise AssertionError("an alternate code directory with the flag is refused")
    if macho_hardened(signature((0, CS_RUNTIME), (0x1000, 0)), "t") or macho_hardened(signature((0, CS_RUNTIME), (0x1004, 0)), "t"):
        raise AssertionError("an alternate code directory without the hardened-runtime flag is accepted")
    try:
        macho_hardened(signature((0x1000, CS_RUNTIME)), "t")
        raise AssertionError("a code signature without the primary code directory is accepted")
    except Refused:
        pass
    def entitled(xml_keys, der_keys):
        """A SuperBlob with a hardened code directory and XML and DER entitlement blobs."""
        import plistlib
        blobs = [(0, struct.pack(">IIII", 0xFADE0C02, 44, 0x20400, CS_RUNTIME) + bytes(28))]
        if xml_keys is not None:
            x = plistlib.dumps({k: True for k in xml_keys}, fmt=plistlib.FMT_XML)
            blobs.append((CSSLOT_ENTITLEMENTS, struct.pack(">II", 0xFADE7171, 8 + len(x)) + x))
        if der_keys is not None:
            pairs = b"".join(b"\x30" + bytes([len(kb) + 5]) + b"\x0c" + bytes([len(kb)]) + kb + b"\x01\x01\xff"
                             for kb in (k.encode() for k in der_keys))
            der = b"\x70" + bytes([len(pairs) + 5]) + b"\x02\x01\x01" + b"\xb0" + bytes([len(pairs)]) + pairs
            blobs.append((CSSLOT_DER_ENTITLEMENTS, struct.pack(">II", 0xFADE7172, 8 + len(der)) + der))
        head = 12 + 8 * len(blobs)
        index, body = b"", b""
        for slot, b in blobs:
            index += struct.pack(">II", slot, head + len(body))
            body += b
        return struct.pack(">III", 0xFADE0CC0, head + len(body), len(blobs)) + index + body
    gta, bad = [GET_TASK_ALLOW], ["com.apple.security.cs.allow-unsigned-executable-memory"]
    cases = [((None, None), False, 0), ((gta, gta), True, 0), ((gta, gta), False, 1), ((bad, bad), True, 1),
             ((gta, bad), True, 1), ((bad, None), True, 1), ((None, bad), True, 1),
             ((["com.apple.security.cs.disable-executable-page-protection"], None), False, 1),
             ((["com.apple.security.cs.allow-dyld-environment-variables",
                "com.apple.security.cs.disable-library-validation"], None), True, 2)]
    for (xml_keys, der_keys), debug_build, refusals in cases:
        got = macho_entitlement_findings(entitled(xml_keys, der_keys), "t", debug_build)
        if len(got) != refusals:
            raise AssertionError("entitlements %r %r (debug build %r) gave %r" % (xml_keys, der_keys, debug_build, got))
    try:
        macho_entitlements(entitled(gta, None)[:-5], "t")
        raise AssertionError("a truncated entitlement blob is accepted")
    except Refused:
        pass
    return ("aslr_dep_check: static-pie accepted; PT_INTERP, DT_NEEDED and a missing DF_1_PIE refused; "
            "the hardened-runtime flag read from every code directory of a code signature, alternates included; "
            "every entitlement refused, from XML or DER, but get-task-allow on a debug build")


def check_elf(path, data, native):
    found = []
    e_type, phdrs = elf_phdrs(path, data)
    types = {t for t, _ in phdrs}
    needed, flags1 = elf_dynamic(path, data)
    if PT_INTERP in types or needed:
        found.append("%s would be started by a dynamic loader or load libraries (PT_INTERP or DT_NEEDED), so code "
                     "could run before its start-up check (decision 9); to fix it, build it with `capstan build`, "
                     "which links it static-pie" % path)
    if native:
        if e_type not in (ET_EXEC, ET_DYN):
            found.append("%s is not an executable" % path)
        if PT_INTERP in types or PT_DYNAMIC in types:
            found.append("%s is a native executable that would load libraries; to fix it, build it with "
                         "`capstan native --x64`" % path)
    elif e_type != ET_DYN or PT_DYNAMIC not in types or not flags1 & DF_1_PIE:
        found.append("%s is not static-pie (ELF type %s, %s): it would not be randomised, or not on its own; to fix "
                     "it, build it with `capstan build`" % (path, "ET_EXEC" if e_type == ET_EXEC else e_type,
                                                          "DF_1_PIE set" if flags1 & DF_1_PIE else "no DF_1_PIE"))
    found += elf_dep(path, phdrs, "the executable")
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
        found.append("%s %s asks for an executable stack (MH_ALLOW_STACK_EXECUTION); to fix it, link it without "
                     "-allow_stack_execute" % (what, path))
    for cmd, body in cmds:
        if cmd == LC_SEGMENT_64 and len(body) >= 72:
            name = body[8:24].rstrip(b"\0").decode(errors="replace")
            maxprot, initprot = struct.unpack_from("<ii", body, 56)
            wx = VM_PROT_WRITE | VM_PROT_EXECUTE
            if initprot & wx == wx or maxprot & wx == wx:
                found.append("%s %s has a segment (%s) that may be both writable and executable; to fix it, link it "
                             "without -segprot giving that segment write and execute" % (what, path, name))
    return found


def macho_hardened(blob, path):
    """True if every CodeDirectory of the code signature blob has the hardened-runtime flag: the
    primary one (slot 0) and each alternate one (slots 0x1000 to 0x1004, SHA-256 and other hash
    types beside SHA-1), since the kernel may validate the binary against any of them."""
    if len(blob) < 12:
        raise Refused("%s has a code signature that cannot be parsed" % path)
    magic, length, count = struct.unpack_from(">III", blob, 0)
    if magic != 0xFADE0CC0 or length > len(blob) or 12 + 8 * count > length:
        raise Refused("%s has a code signature that cannot be parsed" % path)
    directories = 0
    primary = False
    for k in range(count):
        slot, off = struct.unpack_from(">II", blob, 12 + 8 * k)
        if slot == 0 or 0x1000 <= slot <= 0x1004:
            if off + 16 > length:
                raise Refused("%s has a code directory that cannot be parsed" % path)
            cd_magic, _, _, flags = struct.unpack_from(">IIII", blob, off)
            if cd_magic != 0xFADE0C02:
                raise Refused("%s has a code directory that cannot be parsed" % path)
            if not flags & CS_RUNTIME:
                return False
            directories += 1
            primary = primary or slot == 0
    if not primary:
        raise Refused("%s has a code signature without a code directory" % path)
    return directories > 0


def der_strings(der):
    """Every UTF8String in a DER encoding (entitlement keys, and any string values)."""
    out, stack = [], [der]
    while stack:
        buf, i = stack.pop(), 0
        while i < len(buf):
            tag = buf[i]
            i += 1
            if (tag & 0x1F) == 0x1F:                     # a high tag number: its bytes follow
                while i < len(buf) and buf[i] & 0x80:
                    i += 1
                i += 1
            if i >= len(buf):
                raise ValueError("truncated")
            n = buf[i]
            i += 1
            if n & 0x80:
                k = n & 0x7F
                if k == 0 or k > 4 or i + k > len(buf):
                    raise ValueError("bad length")
                n = int.from_bytes(buf[i:i + k], "big")
                i += k
            if i + n > len(buf):
                raise ValueError("truncated")
            body = buf[i:i + n]
            i += n
            if tag == 0x0C:
                out.append(body.decode("utf-8"))
            elif tag & 0x20:                             # constructed: look inside
                stack.append(body)
    return out


def macho_entitlements(blob, path):
    """The entitlement keys of a code signature blob, from its XML and its DER entitlement blobs
    (a key in either counts). Refused if either cannot be read."""
    import plistlib
    keys = set()
    _, length, count = struct.unpack_from(">III", blob, 0)
    for k in range(count):
        slot, off = struct.unpack_from(">II", blob, 12 + 8 * k)
        if slot not in (CSSLOT_ENTITLEMENTS, CSSLOT_DER_ENTITLEMENTS):
            continue
        if off + 8 > length:
            raise Refused("%s has entitlements that cannot be read" % path)
        magic, size = struct.unpack_from(">II", blob, off)
        if size < 8 or off + size > length:
            raise Refused("%s has entitlements that cannot be read" % path)
        payload = blob[off + 8:off + size]
        try:
            if slot == CSSLOT_ENTITLEMENTS and magic == 0xFADE7171:
                d = plistlib.loads(payload, fmt=plistlib.FMT_XML)
                if not isinstance(d, dict):
                    raise ValueError("not a dictionary")
                keys.update(d)
            elif slot == CSSLOT_DER_ENTITLEMENTS and magic == 0xFADE7172:
                keys.update(der_strings(payload))
            else:
                raise ValueError("unknown blob")
        except Exception:
            raise Refused("%s has entitlements that cannot be read" % path) from None
    return keys


def macho_entitlement_findings(blob, path, debug_build):
    allowed = {GET_TASK_ALLOW} if debug_build else set()
    found = []
    for key in sorted(macho_entitlements(blob, path) - allowed):
        if key == GET_TASK_ALLOW:
            found.append("%s grants %s, which only a build made by `capstan debug` may carry (decision 15); "
                         "to fix it, build it with `capstan build`, which signs it without entitlements" % (path, key))
        else:
            found.append("%s grants the entitlement %s, which could switch a protection of the hardened runtime "
                         "off (decision 9); to fix it, build it with `capstan build`, which signs it without "
                         "entitlements" % (path, key))
    return found


def check_macho(path, data, debug_build=False):
    found = []
    filetype, flags, cmds = macho_commands(path, data)
    if filetype != MH_EXECUTE:
        found.append("%s is not a Mach-O executable" % path)
    if not flags & MH_PIE:
        found.append("%s is not position-independent (no MH_PIE): it would not be randomised; to fix it, build "
                     "it with `capstan build`" % path)
    found += macho_dep(path, flags, cmds, "the executable")
    if not any(cmd == LC_SEGMENT_64 and len(body) >= 24 and body[8:24].rstrip(b"\0") == b"__RESTRICT" for cmd, body in cmds):
        found.append("%s has no __RESTRICT segment, so dyld could honour DYLD_INSERT_LIBRARIES (decision 9); to "
                     "fix it, build it with `capstan build`, which links one in" % path)
    sigs = [body for cmd, body in cmds if cmd == LC_CODE_SIGNATURE and len(body) >= 16]
    if len(sigs) != 1:
        found.append("%s is not signed with the hardened runtime, so dyld would honour DYLD_INSERT_LIBRARIES "
                     "(decision 9); to fix it, build it with `capstan build`, which signs it "
                     "(codesign -s - -o runtime)" % path)
    else:
        dataoff, datasize = struct.unpack_from("<II", sigs[0], 8)
        if dataoff + datasize > len(data) or not macho_hardened(data[dataoff:dataoff + datasize], path):
            found.append("%s is not signed with the hardened runtime, so dyld would honour DYLD_INSERT_LIBRARIES "
                         "(decision 9); to fix it, build it with `capstan build`, which signs it "
                         "(codesign -s - -o runtime)" % path)
        else:
            found += macho_entitlement_findings(data[dataoff:dataoff + datasize], path, debug_build)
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


def check_ccam_startup(path, data):
    """A CCAM executable (--ccam) starts with the ASLR and DEP check (decision 17):
    tools/ccam_startup.py verify, loaded by its path (python3 -I puts no directory on sys.path)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "ccam_startup", os.path.join(os.path.dirname(os.path.abspath(__file__)), "ccam_startup.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    try:
        module.verify(data)
    except module.Refused as e:
        return ["%s: %s, so it would run without the ASLR and DEP start-up check (decision 17); to fix it, "
                "build it with `capstan native`" % (path, e)]
    return []


def main(argv):
    native = ccam = False
    if argv and argv[0] == "--ccam":
        native, ccam, argv = True, True, ["--native"] + argv[1:]
    if argv == ["--self-test"]:
        print(self_test())
        return 0
    debug_build = False
    if argv and argv[0] == "--native":
        native, argv = True, argv[1:]
    elif argv and argv[0] == "--debug-build":
        debug_build, argv = True, argv[1:]
    if len(argv) != 1:
        print("usage: aslr_dep_check.py [--native | --ccam | --debug-build] FILE", file=sys.stderr)
        return 2
    path = argv[0]
    try:
        data = read(path)
        if data[:4] == b"\x7fELF":
            found = check_elf(path, data, native)
            if ccam:
                found += check_ccam_startup(path, data)
        elif native:
            found = ["%s is not an ELF file" % path]
        else:
            found = check_macho(path, data, debug_build)
    except Refused as e:
        found = [str(e)]
    for f in found:
        print("capstan: refusing the executable: %s [ASLR and DEP are mandatory: decisions 4 and 5 of 15 December 2026]" % f,
              file=sys.stderr)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
