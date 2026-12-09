#!/usr/bin/env python3
"""validate_name() and validate_path() agree across the implementations of path names
(docs/proposals/SINK-TYPES-PATHS-V0.1.md, decision D4), and agree with the rule as written.

  1. The generated Unicode tables (tools/unicode/gen_names.py) are the same text in the C
     runtime, the native runtime, stage 0 and the compiler; when the running Python's Unicode
     Character Database is the pinned version, they are what the generator writes.
  2. The C runtime and stage 0 give the same answer on every input of a corpus: every single code
     point, every byte, the device names, the dot rules, and random names built from the code
     points that matter (combining marks, Hangul jamo, decomposable letters, format controls).
  3. With the pinned UCD, both equal an independent statement of the rule written over
     unicodedata (general category and unicodedata.is_normalized).
  4. Given a compiler (argument 2), its own run of the validator on a whole literal agrees: a
     literal converts to PathName exactly when validate_name() accepts its value.
  5. Given a native compiler on Linux x86-64 (argument 3, with --native), the native runtime agrees.

  python3 -I tests/unit/path_names_agree.py ROOT [CAPSTANC] [--native]
"""
from __future__ import annotations

import os
import platform
import random
import re
import subprocess
import sys
import tempfile
import unicodedata

ROOT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CAPSTANC = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else ""
NATIVE = "--native" in sys.argv
CC = os.environ.get("CC", "cc")
PINNED = "15.1.0"
errors: list[str] = []


def blocks() -> list[tuple[str, dict[str, str]]]:
    out = []
    for rel in ("runtime/capstan_rt.h", "lib/native/rt.cap", "bootstrap/capstan0.py", "compiler/ast.cap"):
        text = open(os.path.join(ROOT, rel), encoding="utf-8").read()
        a = text.find("BEGIN GENERATED unicode-names")
        b = text.find("END GENERATED unicode-names")
        if a < 0 or b < a:
            errors.append(f"{rel}: no generated unicode-names block")
            continue
        found = dict(re.findall(r'(ALLOWED|CCC|DECOMP|COMP|allowed|ccc|decomp|comp)\w*\s*(?:\[\])?\s*=\s*"([A-Za-z0-9+/]*)"', text[a:b]))
        out.append((rel, {k.upper(): v for k, v in found.items()}))
    return out


tabs = blocks()
for rel, t in tabs[1:]:
    if t != tabs[0][1]:
        errors.append(f"{rel}: generated tables differ from {tabs[0][0]}")
# The oracle and the generator need the pinned Unicode data: a different version is a failure,
# never a skip (CI pins Python 3.13).
if unicodedata.unidata_version != PINNED:
    errors.append(f"Python's UCD is {unicodedata.unidata_version}, not the pinned {PINNED}: run with Python 3.13")
r = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools/unicode/gen_names.py"), "--check"], capture_output=True, text=True)
if r.returncode != 0:
    errors.append("generator: " + r.stdout.strip())

# Stage 0's implementation.
src = open(os.path.join(ROOT, "bootstrap/capstan0.py"), encoding="utf-8").read()
ns: dict = {}
exec(src[src.index("def _utf8_seq"):src.index("def _log_hostile")], ns)
exec(src[src.index("# BEGIN GENERATED unicode-names"):src.index("def b_validate_range")], ns)


def stage0(b: bytes) -> str:
    t = b.decode("latin-1")
    return ("1" if ns["b_validate_name"](t) is not None else "0") + ("1" if ns["b_validate_path"](t) is not None else "0")


# The rule as D4 states it, over unicodedata: an independent oracle.
# Decision D9: what a Windows best-fit conversion maps to '/', '\\', '.' or ':' (the published
# tables, as tools/unicode/bestfit.py reads them).
BESTFIT = {0x00A5, 0x00B4, 0x0589, 0x2044, 0x20A9, 0x2215, 0x2216, 0x2236, 0xFF0E, 0xFF0F, 0xFF1A, 0xFF3C}
DEVICES = {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$"} | {p + d for p in ("COM", "LPT") for d in "0123456789¹²³"}


def oracle_name(b: bytes) -> bool:
    if not 1 <= len(b) <= 255:
        return False
    try:
        s = b.decode("utf-8")
    except UnicodeDecodeError:
        return False
    for ch in s:
        cat = unicodedata.category(ch)
        if cat in ("Cc", "Cf", "Cs", "Co", "Cn", "Zl", "Zp") or (cat == "Zs" and ch != " ") or ch in '/\\:*?"<>|' or ord(ch) in BESTFIT:
            return False
    if s[0] in "- " or s[-1] in " ." or s == "." or s.startswith(("..", "._")):
        return False
    stem = s.split(".")[0].rstrip(" ")
    if "".join(c.upper() if "a" <= c <= "z" else c for c in stem) in DEVICES:
        return False
    return unicodedata.is_normalized("NFC", s)


def oracle(b: bytes) -> str:
    path = 0 < len(b) <= 4096 and all(oracle_name(seg) for seg in b.split(b"/"))
    return ("1" if oracle_name(b) else "0") + ("1" if path else "0")


SPECIAL: list[bytes] = []


def corpus() -> list[bytes]:
    r = random.Random(int(os.environ.get("CAPSTAN_SEED", "1")))
    out = [bytes([c]) for c in range(256)]
    out += [chr(cp).encode("utf-8") for cp in range(0x80, 0x110000, 1) if not 0xD800 <= cp < 0xE000]
    out += [b"ed\xa0\x80", b"\xc0\xaf", b"\xe0\x80\xaf", b"\xf4\x90\x80\x80", b"\xed\xbf\xbf", b"a\xff"]
    words = ["con", "CON", "nul.txt", "Aux.c", "com1", "COM9.log", "lpt0", "com¹", "LPT³.x", "com⁴", "conin$",
             "CONOUT$.txt", "con .txt", "con  ", "con. ", "a.con", "console", ".", "..", "...", "._x", ".x", "..x", "x.",
             "x..y", "-rf", "a-", " a", "a ", "a b", "my notes.txt", "résumé.txt", "résumé.txt",
             "café", "café", "가", "가", "각", "각", "a‍b", "a‌b",
             "﻿x", "a‮x", "a b", "a b", "a　b", "", "\U000f0000", "x͸", "́x",
             "x́", "ẹ́", "ẹ́", "ẛ̣", "ো", "ো", "ୋ",
             "が", "が", "̈́", "ཱི", "ཱི", "a:b", "a\\b", "a*", "a?", 'a"', "<a>", "a|b",
             "a/b", "a//b", "/a", "a/", "a/./b", "a/../b", "Å", "Å", "Ω", "Ω", "Ａ", "\U0001f600",
             "\U0001f468‍\U0001f469", "x" * 255, "x" * 256, "é" * 127, "é" * 128, "/".join(["a"] * 2048),
             "/".join(["ab"] * 1366)]
    out += [w.encode("utf-8") for w in words]
    SPECIAL.extend(w.encode("utf-8") for w in words)
    pool = [cp for cp in range(0x300, 0x370)] + [0x0323, 0x0345, 0x05B0, 0x0E38, 0x302A, 0x3099, 0x309A, 0x1DCE, 0x0F71, 0x0F72, 0x0F74, 0x0F80]
    pool += list(range(0x1100, 0x1113)) + list(range(0x1161, 0x1176)) + list(range(0x11A7, 0x11C4)) + [0xAC00, 0xAC01, 0xAC1C, 0xD7A3]
    pool += [cp for cp in range(0xC0, 0x2000) if unicodedata.decomposition(chr(cp))[:1] not in ("", "<")][:300]
    pool += [ord(c) for c in "aeiouAEIOUnNcCsSzZ .-_/"] + [0x09C7, 0x09BE, 0x09D7, 0x0B47, 0x0B3E, 0x0B56, 0x0B57, 0x0BC6, 0x0BBE, 0x0BD7,
            0x0D46, 0x0D3E, 0x0D57, 0x0CC6, 0x0CC2, 0x0CD5, 0x0CD6, 0x1025, 0x102E, 0x304B, 0x0344, 0x0F73, 0x1E9B, 0x200C, 0x200D,
            0x00AD, 0x2060, 0xFEFF, 0x0378, 0xE000, 0x2028, 0x00A0, 0x212B, 0x2126, 0x1D15E, 0x1D165, 0x1D16E, 0x0958, 0x0915, 0x093C]
    for _ in range(60000):
        out.append("".join(chr(r.choice(pool)) for _ in range(r.randint(1, 6))).encode("utf-8"))
    for _ in range(20000):
        out.append(bytes(r.choice([0x41, 0x2E, 0x2F, 0x2D, 0x20, 0x5F, 0xC3, 0xA9, 0xCC, 0x81, 0xE2, 0x80, 0x8D, 0x00]) for _ in range(r.randint(1, 8))))
    return out


inputs = corpus()
work = tempfile.mkdtemp()
c = os.path.join(work, "vn.c")
open(c, "w").write('#include "capstan_rt.h"\nstatic const char *f[] = {"x"};\n'
                   "int main(void) { cap_gc_init(); cap_files = f; static unsigned char b[8192]; int n;\n"
                   "  while ((n = getchar()) != EOF) { n = n * 256 + getchar(); for (int i = 0; i < n; i++) b[i] = (unsigned char)getchar();\n"
                   "    CapStr *s = cap_str_new((char *)b, n);\n"
                   "    putchar(cap_validate_name(s) ? '1' : '0'); putchar(cap_validate_path(s) ? '1' : '0'); }\n"
                   "  return 0; }\n")
exe = os.path.join(work, "vn")
subprocess.run([CC, "-O2", "-std=gnu11", "-w", "-I" + os.path.join(ROOT, "runtime"), c, "-o", exe], check=True)
feed = b"".join(bytes([len(x) >> 8, len(x) & 255]) + x for x in inputs)
got_c = subprocess.run([exe], input=feed, capture_output=True, check=True).stdout.decode()
got_c = [got_c[i:i + 2] for i in range(0, len(got_c), 2)]
got_s = [stage0(x) for x in inputs]
pinned = unicodedata.unidata_version == PINNED
names = sum(g[0] == "1" for g in got_c)
for x, a, b in zip(inputs, got_c, got_s):
    if a != b:
        errors.append(f"{x!r}: C runtime {a}, stage 0 {b}")
    elif pinned and a != oracle(x):
        errors.append(f"{x!r}: runtimes {a}, the rule over unicodedata {oracle(x)}")
    if len(errors) > 20:
        break


def capstan_literal(b: bytes) -> str:
    # Capstan's escapes are \n \t \r \0 \\ \" and \'; every other byte is written as itself.
    esc = {0: "\\0", 10: "\\n", 9: "\\t", 13: "\\r", 0x22: '\\"', 0x5C: "\\\\"}
    return '"' + "".join(esc.get(c, chr(c)) for c in b) + '"'


checked = 0
if CAPSTANC and not errors:
    # The compiler's run of the validator on a whole literal: one function per literal, so each
    # refusal names its line.
    # Only text the lexer takes: it refuses invalid UTF-8, raw controls and the invisible and
    # bidirectional characters (CWE-1007) before any literal is checked, which is a refusal too.
    def lexable(x: bytes) -> bool:
        try:
            t = x.decode("utf-8")
        except UnicodeDecodeError:
            return False
        return all(ch in "\0\n\t\r" or unicodedata.category(ch) not in ("Cc", "Cf", "Zl", "Zp", "Cs") for ch in t)
    sample = [x for x in SPECIAL + inputs[::150] if len(x) <= 300 and lexable(x)]
    prog = ["// generated by tests/unit/path_names_agree.py"]
    for k, x in enumerate(sample):
        prog.append(f"PathName n{k}() {{ return {capstan_literal(x)}; }}")
    prog.append("int main() { return 0; }")
    p = os.path.join(work, "lits.cap")
    open(p, "w", encoding="latin-1").write("\n".join(prog) + "\n")
    r = subprocess.run([CAPSTANC, "check", p], capture_output=True, text=True, errors="replace")
    refused = {int(m.group(1)) - 2 for m in re.finditer(r"lits\.cap:(\d+):\d+: error", r.stdout + r.stderr)}
    for k, x in enumerate(sample):
        want = stage0(x)[0] == "1"
        if want == (k in refused):
            errors.append(f"{x!r}: validate_name gives {want}, the compiler {'refuses' if k in refused else 'accepts'} the literal")
            if len(errors) > 20:
                break
    checked = len(sample)

native = 0
if NATIVE and CAPSTANC and not errors and platform.system() == "Linux" and platform.machine() in ("x86_64", "AMD64"):
    p = os.path.join(work, "vn.cap")
    open(p, "w").write("""int main() {
    while (true) {
        if (let line = read_line(8192)) {
            if (let _n = validate_name(line)) { print("1"); } else { print("0"); }
            if (let _q = validate_path(line)) { print("1"); } else { print("0"); }
        } else { return 0; }
    }
}
""")
    exe2 = os.path.join(work, "vn-native")
    subprocess.run([CAPSTANC, "native", "-o", exe2, "--rt", os.path.join(ROOT, "lib/native/rt.cap"), p], check=True)
    os.chmod(exe2, 0o755)
    sample = [x for x in SPECIAL + inputs[::7] if b"\n" not in x]
    out = subprocess.run([exe2], input=b"".join(x + b"\n" for x in sample), capture_output=True, check=True).stdout.decode()
    for k, x in enumerate(sample):
        if out[2 * k:2 * k + 2] != stage0(x):
            errors.append(f"{x!r}: native runtime {out[2 * k:2 * k + 2]}, stage 0 {stage0(x)}")
            if len(errors) > 20:
                break
    native = len(sample)

for e in errors[:20]:
    print("  " + e)
print(f"path names: {len(inputs)} inputs ({names} names), C runtime and stage 0"
      + (" and the rule over unicodedata" if pinned else f" (UCD {unicodedata.unidata_version}: oracle skipped)")
      + (f", {checked} literals in the compiler" if checked else "") + (f", {native} in the native runtime" if native else "")
      + (": agree" if not errors else f": {len(errors)} disagreements"))
sys.exit(1 if errors else 0)
