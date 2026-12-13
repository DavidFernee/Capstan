#!/usr/bin/env python3
"""escape_log(), escape_html() and read_line() in the native runtime (lib/native/rt.cap)
against the C runtime, byte for byte, on adversarial input: control bytes, backslashes,
quotes and markup, valid, invalid and hostile UTF-8, runs long enough to cross the
runtime's 1,024-piece blocks and the 64 KiB input buffer, empty lines, and input without
a final newline. Also checks that escaping a megabyte of untrusted bytes natively stays
within a heap a small multiple of its output (it was twenty times the input).

usage: escapes_agree.py C_EXECUTABLE NATIVE_EXECUTABLE SCRATCH_DIR [seed]"""
import os, random, subprocess, sys

cexe, nexe, work = sys.argv[1], sys.argv[2], sys.argv[3]
# Decision 18: the programs reach the file they write only through the directory
# bin/capstan-launch opens and passes.
LAUNCH = [sys.executable, "-I", "-S", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "bin", "capstan-launch")]
r = random.Random(int(sys.argv[4]) if len(sys.argv) > 4 else 1)
os.makedirs(work, exist_ok=True)

ASCII = bytes(range(32, 127))
POOL = [b"\\", b"\\x41", b"\\\\", b"&", b"<", b">", b'"', b"'", b"\x00", b"\x01", b"\x07", b"\x08", b"\t", b"\x0b",
        b"\x0c", b"\r", b"\x1b", b"\x1b[31m", b"\x7f", b"\x80", b"\x9f", b"\xa0", b"\xbf", b"\xc0", b"\xc1", b"\xc2",
        b"\xc2\x80", b"\xc2\x9f", b"\xc2\xa0", b"\xdf\xbf", b"\xe0\x80\x80", b"\xe0\xa0\x80", b"\xed\x9f\xbf",
        b"\xed\xa0\x80", b"\xef\xbb\xbf", b"\xef\xbf\xbd", b"\xe2\x80\xa8", b"\xe2\x80\xa9", b"\xe2\x80\xae",
        b"\xe2\x81\xa6", b"\xd8\x9c", b"\xe2\x80\x8e", b"\xf0\x9f\x98\x80", b"\xf0\x80\x80\x80", b"\xf4\x8f\xbf\xbf",
        b"\xf4\x90\x80\x80", b"\xf5", b"\xff", b"\xe2\x82", b"\xf0\x9f", "é".encode(), "日本語".encode(), b"a", b" ", b"="]


def fragment(n):
    out = []
    for _ in range(n):
        k = r.random()
        if k < 0.45:
            out.append(bytes(r.choice(ASCII) for _ in range(r.randint(1, 12))))
        elif k < 0.95:
            out.append(r.choice(POOL))
        else:
            out.append(bytes([r.randrange(256)]))
    return b"".join(out).replace(b"\n", b"\x0b")


lines = [b"", b"plain text", b"\\", b"&<>\"'", b"\x00", b"\xff", b"a" * 1023, b"a" * 1024, b"a" * 1025]
lines += [bytes([b]) for b in range(256) if b != 10]
lines += [bytes([b, c]) for b in (0x5c, 0x26, 0xc2, 0xe2, 0xef, 0xf0) for c in range(256) if c != 10]
lines += [fragment(r.randint(0, 40)) for _ in range(3000)]
lines += [b"\x01" * 5000, b"&" * 5000, b"\\" * 5000, b"\xff" * 3000, b"<a>" * 2000, "é".encode() * 4000,
          b"x" * 65535, b"y" * 65536, b"z" * 65537, b"\x02" * 70000, fragment(60000), b"k" * 1048576]
inputs = {"lines": b"\n".join(lines) + b"\n",
          "lines-no-final-newline": b"\n".join(lines[:400]) + b"\nlast line without a newline",
          "lines-empty": b"", "lines-only-newlines": b"\n\n\n",
          "bytes": b"\n".join(lines[:2000]) + b"\n\x00\n\\\n",
          "bytes-control": b"\x01" * 1048576, "bytes-markup": b"&" * 1048576,
          "bytes-random": bytes(r.randrange(256) for _ in range(300000))}


def run(exe, mode, data, tag, env=None):
    path = os.path.join(work, tag + ".html")
    if os.path.exists(path):
        os.remove(path)
    p = subprocess.run(LAUNCH + [exe, mode.split("-")[0], path], input=data, capture_output=True, env=env, timeout=300)
    html = open(path, "rb").read() if os.path.exists(path) else None
    return p.returncode, p.stdout, p.stderr, html


bad = []
total = 0
for name, data in inputs.items():
    c = run(cexe, name, data, "c")
    n = run(nexe, name, data, "n")
    total += len(data)
    if c != n or c[0] != 0:
        where = [what for what, x, y in zip(("status", "stdout", "stderr", "html"), c, n) if x != y]
        bad.append(f"{name}: differs in {', '.join(where) or 'nothing, but status ' + str(c[0])}")
# Over the limit: the same stop.
over = b"q" * 1048577 + b"\n"
c, n = run(cexe, "lines", over, "c"), run(nexe, "lines", over, "n")
if c != n or c[0] != 101 or b"read_line() input exceeds explicit byte limit" not in c[2]:
    bad.append("a line one byte over the limit does not stop both the same way")
# A megabyte of bytes that all need escaping, natively, within a 32 MiB heap (the output
# is 4 MiB of \xNN and 3 MiB of U+FFFD; one list word and several strings a byte needed more).
env = dict(os.environ, CAPSTAN_MAX_HEAP="32M")
small = run(nexe, "bytes", b"\x01" * 1048576, "n", env)
if small[0] != 0 or small[1] != b"\\x01" * 1048576 + b"\n":
    bad.append(f"1 MiB of control bytes is not escaped within a 32 MiB heap (status {small[0]}: {small[2][:80]!r})")
if bad:
    print("escapes: native and C runtimes differ: " + "; ".join(bad))
    sys.exit(1)
print(f"escape_log, escape_html and read_line: native and C runtimes agree byte for byte on {len(inputs)} "
      f"adversarial inputs ({total} bytes), and 1 MiB of control bytes is escaped within a 32 MiB heap")
