#!/usr/bin/env python3
"""validate_name() and validate_path() agree across the implementations of path names
(docs/proposals/SINK-TYPES-PATHS-V0.1.md, decision D4), and agree with the rule as written.

  1. The generated Unicode tables (tools/unicode/gen_names.py) are the same text in the C
     runtime, the native runtime, stage 0, the compiler and the CCAM evaluator; when the running Python's Unicode
     Character Database is the pinned version, they are what the generator writes.
  2. The C runtime and stage 0 give the same answer on every input of a corpus: every single code
     point, every byte, the device names, the dot rules, and random names built from the code
     points that matter (combining marks, Hangul jamo, decomposable letters, format controls).
  3. With the pinned UCD, both equal an independent statement of the rule written over
     unicodedata (general category and unicodedata.is_normalized).
  4. Given a compiler (argument 2), its own run of the validator on a whole literal agrees: a
     literal converts to PathName exactly when validate_name() accepts its value.
  5. Given a native compiler on Linux x86-64 (argument 3, with --native), the native runtime agrees,
     and so does the definition that the CCAM v0.2-M evaluator runs (verification/ccam_m_names.cap).
  6. The folding data of the exact-name rule (the "unicode-fold" block) is the same text in the
     three runtimes, and their fold keys, sole-spelling tests and probes agree with each other
     and with the generator's statement of the kernel's tables over unicodedata (the native
     runtime's functions compiled from lib/native/rt.cap as a program, given a compiler).

  python3 -I tests/unit/path_names_agree.py ROOT [CAPSTANC] [--native]
"""
from __future__ import annotations

import os
import platform
import random
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata

# Every Capstan program is linked as it ships, by tools/capstan-cc (static-pie against musl on
# Linux, the hardened runtime on macOS): one linked any other way refuses to run. CC, if set,
# names the C compiler under it.
# CAPSTAN_TEST_LINK (tests/coverage.py) names a linker that itself goes through tools/capstan-cc.
CAPSTAN_LINK = os.environ.get("CAPSTAN_TEST_LINK") or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools", "capstan-cc")

ROOT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CAPSTANC = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else ""
NATIVE = "--native" in sys.argv
CC = CAPSTAN_LINK
PINNED = "15.1.0"
errors: list[str] = []


def blocks() -> list[tuple[str, dict[str, str]]]:
    out = []
    for rel in ("runtime/capstan_rt.h", "lib/native/rt.cap", "bootstrap/capstan0.py", "compiler/ast.cap", "verification/ccam_m_names.cap"):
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
# Read here from tools/unicode/bestfit-map.txt directly, not from the generated tables.
BF_MAP: dict[int, dict[int, list[str]]] = {}
for _line in open(os.path.join(ROOT, "tools/unicode/bestfit-map.txt"), encoding="ascii"):
    if _line.startswith("#") or not _line.strip():
        continue
    _u, _b, _cps = _line.split()
    BF_MAP.setdefault(int(_u, 16), {})[int(_b, 16)] = _cps.split(",")
BESTFIT = {u for u, m in BF_MAP.items() if any(b < 0x20 or b == 0x7F or chr(b) in '"*/:<>?\\|.' for b in m)}
BF_PAGES = sorted({c for m in BF_MAP.values() for cps in m.values() for c in cps})


def bf_images_ok(s: str) -> bool:
    """D9's positional rules on the best-fit image of s under each code page."""
    for page in BF_PAGES:
        img = "".join(next((chr(b) for b, cps in BF_MAP.get(ord(ch), {}).items() if page in cps), ch) if ord(ch) >= 0x80 else ch for ch in s)
        if img == s:
            continue
        if img.startswith("-"):
            return False
        stem = img.split(".")[0].rstrip(" ")
        if "".join(c.upper() if "a" <= c <= "z" else c for c in stem) in DEVICES:
            return False
        # 8.3 alias: the part before the last '.' (all of it if none) is one to six characters
        # without '~', '~', a digit 1-9 and up to five more digits; what follows the last '.' is
        # at most three characters. So "a.b～1" is not one: its last '.' leaves "a" and "b~1".
        base, _, ext = img.rpartition(".") if "." in img else (img, "", "")
        # Lengths count characters: a character a code page cannot convert becomes one byte.
        if re.fullmatch(r"[^~]{1,6}~[1-9][0-9]{0,5}", base) and len(ext) <= 3:
            return False
    return True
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
    return unicodedata.is_normalized("NFC", s) and bf_images_ok(s)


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
             "/".join(["ab"] * 1366), "ＮＵＬ", "ＣＯＮ.txt", "ｃｏｍ１", "‐rf", "−x", "－x", "a‐b", "PROGRA～1", "ＡＢ～1.TXT",
             "a☺b", "a⌂b", "ab⌂", "x＂y", "x＊y", "x＜y", "x？y", "x｜y", "¿x", "NUL～", "ab~1", "AB~1.TXT", "a.b～1", "a.b.～1", "ab～1.c.txt", "ｎｕｌ.c", "ſtuff", "a.jſ"]
    out += [w.encode("utf-8") for w in words]
    SPECIAL.extend(w.encode("utf-8") for w in words)
    pool = [cp for cp in range(0x300, 0x370)] + [0x0323, 0x0345, 0x05B0, 0x0E38, 0x302A, 0x3099, 0x309A, 0x1DCE, 0x0F71, 0x0F72, 0x0F74, 0x0F80]
    pool += list(range(0x1100, 0x1113)) + list(range(0x1161, 0x1176)) + list(range(0x11A7, 0x11C4)) + [0xAC00, 0xAC01, 0xAC1C, 0xD7A3]
    pool += [cp for cp in range(0xC0, 0x2000) if unicodedata.decomposition(chr(cp))[:1] not in ("", "<")][:300]
    pool += [ord(c) for c in "aeiouAEIOUnNcCsSzZ .-_/"] + [0x09C7, 0x09BE, 0x09D7, 0x0B47, 0x0B3E, 0x0B56, 0x0B57, 0x0BC6, 0x0BBE, 0x0BD7,
            0x0D46, 0x0D3E, 0x0D57, 0x0CC6, 0x0CC2, 0x0CD5, 0x0CD6, 0x1025, 0x102E, 0x304B, 0x0344, 0x0F73, 0x1E9B, 0x200C, 0x200D,
            0x00AD, 0x2060, 0xFEFF, 0x0378, 0xE000, 0x2028, 0x00A0, 0x212B, 0x2126, 0x1D15E, 0x1D165, 0x1D16E, 0x0958, 0x0915, 0x093C]
    # D9's position rules, compared broadly: '~' and '-' look-alikes, fullwidth letters and digits,
    # U+017F (which folds to 's'), and the ASCII they become.
    pool += [0xFF5E, 0xFF0D, 0x2010, 0x2011, 0x2212, 0x017F, 0xFF2E, 0xFF35, 0xFF2C, 0xFF23, 0xFF2F, 0xFF4E, 0xFF55,
             0xFF4C, 0xFF11, 0xFF19, 0x2081, 0xB9] + [ord(c) for c in "~-.NULCOMnul19 "]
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



def native_answers(name: str, sources: list[str], sample: list[bytes], feed: bytes) -> int:
    """Runs a program that answers with two digits for each of the sample, and compares it with stage 0."""
    exe2 = os.path.join(work, "vn-native")
    subprocess.run([CAPSTANC, "native", "-o", exe2, "--rt", os.path.join(ROOT, "lib/native/rt.cap"), *sources], check=True)
    os.chmod(exe2, 0o700)
    out = subprocess.run([exe2], input=feed, capture_output=True, check=True).stdout.decode()
    for k, x in enumerate(sample):
        if out[2 * k:2 * k + 2] != stage0(x):
            errors.append(f"{x!r}: {name} {out[2 * k:2 * k + 2]}, stage 0 {stage0(x)}")
            if len(errors) > 20:
                break
    return len(sample)


native = evaluator = 0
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
    sample = [x for x in SPECIAL + inputs[::7] if b"\n" not in x]
    native = native_answers("native runtime", [p], sample, b"".join(x + b"\n" for x in sample))
    # The evaluator's definition takes numbers, not input: each text is lines of hexadecimal, after a letter.
    open(p, "w").write("""import "ccam_m_names.cap";
int digit(int c) {
    if (c >= 'a') { return c - 'a' + 10; }
    return c - '0';
}
int main() {
    List<int> s = new List<int>();
    while (true) {
        if (let line = read_line(8192)) {
            string x = "";
            if (let h = validate_ident(line)) { x = h; }
            for (int i = 1; i + 1 < x.len(); i += 2) { s.push(digit(x.at(i)) * 16 + digit(x.at(i + 1))); }
            if (x.at(0) == 'e') {
                if (ccam_m_is_name(s, 0, s.len())) { print("1"); } else { print("0"); }
                if (ccam_m_is_path(s)) { print("1"); } else { print("0"); }
                s = new List<int>();
            }
        } else { return 0; }
    }
}
""")
    shutil.copy(os.path.join(ROOT, "verification/ccam_m_names.cap"), work)
    sample = SPECIAL + inputs[::7]
    hexed = "".join("".join("z" + x.hex()[i:i + 200] + "\n" for i in range(0, len(x) * 2, 200)) + "e\n" for x in sample)
    evaluator = native_answers("the CCAM evaluator's definition", [p], sample, hexed.encode())

# 6. Folding.
def fold_blocks() -> list[tuple[str, dict[str, str]]]:
    out = []
    for rel in ("runtime/capstan_rt.h", "lib/native/rt.cap", "bootstrap/capstan0.py"):
        text = open(os.path.join(ROOT, rel), encoding="utf-8").read()
        a = text.find("BEGIN GENERATED unicode-fold")
        b = text.find("END GENERATED unicode-fold")
        if a < 0 or b < a:
            errors.append(f"{rel}: no generated unicode-fold block")
            continue
        found = dict(re.findall(r'(FOLDCLASS|FOLD|IGNORE|PARTNER|OLD|foldclass|fold|ignore|partner|old)\w*\s*(?:\[\])?\s*=\s*"([A-Za-z0-9+/]*)"', text[a:b]))
        out.append((rel, {k.upper(): v for k, v in found.items()}))
    return out


ftabs = fold_blocks()
for rel, t in ftabs[1:]:
    if t != ftabs[0][1]:
        errors.append(f"{rel}: generated folding tables differ from {ftabs[0][0]}")
if ftabs and set(ftabs[0][1]) != {"FOLD", "IGNORE", "FOLDCLASS", "PARTNER", "OLD"}:
    errors.append("folding tables: " + ", ".join(sorted(ftabs[0][1])))
exec(src[src.index("def _fs_casefold"):src.index("def _name_ok")], ns)
sys.path.insert(0, os.path.join(ROOT, "tools", "unicode"))
import gen_names  # noqa: E402

fr = random.Random(int(os.environ.get("CAPSTAN_SEED", "1")) + 6)
fpool = [0x3B, 0x60, 0x31, 0x41, 0x61, 0x4B, 0x6B, 0xDF, 0xE9, 0x65, 0x301, 0x323, 0x37E, 0x1FEF, 0x212A, 0x212B,
         0xC5, 0x130, 0x1E9E, 0x3A3, 0x3C2, 0x3C3, 0x390, 0x1F82, 0xAC00, 0xAC01, 0x1100, 0x1161, 0x11A8, 0x627, 0x653,
         0x65E5, 0xF900, 0x8C48, 0xAD, 0x34F, 0x200B, 0xFE00, 0x2D, 0x2E, 0x5F, 0x20, 0x1F600, 0xA7C0, 0xA7C1, 0x13A0, 0xAB70]
fcorpus = [chr(c).encode() for c in fpool] + ["1;2", "1`2", "123", "abc", "café", "cafe\u0301", "straße", "STRASSE"]
fcorpus = [x if isinstance(x, bytes) else x.encode() for x in fcorpus]
fcorpus += ["".join(chr(fr.choice(fpool)) for _ in range(fr.randint(1, 5))).encode() for _ in range(3000)]
fcorpus += [chr(cp).encode() for cp in range(0x20, 0x3000, 7) if not 0xD800 <= cp < 0xE000]
memo: dict = {}


def fold_line(key, sole, probe, soft) -> str:
    h = lambda b: "-" if b is None else b.hex()
    return " ".join(["-" if key is None else ",".join("%x" % c for c in key), "1" if sole else "0", h(probe), h(soft)])


def fold_oracle(x: bytes) -> tuple:
    try:
        cps = [ord(ch) for ch in x.decode("utf-8")]
    except UnicodeDecodeError:
        return None
    return gen_names.fold_key(cps, True, memo)


fc = os.path.join(work, "fold.c")
open(fc, "w").write('#include "capstan_rt.h"\nstatic const char *f[] = {"x"};\n'
                    "static void hex(const char *p) { if (!p) { printf(\"-\"); return; } if (!*p) printf(\"\"); for (; *p; p++) printf(\"%02x\", (unsigned char)*p); }\n"
                    "int main(void) { cap_gc_init(); cap_files = f; static char b[8192]; static int64_t k[255 * 18]; int n; char pr[256], so[256];\n"
                    "  while ((n = getchar()) != EOF) { n = n * 256 + getchar(); for (int i = 0; i < n; i++) b[i] = (char)getchar();\n"
                    "    int64_t m = cap_fs_fold_key(b, n, true, k, 255 * 18);\n"
                    "    if (m < 0) printf(\"-\"); for (int64_t i = 0; i < m; i++) printf(i ? \",%llx\" : \"%llx\", (long long)k[i]);\n"
                    "    printf(\" %d \", cap_fs_sole_spelling(b, n));\n"
                    "    hex(cap_fs_fold_probe(b, n, false, pr) ? pr : NULL); printf(\" \"); hex(cap_fs_fold_probe(b, n, true, so) ? so : NULL); printf(\"\\n\"); }\n"
                    "  return 0; }\n")
fexe = os.path.join(work, "fold")
subprocess.run([CC, "-O2", "-std=gnu11", "-w", "-I" + os.path.join(ROOT, "runtime"), fc, "-o", fexe], check=True)
ffeed = b"".join(bytes([len(x) >> 8, len(x) & 255]) + x for x in fcorpus)
fold_c = subprocess.run([fexe], input=ffeed, capture_output=True, check=True).stdout.decode().splitlines()
pre1 = {k[0] for cp in range(0x110000) if not 0xD800 <= cp < 0xE000 for k in [gen_names.fold_key([cp], False, memo)] if k != [cp] and len(k) == 1}
prem = {k[0] for cp in range(0x110000) if not 0xD800 <= cp < 0xE000 for k in [gen_names.fold_key([cp], False, memo)] if len(k) > 1}
for x, got in zip(fcorpus, fold_c):
    s0 = fold_line(ns["_fs_fold_key"](x, True), ns["_fs_sole_spelling"](x), ns["_fs_fold_probe"](x, False), ns["_fs_fold_probe"](x, True))
    if got != s0:
        errors.append(f"fold {x!r}: C runtime {got}, stage 0 {s0}")
        continue
    if pinned:
        if got.split(" ")[0] != fold_line(fold_oracle(x), 0, None, None).split(" ")[0]:
            errors.append(f"fold {x!r}: key {got.split(' ')[0]}, the kernel's tables over unicodedata {fold_line(fold_oracle(x), 0, None, None).split(' ')[0]}")
        cps = [ord(ch) for ch in x.decode("utf-8")]
        if len(cps) == 1:
            c = cps[0]
            # A key of two or more code points never equals a key of one: prem does not count here.
            want = gen_names.fold_key([c], False, memo) == [c] and c not in pre1
            if (got.split(" ")[1] == "1") != want:
                errors.append(f"fold {x!r}: sole spelling {got.split(' ')[1]}, by the tables {want}")
        probe = ns["_fs_fold_probe"](x, False)
        if probe is not None and (probe == x or gen_names.fold_key([ord(ch) for ch in probe.decode()], False, memo) != gen_names.fold_key(cps, False, memo)):
            errors.append(f"fold {x!r}: probe {probe!r} is not another spelling of the same key")
        if probe is not None:
            # One code point replaced, and the code point and what replaced it were assigned by 3.2.
            pc = [ord(ch) for ch in probe.decode()]
            a = 0
            while a < min(len(cps), len(pc)) and cps[a] == pc[a]:
                a += 1
            tail = len(cps) - a - 1
            new_part = pc[a:len(pc) - tail] if tail else pc[a:]
            if tail < 0 or pc[len(pc) - tail:] != cps[len(cps) - tail:] if tail else False:
                errors.append(f"fold {x!r}: probe {probe!r} is not one code point replaced")
            elif any(gen_names.unicodedata.ucd_3_2_0.category(chr(c)) == "Cn" for c in [cps[a]] + new_part):
                errors.append(f"fold {x!r}: probe {probe!r} replaces or uses a code point Unicode 3.2 did not assign")
    if len(errors) > 20:
        break
fold_native = 0
if CAPSTANC and not errors:
    # The native runtime's folding functions, compiled from lib/native/rt.cap as a program.
    rt = open(os.path.join(ROOT, "lib/native/rt.cap"), encoding="utf-8").read()
    def fn(name: str) -> str:
        m = re.search(r"^[A-Za-z<>]+ " + name + r"\(.*?^}\n", rt, re.S | re.M)
        if not m:
            errors.append(f"lib/native/rt.cap: no {name}")
            return ""
        return m.group(0)
    consts = [ln for ln in rt.splitlines() if ln.startswith("const string RT_UCD_")]
    fnames = ["rt_utf8_len", "rt_utf8_cp", "rt_pn_ucd_val", "rt_pn_ucd_range", "rt_pn_ucd_class", "rt_pn_ucd_decompose",
             "rt_fs_casefold", "rt_fs_key_cp", "rt_fs_fold_key", "rt_fs_sole_spelling", "rt_fs_utf8", "rt_fs_fold_probe"]
    prog = "\n".join(consts) + "\n" + "\n".join(fn(n) for n in fnames) + """
string hexs(string s) {
    List<string> out = new List<string>();
    string d = "0123456789abcdef";
    for (int i = 0; i < s.len(); i += 1) { out.push(d.slice(s.at(i) / 16, s.at(i) / 16 + 1) + d.slice(s.at(i) % 16, s.at(i) % 16 + 1)); }
    return join(out, "");
}
string hexn(int v) {
    string d = "0123456789abcdef";
    if (v < 16) { return d.slice(v, v + 1); }
    return hexn(v / 16) + d.slice(v % 16, v % 16 + 1);
}
int main() {
    while (true) {
        if (let line = read_line(8192)) {
            string x = "";
            if (let h = validate_ident(line)) { x = h; }
            List<string> raw = new List<string>();
            for (int i = 1; i + 1 < x.len(); i += 2) {
                string d = "0123456789abcdef";
                int hi = 0;
                int lo = 0;
                for (int k = 0; k < 16; k += 1) {
                    if (d.at(k) == x.at(i)) { hi = k; }
                    if (d.at(k) == x.at(i + 1)) { lo = k; }
                }
                raw.push(char_str(hi * 16 + lo));
            }
            string b = join(raw, "");
            List<int> key = rt_fs_fold_key(b, true);
            List<string> ks = new List<string>();
            for (int i = 0; i < key.len(); i += 1) { ks.push(hexn(key[i])); }
            string out = join(ks, ",");
            if (key.len() == 1 && key[0] == -1) { out = "-"; }
            if (rt_fs_sole_spelling(b)) { out = out + " 1"; } else { out = out + " 0"; }
            string p = rt_fs_fold_probe(b, false);
            if (p.len() == 0) { out = out + " -"; } else { out = out + " " + hexs(p); }
            string q = rt_fs_fold_probe(b, true);
            if (q.len() == 0) { out = out + " -"; } else { out = out + " " + hexs(q); }
            println(out);
        } else { return 0; }
    }
}
"""
    fp = os.path.join(work, "fold.cap")
    open(fp, "w", encoding="utf-8").write(prog)
    sample = fcorpus[::5]
    fcc = os.path.join(work, "foldcap.c")
    r = subprocess.run([CAPSTANC, "build", "-o", fcc, fp], capture_output=True, text=True)
    if r.returncode != 0:
        errors.append("the native runtime's folding functions do not compile as a program: " + (r.stdout + r.stderr)[-600:])
    else:
        fce = os.path.join(work, "foldcap")
        subprocess.run([CC, "-O2", "-std=gnu11", "-w", "-I" + os.path.join(ROOT, "runtime"), fcc, "-o", fce], check=True)
        out = subprocess.run([fce], input="".join("z" + x.hex() + "\n" for x in sample).encode(), capture_output=True, check=True).stdout.decode().splitlines()
        for x, got in zip(sample, out):
            want = fold_line(ns["_fs_fold_key"](x, True), ns["_fs_sole_spelling"](x), ns["_fs_fold_probe"](x, False), ns["_fs_fold_probe"](x, True))
            if got != want:
                errors.append(f"fold {x!r}: lib/native/rt.cap {got}, stage 0 {want}")
                if len(errors) > 20:
                    break
        fold_native = len(sample)

for e in errors[:20]:
    print("  " + e)
print(f"path names: {len(inputs)} inputs ({names} names), C runtime and stage 0"
      + (" and the rule over unicodedata" if pinned else f" (UCD {unicodedata.unidata_version}: oracle skipped)")
      + (f", {checked} literals in the compiler" if checked else "") + (f", {native} in the native runtime" if native else "")
      + (f", {evaluator} in the CCAM evaluator's definition" if evaluator else "")
      + f"; folding: {len(fcorpus)} names in the C runtime and stage 0" + (f", {fold_native} in lib/native/rt.cap's functions" if fold_native else "")
      + (": agree" if not errors else f": {len(errors)} disagreements"))
sys.exit(1 if errors else 0)
