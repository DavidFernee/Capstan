"""Calls tests/net/parts.cap: one letter, some bytes in, numbers out."""

import struct
import subprocess


def num(n):
    return struct.pack(">Q", n)


class Parts:
    def __init__(self, program):
        self.p = subprocess.Popen([program], stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    def raw(self, call, *args):
        out = call.encode() + bytes([len(args)])
        for a in args:
            out += struct.pack(">I", len(a)) + a
        self.p.stdin.write(out)
        self.p.stdin.flush()
        line = self.p.stdout.readline()
        if not line.endswith(b"\n"):
            raise SystemExit(f"the library stopped on call {call} {[a.hex() for a in args]}")
        return line.decode().strip()

    def __call__(self, call, *args):
        """Numbers as int, bytes as bytes, None for "none"; or a string that says why it was refused."""
        line = self.raw(call, *args)
        if line.startswith("refused"):
            return line[8:]
        got = []
        for word in line.split(" "):
            if word == "none":
                got.append(None)
            elif word.startswith("x"):
                got.append(bytes(int(n) for n in word.split(".")[1:]))
            elif word.lstrip("-").isdigit():
                got.append(int(word))
            elif word:
                got.append(word)
        return got
