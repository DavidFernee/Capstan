#!/usr/bin/env python3
"""The flash chips of tools/schooner_mac/flash.c, tried on Linux: python3 -I tests/helm/flash_chip.py ROOT

    - What they answer is what a model of two such chips answers, for some thousands of commands.
    - What was written is there after the machine is stopped at once, and a second start finds it.
    - Asked for their status after a change, they are busy until the file is on the disk, and then only.
    - If the disk fails, they say that something is wrong, and go on saying it.
    - A file that is something else, or not whole, is refused and stays as it was.
"""
import os
import random
import subprocess
import sys
import tempfile

HARNESS = r'''
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
static int syncs, slow, fails;
static int fcntl_here(int fd, int what, ...) { (void)fd; (void)what; usleep(slow * 1000); __atomic_add_fetch(&syncs, 1, __ATOMIC_SEQ_CST); return fails ? -1 : 0; }
#define fcntl fcntl_here
#define pread pread_
#define pwrite pwrite_
#define ftruncate ftruncate_
#include "flash.c"
#undef pread
#undef pwrite
#undef ftruncate
long pread_(int f, void *to, usize n, long long at) { return pread(f, to, n, at); }
long pwrite_(int f, const void *from, usize n, long long at) { return pwrite(f, from, n, at); }
int ftruncate_(int f, long long n) { return ftruncate(f, n); }
void stop(const char *why, u64 number) { printf("stop %s %llx\n", why, number); fflush(stdout); _exit(1); }
int main(int n, char **a) {
    char what; unsigned at, v;
    (void)n;
    flash_open(a[1]);
    while (scanf(" %c %x %x", &what, &at, &v) == 3) {
        if (what == 'w') { flash_write(at, v); }
        if (what == 'r') { printf("%x\n", flash_read(at)); }
        if (what == 's') { slow = (int)at; fails = (int)v; }
        if (what == 'n') { printf("%x\n", __atomic_load_n(&syncs, __ATOMIC_SEQ_CST)); }
        if (what == 'p') { usleep(at * 1000); }
        if (what == 'k') { fflush(stdout); abort(); }
    }
    return 0;
}
'''
SECTOR, SIZE, ONES, HEAD = 256 << 10, 64 << 20, 0xFFFFFFFF, 4096
BOTH = 0x10001


def ask(tool, path, lines, status=0):
    p = subprocess.run([tool, path], input="".join("%s %x %x\n" % l for l in lines), stdout=subprocess.PIPE, text=True, timeout=60)
    if p.returncode != status:
        sys.exit("FAIL flash chips: ended with %d, not %d: %s" % (p.returncode, status, p.stdout[-200:]))
    return p.stdout.split("\n")[:-1]


def want(what, got, expected):
    if got != expected:
        sys.exit("FAIL flash chips: %s: %s, not %s" % (what, got[:6], expected[:6]))


def main():
    root = sys.argv[1]
    rng = random.Random(31)
    with tempfile.TemporaryDirectory() as tmp:
        tool, path = os.path.join(tmp, "chips"), os.path.join(tmp, "storage")
        with open(os.path.join(tmp, "chips.c"), "w") as f:
            f.write(HARNESS)
        subprocess.run(["cc", "-O1", "-Wall", "-Wextra", "-Werror", "-I", os.path.join(root, "tools", "schooner_mac"), "-o", tool, os.path.join(tmp, "chips.c"), "-lpthread"], check=True)

        # Words of a few sectors, written and erased at random, against a model.
        model, lines, expected, places = {}, [], [], [s * SECTOR + 4 * w for s in (0, 1, 7, 255) for w in (0, 1, 5, 65535)]
        for _ in range(4000):
            at, v = rng.choice(places), rng.getrandbits(32)
            act = rng.random()
            if act < 0.55:
                lines += [("w", at, 0x40 * BOTH), ("w", at, v), ("r", at, 0)]
                model[at] = model.get(at, ONES) & v
                expected.append("%x" % (0x80 * BOTH))
            elif act < 0.65:
                lines += [("w", at, 0x20 * BOTH), ("w", at, 0xD0 * BOTH), ("r", at, 0)]
                model = {a: x for a, x in model.items() if a // SECTOR != at // SECTOR}
                expected.append("%x" % (0x80 * BOTH))
            else:
                lines += [("w", 0, 0xFF * BOTH), ("r", at, 0)]
                expected.append("%x" % model.get(at, ONES))
        lines += [("w", 85 * 4, 0x98 * BOTH)] + [("r", 4 * i, 0) for i in (16, 17, 18, 19, 44, 47, 48)]
        expected += ["%x" % (v * BOTH) for v in (ord("Q"), ord("R"), ord("Y"), 1, 1, 0, 2)]
        want("answers", ask(tool, path, lines + [("k", 0, 0)], -6), expected)
        want("after a stop", ask(tool, path, [("r", a, 0) for a in places]), ["%x" % model.get(a, ONES) for a in places])
        if os.stat(path).st_blocks * 512 > 4 << 20:
            sys.exit("FAIL flash chips: an empty chip takes room on the disk")

        # Busy until all of it is on the disk: 60 ms, looked at after 20 and 120.
        change, status = [("w", 0, 0x40 * BOTH), ("w", 0, 0)], ("w", 0, 0x70 * BOTH)
        ready, busy, bad = "%x" % (0x80 * BOTH), "0", "%x" % (0x90 * BOTH)
        got = ask(tool, path, [("s", 60, 0)] + change + [("r", 0, 0), ("n", 0, 0), status, ("r", 0, 0), ("p", 20, 0), ("r", 0, 0), ("p", 100, 0), ("r", 0, 0), ("n", 0, 0), status, ("r", 0, 0), ("n", 0, 0)])
        want("settling", got, [ready, "0", busy, busy, ready, "1", ready, "1"])
        # A change while it is busy is waited for too.
        got = ask(tool, path, [("s", 60, 0)] + change + [status, ("r", 0, 0)] + change + [status, ("r", 0, 0), ("p", 100, 0), ("r", 0, 0), ("p", 100, 0), ("r", 0, 0), ("n", 0, 0)])
        want("a change while busy", got, [busy, busy, busy, ready, "2"])
        got = ask(tool, path, [("s", 0, 1)] + change + [status, ("r", 0, 0), ("p", 50, 0), ("r", 0, 0), ("w", 0, 0x50 * BOTH), ("r", 0, 0)])
        want("a disk that fails", got, [busy, bad, bad])

        want("a word for one chip only", [ask(tool, path, [("w", 0, 0xFF)], 1)[0][:34]], ["stop the two flash chips were told"])
        for name, data in (("letter", b"Dear Sam, thank you for coming.\n" * 9), ("short", open(path, "rb").read(HEAD + 1000)), ("tiny", b"S"), ("zeros", b"\0" * HEAD)):
            other = os.path.join(tmp, name)
            with open(other, "wb") as f:
                f.write(data)
            said = ask(tool, other, [("w", 0, 0x40 * BOTH), ("w", 0, 0)], 1)
            if "left as it is" not in said[0] or open(other, "rb").read() != data:
                sys.exit("FAIL flash chips: %s was not refused, or changed: %s" % (name, said))
    print("the Mac's flash chips: 4000 commands as the model answers, kept over a stop, busy until the disk has it, and 4 other files refused unchanged")


main()
