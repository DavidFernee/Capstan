#!/usr/bin/env python3
"""Seachest's integrity test (design §6.1, stage L6), on the native backend.

    check.py CAPSTANC CC [CFLAGS...]

The native backend emits Seachest's functions as one contiguous block and seals its
SHA-256 into the executable. This builds integrity_test.cap natively and checks:
- unchanged, the integrity test passes and the module serves;
- with one byte changed inside a Seachest function the test never calls before the
  integrity test runs (sc_mldsa_verify_mu, located with --map), the module enters the
  error state and refuses every service, and hash() stops the program;
- the C build reports the test as not applicable (it carries no sealed block);
- changing the seal itself fails closed too (found by the independent review of #792): zeroing
  the sealed code range's start word, setting its top bit, zeroing its end word, emptying the
  sealed literal range or flipping a bit of the sealed digest never lets the module serve;
  nor does presetting the process-wide flags word in the file to "integrity passed" (2)
  together with a changed code byte, for a handle or for hash().
Skipped, with a note, where the native backend does not run (not Linux x86-64).
"""
import os, platform, struct, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
TEXT_BASE = 0x400000
FAILED = "error state: integrity test failed: Seachest's code does not match the digest sealed when it was built"
NOT_APPLICABLE = "not applicable: a C build carries no sealed code block (only the native executable is the validated module)"


DATA_BASE = 0x10000000
SEAL_CODE, SEAL_DATA, SEAL_DIGEST = 4896, 4912, 4928   # native.cap ND_SEACHEST_CODE, _DATA, _DIGEST
FLAGS = 4888                                           # native.cap ND_SEACHEST: process-wide flags
SEAL_PRE = 4968                                        # native.cap ND_SEACHEST_PRE: file names, sealed
FILES, CHARS = 48, 64                                  # ND_FILES, ND_CHARS (256 one-byte strings)
ROOTS, SAFEPOINTS, NSAFEPOINTS, FREE_DESC = 4808, 4816, 4824, 4840   # the collector's build-time words


def file_offset(image, addr):
    """The file offset of virtual address addr in a 64-bit ELF (its PT_LOAD segments)."""
    phoff, = struct.unpack_from("<Q", image, 32)
    phentsize, phnum = struct.unpack_from("<HH", image, 54)
    for i in range(phnum):
        o = phoff + i * phentsize
        ptype, _, offset, vaddr, _, filesz = struct.unpack_from("<IIQQQQ", image, o)
        if ptype == 1 and vaddr <= addr < vaddr + filesz:
            return offset + (addr - vaddr)
    raise ValueError(f"address {addr:#x} is not in a loaded segment")


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=300)


def main():
    capstanc, cc, flags = sys.argv[1], sys.argv[2], sys.argv[3:]
    api, prog = os.path.join(ROOT, "lib/seachest/api.cap"), os.path.join(HERE, "integrity_test.cap")
    with tempfile.TemporaryDirectory() as d:
        c, cexe = os.path.join(d, "i.c"), os.path.join(d, "ic")
        r = run([capstanc, "build", "--strict", "-o", c, api, prog])
        if r.returncode != 0:
            print("FAIL C build:\n" + (r.stdout + r.stderr)[-1500:])
            return 1
        subprocess.run([cc] + flags + [c, "-o", cexe, "-lm"], check=True)
        p = run([cexe])
        if p.returncode != 0 or p.stdout.splitlines()[:3] != ["integrity " + NOT_APPLICABLE, "operational true []", "digest ok 32 false"]:
            print(f"FAIL C build: integrity must be not applicable and the module must serve:\n{p.stdout}{p.stderr[-300:]}")
            return 1
        if not (platform.system() == "Linux" and platform.machine() == "x86_64"):
            print("seachest integrity: C build reports not applicable; native checks skipped (not Linux x86-64)")
            return 0
        exe, mp = os.path.join(d, "in"), os.path.join(d, "in.map")
        r = run([capstanc, "native", "-o", exe, "--rt", os.path.join(ROOT, "lib/native/rt.cap"), "--map", mp, api, prog])
        if r.returncode != 0:
            print("FAIL native build:\n" + (r.stdout + r.stderr)[-1500:])
            return 1
        os.chmod(exe, 0o700)
        p = run([exe])
        want = ["integrity verified", "operational true []", "digest ok 32 true"]
        if p.returncode != 0 or p.stdout.splitlines() != want:
            print(f"FAIL native build: unchanged, the integrity test must pass:\n{p.stdout}{p.stderr[-300:]}")
            return 1
        addr = main_addr = None
        with open(mp) as f:
            for line in f:
                h, _, name = line.strip().partition(" ")
                if name == "sc_mldsa_verify_mu":
                    addr = int(h, 16)
                elif name == "main":
                    main_addr = int(h, 16)
        if main_addr is None:
            print("FAIL the symbol map has no main")
            return 1
        if addr is None:
            print("FAIL the symbol map has no sc_mldsa_verify_mu")
            return 1
        with open(exe, "rb") as f:
            image = bytearray(f.read())
        off = addr - TEXT_BASE + 16
        image[off] ^= 0x01
        bad = os.path.join(d, "in_bad")
        with open(bad, "wb") as f:
            f.write(image)
        os.chmod(bad, 0o700)
        p = run([bad])
        want = ["integrity failed", f"operational false [{FAILED}]", f"digest error {FAILED}"]
        if p.returncode != 0 or p.stdout.splitlines() != want:
            print(f"FAIL native build with one byte changed: the module must enter the error state:\n{p.stdout}{p.stderr[-300:]}")
            return 1
        # A constant's literal, changed (third audit, L-1): Seachest's version string also goes
        # into the DRBG's personalisation input, so it must lie inside the sealed data range.
        with open(exe, "rb") as f:
            image = bytearray(f.read())
        version = b"0.3.0"
        hits = [i for i in range(len(image) - len(version) + 1) if image[i:i + len(version)] == version]
        if not hits:
            print("FAIL the version literal " + version.decode() + " is not in the executable")
            return 1
        for i in hits:
            image[i:i + len(version)] = b"9.9.9"
        vb = os.path.join(d, "in_version")
        with open(vb, "wb") as f:
            f.write(image)
        os.chmod(vb, 0o700)
        p = run([vb])
        if p.returncode != 0 or p.stdout.splitlines()[:1] != ["integrity failed"]:
            print(f"FAIL with Seachest's version literal changed, the integrity test must fail:\n{p.stdout}{p.stderr[-300:]}")
            return 1
        # Everything else the seal covers, changed one region at a time: each must fail closed
        # (the integrity test fails, or the program stops) and never report "verified".
        with open(exe, "rb") as f:
            clean = bytes(f.read())

        def word(addr):
            off = file_offset(clean, addr)
            return int.from_bytes(clean[off:off + 8], "little")
        # The program's own main, outside Seachest: its prologue (push rbp; mov rbp, rsp;
        # push imm32) pushes the address of its frame descriptor, whose first word is the
        # number of reference slots the collector scans.
        mo = file_offset(clean, main_addr)
        if clean[mo:mo + 5] != bytes([0x55, 0x48, 0x89, 0xE5, 0x68]):
            print(f"FAIL main does not start with the expected prologue: {clean[mo:mo + 5].hex()}")
            return 1
        main_desc = int.from_bytes(clean[mo + 5:mo + 9], "little")
        covered = [
            ("an ELF identification padding byte", TEXT_BASE + 9),
            ("a program-header byte (the data segment's alignment)", TEXT_BASE + 64 + 56 + 48),
            ("a one-byte string ('A')", DATA_BASE + CHARS + 16 * 65 + 8),
            ("a file-name byte", word(DATA_BASE + SEAL_PRE) + 8),
            ("a root-list entry", word(DATA_BASE + ROOTS) + 8),
            ("a safepoint-table entry", word(DATA_BASE + SAFEPOINTS) + 8),
            ("main's frame descriptor (outside Seachest)", main_desc),
        ] + [("the fixed word at %d" % w, DATA_BASE + w) for w in (FILES, ROOTS, SAFEPOINTS, NSAFEPOINTS, FREE_DESC, SEAL_PRE, SEAL_PRE + 8)]
        for what, addr in covered:
            off = file_offset(clean, addr)
            if off < 0:
                print(f"FAIL {what}: address {addr:#x} is not in the executable's file image")
                return 1
            image = bytearray(clean)
            image[off] ^= 0x01
            cb = os.path.join(d, "in_cov_%d" % off)
            with open(cb, "wb") as f:
                f.write(image)
            os.chmod(cb, 0o700)
            p = run([cb])
            lines = p.stdout.splitlines()
            if p.returncode == 0 and (not lines or lines[0] != "integrity failed"):
                print(f"FAIL with {what} changed, the module must not report its integrity verified:\n{p.stdout}{p.stderr[-300:]}")
                return 1
        # The seal itself, changed: every change must fail closed (an error state or a stop).
        with open(exe, "rb") as f:
            clean = f.read()
        seal_case = 0
        for what, addr, change in (("the code range's start zeroed", DATA_BASE + SEAL_CODE, lambda b: bytes(8)),
                                   ("the code range's start with its top bit set", DATA_BASE + SEAL_CODE, lambda b: b[:7] + bytes([b[7] | 0x80])),
                                   ("the code range's end zeroed", DATA_BASE + SEAL_CODE + 8, lambda b: bytes(8)),
                                   ("the literal range emptied", DATA_BASE + SEAL_DATA + 8, lambda b: clean[file_offset(clean, DATA_BASE + SEAL_DATA):][:8]),
                                   ("a bit of the sealed digest flipped", DATA_BASE + SEAL_DIGEST, lambda b: bytes([b[0] ^ 1]) + b[1:])):
            image = bytearray(clean)
            off = file_offset(image, addr)
            image[off:off + 8] = change(bytes(image[off:off + 8]))
            if bytes(image) == clean:
                print(f"FAIL the seal test made no change: {what}")
                return 1
            # A fresh name for each case: rewriting a file that was just executed can fail with
            # "Text file busy" (ETXTBSY) on CI.
            seal_case += 1
            sb = os.path.join(d, "in_seal_%d" % seal_case)
            with open(sb, "wb") as f:
                f.write(image)
            os.chmod(sb, 0o700)
            p = run([sb])
            lines = p.stdout.splitlines()
            if p.returncode == 0 and (not lines or lines[0] != "integrity failed"):
                print(f"FAIL with {what}, the module must not serve:\n{p.stdout}{p.stderr[-300:]}")
                return 1
        # The flags word preset to "integrity passed", with a code byte changed (the review's
        # one-bit bypass): the runtime clears the word at start-up, so the test still runs.
        with open(bad, "rb") as f:
            image = bytearray(f.read())
        off = file_offset(image, DATA_BASE + FLAGS)
        image[off:off + 8] = (2).to_bytes(8, "little")
        fb = os.path.join(d, "in_flags")
        with open(fb, "wb") as f:
            f.write(image)
        os.chmod(fb, 0o700)
        p = run([fb])
        lines = p.stdout.splitlines()
        if p.returncode == 0 and (not lines or lines[0] != "integrity failed"):
            print(f"FAIL with the flags word preset and a code byte changed, the module must not serve:\n{p.stdout}{p.stderr[-300:]}")
            return 1
        q = run([fb, "builtin"])
        if q.returncode != 101:
            print(f"FAIL with the flags word preset and a code byte changed, hash() must stop (exit {q.returncode})")
            return 1
        q = run([bad, "builtin"])
        if q.returncode != 101 or "Seachest is in the error state for this process" not in q.stderr:
            print(f"FAIL with one byte changed, hash() must stop the program (exit {q.returncode}):\n{q.stderr[-300:]}")
            return 1
        # hash() alone in a changed build: the builtins run the integrity test themselves.
        prog2 = os.path.join(d, "h.cap")
        with open(prog2, "w") as f:
            f.write('void main() { println(hash("x")); }\n')
        exe2, mp2 = os.path.join(d, "h"), os.path.join(d, "h.map")
        r = run([capstanc, "native", "-o", exe2, "--rt", os.path.join(ROOT, "lib/native/rt.cap"), "--map", mp2, prog2])
        if r.returncode != 0:
            print("FAIL native build of a hash() program:\n" + (r.stdout + r.stderr)[-800:])
            return 1
        os.chmod(exe2, 0o700)
        if run([exe2]).returncode != 0:
            print("FAIL an unchanged hash() program must run")
            return 1
        addr2 = None
        with open(mp2) as f:
            for line in f:
                h, _, name = line.strip().partition(" ")
                if name == "seachest_builtin_needs_rehash":
                    addr2 = int(h, 16)
        with open(exe2, "rb") as f:
            image = bytearray(f.read())
        image[addr2 - TEXT_BASE + 16] ^= 0x01
        with open(exe2 + "_bad", "wb") as f:
            f.write(image)
        os.chmod(exe2 + "_bad", 0o700)
        q = run([exe2 + "_bad"])
        if q.returncode != 101 or "Seachest integrity test failed" not in q.stderr:
            print(f"FAIL a hash() program with one byte of Seachest changed must stop (exit {q.returncode}):\n{q.stderr[-300:]}")
            return 1
    print("seachest integrity: native builds seal Seachest's code; one changed byte puts the module in the error state and stops the builtins; 5 changes to the seal itself, a changed constant literal, 14 changes to the ELF headers, one-byte strings, file names, collector tables, a frame descriptor outside Seachest and build-time words, and a preset flags word, fail closed; the C build reports not applicable")
    return 0


if __name__ == "__main__":
    sys.exit(main())
