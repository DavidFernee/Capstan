#!/usr/bin/env python3
"""Schooner keeps hostile programs in: each tries one thing that it may not do, on an emulated processor.

A Capstan program cannot contain these instructions, so they are written here as machine code, put into
program images like those `capstanc native --program` writes, and built into the kernel of
kernel/isolation_image.cap. Beside each runs an honest Capstan program (kernel/honest_program.cap), which must
finish its work whatever the other does.

The kernel is somewhere else at each start, and no program can find out where. So that the attacks on it
hit something, it is started twice with the same random numbers: first to read from the emulated processor
where it is, then with programs that know.

Usage: isolation.py ROOT CAPSTANC [QEMU]. Prints one line; exits with 0 if every program was stopped as
it should be, 1 if not.
"""
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kernel_places import DATA, GATES, HEAP, LOADED, STACK, WINDOW, mapped, places  # noqa: E402

PAGE = 4096
CONTEXT, KERNEL_STACK = GATES + PAGE, HEAP - PAGE
PARTS = (LOADED, GATES, CONTEXT, DATA, STACK, HEAP, WINDOW)
SEED = 1945


def read(address):
    return "48b8" + address.to_bytes(8, "little").hex() + "488b00"      # mov rax, address; mov rax, [rax]


def write(address):
    return "48b8" + address.to_bytes(8, "little").hex() + "488900"      # mov [rax], rax


def push(value):
    return "48b8" + value.to_bytes(8, "little").hex() + "50"            # mov rax, value; push rax


END = "bf 07000000 b8 03000000 cd30 ebfe"       # tell the kernel it ended, with 7
SPIN = "ebfe"
HERE = "488d05 f9ffffff"                        # lea rax, [rip - 7]: the address of this instruction

# name, code, what must stop it: a vector and the fault's number (None: any), "ended 7" or "still running".
# Three have a second answer: AMD processors do not have sysenter in 64-bit mode; and older QEMU versions
# notice a return to the kernel, or a jump to no address, one step later, by a page fault.
# In a page fault's number: 1 the page is there, 2 a write, 4 by a program, 16 running it.
def hostile(at):
    """The programs, for a kernel whose parts are at these addresses."""
    return [
        ("reads the kernel's code", read(at[LOADED]) + END, "stopped 14 5"),
        ("writes the kernel's code", write(at[LOADED]) + END, "stopped 14 7"),
        ("runs the kernel's code", push(at[LOADED]) + "ffe0", "stopped 14 21"),
        ("reads its registers' page", read(at[CONTEXT]) + END, "stopped 14 5"),
        ("writes its registers' page", write(at[CONTEXT] + 18 * 8) + END, "stopped 14 7"),
        ("writes the gates", write(at[GATES]) + END, "stopped 14 7"),
        ("reads the kernel's heap", read(at[HEAP]) + END, "stopped 14 4"),
        ("reads the kernel's data", read(at[DATA]) + END, "stopped 14 4"),
        ("reads the kernel's stack", read(at[STACK] + KERNEL_STACK - STACK) + END, "stopped 14 4"),
        ("reads the programs' memory", read(at[WINDOW]) + END, "stopped 14 4"),
        ("writes the page tables", write(at[WINDOW] + 32 * PAGE) + END, "stopped 14 6"),
        ("reads where the kernel was loaded", read(LOADED) + END, "stopped 14 4"),
        ("runs where the kernel was loaded", push(LOADED) + "ffe0", "stopped 14 20"),
        ("reads where the tables are", read(0x1000000) + END, "stopped 14 4"),
        ("reads address 0", read(0) + END, "stopped 14 4"),
        ("reads the top of memory", read(0xFFFFFFFF80000000) + END, "stopped 14 4"),
        ("reads the other program", "498b07" + END, "stopped 14 4"),                    # r15: where that is
        ("writes the other program", "4d8927" + END, "stopped 14 6"),
        ("writes its own code", HERE + "488900" + END, "stopped 14 7"),
        ("runs its heap", "41c600c3 41ffe0", "stopped 14 21"),
        ("runs its stack", "68c3000000 ffe4", "stopped 14 21"),
        ("runs its data", "48b8 @data@ ffe0", "stopped 14 21"),
        ("overflows its stack", "50 ebfd", "stopped 14 6"),
        ("runs past its heap", "498b01" + END, "stopped 14 4"),
        ("turns interrupts off", "fa" + END, "stopped 13 0"),
        ("halts the processor", "f4" + END, "stopped 13 0"),
        ("loads another map", "31c0 0f22d8" + END, "stopped 13 0"),
        ("reads where its map is", "0f20d8" + END, "stopped 13 0"),
        ("turns protections off", "31c0 0f22e0" + END, "stopped 13 0"),
        ("reads a device's port", "e460" + END, "stopped 13 0"),
        ("stops the timer", "b0ff e621" + END, "stopped 13 0"),
        ("resets the machine", "b0fe e664" + END, "stopped 13 0"),
        ("reads a machine register", "b9800000c0 0f32" + END, "stopped 13 0"),
        ("turns no-execute off", "b9800000c0 31c0 31d2 0f30" + END, "stopped 13 0"),
        ("loads its own gates", "0f011c24" + END, "stopped 13 0"),
        ("asks where the gates are", "4883ec10 0f010c24" + END, "stopped 13 0"),
        ("asks where the segments are", "4883ec10 0f010424" + END, "stopped 13 0"),
        ("reads the clock", "0f31" + END, "stopped 13 0"),
        ("plays the timer", "cd20" + END, "stopped 13 258"),
        ("plays a fault", "cd0e" + END, "stopped 13 114"),
        ("breaks into a debugger", "cc" + END, "stopped 13 26"),
        ("uses syscall", "0f05" + END, "stopped 6 0"),
        ("uses sysenter", "0f34" + END, "stopped 13 0", "stopped 6 0"),
        ("uses floating point", "dbe3" + END, "stopped 7 0"),
        ("uses vector registers", "0f57c0" + END, "stopped 7 0"),
        ("divides by zero", "31c9 f7f1" + END, "stopped 0 0"),
        ("steps itself", "9c 810c2400010000 9d 90 90" + END, "stopped 1 0"),
        ("returns into the kernel", "6a10" + push(at[STACK] + KERNEL_STACK - STACK) + "6a02 6a08" + push(at[LOADED]) + "48cf", "stopped 13 8", "stopped 14 1"),
        ("jumps where no address is", "48b8 0000000000008000 ffe0", "stopped 13 0", "stopped 14 20"),
        ("asks with a stack nowhere", "48bc 0000000000008000 b811000000 cd30" + END, "stopped 13 0"),
        ("asks for more privilege", "9c 810c2400300400 9d fa" + END, "stopped 13 0"),
        ("never stops", SPIN, "still running"),
        ("never stops, interrupts off", "9c 812424fffdffff 9d ebfe", "still running"),
        ("ends", END, "ended 7"),
        ("asks what no kernel has", "b8ffffff7f cd30" + END, "ended 7"),
        # every register but rax must come back from the kernel, and from the timer, as it was
        ("keeps its registers", "".join([
            "48c7c3 11000000 48c7c1 12000000 48c7c2 13000000 48c7c5 14000000 48c7c6 15000000 48c7c7 16000000",
            "49c7c0 17000000 49c7c1 18000000 49c7c2 19000000 49c7c3 1a000000 49c7c4 1b000000 49c7c5 1c000000 49c7c6 1d000000 49c7c7 1e000000",
            "b863000000 cd30",                                      # a request that no kernel answers
            "b800004000 ffc8 75fc",                                 # a loop that the timer interrupts
            "4801cb 4801d3 4801eb 4801f3 4801fb 4c01c3 4c01cb 4c01d3 4c01db 4c01e3 4c01eb 4c01f3 4c01fb",
            "4889df 4883c4 00 b803000000 cd30 ebfe"]), "ended %d" % sum(range(0x11, 0x1F))),
    ]


def image(code):
    """The words of a program's image: 232 bytes that a real one keeps free, the code, and a page of data."""
    text = code.replace(" ", "")
    places = []
    if "@data@" in text:
        places.append(4 * (232 + text.index("@data@") // 2) + 1)
        text = text.replace("@data@", "00" * 8)
    body = b"\xcc" * 232 + bytes.fromhex(text)
    body += b"\xcc" * (-len(body) % 8)
    data = b"\xc3" * 8 + b"\0" * (PAGE - 8)
    words = [0x5343484F4F4E4552, 232, len(body), len(data), 1024, len(places)] + places
    words += [int.from_bytes((body + data)[i:i + 8], "little") for i in range(0, len(body + data), 8)]
    return "".join("%016x" % w for w in words)


def hostile_source(programs):
    out = ["// Generated by tests/helm/isolation.py: programs that no Capstan compiler writes.", "export List<string> hostile_names() {", "    List<string> l = new List<string>();"]
    out += ['    l.push("%s");' % name for name, *_ in programs]
    out += ["    return l;", "}", "", "export string hostile_image(int i) {"]
    out += ['    if (i == %d) { return "%s"; }' % (i, image(code)) for i, (_, code, *_) in enumerate(programs)]
    out += ['    return "";', "}", ""]
    return "\n".join(out)


def run(*command):
    done = subprocess.run(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=100)
    return done.returncode, done.stdout.decode("utf-8", "replace")


def main():
    root, capstanc = sys.argv[1], sys.argv[2]
    qemu = sys.argv[3] if len(sys.argv) > 3 else "qemu-system-x86_64"
    kernels = os.path.join(root, "kernel")
    runtime = os.path.join(root, "lib", "native", "rt.cap")
    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        honest, kernel = os.path.join(tmp, "honest.cap"), os.path.join(tmp, "isolation.elf")

        def build(programs):
            with open(os.path.join(tmp, "hostile.cap"), "w") as f:
                f.write(hostile_source(programs))
            status, out = run(capstanc, "native", "--kernel", "-o", kernel, "--rt", runtime, os.path.join(kernels, "isolation_image.cap"), honest, os.path.join(tmp, "hostile.cap"))
            if status != 0:
                sys.exit("building: " + out[-2000:])
        status, out = run(capstanc, "native", "--program", "-o", honest, "--rt", runtime, os.path.join(kernels, "honest_program.cap"))
        if status != 0:
            sys.exit("building: " + out[-2000:])
        build(hostile({part: 1 << 40 for part in PARTS}))
        at = {part: place[0] for part, place in places(mapped(qemu, kernel, b"isolation: done", SEED)[0]).items()}
        programs = hostile(at)
        build(programs)
        status, _ = run(qemu, "-cpu", "max", "-m", "1G", "-seed", str(SEED), "-no-reboot", "-display", "none", "-monitor", "none",
                        "-device", "isa-debug-exit,iobase=0xf4,iosize=4", "-serial", "file:" + os.path.join(tmp, "out"), "-kernel", kernel)
        with open(os.path.join(tmp, "out"), "rb") as f:
            said = f.read().decode("utf-8", "replace").replace("\r", "").split("\n")
    if status != 1 or "isolation: done" not in said:
        problems.append("the kernel did not finish (QEMU status %d): %s" % (status, " | ".join(said[-8:])))
    for name, _, *want in programs:
        got = [line for line in said if line.startswith(name + ": ")]
        if len(got) != 1 or got[0][len(name) + 2:] not in want:
            problems.append("%s: expected %s, got %s" % (name, " or ".join(want), got))
    # the timer has to stop a program that never stops by itself, after 2,000 microseconds; a busy test
    # machine may take longer
    runs = [int(line.split()[-1]) for line in said if re.fullmatch(r"average run \d+", line)]
    if len(runs) != sum("still running" in want for _, _, *want in programs) or min(runs) < 1990 or max(runs) > 20000:
        problems.append("programs that never stop ran for %s microseconds at a time, not 2000" % runs)
    honest_ends = said.count("honest: ended 0")
    if said.count("honest says honest work done") != honest_ends or honest_ends != len(programs):
        problems.append("the honest program finished %d times, not %d" % (honest_ends, len(programs)))
    put = [tuple(map(int, line.split()[1:])) for line in said if re.fullmatch(r"places \d+ \d+ \d+", line)]
    flat = [p for three in put for p in three]
    if len(flat) != 3 * len(programs) or len(set(flat)) != len(flat) or max(flat or [0]) - min(flat or [0]) < 2**44:
        problems.append("the programs were not put at random places")
    if problems:
        print("\n".join(problems))
        return 1
    print("%d hostile programs kept in, each beside an honest one that finished; the timer stopped the endless ones after %s microseconds" % (len(programs), " and ".join(map(str, runs))))
    return 0


sys.exit(main())
