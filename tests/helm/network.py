#!/usr/bin/env python3
"""One program with the network card: python3 -I tests/helm/network.py ROOT CAPSTANC [QEMU]

This builds kernel/network_image.cap and boots it on the ARM board with a network card, whose other end is this test.
  - Frames of several sizes go out and come back changed as they must be, with the right addresses, nothing lost or added.
  - Among them this end sends what may not pass: IPv4, and frames for another address. No program sees any of it.
  - Frames that the card's program must not send, under another address or not IPv6, never reach this end.
  - Two programs reach the sites that the plan gives each of them, and no others; one without a network reaches nothing,
    and is stopped when it reads the card.
  - Every other device on the board's bus is off, even one that was on before the kernel started.
  - A board without a card is refused, and so is a PC, for which there is no such card yet.
"""
import os
import re
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board import Board, run  # noqa: E402

PROGRAMS = ["network_card", "network_test_stack", "network_test_user", "network_test_stranger"]
CARD = bytes([0x52, 0x54, 0, 0x12, 0x34, 0x56])
HERE = b"\xfe" + b"\xff" * 5                # the other end: kernel/network_test_stack.cap sends to it
OTHERS = bytes([0x52, 0x54, 0, 0x12, 0x34, 0x57])
IPV6, IPV4 = b"\x86\xdd", b"\x08\x00"
MASK = 0x11                                 # what each byte after the addresses comes back changed by
SIZES = [60, 896, 897, 1514, 61, 300]
ROUNDS = 12
CONFIG = 0x4010000000                       # the bus's settings on QEMU's board, 4 KiB for each device's function
LONGEST = 100                               # seconds


class FarEnd(threading.Thread):
    """The other end of the wire. QEMU sends each frame as one datagram."""
    def __init__(self, here, there):
        super().__init__(daemon=True)
        self.socket = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        self.socket.bind(here)
        self.socket.settimeout(0.2)
        self.there, self.came, self.wrong, self.over = there, [], [], False

    def send(self, frame):
        try:
            self.socket.sendto(frame, self.there)
        except (ConnectionError, FileNotFoundError):
            pass                            # the machine has just ended

    def run(self):
        while not self.over:
            try:
                frame = self.socket.recv(4096)
            except socket.timeout:
                continue
            self.came.append(len(frame))
            if frame[:6] != HERE or frame[6:12] != CARD or frame[12:14] != IPV6:
                self.wrong.append(frame[:16].hex())
                continue
            self.send(CARD + HERE + IPV4 + b"\x45" * 60)
            self.send(OTHERS + HERE + IPV6 + b"\x60" * 300)
            self.send(CARD + HERE + frame[12:16] + bytes(b ^ MASK for b in frame[16:]))


def build(root, capstanc, board, tmp):
    runtime, kernels = os.path.join(root, "lib", "native", "rt.cap"), os.path.join(root, "kernel")
    flags = ["--rt", runtime] + board.flags
    tmp = os.path.join(tmp, "arm" if board.arm else "x86")
    os.mkdir(tmp)
    images = [os.path.join(tmp, p + ".cap") for p in PROGRAMS]
    with ThreadPoolExecutor(4) as pool:
        built = list(pool.map(lambda p: run(capstanc, "native", "--program", "-o", p[1], *flags, os.path.join(kernels, p[0] + ".cap")), zip(PROGRAMS, images)))
    kernel = os.path.join(tmp, "network.elf")
    built.append(run(capstanc, "native", "--kernel", "-o", kernel, *flags, os.path.join(kernels, "network_image.cap"), *images))
    for status, out in built:
        if status != 0:
            sys.exit("building: " + out[-2000:])
    return kernel


def ask_monitor(path, line):
    """What QEMU's monitor answers."""
    with socket.socket(socket.AF_UNIX) as s:
        s.settimeout(10)
        s.connect(path)

        def answer():
            got = b""
            while not got.endswith(b"(qemu) "):
                more = s.recv(4096)
                if not more:
                    break
                got += more
            return got.decode("utf-8", "replace")
        answer()
        s.sendall(line.encode() + b"\n")
        return answer()


def turn_on(path, place, monitor):
    """Let the device at this place of the bus do everything, before the kernel starts, and then let the machine run. Returns what
    `commands_of` says between the two."""
    with socket.socket(socket.AF_UNIX) as s:
        s.settimeout(10)
        s.connect(path)
        for packet in (b"Qqemu.PhyMemMode:1", b"M%x,2:0700" % (CONFIG + (place << 15) + 4), b"D"):
            if packet == b"D":
                before = commands_of(monitor)
            s.sendall(b"$%s#%02x" % (packet, sum(packet) & 255))
            answer = b""
            while not answer.endswith(b"$OK#9a"):
                more = s.recv(100)
                if not more:
                    sys.exit("QEMU did not turn the device on: %r" % answer)
                answer += more
            s.sendall(b"+")
    return before


def commands_of(monitor):
    """Each device on the bus, by its maker and kind, with what it is allowed to do: 1 ports, 2 memory, 4 to reach memory by itself."""
    found = []
    for place in range(32):
        words = re.findall(r"0x([0-9a-f]{8})\b", ask_monitor(monitor, "xp /2wx 0x%x" % (CONFIG + (place << 15))).split("\n", 1)[1])
        first, second = (int(w, 16) for w in words[-2:])
        if first != 0xffffffff:
            found.append((struct.pack(">HH", first & 0xffff, first >> 16).hex(), second & 7))
    return found


def start(board, kernel, tmp):
    """Boot with a card, and with a device beside it that is on from the start. Returns what was said, the far end and the bus."""
    serial, monitor, here, there = (os.path.join(tmp, n) for n in ("serial", "monitor", "here", "there"))
    debugger = os.path.join(tmp, "debugger")
    far = FarEnd(here, there)
    command = board.command + [
        "-monitor", "unix:%s,server=on,wait=off" % monitor, "-serial", "file:" + serial, "-kernel", kernel,
        "-netdev", "dgram,id=wire,local.type=unix,local.path=%s,remote.type=unix,remote.path=%s" % (there, here),
        "-device", "ne2k_pci,netdev=wire,addr=5,mac=" + ":".join("%02x" % b for b in CARD),
        "-device", "pci-testdev,addr=3", "-S", "-gdb", "unix:%s,server=on,wait=off" % debugger]
    machine = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    far.start()

    def said():
        if not os.path.exists(serial):
            return ""
        with open(serial, "rb") as f:
            return f.read().decode("utf-8", "replace").replace("\r", "")
    bus = None
    try:
        end = time.time() + LONGEST
        while not os.path.exists(debugger) and time.time() < end:
            time.sleep(0.05)
        before = turn_on(debugger, 3, monitor)
        while machine.poll() is None and time.time() < end:
            if bus is None and "stack says address" in said():
                bus = commands_of(monitor)
            time.sleep(0.05)
    finally:
        machine.kill()
        trouble = machine.communicate()[1].decode("utf-8", "replace")
        far.over = True
        far.join()
        far.socket.close()
    return said() + trouble, far, before, bus


def main():
    root, capstanc = sys.argv[1], sys.argv[2]
    arm, pc = Board("arm", *sys.argv[3:]), Board("x86")
    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        with ThreadPoolExecutor(2) as pool:
            kernel, pc_kernel = pool.map(lambda b: build(root, capstanc, b, tmp), (arm, pc))
        said, far, before, bus = start(arm, kernel, tmp)
        for line in ("stack says sites: 5, and 1 with the names below it, for the browser", "stack says place: as the plan says", "stack says address: %d" % int.from_bytes(CARD, "little"), "stack says refused: 16",
                     "stack says frames: %d right, 0 wrong, 0 of another kind, 0 not sent" % (ROUNDS * len(SIZES)),
                     "user says may reach: 11100", "reader says may reach: 10010", "stranger says reached: 0", "network image: done"):
            if line not in said.split("\n"):
                problems.append("not said: " + line)
        if "read the card" in said or not re.search(r"^stranger stopped: (?!0$)", said, re.M):
            problems.append("a program without the card read it")
        if far.wrong:
            problems.append("sent, and should not have been: " + ", ".join(far.wrong[:5]))
        if sorted(far.came) != sorted(SIZES * ROUNDS):
            problems.append("%d frames came to the other end, of these sizes: %s" % (len(far.came), sorted(set(far.came))))
        if ("1b360005", 7) not in before:
            problems.append("the other device was not on before the kernel started: %s" % before)
        if bus is None or dict(bus).get("10ec8029") != 1 or len(bus) < 3 or any(on for kind, on in bus if kind != "10ec8029"):
            problems.append("on the bus, and what each may do: %s" % bus)
        if problems:
            problems.append(said[-3000:])
        for board, elf, more in ((arm, kernel, ["-nic", "none"]), (pc, pc_kernel, ["-device", "ne2k_pci"])):
            status, alone = board.start(elf, *more)
            if status != 1 or "programs did not start: the board has no network card" not in alone:
                problems.append("without a card it ended with %s and said: %s" % (status, alone[-800:]))
    if problems:
        print("\n".join(problems))
        return 1
    print("%d frames of 60 to 1,514 bytes went out and came back right; what may not pass did not, either way; each program has its own sites; "
          "the other %d devices on the bus are off; a board without a card is refused" % (len(far.came), len(bus) - 1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
