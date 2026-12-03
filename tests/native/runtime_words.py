#!/usr/bin/env python3
"""Run-time state in a native executable starts zero whatever the file holds.

The native backend keeps its run-time state (heap pointers, free-list heads, the map hash
key, buffer lengths, collector settings and statistics, Seachest's process flags) in fixed
words at the start of the data segment. Seachest's seal does not cover them, because they
change as the program runs, so _start zeroes them before anything reads one (independent
review of #821). This test presets each such word in the executable file, one at a time and
to two different values, and requires the program to behave exactly as the unchanged
executable does: the same output, the same diagnostics, the same exit status. Some words
(the map hash key, collector settings and statistics) leave no trace in a program's
output, so the test also decodes the zeroing code at the entry point and requires it to
store to exactly the run-time words, and requires every word the file holds as nonzero to be
a listed build-time word.

Usage: runtime_words.py <root> <capstanc>
"""
import os
import platform
import subprocess
import sys
import tempfile

DATA_BASE = 0x10000000   # native.cap NX_DATA_BASE
CHARS = 64               # native.cap ND_CHARS: 256 one-byte strings of 16 bytes
FIXED_END = 4984         # native.cap ND_FIXED_END
TEXT_BASE = 0x400000     # native.cap NX_TEXT_BASE
PRESETS = (1, DATA_BASE + 8)
# The words the backend sets at build time (native.cap nx_sealed_words): the file-name
# table, the collector's root list, safepoint table and count, the free-block descriptor,
# and Seachest's code, data and file-name ranges. Then the sealed digest (32 bytes).
BUILD_TIME = {48, 4808, 4816, 4824, 4840, 4896, 4904, 4912, 4920, 4968, 4976}
DIGEST = set(range(4928, 4960, 8))
FIXED = list(range(0, CHARS, 8)) + list(range(CHARS + 4096, FIXED_END, 8))
RUNTIME = [off for off in FIXED if off not in BUILD_TIME and off not in DIGEST]
# _start begins: mov rdx, DATA_BASE; mov rcx, 0; then mov [rdx + disp32], rcx per word.
ENTRY = bytes.fromhex("48c7c200000010" "48c7c100000000")
STORE = bytes.fromhex("48898a")


def entry_stores(image):
    """The displacements of the stores at the start of _start, or None if it does not begin
    with the zeroing code."""
    entry = int.from_bytes(image[24:32], "little")
    at = entry - TEXT_BASE
    if image[at:at + len(ENTRY)] != ENTRY:
        return None
    at += len(ENTRY)
    out = []
    while image[at:at + 3] == STORE:
        out.append(int.from_bytes(image[at + 3:at + 7], "little", signed=True))
        at += 7
    return out


def data_offset(image):
    """The file offset of the data segment (the PT_LOAD whose address is DATA_BASE)."""
    phoff = int.from_bytes(image[32:40], "little")
    phnum = int.from_bytes(image[56:58], "little")
    for i in range(phnum):
        ph = phoff + 56 * i
        if int.from_bytes(image[ph:ph + 4], "little") == 1 and int.from_bytes(image[ph + 16:ph + 24], "little") == DATA_BASE:
            return int.from_bytes(image[ph + 8:ph + 16], "little")
    return -1


def run(exe, cwd):
    p = subprocess.run([exe], input="a line of input\n", capture_output=True, text=True, timeout=120, cwd=cwd,
                       env={k: v for k, v in os.environ.items() if not k.startswith("CAPSTAN_")})
    return p.returncode, p.stdout, p.stderr


def main():
    root, capstanc = sys.argv[1], sys.argv[2]
    if not (platform.system() == "Linux" and platform.machine() == "x86_64"):
        print("native run-time words: not run (needs Linux x86-64)")
        return 0
    with tempfile.TemporaryDirectory() as d:
        exe = os.path.join(d, "words")
        r = subprocess.run([capstanc, "native", "-o", exe, "--rt", os.path.join(root, "lib/native/rt.cap"),
                            os.path.join(root, "tests/native/runtime_words.cap")], capture_output=True, text=True)
        if r.returncode != 0:
            print("FAIL the test program does not build:\n" + (r.stdout + r.stderr)[-1500:])
            return 1
        with open(exe, "rb") as f:
            clean = f.read()
        base = data_offset(clean)
        if base < 0:
            print("FAIL the executable has no data segment at %#x" % DATA_BASE)
            return 1
        os.chmod(exe, 0o700)
        want = run(exe, d)
        if want[0] != 0:
            print("FAIL the unchanged program must succeed:\n" + want[1][-300:] + want[2][-300:])
            return 1
        # Statically: _start zeroes exactly the run-time words, and the file holds no nonzero
        # word outside the listed build-time words (a new build-time word must be listed in
        # nx_sealed_words, so the seal covers it, and here).
        stores = entry_stores(clean)
        if stores is None:
            print("FAIL _start does not begin by zeroing the run-time words")
            return 1
        if sorted(stores) != RUNTIME or len(stores) != len(RUNTIME):
            print("FAIL _start zeroes %d words; want exactly the %d run-time words. Missing: %s; extra: %s"
                  % (len(stores), len(RUNTIME), sorted(set(RUNTIME) - set(stores)), sorted(set(stores) - set(RUNTIME))))
            return 1
        stray = [off for off in FIXED if off not in BUILD_TIME and off not in DIGEST and clean[base + off:base + off + 8] != bytes(8)]
        if stray:
            print("FAIL the file holds nonzero fixed words that are not listed build-time words: %s" % stray)
            return 1
        # Behaviourally: every fixed word the file holds as zero, preset (the run-time words,
        # and in this program, which does not use Seachest, its unset seal words too).
        words = [off for off in FIXED if clean[base + off:base + off + 8] == bytes(8)]
        case = 0
        for off in words:
            for value in PRESETS:
                image = bytearray(clean)
                image[base + off:base + off + 8] = value.to_bytes(8, "little")
                # A fresh name for each case: rewriting a file that was just executed can fail
                # with "Text file busy" (ETXTBSY).
                case += 1
                bad = os.path.join(d, "preset_%d" % case)
                with open(bad, "wb") as f:
                    f.write(image)
                os.chmod(bad, 0o700)
                got = run(bad, d)
                os.remove(bad)
                if got != want:
                    print("FAIL with the fixed word at %d preset to %#x in the file, the program must behave as the unchanged one:\n"
                          "exit %d (want %d)\nstdout: %s\nstderr: %s" % (off, value, got[0], want[0], got[1][-300:], got[2][-300:]))
                    return 1
    print("native run-time words: _start zeroes exactly the %d run-time words; each of %d fixed words preset to %d values in the file, the program behaves as the unchanged one"
          % (len(RUNTIME), len(words), len(PRESETS)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
