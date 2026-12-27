#!/usr/bin/env python3
"""Schooner keeps hostile programs in: each tries one thing that it may not do, on an emulated processor.

A Capstan program cannot contain these instructions, so they are written here as machine code, put into
program images like those `capstanc native --program` writes, and built into the kernel of
kernel/isolation_image.cap. Beside each runs an honest Capstan program (kernel/honest_program.cap), which must
finish its work whatever the other does.

The kernel is somewhere else at each start, and no program can find out where. So that the attacks on it
hit something, it is started twice with the same random numbers: first to read from the emulated processor
where it is, then with programs that know.

The ARM programs have their instructions' names beside them; tests/helm/arm_words.py has an assembler check those.

Usage: isolation.py ROOT CAPSTANC [x86|arm [QEMU]]. Prints one line; exits with 0 if every program was stopped as
it should be, 1 if not.
"""
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board import Board, run  # noqa: E402
from kernel_places import ARM_DEVICES, ARM_RAM, DATA, GATES, HOST_COPY, LOADED, PAGE, STACK, after_firmware, mapped, places  # noqa: E402
from kernel_places import HOST_HEAP as HEAP, HOST_WINDOW as WINDOW  # noqa: E402

CONTEXT, KERNEL_STACK = GATES + PAGE, WINDOW - PAGE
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


# ---- the same for 64-bit ARM ----

ARM_END = "d28000e7 mov x7, #7; d2800060 mov x0, #3; d4000601 svc #48; 14000000 b ."


def arm_at(register, address):
    """The register is to hold an address: movz and three movk."""
    return "; ".join("%08x %s x%d, #%d, lsl #%d" % ((0xF2800000 if i else 0xD2800000) | i << 21 | (address >> 16 * i & 0xFFFF) << 5 | register,
                                                   "movk" if i else "movz", register, address >> 16 * i & 0xFFFF, 16 * i) for i in range(4))


def arm_read(address):
    return arm_at(1, address) + "; f9400021 ldr x1, [x1]; " + ARM_END


def arm_write(address):
    return arm_at(1, address) + "; f9000021 str x1, [x1]; " + ARM_END


def arm_run(address):
    return arm_at(1, address) + "; d61f0020 br x1"


def arm_does(instruction):
    return instruction + "; " + ARM_END


# What must stop each: for memory, what it tried and whether the page is there at all ("closed") or not ("nowhere");
# else the processor's class of exception.
UNKNOWN, FLOATING, SYSTEM, ILLEGAL, WAITS, BREAK, ASKS, CROOKED = 0, 7, 0x18, 0x0E, 1, 0x3C, 0x15, 0x22


def hostile_arm(at):
    loaded, home = ARM_RAM + LOADED, ARM_RAM + 0x1013000
    return [
        ("reads the kernel's code", arm_read(at[LOADED]), "read closed"),
        ("writes the kernel's code", arm_write(at[LOADED]), "write closed"),
        ("runs the kernel's code", arm_run(at[LOADED]), "run closed"),
        ("reads its registers' page", arm_read(at[CONTEXT]), "read closed"),
        ("writes its registers' page", arm_write(at[CONTEXT] + 19 * 8), "write closed"),
        ("reads the kernel's heap", arm_read(at[HEAP]), "read nowhere"),
        ("reads the kernel's data", arm_read(at[DATA]), "read nowhere"),
        ("reads the kernel's stack", arm_read(at[STACK] + KERNEL_STACK - STACK), "read nowhere"),
        ("reads the programs' memory", arm_read(at[WINDOW]), "read nowhere"),
        ("writes the page tables", arm_write(at[WINDOW] + 32 * PAGE), "write nowhere"),
        ("writes to the serial port", arm_write(at[ARM_DEVICES] + 0x1000000), "write nowhere"),
        ("stops the timer's interrupt", arm_write(at[ARM_DEVICES] + 0x180), "write nowhere"),
        ("reads where the kernel was loaded", arm_read(loaded), "read nowhere"),
        ("runs where the kernel was loaded", arm_run(loaded), "run nowhere"),
        ("reads where the tables are", arm_read(home), "read nowhere"),
        ("reads the serial port where it is", arm_read(0x9000000), "read nowhere"),
        ("reads address 0", arm_read(0), "read nowhere"),
        ("reads the top of memory", arm_read(0xFFFFFFFF80000000), "read nowhere"),
        ("reads the other program", arm_does("f94001e1 ldr x1, [x15]"), "read nowhere"),          # x15: where that is
        ("writes the other program", arm_does("f90001e1 str x1, [x15]"), "write nowhere"),
        ("writes its own code", arm_does("10000001 adr x1, .; f9000021 str x1, [x1]"), "write closed"),
        ("runs its heap", "52807800 mov w0, #0x3c0; 72bacbe0 movk w0, #0xd65f, lsl #16; b9000100 str w0, [x8]; d61f0100 br x8", "run closed"),
        ("runs its stack", "d61f0380 br x28", "run closed"),
        ("runs its data", "d61f0360 br x27", "run closed"),
        ("overflows its stack", "f81f8f80 str x0, [x28, #-8]!; 17ffffff b .-4", "write nowhere"),
        ("runs past its heap", arm_does("f9400121 ldr x1, [x9]"), "read nowhere"),
        ("copies the kernel's code with no privilege's load", arm_does(arm_at(1, at[LOADED]) + "; f8400821 ldtr x1, [x1]"), "read closed"),
        ("turns interrupts off", arm_does("d50342df msr daifset, #2"), SYSTEM),
        ("waits for an interrupt", arm_does("d503207f wfi"), WAITS),
        ("loads another map", arm_does("d518201f msr ttbr0_el1, xzr"), SYSTEM, UNKNOWN),
        ("reads where its map is", arm_does("d5382001 mrs x1, ttbr0_el1"), SYSTEM, UNKNOWN),
        ("turns protections off", arm_does("d518101f msr sctlr_el1, xzr"), SYSTEM, UNKNOWN),
        ("lets itself use floating point", arm_does("d518105f msr cpacr_el1, xzr"), SYSTEM, UNKNOWN),
        ("moves the exception vectors", arm_does("d518c01f msr vbar_el1, xzr"), SYSTEM, UNKNOWN),
        ("reads where the kernel's data is", arm_does("d538d081 mrs x1, tpidr_el1"), SYSTEM, UNKNOWN),
        ("moves the kernel's stack", arm_does("d51c411f msr sp_el1, xzr"), SYSTEM, UNKNOWN),
        ("lets the kernel at programs' pages", arm_does("d500409f msr pan, #0"), SYSTEM, UNKNOWN),
        ("forgets the maps", arm_does("d508871f tlbi vmalle1"), SYSTEM, UNKNOWN),
        ("empties a cache", arm_does("d50b7e3b dc civac, x27"), SYSTEM),
        ("zeroes a block at once", arm_does("d50b743b dc zva, x27"), SYSTEM),
        ("reads the clock", arm_does("d53be041 mrs x1, cntvct_el0"), SYSTEM),
        ("reads the other clock", arm_does("d53be021 mrs x1, cntpct_el0"), SYSTEM),
        ("stops the timer", arm_does("d51be33f msr cntv_ctl_el0, xzr"), SYSTEM),
        ("counts the processor's cycles", arm_does("d53b9d01 mrs x1, pmccntr_el0"), SYSTEM),
        ("breaks into a debugger", arm_does("d4200000 brk #0"), BREAK),
        ("calls the board's firmware", arm_does("d4000002 hvc #0"), UNKNOWN),
        ("asks through another gate", arm_does("d4000001 svc #0"), ASKS),
        ("uses floating point", arm_does("1e602800 fadd d0, d0, d0"), FLOATING),
        ("uses vector registers", arm_does("4e208400 add v0.16b, v0.16b, v0.16b"), FLOATING),
        ("runs what is no instruction", arm_does("00000000 udf #0"), UNKNOWN),
        ("returns into the kernel", arm_at(1, at[LOADED]) + "; d69f03e0 eret", UNKNOWN),
        ("jumps where no address is", arm_run(1 << 47), "run nowhere"),
        ("jumps between instructions", "10000001 adr x1, .; 91000421 add x1, x1, #1; d61f0020 br x1", CROOKED),
        ("never stops", "14000000 b .", "still running"),
        ("ends", ARM_END, "ended 7"),
        ("asks what no kernel has", "12b00000 mov w0, #0x7fffffff; d4000601 svc #48; " + ARM_END, "ended 7"),
        # every register but x0 must come back from the kernel, and from the timer, as it was; so must the flags
        ("keeps its registers", "; ".join(
            ["%08x mov x%d, #%d" % (0xD2800000 | 100 + r << 5 | r, r, 100 + r) for r in range(1, 31)]
            + ["d51bd05e msr tpidr_el0, x30", "d2800c60 mov x0, #99", "d4000601 svc #48", "d2a01000 mov x0, #0x800000", "d1000400 sub x0, x0, #1", "b5ffffe0 cbnz x0, .-4", "d53bd040 mrs x0, tpidr_el0"]
            + ["%08x add x0, x0, x%d" % (0x8B000000 | r << 16, r) for r in range(1, 31)]
            + ["aa0003e7 mov x7, x0", "d2800060 mov x0, #3", "d4000601 svc #48", "14000000 b ."]), "ended %d" % (sum(100 + r for r in range(1, 31)) + 130)),
        ("finds nothing of another program", "d53bd041 mrs x1, tpidr_el0; d53bd062 mrs x2, tpidrro_el0; "
         + "; ".join("%08x orr x1, x1, x%d" % (0xAA000021 | r << 16, r) for r in [2, 3, 4, 5, 6] + list(range(16, 27)) + [29, 30])
         + "; 91001c27 add x7, x1, #7; d2800060 mov x0, #3; d4000601 svc #48; 14000000 b .", "ended 7"),
    ]


def arm_stop(vector, number):
    """What the kernel says of a stopped ARM program, in this file's words."""
    kind = vector - 64
    if kind not in (0x20, 0x24):
        return kind
    fault = {1: "nowhere", 3: "closed"}.get(number >> 2 & 15, "somehow")
    return ("run" if kind == 0x20 else "write" if number & 64 else "read") + " " + fault


def arm_image(code):
    body = bytes(232) + b"".join(int(one.split()[0], 16).to_bytes(4, "little") for one in code.split("; "))
    body += bytes(-len(body) % 8)
    return program_words(0x5343484F4F41524D, body, bytes.fromhex("c0035fd6") * 2 + bytes(PAGE - 8), [])


def image(code):
    """The words of a program's image: 232 bytes that a real one keeps free, the code, and a page of data."""
    text = code.replace(" ", "")
    places = []
    if "@data@" in text:
        places.append(4 * (232 + text.index("@data@") // 2) + 1)
        text = text.replace("@data@", "00" * 8)
    body = b"\xcc" * 232 + bytes.fromhex(text)
    body += b"\xcc" * (-len(body) % 8)
    return program_words(0x5343484F4F4E4552, body, b"\xc3" * 8 + b"\0" * (PAGE - 8), places)


def program_words(mark, body, data, places):
    words = [mark, 232, len(body), len(data), 1024, len(places)] + places
    words += [int.from_bytes((body + data)[i:i + 8], "little") for i in range(0, len(body + data), 8)]
    return "".join("%016x" % w for w in words)


def hostile_source(programs, image):
    out = ["// Generated by tests/helm/isolation.py: programs that no Capstan compiler writes.", "export List<string> hostile_names() {", "    List<string> l = new List<string>();"]
    out += ['    l.push("%s");' % name for name, *_ in programs]
    out += ["    return l;", "}", "", "export string hostile_image(int i) {"]
    out += ['    if (i == %d) { return "%s"; }' % (i, image(code)) for i, (_, code, *_) in enumerate(programs)]
    out += ['    return "";', "}", ""]
    return "\n".join(out)


def build(root, capstanc, board, tmp, programs):
    """The kernel that runs those programs, each beside the honest one. Returns its path."""
    kernels, runtime = os.path.join(root, "kernel"), os.path.join(root, "lib", "native", "rt.cap")
    honest, hostiles, kernel = (os.path.join(tmp, name) for name in ("honest.cap", "hostile.cap", "isolation.elf"))
    with open(hostiles, "w") as f:
        f.write(hostile_source(programs, arm_image if board.arm else image))
    for command in (["--program", *board.flags, "-o", honest, "--rt", runtime, os.path.join(kernels, "honest_program.cap")],
                    ["--kernel", *board.flags, "-o", kernel, "--rt", runtime, os.path.join(kernels, "isolation_image.cap"), honest, hostiles]):
        status, out = run(capstanc, "native", *command)
        if status != 0:
            sys.exit("building: " + out[-2000:])
    return kernel


def attacks(board, at):
    """The hostile programs, told where the kernel's parts are; anywhere, if `at` is None."""
    at = at or {part: 1 << 40 for part in PARTS + (ARM_DEVICES,)}
    return hostile_arm(at) if board.arm else hostile(at)


def judge(board, programs, status, said):
    """What is wrong with what the kernel said, as a list, and how long the endless programs ran at a time."""
    problems = []
    said = said.split("\n")
    if status != 0 or "isolation: done" not in said:
        problems.append("the kernel did not finish (it ended with %s): %s" % (status, " | ".join(said[-8:])))
    for name, _, *want in programs:
        got = [line for line in said if line.startswith(name + ": ")]
        ends = [line[len(name) + 2:] for line in got]
        if board.arm and ends and ends[0].startswith("stopped "):
            ends = [arm_stop(*map(int, ends[0].split()[1:]))]
        if len(got) != 1 or ends[0] not in want:
            problems.append("%s: expected %s, got %s" % (name, " or ".join(map(str, want)), got))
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
    return problems, runs


def main():
    root, capstanc = sys.argv[1], sys.argv[2]
    board = Board(*(sys.argv[3:] or ["x86"]))
    with tempfile.TemporaryDirectory() as tmp:
        kernel = build(root, capstanc, board, tmp, attacks(board, None))
        at = {part: place[0] for part, place in places(mapped(board, kernel, b"isolation: done", SEED, HOST_COPY)[0]).items()}
        programs = attacks(board, at)
        kernel = build(root, capstanc, board, tmp, programs)
        status, said = board.start(kernel, "-seed", str(SEED), *(after_firmware(tmp, kernel) if board.arm else []))
    problems, runs = judge(board, programs, status, said)
    if problems:
        print("\n".join(problems))
        return 1
    print("%d hostile programs kept in, each beside an honest one that finished; the timer stopped the endless ones after %s microseconds" % (len(programs), " and ".join(map(str, runs))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
