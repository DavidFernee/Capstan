#!/usr/bin/env python3
"""escape_csv(), csv_int(), csv_row() and csv_row_of() on the C backend, on stage 0 and (with
--native RT) on the native backend must write, byte for byte, what one independent model says,
and what they write must read back, with a strict RFC 4180 reader, as exactly the cells given.

    csv_agree.py CAPSTANC [COUNT] [SEED] [--native RT]

A small Capstan driver (DRIVER below) reads a script from a file: records, each a list of cells,
each cell text (any bytes) or a number. It builds every record with the constructors the language
has (docs/proposals/SINK-TYPES-CSV-V0.1.md): csv_row() of one to four fields, csv_row_of() of a
list of any length (none for an empty list), rows collected in a List<CsvRow> and joined, and
CsvText built with `+` and `+=`. It writes the CsvText with write_csv_file().

The model here is written from the document, not from any of the three implementations:

  text    '"', then "'" if the cell would be read as a formula, then the cell with each '"'
          doubled, then '"'. A formula: after leading spaces, the first byte is one of
          = + - @ TAB CR LF VT FF, or the bytes are the full-width = + - @ (EF BC 9D/8B/8D/A0)
  number  the decimal digits, '-' first for a negative number, not quoted
  record  its fields with ',' between them and CR LF after the last
  file    the records, one after another

For every script each implementation's file must equal the model's. The model's bytes are then
read by a strict RFC 4180 parser (below: a quote only at the start of a field, doubled inside
one, a field ends only at ',' or CR LF, a record only at CR LF): it must give back the same
number of records and fields, each text cell unchanged but for the apostrophe, each number
unquoted digits; and no cell it reads begins, after spaces, with a formula byte, except a
negative number, which is '-' and digits only.

Cells are drawn from the bytes that matter (quote, comma, CR, LF, every formula leader with and
without leading spaces, the full-width forms and their near misses, NUL, bytes above 127) and
numbers from both ends of the range, INT64_MIN included. A wrong expectation is planted as a
negative control and must be noticed by every implementation.
"""
import os
import platform
import random
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
I64MIN, I64MAX = -(1 << 63), (1 << 63) - 1

DRIVER = r'''
int num(Tainted d, int p) { return d.at(p) * 256 + d.at(p + 1); }
int main() {
    List<string> a = args(2, 4096, 8192);
    if (a.len() != 2) { return 2; }
    if (let d = read_file(a[0], 4194304)) {
        CsvText out = "";
        List<CsvRow> kept = new List<CsvRow>();
        int p = 0;
        while (p < d.len()) {
            int mode = d.at(p);
            int n = d.at(p + 1);
            p += 2;
            List<CsvField> fs = new List<CsvField>();
            for (int i = 0; i < n; i += 1) {
                int kind = d.at(p);
                int len = num(d, p + 1);
                p += 3;
                Tainted cell = d.slice(p, p + len);
                p += len;
                if (kind == 'I') {
                    if (let v = validate_int(cell)) { fs.push(csv_int(v)); } else { return 3; }
                } else {
                    fs.push(escape_csv(cell));
                }
            }
            if (mode == 'L') {
                if (let row = csv_row_of(fs)) {
                    out += row;
                    println("row");
                } else {
                    println("none");
                }
            } else if (mode == 'K') {
                if (let held = csv_row_of(fs)) { kept.push(held); } else { println("none"); }
            } else if (mode == 'J') {
                out = out + join(kept, "");
                kept = new List<CsvRow>();
            } else if (n == 1) {
                out += csv_row(fs[0]);
            } else if (n == 2) {
                out = out + csv_row(fs[0], fs[1]);
            } else if (n == 3) {
                CsvRow three = csv_row(fs[0], fs[1], fs[2]);
                CsvText both = "";
                both = three + both;
                out += both;
            } else if (n == 4) {
                CsvText four = csv_row(fs[0], fs[1], fs[2], fs[3]);
                out = out + four;
            } else {
                return 4;
            }
        }
        out += join(kept, "");
        if (!write_csv_file(a[1], out)) { return 5; }
        return 0;
    }
    return 6;
}
'''
FULLWIDTH = [b"\xef\xbc\x9d", b"\xef\xbc\x8b", b"\xef\xbc\x8d", b"\xef\xbc\xa0"]
LEADERS = b"=+-@\t\r\n\x0b\x0c"


def formula(cell):
    """The document's rule C2, written out."""
    i = 0
    while i < len(cell) and cell[i] == 0x20:
        i += 1
    if i >= len(cell):
        return False
    return cell[i] in LEADERS or cell[i:i + 3] in FULLWIDTH


def field(cell):
    if isinstance(cell, int):
        return str(cell).encode()
    return b'"' + (b"'" if formula(cell) else b"") + cell.replace(b'"', b'""') + b'"'


def model(script):
    """(the file's bytes, the lines printed, the records as lists of cells)."""
    out, lines, records, kept = [], [], [], []
    for mode, cells in script:
        if mode == "J":
            out += [r for r, _ in kept]
            records += [c for _, c in kept]
            kept = []
            continue
        if mode in "LK" and not cells:
            lines.append("none")
            continue
        row = b",".join(field(c) for c in cells) + b"\r\n"
        if mode == "K":
            kept.append((row, cells))
            continue
        if mode == "L":
            lines.append("row")
        out.append(row)
        records.append(cells)
    out += [r for r, _ in kept]
    records += [c for _, c in kept]
    return b"".join(out), lines, records


def encode(script):
    out = bytearray()
    for mode, cells in script:
        out += mode.encode() + bytes([len(cells)])
        for c in cells:
            body = str(c).encode() if isinstance(c, int) else c
            out += (b"I" if isinstance(c, int) else b"T") + bytes([len(body) >> 8, len(body) & 255]) + body
    return bytes(out)


def rfc4180(data):
    """A strict reader: the records of `data`, each a list of (quoted, bytes); raises ValueError."""
    records, fields, i, n = [], [], 0, len(data)
    while i < n:
        if data[i:i + 1] == b'"':
            j, value = i + 1, bytearray()
            while True:
                if j >= n:
                    raise ValueError("a quoted field is not closed")
                if data[j] == 0x22:
                    if data[j + 1:j + 2] == b'"':
                        value.append(0x22)
                        j += 2
                        continue
                    break
                value.append(data[j])
                j += 1
            fields.append((True, bytes(value)))
            i = j + 1
        else:
            j = i
            while j < n and data[j] not in b',"\r\n':
                j += 1
            if data[j:j + 1] == b'"':
                raise ValueError("a quote inside an unquoted field at byte %d" % j)
            fields.append((False, data[i:j]))
            i = j
        if data[i:i + 1] == b",":
            i += 1
            if i >= n:
                raise ValueError("the file ends after a comma")
            continue
        if data[i:i + 2] == b"\r\n":
            records.append(fields)
            fields = []
            i += 2
            continue
        raise ValueError("byte %d after a field is neither ',' nor CR LF" % i)
    if fields:
        raise ValueError("the last record has no line break")
    return records


def read_back(data, records):
    """What is wrong with `data` as CSV for `records`, or ''."""
    try:
        got = rfc4180(data)
    except ValueError as e:
        return "not RFC 4180: %s" % e
    if len(got) != len(records):
        return "%d records read, %d written" % (len(got), len(records))
    for row, cells in zip(got, records):
        if len(row) != len(cells):
            return "a record of %d cells reads as %d fields: %r" % (len(cells), len(row), row[:4])
        for (quoted, value), cell in zip(row, cells):
            if isinstance(cell, int):
                if quoted or not re.fullmatch(rb"-?[0-9]+", value) or int(value) != cell:
                    return "the number %d reads as %r" % (cell, value)
                continue
            want = (b"'" if formula(cell) else b"") + cell
            if not quoted or value != want:
                return "the cell %r reads as %r" % (cell, value)
            if formula(value):
                return "the cell %r reads as the formula %r" % (cell, value)
    return ""


POOL = [b'"', b'""', b",", b"\r", b"\n", b"\r\n", b"=", b"+", b"-", b"@", b"\t", b"\x0b", b"\x0c", b" ", b"  ", b"'",
        b"\x00", b"\xff", b"\xef", b"\xbc", b"\x9d", b"\xef\xbc", b"a", b"1", b"=cmd|' /C calc'!A0", b"\\", b";"] + FULLWIDTH
NUMBERS = [0, 1, -1, 9, -9, 10, -10, I64MAX, I64MIN, I64MIN + 1, I64MAX - 1, 1 << 32, -(1 << 32)]


def cell(r):
    k = r.randint(0, 9)
    if k == 0:
        return r.choice(NUMBERS)
    if k == 1:
        return r.randint(I64MIN, I64MAX)
    if k == 2:
        return b" " * r.randint(0, 3) + r.choice([bytes([b]) for b in LEADERS] + FULLWIDTH) + bytes(r.randrange(256) for _ in range(r.randint(0, 4)))
    if k == 3:
        return bytes(r.randrange(256) for _ in range(r.randint(0, 40)))
    return b"".join(r.choice(POOL) for _ in range(r.randint(0, 8)))


def script(r):
    out = []
    for _ in range(r.randint(1, 12)):
        mode = r.choice("RRRLLKJ")
        if mode == "J":
            out.append(("J", []))
        elif mode == "R":
            out.append(("R", [cell(r) for _ in range(r.randint(1, 4))]))
        else:
            out.append((mode, [cell(r) for _ in range(r.choice([0, 1, 1, 2, 3, 5, 40]))]))
    return out


def fixed_scripts():
    out = []
    # every byte by itself, and after one and two spaces
    for pad in (b"", b" ", b"  "):
        out.append([("L", [pad + bytes([b]) for b in range(128)]), ("L", [pad + bytes([b]) for b in range(128, 256)])])
    # every leader and full-width form, and the near misses of the full-width forms
    forms = [bytes([b]) for b in LEADERS] + FULLWIDTH
    out.append([("R", [f + b"1+1"]) for f in forms])
    out.append([("R", [b"   " + f, f + f, b"x" + f]) for f in forms])
    out.append([("L", [b"\xef\xbc" + bytes([b]) for b in range(0x80, 0xc0)])])
    out.append([("R", [b"\xef", b"\xef\xbc", b" \xef\xbc"]), ("R", [b"", b" ", b"   "])])
    # quotes, commas and line breaks inside a field
    out.append([("R", [b'a"b', b"c,d", b"e\r\nf", b'"']), ("R", [b'""', b'","', b"\r", b"\n"]), ("R", [b'a","b\r\n"c'])])
    # numbers at both ends, alone and between text
    out.append([("R", [n]) for n in NUMBERS])
    out.append([("R", [b"=1", I64MIN, b"-1", -1]), ("L", [I64MIN, I64MAX, 0]), ("L", [b"-5", -5])])
    # csv_row_of(): none for an empty list, and a long record
    out.append([("L", []), ("L", [b"only"]), ("L", []), ("K", []), ("L", [b"x%d" % i for i in range(200)])])
    # join(List<CsvRow>, ""): none, one, several, and rows kept to the end
    out.append([("J", []), ("K", [b"k1"]), ("J", []), ("K", [b"k2", 2]), ("K", [b"k3"]), ("J", []), ("K", [b"last"])])
    out.append([("J", [])])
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
    cc = os.environ.get("CC", "cc")
    work = tempfile.mkdtemp()
    src = os.path.join(work, "csv_driver.cap")
    with open(src, "w") as f:
        f.write(DRIVER)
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
            sys.exit("csv_agree: --native needs Linux x86-64")
        n = os.path.join(work, "dn")
        subprocess.run([capstanc, "native", "-o", n, "--rt", native_rt, src], check=True)
        os.chmod(n, 0o755)
        impls.append(("native backend", [n]))
    scripts = fixed_scripts() + [script(r) for _ in range(count)]
    bad, n_records, n_cells = [], 0, 0
    path = os.path.join(work, "script.bin")
    out_path = os.path.join(work, "out.csv")

    def check(ops, want, lines):
        faults = []
        with open(path, "wb") as f:
            f.write(encode(ops))
        for name, cmd in impls:
            if os.path.exists(out_path):
                os.remove(out_path)
            got = subprocess.run(cmd + [path, out_path], capture_output=True, timeout=120)
            printed = got.stdout.decode("latin-1").split("\n")
            if printed and printed[-1] == "":
                printed.pop()
            data = open(out_path, "rb").read() if os.path.exists(out_path) else None
            if got.returncode != 0 or got.stderr:
                faults.append("%s: exit %d %r" % (name, got.returncode, got.stderr[:160]))
            elif data != want:
                at = next((i for i, (x, y) in enumerate(zip(data or b"", want)) if x != y), min(len(data or b""), len(want)))
                faults.append("%s: the file differs from the model at byte %d: %r, the model says %r" % (name, at, (data or b"")[at:at + 24], want[at:at + 24]))
            elif printed != lines:
                faults.append("%s: printed %r, the model says %r" % (name, printed[:8], lines[:8]))
        return faults

    for ops in scripts:
        want, lines, records = model(ops)
        n_records += len(records)
        n_cells += sum(len(c) for c in records)
        why = read_back(want, records)
        if why:
            bad.append((ops, "the model's own bytes: " + why))
        for fault in check(ops, want, lines):
            bad.append((ops, fault))
    # negative controls: a wrong expectation must be noticed by every implementation, and the
    # reader must refuse the three defects the types exist to prevent
    ops = [("R", [b"a", 1]), ("L", [b"b"])]
    want, lines, records = model(ops)
    planted = check(ops, want.replace(b"\r\n", b"\n", 1), lines)
    if len(planted) != len(impls):
        bad.append((ops, "negative control: a line break of LF was noticed by %d of %d implementations" % (len(planted), len(impls))))
    for defect, what in [(b'"a""b"\r\n', "two fields with nothing between them"), (b'"a"x,"b"\r\n', "text after a field"),
                         (b'"a","b"', "a record with no line break"), (b'"=1"\r\n', "a formula cell")]:
        cells = [[b"a", b"b"]] if b"b" in defect else [[b"=1"]]
        if not read_back(defect, cells):
            bad.append((ops, "negative control: the reader accepted %s" % what))
    for ops, fault in bad[:6]:
        print("  %s\n    script: %r" % (fault, ops[:4]))
    print("CSV fields and rows: %s write the model's bytes for %d of %d scripts (%d records, %d cells), and a strict RFC 4180 reader gives every cell back with no formula; wrong expectations are noticed"
          % (", ".join(n for n, _ in impls), len(scripts) - len({id(o) for o, _ in bad}), len(scripts), n_records, n_cells))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
