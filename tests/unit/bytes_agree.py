#!/usr/bin/env python3
"""Bytes and ByteBuffer on the C backend, on stage 0 and (with --native RT) on the native
backend must behave as one independent model says, operation by operation and stop by stop.

    bytes_agree.py CAPSTANC [COUNT] [SEED] [--native RT]

A small Capstan driver (DRIVER below) reads a script of operations from a file and prints one
line per operation, always as numbers: nothing converts Bytes to text. A script is a random
sequence over every operation the types have:

  ByteBuffer  byte_buffer(capacity), push, set, at, len, append, freeze, and a run of several
              thousand pushes, so that buffers cross the native runtime's 4096-byte chunks
  Bytes       bytes_of_text (from the script's own bytes, all 256 values), bytes_of_list
              (values inside and outside 0..255), len, at, slice, == and !=, and text_of_bytes
              (text only when the bytes are well-formed UTF-8 with no NUL)

with operands drawn from both sides of every bound: positions -1, 0, len - 1, len and beyond,
byte values -1, 0, 255, 256, capacities -1 and 2^30 + 1. The model (a Python bytearray and
bytes) says for each script what is printed and, where an operation must stop the program,
with which message and CWE. Each implementation must print exactly the model's lines, exit
with the model's status (0, or 101 at a stop) and name the model's message and CWE.

A wrong expectation is planted as a negative control (a script whose model output is altered
by one number): the comparison must notice it.
"""
import os
import platform
import random
import subprocess
import sys
import tempfile

# Every Capstan program is linked as it ships, by tools/capstan-cc (static-pie against musl on
# Linux, the hardened runtime on macOS): one linked any other way refuses to run. CC, if set,
# names the C compiler under it.
# CAPSTAN_TEST_LINK (tests/coverage.py) names a linker that itself goes through tools/capstan-cc.
CAPSTAN_LINK = os.environ.get("CAPSTAN_TEST_LINK") or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools", "capstan-cc")

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# Decision 18: a program reaches the files its command line names only through the directories
# bin/capstan-launch opens and passes. launched(cmd) runs cmd (its program is all of cmd) so.
def launched(cmd):
    return [sys.executable, "-I", "-S", os.path.join(ROOT, "bin", "capstan-launch"), "--command-words", str(len(cmd))] + cmd
MAX = 1 << 30

DRIVER = r'''
int hexv(int c) { if (c >= 'a') { return c - 'a' + 10; } return c - '0'; }
// The script's byte p. The scripts are fixed text of this program (scripts_source() below): a
// number read out of a file would be labelled, and could not choose a position or a size.
int byte(string d, int p) { return hexv(d.at(2 * p)) * 16 + hexv(d.at(2 * p + 1)); }
int num(string d, int p) { return byte(d, p) * 256 + byte(d, p + 1) - 1000; }
Tainted text(string d, int p, int n) {
    List<Tainted> out = new List<Tainted>();
    for (int i = 0; i < n; i += 1) { out.push(taint_char(byte(d, p + i))); }
    return join(out, "");
}
void show(Bytes b) {
    ByteInt sum = 0;
    ByteInt mix = 0;
    for (int i = 0; i < b.len(); i += 1) {
        sum += b.at(i);
        mix = (mix * 31 + b.at(i) + 1) % 1000003;
    }
    LogText line = "bytes " + int_to_str(b.len()) + " " + int_to_str(sum) + " " + int_to_str(mix);
    for (int i = 0; i < b.len() && i < 24; i += 1) { line = line + " " + int_to_str(b.at(i)); }
    println(line);
}
int main() {
    List<Tainted> a = args(1, 4096, 4096);
    if (a.len() != 1) { return 2; }
    // The argument picks a script by its number.
    if (let d = script_of(a[0])) {
        ByteBuffer buf = byte_buffer(0);
        Bytes cur = bytes("");
        Bytes prev = bytes("");
        int p = 0;
        while (2 * p < d.len()) {
            int op = byte(d, p);
            p += 1;
            if (op == 'B') {
                buf = byte_buffer(num(d, p) * 65536 + num(d, p + 2));
                p += 4;
                println("buffer " + int_to_str(buf.len()));
            } else if (op == 'p') {
                buf.push(num(d, p));
                p += 2;
                println("pushed " + int_to_str(buf.len()));
            } else if (op == 'R') {
                int count = num(d, p);
                int seed = num(d, p + 2);
                p += 4;
                for (int i = 0; i < count; i += 1) { buf.push((i * 7 + seed) % 256); }
                println("run " + int_to_str(buf.len()));
            } else if (op == 's') {
                buf.set(num(d, p), num(d, p + 2));
                p += 4;
                println("set");
            } else if (op == 'a') {
                println("at " + int_to_str(buf.at(num(d, p))));
                p += 2;
            } else if (op == 'l') {
                println("len " + int_to_str(buf.len()));
            } else if (op == 'A') {
                buf.append(cur);
                println("appended " + int_to_str(buf.len()));
            } else if (op == 'f') {
                prev = cur;
                cur = buf.freeze();
                show(cur);
                println("left " + int_to_str(buf.len()));
            } else if (op == 'c') {
                Bytes part = cur.slice(num(d, p), num(d, p + 2));
                p += 4;
                prev = cur;
                cur = part;
                show(cur);
            } else if (op == 'g') {
                println("byte " + int_to_str(cur.at(num(d, p))));
                p += 2;
            } else if (op == 'n') {
                println("length " + int_to_str(cur.len()));
            } else if (op == 'e') {
                if (cur == prev) { println("equal"); }
                if (cur != prev) { println("differ"); }
            } else if (op == 't') {
                int k = num(d, p);
                p += 2;
                prev = cur;
                cur = bytes_of_text(text(d, p, k));
                p += k;
                show(cur);
            } else if (op == 'u') {
                if (let text = text_of_bytes(cur)) {
                    if (bytes_of_text(text) == cur) { println("text " + int_to_str(text.len())); } else { println("text changed"); }
                } else {
                    println("not text");
                }
            } else if (op == 'L') {
                int k = num(d, p);
                p += 2;
                List<int> values = new List<int>();
                for (int i = 0; i < k; i += 1) { values.push(num(d, p + 2 * i)); }
                p += 2 * k;
                if (let made = bytes_of_list(values)) {
                    prev = cur;
                    cur = made;
                    show(cur);
                } else {
                    println("none");
                }
            } else {
                return 3;
            }
        }
        println("end");
        return 0;
    }
    return 4;
}
'''


class Stop(Exception):
    def __init__(self, message, cwe):
        self.message, self.cwe = message, cwe


def enc(v):
    v += 1000
    assert 0 <= v < 65536, v
    return bytes([v >> 8, v & 255])


def show(b):
    mix = 0
    for x in b:
        mix = (mix * 31 + x + 1) % 1000003
    return " ".join(["bytes", str(len(b)), str(sum(b)), str(mix)] + [str(x) for x in b[:24]])


def is_text(b):
    """text_of_bytes(): well-formed UTF-8 (Python's strict decoder refuses overlong forms,
    surrogates and anything above U+10FFFF) with no NUL."""
    if 0 in b:
        return False
    try:
        b.decode("utf-8")
    except UnicodeDecodeError:
        return False
    return True


# Pieces of text and of almost-text: every sequence length at its first and last code point,
# and the forms a decoder must refuse (NUL, a lone continuation byte, overlong forms, a
# surrogate, above U+10FFFF, a truncated sequence, the bytes that never occur).
TEXT_PIECES = [b"a", b"hello, world", b"\x7f", b"\n", b"\xc2\x80", b"\xdf\xbf", b"\xe0\xa0\x80", b"\xed\x9f\xbf",
               b"\xee\x80\x80", b"\xef\xbf\xbf", b"\xf0\x90\x80\x80", b"\xf4\x8f\xbf\xbf", "\u00e9\u20ac\U0001d11e".encode("utf-8")]
NOT_TEXT_PIECES = [b"\x00", b"\x80", b"\xbf", b"\xc0\x80", b"\xc1\xbf", b"\xe0\x9f\xbf", b"\xed\xa0\x80", b"\xed\xbf\xbf",
                   b"\xf0\x8f\xbf\xbf", b"\xf4\x90\x80\x80", b"\xf5\x80\x80\x80", b"\xfe", b"\xff", b"\xc2", b"\xe2\x82",
                   b"\xf0\x9f\x98", b"\xc2a", b"\xe2\x82a"]


def model(ops):
    """What a script prints, and the stop it ends in (or None)."""
    out, buf, cur, prev = [], bytearray(), b"", b""
    try:
        for op in ops:
            k = op[0]
            if k == "B":
                cap = op[1] * 65536 + op[2]
                if cap < 0 or cap > MAX:
                    raise Stop("byte_buffer() capacity outside 0..2^30", "CWE-789")
                buf = bytearray()
                out.append("buffer 0")
            elif k == "p":
                if op[1] < 0 or op[1] > 255:
                    raise Stop("byte value outside 0..255", "CWE-704")
                buf.append(op[1])
                out.append("pushed %d" % len(buf))
            elif k == "R":
                for i in range(op[1]):
                    buf.append((i * 7 + op[2]) % 256)
                out.append("run %d" % len(buf))
            elif k == "s":
                if op[1] < 0 or op[1] >= len(buf):
                    raise Stop("ByteBuffer index out of bounds", "CWE-787")
                if op[2] < 0 or op[2] > 255:
                    raise Stop("byte value outside 0..255", "CWE-704")
                buf[op[1]] = op[2]
                out.append("set")
            elif k == "a":
                if op[1] < 0 or op[1] >= len(buf):
                    raise Stop("ByteBuffer index out of bounds", "CWE-125")
                out.append("at %d" % buf[op[1]])
            elif k == "l":
                out.append("len %d" % len(buf))
            elif k == "A":
                buf += cur
                out.append("appended %d" % len(buf))
            elif k == "f":
                prev, cur, buf = cur, bytes(buf), bytearray()
                out.append(show(cur))
                out.append("left 0")
            elif k == "c":
                if op[1] < 0 or op[2] < op[1] or op[2] > len(cur):
                    raise Stop("Bytes slice out of bounds", "CWE-125")
                prev, cur = cur, cur[op[1]:op[2]]
                out.append(show(cur))
            elif k == "g":
                if op[1] < 0 or op[1] >= len(cur):
                    raise Stop("Bytes index out of bounds", "CWE-125")
                out.append("byte %d" % cur[op[1]])
            elif k == "n":
                out.append("length %d" % len(cur))
            elif k == "e":
                out.append("equal" if cur == prev else "differ")
            elif k == "t":
                prev, cur = cur, op[1]
                out.append(show(cur))
            elif k == "u":
                out.append("text %d" % len(cur) if is_text(cur) else "not text")
            elif k == "L":
                if all(0 <= v <= 255 for v in op[1]):
                    prev, cur = cur, bytes(op[1])
                    out.append(show(cur))
                else:
                    out.append("none")
    except Stop as s:
        return out, s
    out.append("end")
    return out, None


def encode(ops):
    parts = []
    for op in ops:
        k = op[0]
        if k == "t":
            parts.append(b"t" + enc(len(op[1])) + op[1])
        elif k == "L":
            parts.append(b"L" + enc(len(op[1])) + b"".join(enc(v) for v in op[1]))
        else:
            parts.append(k.encode() + b"".join(enc(v) for v in op[1:]))
    return b"".join(parts)


def script(r, stop_wanted):
    """A random script; with stop_wanted, operands may fall outside the bounds."""
    ops, blen, clen = [], 0, 0          # the model's lengths, tracked so most operands are in range
    def pos(n):
        edge = [0, n - 1, n // 2] if n > 0 else [0]
        if stop_wanted and r.random() < 0.08:
            return r.choice([-1, n, n + 1, n + 300])
        return max(0, r.choice(edge + [r.randrange(n) if n > 0 else 0]))
    def val():
        if stop_wanted and r.random() < 0.05:
            return r.choice([-1, 256, 257, 1000, -1000])
        return r.choice([0, 255, 127, 128, r.randrange(256)])
    for _ in range(r.randint(8, 40)):
        k = r.choice("ppppRsaalAffccggneettuuuLLB")
        if k == "B":
            if stop_wanted and r.random() < 0.3:
                ops.append(("B",) + r.choice([(-1, 0), (0, -1), (16384, 1), (16385, 0), (20000, 0)]))
            else:
                ops.append(("B",) + r.choice([(0, 0), (0, 1), (0, 4096), (1, 0)]))
            blen = 0
        elif k == "p":
            ops.append(("p", val())); blen += 1
        elif k == "R":
            if blen > 40000: continue
            n = r.choice([1, 100, 4095, 4096, 4097, 9000])
            ops.append(("R", n, r.randrange(256))); blen += n
        elif k == "s":
            if blen == 0 and not stop_wanted: continue
            ops.append(("s", pos(blen), val()))
        elif k == "a":
            if blen == 0 and not stop_wanted: continue
            ops.append(("a", pos(blen)))
        elif k == "l":
            ops.append(("l",))
        elif k == "A":
            if blen + clen > 60000: continue
            ops.append(("A",)); blen += clen
        elif k == "f":
            ops.append(("f",)); clen, blen = blen, 0
        elif k == "c":
            a = pos(clen) if clen else 0
            b = r.choice([a, clen, min(clen, a + r.randrange(1, 5000))])
            if stop_wanted and r.random() < 0.08:
                a, b = r.choice([(-1, clen), (0, clen + 1), (clen, clen - 1) if clen else (1, 0), (clen + 1, clen + 1)])
            ops.append(("c", a, b)); clen = max(0, b - a)
        elif k == "g":
            if clen == 0 and not stop_wanted: continue
            ops.append(("g", pos(clen)))
        elif k == "n":
            ops.append(("n",))
        elif k == "e":
            ops.append(("e",))
        elif k == "t":
            data = bytes(r.randrange(256) for _ in range(r.choice([0, 1, 2, 30, 300])))
            if r.random() < 0.6:
                # text, or text with one piece in it that is not: random bytes are almost never text
                pieces = [r.choice(TEXT_PIECES) for _ in range(r.randint(0, 12))]
                if pieces and r.random() < 0.4:
                    pieces[r.randrange(len(pieces))] = r.choice(NOT_TEXT_PIECES)
                data = b"".join(pieces)
            ops.append(("t", data)); clen = len(data)
        elif k == "u":
            ops.append(("u",))
        elif k == "L":
            values = [r.randrange(256) for _ in range(r.choice([0, 1, 3, 40]))]
            if values and r.random() < 0.3:
                values[r.randrange(len(values))] = r.choice([-1, 256, 300, -1000, 64000])
            ops.append(("L", values))
            if all(0 <= v <= 255 for v in values): clen = len(values)
    return ops


def scripts_source(scripts):
    """script_of(): the encoded script whose number the argument is."""
    lines = ["string? script_of(Tainted n) {"]
    lines += ['    if (n == "%d") { return "%s"; }' % (i, encode(ops).hex()) for i, ops in enumerate(scripts)]
    return "\n".join(lines + ["    return none;", "}", ""])


def fixed_scripts():
    """Every stop once, by itself, and the boundaries that must not stop."""
    every = bytes(range(256))
    base = [("t", every), ("n",), ("g", 0), ("g", 255), ("c", 0, 256), ("c", 256, 256), ("e",), ("c", 0, 0), ("e",)]
    out = [base, [("L", list(range(256)))], [("L", [])], [("B", 0, 0), ("l",), ("f",), ("f",), ("e",)],
           [("B", 1, 0), ("p", 0), ("p", 255), ("a", 0), ("a", 1), ("s", 1, 0), ("s", 0, 255), ("f",)],
           [("R", 4096, 1), ("s", 4095, 9), ("a", 4095), ("f",), ("A",), ("A",), ("R", 1, 0), ("A",), ("f",), ("c", 4095, 8193)],
           [("R", 9000, 5), ("s", 0, 1), ("s", 4096, 2), ("s", 8999, 3), ("a", 4096), ("f",), ("g", 8999), ("g", 4096)]]
    for bad in [("p", 256), ("p", -1), ("a", 1), ("a", -1), ("s", 1, 0), ("s", -1, 0), ("s", 0, 256), ("s", 0, -1), ("s", 1, 256),
                ("g", 0), ("g", -1), ("c", 0, 1), ("c", -1, 0), ("c", 1, 0), ("B", -1, 0), ("B", 16384, 1), ("B", 0, -1)]:
        out.append([("p", 7), bad, ("l",)])
    # after freeze() the buffer is empty: its old positions are out of bounds
    out.append([("p", 1), ("p", 2), ("f",), ("a", 0)])
    out.append([("p", 1), ("p", 2), ("f",), ("s", 0, 9)])
    out.append([("p", 1), ("p", 2), ("f",), ("g", 2)])
    # text_of_bytes(): every piece by itself, all the text together, the empty sequence, and a
    # sequence cut short by slice()
    out.append([("u",), ("t", b"".join(TEXT_PIECES)), ("u",), ("c", 0, 0), ("u",)])
    for piece in TEXT_PIECES + NOT_TEXT_PIECES:
        out.append([("t", piece), ("u",), ("t", b"ab" + piece + b"cd"), ("u",)])
    euro = "\u20ac".encode("utf-8")
    out.append([("t", euro + euro), ("u",), ("c", 0, 5), ("u",), ("c", 0, 3), ("u",), ("c", 1, 3), ("u",)])
    return out


def main():
    argv = sys.argv[1:]
    native_rt = None
    if "--native" in argv:
        i = argv.index("--native")
        native_rt = argv[i + 1]
        del argv[i:i + 2]
    capstanc = os.path.abspath(argv[0])
    count = int(argv[1]) if len(argv) > 1 else 150
    r = random.Random(int(argv[2]) if len(argv) > 2 else 1)
    scripts = fixed_scripts()
    scripts += [script(r, False) for _ in range(count // 2)] + [script(r, True) for _ in range(count - count // 2)]
    # negative control: a model output altered by one number must be noticed by every implementation
    control = [("R", 300, 3), ("f",), ("n",)]
    scripts.append(control)
    cc = CAPSTAN_LINK
    work = tempfile.mkdtemp()
    src = os.path.join(work, "bytes_driver.cap")
    with open(src, "w") as f:
        f.write(DRIVER + scripts_source(scripts))
    impls = []
    c = os.path.join(work, "d.c")
    subprocess.run([capstanc, "build", "-o", c, src], check=True)
    subprocess.run([cc, "-O1", "-std=gnu11", "-w", "-I" + os.path.join(ROOT, "runtime"), c, "-o", os.path.join(work, "d")], check=True)
    impls.append(("C backend", [os.path.join(work, "d")]))
    s0 = os.path.join(work, "d0.py")
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "bootstrap/capstan0.py"), s0, src], check=True)
    impls.append(("stage 0", [sys.executable, "-I", s0]))
    if native_rt:
        if platform.system() != "Linux" or platform.machine() != "x86_64":
            sys.exit("bytes_agree: --native needs Linux x86-64")
        n = os.path.join(work, "dn")
        subprocess.run([capstanc, "native", "-o", n, "--rt", native_rt, src], check=True)
        os.chmod(n, 0o700)
        impls.append(("native backend", [n]))
    bad, stops, ops_run = [], 0, 0

    def check(number, want, stop):
        faults = []
        for name, cmd in impls:
            got = subprocess.run(launched(cmd) + [str(number)], capture_output=True, timeout=120)
            lines = got.stdout.decode("latin-1").split("\n")
            if lines and lines[-1] == "":
                lines.pop()
            err = got.stderr.decode("latin-1")
            if lines != want:
                first = next((i for i, (x, y) in enumerate(zip(lines, want)) if x != y), min(len(lines), len(want)))
                faults.append("%s: line %d is %r, the model says %r" % (name, first + 1, lines[first:first + 1], want[first:first + 1]))
            elif stop is None and (got.returncode != 0 or err):
                faults.append("%s: exit %d %r, the model says it ends normally" % (name, got.returncode, err[:120]))
            elif stop is not None and (got.returncode != 101 or stop.message not in err or stop.cwe not in err):
                faults.append("%s: exit %d %r, the model says it stops with %s (%s)" % (name, got.returncode, err[:160], stop.message, stop.cwe))
        return faults

    for number, ops in enumerate(scripts):
        want, stop = model(ops)
        ops_run += len(want)
        stops += stop is not None
        for fault in check(number, want, stop):
            bad.append((ops, fault))
    want, stop = model(control)
    wrong = list(want)
    wrong[2] = "length 301"
    planted = check(len(scripts) - 1, wrong, stop)
    if len(planted) != len(impls):
        bad.append((control, "negative control: a wrong expected length was noticed by %d of %d implementations" % (len(planted), len(impls))))
    for ops, fault in bad[:6]:
        print("  %s\n    script: %r" % (fault, ops[:12]))
    print("Bytes and ByteBuffer: %s agree with the model on %d of %d scripts (%d operations, %d ending in a stop with the model's message and CWE); a wrong expectation is noticed"
          % (", ".join(n for n, _ in impls), len(scripts) - len({id(o) for o, _ in bad}), len(scripts), ops_run, stops))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
