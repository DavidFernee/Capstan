#!/usr/bin/env python3
"""The native backend for Macs, without a Mac: `capstanc native --macos`.

Each program of tests/runtime and tests/accept is built for x86-64 and for a Mac, and both must say the same and end
with the same number. The programs of tests/runtime break one rule of the language each, or come just short of it, so this
says that every check is there. The Mac's run in a stand-in (loader.c) on an emulated 64-bit ARM processor. Then:
- the file is read again here: its parts, its list of addresses and every fingerprint in its signature;
- a program refuses to start where ASLR or DEP does not hold, as the C runtime does on a Mac;
- what this target does not have is refused when the program is built.
Whether a Mac takes the file, only a Mac can say.

Usage: mac.py ROOT CAPSTANC [NAME...], or mac.py ROOT CAPSTANC --compiler SOURCE... Prints one line; exits with 0 if all is well, 1 if not, 3 if the emulator or the
C compiler for it is not installed. With names (runtime/x.cap), only those programs are compared. With --compiler,
the compiler itself is built for a Mac from its sources, and compiles itself there to the very same file.
"""
import hashlib
import os
import re

import shutil
import struct
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

GCC, QEMU = "aarch64-linux-gnu-gcc", "qemu-aarch64"
# what the stand-in makes wrong, and what the program must say
FAULTS = [
    ("unsigned", "code-signing status cannot be read"), ("soft", "not signed with the hardened runtime"),
    ("inserted", "not part of the system"), ("wxlibrary", "a segment that may be both writable and executable"),
    ("lost", "cannot be found among the loaded images"), ("noslide", "the executable was not slid"),
    ("nostack", "asks for an executable stack"), ("nopie", "not position-independent"), ("unrestricted", "no __RESTRICT segment"),
    ("wxmemory", "memory is both writable and executable"), ("wxsubmap", "memory is both writable and executable"),
    ("deep", "nest too deeply"), ("noregions", "the address space cannot be listed"),
]
# Builtins this target does not have: the compiler must say so.
LACKS = ["host_display()"]
# Programs that fill whatever memory they may have, given less of it so that the emulator is done in a moment.
LITTLE_MEMORY = {"runtime/heap_limit.cap": "64M"}
# Programs that collect at every allocation on the Mac, with nothing freed used again.
COLLECTED = ["mac/collected.cap"]
EVERY_TIME = {"CAPSTAN_GC_STRESS": "1", "CAPSTAN_GC_VERIFY": "1"}
AT_LEAST = 235


def run(*command, env=None, cwd=None):
    """A command's exit status and what it writes."""
    try:
        done = subprocess.run(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=180, env=env, cwd=cwd)
    except subprocess.TimeoutExpired:
        return -1, "still running after 180 s"
    return done.returncode, done.stdout.decode("utf-8", "replace")


def file_problem(path):
    """What is wrong with a Mac's executable, or ""."""
    with open(path, "rb") as f:
        b = f.read()
    magic, cpu, _, kind, count, size, flags, _ = struct.unpack_from("<8I", b)
    if (magic, cpu, kind, flags) != (0xFEEDFACF, 0x0100000C, 2, 0x200085):
        return "the header"
    at, segments, signature = 32, {}, None
    for _ in range(count):
        command, length = struct.unpack_from("<2I", b, at)
        if command == 0x19:
            name = b[at + 8:at + 24].rstrip(b"\0").decode()
            segments[name] = struct.unpack_from("<4Q4I", b, at + 24)
        elif command == 0x1D:
            signature = struct.unpack_from("<2I", b, at + 8)
        at += length
    if at != 32 + size or at > 0x4000:
        return "the length of the commands"
    if list(segments) != ["__PAGEZERO", "__TEXT", "__DATA_CONST", "__DATA", "__RESTRICT", "__LINKEDIT"]:
        return "the segments: %s" % list(segments)
    end = 0
    for name, (address, room, offset, length, most, now, _, _) in segments.items():
        if most != now or now & 6 == 6 or (now & 4 and name != "__TEXT") or address % 0x4000 or offset % 0x4000 or length > room:
            return "the segment " + name
        if address < end:
            return "%s is over the segment before it" % name
        end = address + room
    if signature is None or signature[0] % 16 or sum(signature) != len(b):
        return "the signature is not the end of the file"
    s = b[signature[0]:]
    magic, length, parts = struct.unpack_from(">3I", s)
    index = [struct.unpack_from(">2I", s, 12 + 8 * i) for i in range(parts)]
    if magic != 0xFADE0CC0 or length != signature[1] or [k for k, _ in index] != [0, 2, 0x10000]:
        return "the signature's parts"
    d = s[index[0][1]:]
    (magic, length, version, flags, hashes, ident, special, pages, limit, hash_size, hash_type, _, page) = struct.unpack_from(">9I4B", d)
    text_at, text_size, text_flags = struct.unpack_from(">3Q", d, 64)
    if (magic, version, flags, special, limit, hash_size, hash_type, page) != (0xFADE0C02, 0x20500, 0x10002, 2, signature[0], 32, 2, 12):
        return "the list of fingerprints: %r" % ((magic, version, flags, special, limit, hash_size, hash_type, page),)
    if (text_at, text_size, text_flags) != (0, segments["__TEXT"][3], 1) or d[ident:d.index(b"\0", ident)] != b"capstan-program":
        return "what the signature says of the code"
    want = [hashlib.sha256(b[i:min(i + 4096, limit)]).digest() for i in range(0, limit, 4096)]
    if len(want) != pages or [d[hashes + 32 * i:hashes + 32 * i + 32] for i in range(pages)] != want:
        return "a fingerprint"
    requirements = s[index[1][1]:index[1][1] + 12]
    if hashlib.sha256(requirements).digest() != d[hashes - 64:hashes - 32] or hashes + 32 * pages != length:
        return "the requirements' fingerprint"
    return ""


class Checks:
    def __init__(self, root, capstanc, tmp):
        self.root, self.capstanc, self.tmp = root, capstanc, tmp
        self.runtime = os.path.join(root, "lib", "native", "rt.cap")
        self.loader = os.path.join(tmp, "loader")
        self.compared = []

    def build(self, source, name, *flags):
        made = os.path.join(self.tmp, name)
        status, out = run(self.capstanc, "native", *flags, "-o", made, "--rt", self.runtime, source)
        return made, (out or "ended with %d" % status if status != 0 else "")

    def start(self, made, fault="", more=None):
        env = {k: v for k, v in os.environ.items() if k != "MAC_FAULT"}
        env.update(more or {})
        if fault:
            env["MAC_FAULT"] = fault
        return run(QEMU, self.loader, made, env=env)

    def text(self, name, body, *flags):
        source = os.path.join(self.tmp, name + ".cap")
        with open(source, "w") as f:
            f.write(body)
        return self.build(source, name, "--macos", *flags)

    def refusals(self):
        made, wrong = self.text("hello", 'int main() { println("hello"); return 3; }\n')
        if wrong:
            return wrong
        if self.start(made) != (3, "hello\n"):
            return "hello: %r" % (self.start(made),)
        for fault, wanted in FAULTS:
            status, said = self.start(made, fault)
            if status != 104 or wanted not in said or not said.startswith("capstan: refusing to run: ") or "hello" in said:
                return "with %s it ended with %d and said %r" % (fault, status, said)
        return ""

    def lacks(self):
        for i, call in enumerate(LACKS):
            _, wrong = self.text("lacks%d" % i, "int main() {\n    if (let h = %s) { println(\"yes\"); }\n    return 0;\n}\n" % call)
            if "on macOS" not in wrong:
                return "%s: %r" % (call, wrong)
        return ""

    def shared_memory(self):
        """tests/shroud/host_io.cap; and where macOS gives no such memory, or lets its size change, the program gets none."""
        whole = ""
        for name in ("lib/shroud/host_errors.cap", "tests/shroud/host_io.cap"):
            with open(os.path.join(self.root, name), encoding="utf-8") as f:
                whole += f.read()
        made, wrong = self.text("shared", whole)
        for fault, checks in (("", 15), ("noshm", 4), ("noseal", 4)):
            said = wrong or self.start(made, fault)
            if said != (0, "host io: %d checks passed\n" % checks):
                return "shared memory with %r: %r" % (fault, said)
        return ""

    def tests(self):
        """A program made with --tests lists its tests, and runs the one it is asked for."""
        made, wrong = self.text("tested", 'int main() { println("main"); return 9; }\nint half(int n) { return n / 2; }\n'
                                'test "a \\"b\\" c" { assert(half(4) == 2); println("in it"); }\ntest "fails" { assert(half(5) == 3); }\n', "--tests")
        if wrong:
            return wrong
        for wanted, status, word in ((None, 0, 'a "b" c\nfails\n'), ("0", 0, "in it\n"), ("1", 101, "assertion failed"), ("2", 101, "not the number of a test"), ("00", 101, "not the number of a test")):
            ended, said = self.start(made, more={"CAPSTAN_TEST": wanted} if wanted else {})
            if ended != status or word not in said or "main" in said:
                return "with CAPSTAN_TEST %s, tests ended with %d and said %r" % (wanted, ended, said)
        _, wrong = self.text("untested", "int main() { return 0; }\n", "--tests")
        return "" if "there are no tests" in wrong else "a program without tests: %r" % wrong

    def twice(self):
        """The same program is the same file."""
        source = os.path.join(self.root, "tests", "accept", "hello.cap")
        source = source if os.path.exists(source) else os.path.join(self.tmp, "hello.cap")
        files = []
        for name in ("one", "two"):
            made, wrong = self.build(source, name, "--macos")
            if wrong:
                return wrong
            with open(made, "rb") as f:
                files.append(f.read())
        return "" if files[0] == files[1] else "the same program made two different files"

    def same(self, name):
        """The program does on a Mac what it does here."""
        source = os.path.join(self.root, "tests", name)
        made = name.replace("/", "_")
        here, wrong = self.build(source, made + ".here")
        there, wrong_there = self.build(source, made + ".there", "--macos")
        if wrong and wrong_there and not name.startswith("mac/"):
            return ""
        if wrong or wrong_there:
            return "building %s: %s" % (name, wrong or wrong_there)
        problem = file_problem(there)
        if problem:
            return "%s: in the file, %s is wrong" % (name, problem)
        os.chmod(here, 0o700)
        more = {"CAPSTAN_MAX_HEAP": LITTLE_MEMORY[name]} if name in LITTLE_MEMORY else {}
        status, says = run(here, env=dict(os.environ, **more))
        ended, said = self.start(there, more=EVERY_TIME if name in COLLECTED else more)
        os.remove(here)
        os.remove(there)
        self.compared.append(name)
        # what a check says goes round the buffer that println fills, so the order may differ
        if ended != status or sorted(said.split("\n")) != sorted(says.split("\n")):
            return "%s: here it ended with %d and said %r; on a Mac with %s and %r" % (name, status, says[-300:], ended, said[-300:])
        return ""


    def stopped(self):
        """Each function stop_ of faults.cap stops with the same message, line and status as on x86-64."""
        with open(os.path.join(self.root, "tests", "mac", "faults.cap")) as f:
            body = f.read()
        names = re.findall(r"^int (stop_\w+)\(\)", body, re.M)
        for name in names:
            _, wrong = self.text(name, body.replace("stop_none()", name + "()"), "--macos")
            here, wrong_here = self.build(os.path.join(self.tmp, name + ".cap"), name + ".here")
            if wrong or wrong_here:
                return "building %s: %s" % (name, wrong or wrong_here)
            os.chmod(here, 0o700)
            status, says = run(here)
            ended, said = self.start(os.path.join(self.tmp, name))
            if status != 101 or "runtime check failed: " not in says:
                return "%s does not stop on x86-64: %d %r" % (name, status, says[-300:])
            if ended != status or sorted(said.split("\n")) != sorted(says.split("\n")):
                return "%s: here it said %r; on a Mac it ended with %d and said %r" % (name, says[-300:], ended, said[-300:])
        return "" if len(names) >= 20 else "only %d functions that stop" % len(names)

    def compiler(self, sources):
        """A compiler for a Mac, made here, makes itself again there."""
        flags = ["native", "--macos", "--rt", os.path.relpath(self.runtime, self.root)]
        first, second = os.path.join(self.tmp, "first"), os.path.join(self.tmp, "second")
        status, out = run(self.capstanc, *flags, "-o", first, *sources, cwd=self.root)
        if status != 0:
            return "building the compiler for a Mac: " + out
        if file_problem(first):
            return "in the compiler's file, %s is wrong" % file_problem(first)
        launch = [sys.executable, "-I", "-S", os.path.join(self.root, "bin", "capstan-launch"), "--command-words", "3", QEMU, self.loader, first]
        status, out = run(*launch, *flags, "-o", second, *sources, cwd=self.root)
        if status != 0:
            return "the compiler on a Mac ended with %d and said %s" % (status, out[-1000:])
        with open(first, "rb") as a, open(second, "rb") as b:
            return "" if a.read() == b.read() else "the compiler on a Mac makes another file of itself"


def main():
    root, capstanc = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    missing = [t for t in (GCC, QEMU) if not shutil.which(t)]
    if missing:
        print(", ".join(missing) + " not installed")
        return 3
    programs = sys.argv[3:] or ["mac/registers.cap", "mac/collected.cap"] + [d + "/" + f for d in ("runtime", "accept") for f in sorted(os.listdir(os.path.join(root, "tests", d))) if f.endswith(".cap")]
    sources = sys.argv[4:] if sys.argv[3:4] == ["--compiler"] else []
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(4) as pool:
        c = Checks(root, capstanc, tmp)
        status, out = run(GCC, "-O1", "-static", "-Wall", "-Werror", "-o", c.loader, os.path.join(root, "tests", "mac", "loader.c"))
        if status != 0:
            print("the stand-in for a Mac does not build: " + out)
            return 1
        if sources:
            problem = c.compiler(sources)
            print(problem or "the compiler for a Mac compiles itself there to the very same file")
            return 1 if problem else 0
        work = [] if sys.argv[3:] else [pool.submit(c.refusals), pool.submit(c.lacks), pool.submit(c.shared_memory), pool.submit(c.tests), pool.submit(c.twice), pool.submit(c.stopped)]
        work += [pool.submit(c.same, p) for p in programs]
        problems = [p for p in (w.result() for w in work) if p]
    if not sys.argv[3:] and len(c.compared) < AT_LEAST:
        problems.append("only %d programs were compared" % len(c.compared))
    if problems:
        print("\n".join(problems))
        return 1
    print("programs for a Mac: %d end as they do on x86-64, each file is whole and rightly signed, and %d faults are refused at the start"
          % (len(c.compared), len(FAULTS)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
