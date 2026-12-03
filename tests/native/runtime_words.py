#!/usr/bin/env python3
"""Run-time state in a native executable starts zero whatever the file holds.

The native backend keeps its run-time state (heap pointers, free-list heads, the map hash
key, buffer lengths, collector settings and statistics, Seachest's process flags) in fixed
words at the start of the data segment. Seachest's seal does not cover them, because they
change as the program runs, so _start zeroes them before anything reads one (independent
review of #821). This test presets each such word in the executable file, one at a time and
to two different values, and requires the program to behave exactly as the unchanged
executable does: the same output, the same diagnostics, the same exit status.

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
PRESETS = (1, DATA_BASE + 8)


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
        # The run-time words are the fixed words outside the one-byte strings that the file
        # holds as zero (the backend sets the build-time ones, such as the collector's tables,
        # to nonzero addresses and counts; the seal covers those).
        words = [off for off in list(range(0, CHARS, 8)) + list(range(CHARS + 4096, FIXED_END, 8))
                 if clean[base + off:base + off + 8] == bytes(8)]
        if len(words) < 90:
            print("FAIL only %d zero fixed words found; the layout has changed" % len(words))
            return 1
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
    print("native run-time words: each of %d fixed words preset to %d values in the file, the program behaves as the unchanged one"
          % (len(words), len(PRESETS)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
