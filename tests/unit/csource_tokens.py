#!/usr/bin/env python3
"""The CSource constructors, attacked: c_string(), c_ident() and c_digits() on the C backend,
on stage 0 and (with --native) on the native backend must give the same bytes, the bytes an
independent model gives, and bytes that a C compiler reads as exactly one token holding the data.

    csource_tokens.py CAPSTANC [COUNT] [SEED] [--native RT] [--full]

A small Capstan driver (DRIVER below) reads records and writes one token a line with
arg_write_c(). For each implementation:

  c_string   every 1-byte string, every 2-byte string, a list of hostile strings (runs of quotes
             and backslashes, every trigraph, comment openers and closers, line splices, printf
             formats, NUL, CR, LF, invalid UTF-8, text that looks like a hex, octal or universal
             character escape followed by digits, long strings) and COUNT random ones. The token
             must be the model's; and a C program whose table is `{ TOKEN, sizeof(TOKEN) - 1 }`
             for every token, compiled by each C compiler found with -Wall -Wextra -Werror as
             ISO C11 (trigraphs on), GNU C11, and GNU C11 with -trigraphs, must write back
             exactly the input bytes with exactly the input lengths, one record a token. A token
             that ended early, absorbed a following digit, formed a trigraph or left anything
             outside the literal fails to compile, changes a length or changes the record count.
             The same tokens are then put inside block comments and line comments
             (`/* name: TOKEN */`, `// name: TOKEN`, and with no space before the closing `*/`
             or after the opening `/*`) in a unit that is preprocessed with -Wall -Wextra
             -Werror: nothing but the declaration that follows the comments may be left, so no
             token closes its comment, opens another or splices a line. No token holds `*/` or
             `/*`.
  c_ident    names over [A-Za-z0-9_] (keywords, reserved spellings, digits first, long names)
             after each of five prefixes in the namespace cv_ give prefix + name, which is no
             keyword of C11, C17, C23 or C++ and compiles as a variable name in each C dialect
             (and as C++ where a C++ compiler is found, although C++ is not in the promise). A name that is empty or holds any other byte stops the
             program (exit 101, CWE-94) on every implementation: all 193 such bytes, at the
             start, the middle and the end of a name (stage 0: a sample, all of them with --full).
  c_digits   0, the edges of int64 and random values give their decimal digits, never a sign,
             never a leading zero; every negative value stops the program.
  prefixes   the prefixes the checker must refuse are derived here from the keyword sets (every
             prefix of a keyword that ends in an underscore), not copied from the checker, and
             `capstanc check` must refuse each of them; every prefix outside the namespace cv_
             is refused for that, and prefixes in it are accepted.
  vocabulary the model's C vocabulary (M_VOCAB) is derived from the emitter's source
             (compiler/codegen.cap), not read from the checker, and must equal the checker's
             c_vocab_rows() both ways: no word the emitter never writes, none it writes missing.

  joins      (docs/proposals/CSOURCE-V0.2.md) COUNT random functions that build C source from
             constructor results, fixed fragments (separators, and letters, digits, dots, signs,
             quotes, prefixes, backslashes and trigraphs that are not), constants, variables of
             type CSource and CChunk, fields, lists, join(), helper functions, a generic identity,
             `+=` across statements and interpolations. `capstanc check` says which it accepts.
             The accepted ones are run on the C backend; the text each returns must be the text a
             model of the pieces gives, and an independent C tokeniser (TOKENISER below:
             trigraphs, line splices, comments, identifiers with `$` and universal character
             names, preprocessing numbers with exponent signs and digit separators, string and
             character literals with every encoding prefix, raw strings, punctuators) must read
             every constructor result as exactly one token of its class, beginning and ending
             where the result does: never merged with a neighbour, never a different kind of
             token. Fixed text that itself opens a literal, a comment or a directive is the
             stated limit and is not token-checked. A list of gluing attempts (a helper function,
             a generic identity, a field, a variable, an optional, `+=` across statements,
             join() with an empty or half separator, an empty constant, fixed digits, letters,
             dots, signs, prefixes, a line splice, a trigraph, a constant parameter) must each be
             refused, and a list of legitimate emitter shapes must each be accepted. Planted
             controls: glued texts (017, 1e9, 1.5, L"x", two names, a spliced line, a trigraph
             splice) given to the tokeniser check must each be noticed.

Wrong model tokens are planted as negative controls: a raw trigraph in the table of literals,
and a literal that closes a comment and one that opens a comment in the comment unit; each
check must notice.
"""
import itertools
import os
import random
import re
import shutil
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
# bin/capstan-launch opens and passes. launched(argv) runs argv (its program is all of argv) so.
def launched(argv):
    return [sys.executable, "-I", "-S", os.path.join(ROOT, "bin", "capstan-launch"), "--command-words", str(len(argv))] + argv

# The strings come from a file, as untrusted text: one line of hexadecimal digits each. The names
# and numbers are fixed text of the program (driver_source() below): a string cannot be made from
# input except by a validator, which would refuse the hostile names this test is for.
DRIVER = r'''
import std "text";
import std "encoding";
int main() {
    List<Tainted> a = args(3, 4096, 12288);
    if (a.len() != 3) { return 2; }
    List<CSource> out = new List<CSource>();
    if (a[0] == "strings") {
        Tainted? got = none;
        if (let d = host_arg_parent(1, "read")) {
            if (let nm = arg_name(1)) { got = dir_read(d, nm, 268435456); }
        }
        if (let data = got) {
            if (let lines = text_split(data, 10, 1000000)) {
                for (int i = 0; i + 1 < lines.len(); i += 1) {
                    if (let bytes_of_line = enc_hex_decode(lines[i], 268435456)) { out.push(c_string(bytes_of_line)); } else { return 5; }
                }
            } else { return 3; }
        } else { return 3; }
    } else {
        if (a[0] == "names") { names(out); }
        else if (a[0] == "numbers") { numbers(out); }
        else { out.push(stopping(a[0])); }
    }
    out.push("");
    if (arg_write_c(2, join(out, "\n")) != 0) { return 4; }
    return 0;
}
'''


def driver_source(names, numbers, bad, negative):
    """DRIVER with its fixed text: the (kind, name) pairs and the numbers it writes in one run, and
    the names and the numbers that each stop a run of their own (arguments n0, n1... and d0, d1...)."""
    def text(name):
        plain = re.fullmatch(rb"[A-Za-z0-9_]*", name)
        return '"%s"' % name.decode() if plain else 'text_of("%s")' % name.hex()
    out = [DRIVER, "int hexv(int c) { if (c >= 'a') { return c - 'a' + 10; } return c - '0'; }", "string text_of(string hex) {", "    List<string> out = new List<string>();",
           "    for (int i = 0; i < hex.len(); i += 2) { out.push(char_str(hexv(hex.at(i)) * 16 + hexv(hex.at(i + 1)))); }", '    return join(out, "");', "}",
           "void names(List<CSource> out) {"]
    out += ['    out.push(c_ident("%s", %s));' % (PREFIX[k], text(n)) for k, n in names]
    out += ["}", "void numbers(List<CSource> out) {"]
    out += ["    out.push(c_digits(%d));" % n for n in numbers]
    out += ["}", "CSource stopping(Tainted which) {"]
    out += ['    if (which == "n%d") { return c_ident("cv_u_", %s); }' % (i, text(n)) for i, n in enumerate(bad)]
    out += ['    if (which == "d%d") { return c_digits(0x%X); }' % (i, n & (2**64 - 1)) for i, n in enumerate(negative)]
    out += ['    return "";', "}", ""]
    return "\n".join(out)


PREFIX = {"i": "cv_u_", "j": "cv_fn_", "k": "cv_St_", "l": "cv_x9_", "m": "cv_CapPolArgs_"}

C_KEYWORDS = """auto break case char const continue default do double else enum extern float for goto if
inline int long register restrict return short signed sizeof static struct switch typedef union
unsigned void volatile while _Alignas _Alignof _Atomic _Bool _Complex _Generic _Imaginary _Noreturn
_Static_assert _Thread_local alignas alignof bool constexpr false nullptr static_assert thread_local
true typeof typeof_unqual _BitInt _Decimal128 _Decimal32 _Decimal64""".split()
CXX_KEYWORDS = """alignas alignof and and_eq asm auto bitand bitor bool break case catch char char8_t
char16_t char32_t class compl concept const consteval constexpr constinit const_cast continue
contract_assert co_await co_return co_yield decltype default delete do double dynamic_cast else enum
explicit export extern false float for friend goto if inline int long mutable namespace new noexcept
not not_eq nullptr operator or or_eq private protected public register reinterpret_cast requires
return short signed sizeof static static_assert static_cast struct switch template this thread_local
throw true try typedef typeid typename union unsigned using virtual void volatile wchar_t while xor
xor_eq atomic_cancel atomic_commit atomic_noexcept synchronized reflexpr""".split()
KEYWORDS = set(C_KEYWORDS) | set(CXX_KEYWORDS)

fails = []


def fail(msg):
    fails.append(msg)
    if len(fails) <= 12:
        print("  " + msg)


def model_string(b):
    out = ['"']
    prev = -1
    for c in b:
        if c in (0x22, 0x5C, 0x3F):
            out.append("\\" + chr(c))
        elif 32 <= c < 127 and c != 0x27 and not (c == 0x2F and prev == 0x2A) and not (c == 0x2A and prev == 0x2F):
            out.append(chr(c))
        else:
            out.append("\\%d%d%d" % (c >> 6, (c >> 3) & 7, c & 7))
        prev = c
    out.append('"')
    return "".join(out).encode()


def hostile_strings(r):
    q, bs = b'"', b"\\"
    s = [b""]
    for k in range(1, 10):
        s += [q * k, bs * k, (bs + q) * k, (q + bs) * k, b"a" + bs * k, bs * k + q, b"?" * k]
    for t in "=(/)'<!>-":
        tri = b"??" + t.encode()
        s += [tri, tri + q, b"?" + tri, tri * 3, b"a" + tri + b"b", bs + tri]
    s += [b"*/", b"/*", b"//", b"/* \" */", b"*/ int x; /*", bs + b"\n", bs + b"\r\n", b"a" + bs + b"\nb",
          b"<:", b":>", b"<%", b"%>", b"%:", b"%:%:", b"#", b"##", b"\n#define x y\n", b"\n#include \"/etc/passwd\"\n",
          b"%s %n %%", b"%", b"%n%n%n%n", b"%1$s", b"\0", b"a\0b", b"\0\0", b"\r", b"\n", b"\r\n", b"\x7f", b"\x1b[31m",
          b"\"; system(\"x", b"\"); }", b"\")); system(\"id\"); ((void)(\"", b"\", 0 }, { \"", b"\" \"", b"\"\"", b"'", b"'\"'",
          b"\\x41" b"1", b"\\x4", b"\\x", b"\\101" b"7", b"\\0", b"\\1" b"2", b"\\12" b"3", b"\\u0041", b"\\U00000041", b"\\u", b"\\N{DOLLAR SIGN}",
          b"\\e", b"\\a\\b\\f\\n\\r\\t\\v", b"\\\\x41", b"\\?", b"\\??/", b"\\\n",
          b"\xc0\x80", b"\xf5", b"\x80", b"\xe2\x82", b"\xef\xbb\xbf", b"\xe2\x80\xa8", b"\xff\xfe", b"caf\xc3\xa9", b"\xed\xa0\x80",
          b"$", b"@", b"`", b"u8", b"L", b"R\"x(", b")x\"",
          b"a" * 100000, q * 70000, bs * 65537, b"?" * 5000, bytes(range(256)) * 40, b"\0" * 4096]
    # a byte that takes an octal escape, followed by digits it must not absorb
    for c in (0, 1, 7, 8, 27, 31, 127, 128, 255):
        for d in (b"0", b"7", b"8", b"9", b"00", b"77", b"377", b"0123456789"):
            s.append(bytes([c]) + d)
    s += [bytes(r.choice(b"\\\"?/*0127x\n\0\xff%") for _ in range(r.randint(1, 40))) for _ in range(600)]
    return s


def ident_names(r):
    alpha = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_"
    names = sorted(KEYWORDS) + ["x", "0", "9a", "_", "__", "_x", "x_", "__x__", "assert", "cast", "eq", "local", "unqual",
                                 "t", "await", "main", "MAX", "C", "char", "errno", "NULL", "EOF", "stdin", "List__Map__int",
                                 "a" * 255, "a" * 256, "b" * 5000, "_" * 300, "0" * 64]
    names += [c for c in alpha]
    names += ["".join(r.choice(alpha) for _ in range(r.randint(1, 24))) for _ in range(400)]
    return names


def bad_names(full):
    bad = [b for b in range(256) if not chr(b).isascii() or not (chr(b).isalnum() or b == 0x5F)]
    assert len(bad) == 193
    out = [b""]
    for b in bad if full else [0, 9, 10, 13, 32, 0x22, 0x24, 0x2A, 0x2D, 0x2E, 0x2F, 0x3B, 0x40, 0x5C, 0x60, 0x7B, 0x7F, 0x80, 0xC3, 0xFF]:
        out += [bytes([b]), b"ab" + bytes([b]), b"a" + bytes([b]) + b"b"]
    return out


class Impl:
    def __init__(self, name, argv):
        self.name, self.argv = name, argv

    def run(self, work, mode, strings=()):
        # arg_write_c() writes only a name whose one extension is .c or .h (S2).
        inp, outp = os.path.join(work, "in.txt"), os.path.join(work, "out-" + self.name + ".c")
        open(inp, "wb").write(b"".join(x.hex().encode() + b"\n" for x in strings))
        if os.path.exists(outp):
            os.remove(outp)
        p = subprocess.run(launched(self.argv) + [mode, inp, outp], capture_output=True)
        data = open(outp, "rb").read() if os.path.exists(outp) else None
        return p.returncode, p.stderr, data


# The bytes a C string literal of the model may hold as themselves: printable ASCII but '"', '?'
# (no trigraph can start) and the backslash.
LITERAL_PLAIN = frozenset(range(0x20, 0x7f)) - {ord('"'), ord('?'), ord('\\')}


def one_c_literal(t):
    """Whether t is exactly one C string literal as the model writes it: plain bytes, the escapes
    \\" \\\\ \\? and three-digit octal escapes from \\000 to \\377. A scan, in linear time."""
    if len(t) < 2 or t[0] != 0x22 or t[-1] != 0x22:
        return False
    i, end = 1, len(t) - 1
    while i < end:
        c = t[i]
        if c in LITERAL_PLAIN:
            i += 1
        elif c == 0x5c and i + 1 < end and t[i + 1] in b'"\\?':
            i += 2
        elif (c == 0x5c and i + 3 < end and t[i + 1] in b"0123"
              and t[i + 2] in b"01234567" and t[i + 3] in b"01234567"):
            i += 4
        else:
            return False
    return i == end


STD = os.path.join(ROOT, "lib", "std")


def build_impls(capstanc, work, native_rt, source):
    cap = os.path.join(work, "driver.cap")
    open(cap, "w").write(source)
    cc = CAPSTAN_LINK
    c, exe = os.path.join(work, "driver.c"), os.path.join(work, "driver")
    subprocess.run([capstanc, "build", "--privileged-tests", "--stdlib", STD, "-o", c, cap], check=True, stdout=subprocess.DEVNULL)
    subprocess.run([cc, "-O1", "-std=gnu11", "-w", "-I" + os.path.join(ROOT, "runtime"), c, "-o", exe], check=True)
    py = os.path.join(work, "driver.py")
    subprocess.run([sys.executable, os.path.join(ROOT, "bootstrap/capstan0.py"), "--stdlib", STD, py, cap], check=True, stdout=subprocess.DEVNULL)
    impls = [Impl("C", [exe]), Impl("stage0", [sys.executable, py])]
    if native_rt:
        nexe = os.path.join(work, "driver.n")
        subprocess.run([capstanc, "native", "--privileged-tests", "--stdlib", STD, "-o", nexe, "--rt", native_rt, cap], check=True, stdout=subprocess.DEVNULL)
        os.chmod(nexe, 0o700)
        impls.append(Impl("native", [nexe]))
    return impls


def c_compilers(work):
    """(name, argv prefix) for each C compiler found, and each dialect it accepts."""
    found = []
    probe = os.path.join(work, "probe.c")
    open(probe, "w").write("int main(void) { return 0; }\n")
    seen = set()
    for cc in [os.environ.get("CC", "cc"), "gcc", "clang"]:
        path = shutil.which(cc)
        if not path or os.path.realpath(path) in seen:
            continue
        seen.add(os.path.realpath(path))
        for flags in (["-std=c11"], ["-std=gnu11"], ["-std=gnu11", "-trigraphs"], ["-std=c2x"], ["-std=gnu2x", "-trigraphs"]):
            argv = [path] + flags + ["-Wall", "-Wextra", "-Werror"]
            if subprocess.run(argv + [probe, "-o", os.path.join(work, "probe")], capture_output=True).returncode == 0:
                found.append((cc + " " + " ".join(flags), argv))
    return found


def cxx_compiler(work):
    probe = os.path.join(work, "probe.cc")
    open(probe, "w").write("int main() { return 0; }\n")
    for cxx in ("c++", "g++", "clang++"):
        path = shutil.which(cxx)
        if path and subprocess.run([path, "-std=c++20", probe, "-o", os.path.join(work, "probe")], capture_output=True).returncode == 0:
            return [path, "-std=c++20", "-w"]
    return None


def c_check_strings(work, compilers, strings, tokens, label):
    """Compile the tokens as a table of literals and compare what the program writes."""
    src = os.path.join(work, "lits.c")
    with open(src, "wb") as f:
        f.write(b"#include <stdio.h>\nstruct lit { const char *s; unsigned long n; };\nstatic const struct lit lits[] = {\n")
        for t in tokens:
            f.write(b"{ " + t + b", sizeof(" + t + b") - 1 },\n")
        f.write(b"};\nint main(void) {\n    unsigned long count = sizeof(lits) / sizeof(lits[0]);\n"
                b"    for (unsigned long i = 0; i < count; i++) {\n"
                b"        unsigned char h[4] = { (unsigned char)(lits[i].n >> 24), (unsigned char)(lits[i].n >> 16), (unsigned char)(lits[i].n >> 8), (unsigned char)lits[i].n };\n"
                b"        fwrite(h, 1, 4, stdout);\n        fwrite(lits[i].s, 1, lits[i].n, stdout);\n    }\n    return 0;\n}\n")
    want = b"".join(len(s).to_bytes(4, "big") + s for s in strings)
    ok = True
    for name, argv in compilers:
        exe = os.path.join(work, "lits")
        p = subprocess.run(argv + [src, "-o", exe], capture_output=True)
        if p.returncode != 0:
            ok = False
            if label:
                fail("%s: %s does not compile the literals: %s" % (label, name, p.stderr.decode("latin-1")[:300]))
            continue
        got = subprocess.run([exe], capture_output=True).stdout
        if got != want:
            ok = False
            if label:
                fail("%s: compiled by %s the literals do not hold the input bytes" % (label, name))
    return ok


def c_check_comments(work, compilers, tokens, label):
    """Each token inside a block comment and inside a line comment: nothing of it may act
    outside the comment. The unit is preprocessed only, and all that may be left is `int ok;`:
    a token that closed its comment leaves text behind, and one that opened a comment or spliced
    a line is an error under -Wall -Werror (-Wcomment)."""
    src = os.path.join(work, "comments.c")
    with open(src, "wb") as f:
        for t in tokens:
            f.write(b"/* name: " + t + b" */\n// name: " + t + b"\n/* " + t + b"*/ /*" + t + b" */\n")
        f.write(b"int ok;\n")
    ok = True
    for name, argv in compilers:
        p = subprocess.run(argv + ["-E", "-P", src], capture_output=True)
        if p.returncode != 0 or p.stdout.split() != [b"int", b"ok;"]:
            ok = False
            if label:
                left = b" ".join(p.stdout.split())[:120]
                fail("%s: under %s a token acts outside its comment: exit %d, left %r %s" % (label, name, p.returncode, left, p.stderr.decode("latin-1")[:200]))
    return ok


# ---- joins: an independent C tokeniser and a random-program check of the join rule --------------
# (docs/proposals/CSOURCE-V0.2.md)

TRIGRAPHS = {"=": "#", "(": "[", "/": "\\", ")": "]", "'": "^", "<": "{", "!": "|", ">": "}", "-": "~"}
PUNCTUATORS = sorted(["%:%:", "...", "<<=", ">>=", "->", "++", "--", "<<", ">>", "<=", ">=", "==", "!=", "&&", "||", "*=", "/=", "%=",
                      "+=", "-=", "&=", "^=", "|=", "##", "<:", ":>", "<%", "%>", "%:", "::", "[", "]", "(", ")", "{", "}", ".", "&", "*",
                      "+", "-", "~", "!", "/", "%", "<", ">", "^", "|", "?", ":", ";", "=", ",", "#"], key=len, reverse=True)
ENC_PREFIXES = ("u8R", "LR", "uR", "UR", "u8", "L", "u", "U", "R")


def c_tokens(text):
    """The preprocessing tokens of `text` (bytes), as (class, first, end): the positions are in
    `text` as given, before trigraphs and line splices are removed, so a token that was put
    together across a splice covers more of the text than its own bytes. Classes: ident, number,
    string, char, punct, other. Reads C11 and C23 with what widens a token elsewhere: `$` in
    names and blanks before the line break of a splice (GNU), a raw string and a literal's
    suffix (C++), and every byte outside ASCII as part of a name. Two string literals side by
    side are two tokens here, as in C (they become one literal in translation phase 6, with or
    without white space between them)."""
    # phases 1 and 2, keeping for each remaining character the place it came from
    chars = []
    i, n = 0, len(text)
    while i < n:
        if text[i:i + 2] == b"??" and i + 2 < n and chr(text[i + 2]) in TRIGRAPHS:
            chars.append((TRIGRAPHS[chr(text[i + 2])], i, i + 3))
            i += 3
        else:
            chars.append((chr(text[i]), i, i + 1))
            i += 1
    spliced = []
    i = 0
    while i < len(chars):
        if chars[i][0] == "\\":
            j = i + 1
            while j < len(chars) and chars[j][0] in " \t\r\v\f":
                j += 1
            if j < len(chars) and chars[j][0] == "\n":
                i = j + 1
                continue
        spliced.append(chars[i])
        i += 1
    ch = [c for c, _, _ in spliced]
    m = len(ch)

    def at(k):
        return ch[k] if k < m else ""

    def name_start(k):
        c = at(k)
        return c != "" and (c.isalpha() and c.isascii() or c in "_$" or ord(c) >= 128 or (c == "\\" and at(k + 1) in ("u", "U")))

    def name_more(k):
        c = at(k)
        return name_start(k) or (c != "" and c.isdigit() and c.isascii())

    def quoted(k, q):
        k += 1
        while k < m and ch[k] != q and ch[k] != "\n":
            k += 2 if ch[k] == "\\" else 1
        return min(k + 1, m)

    toks = []
    i = 0
    while i < m:
        c = ch[i]
        j = i
        if c in " \t\n\r\v\f":
            i += 1
            continue
        if c == "/" and at(i + 1) == "*":
            j = i + 2
            while j < m and not (ch[j] == "*" and at(j + 1) == "/"):
                j += 1
            i = min(j + 2, m)
            continue
        if c == "/" and at(i + 1) == "/":
            while i < m and ch[i] != "\n":
                i += 1
            continue
        if c.isdigit() and c.isascii() or (c == "." and at(i + 1).isdigit() and at(i + 1).isascii()):
            j = i + 1
            while j < m:
                d = ch[j]
                if d in "eEpP" and at(j + 1) in ("+", "-"):
                    j += 2
                elif d == "'" and name_more(j + 1) and at(j + 1) != "\\":
                    j += 2
                elif d == "." or name_more(j):
                    j += 1
                else:
                    break
            kind = "number"
        elif name_start(i):
            j = i
            while name_more(j):
                j += 1
            word = "".join(ch[i:j])
            kind = "ident"
            if word in ENC_PREFIXES and at(j) == '"':
                kind = "string"
                if word.endswith("R"):
                    k = j + 1
                    while k < m and ch[k] != "(":
                        k += 1
                    close = ")" + "".join(ch[j + 1:k]) + '"'
                    rest = "".join(ch[k:])
                    e = rest.find(close)
                    j = m if e < 0 else k + e + len(close)
                else:
                    j = quoted(j, '"')
            elif word in ("L", "u", "U", "u8") and at(j) == "'":
                kind = "char"
                j = quoted(j, "'")
        elif c == '"':
            j = quoted(i, '"')
            kind = "string"
        elif c == "'":
            j = quoted(i, "'")
            kind = "char"
        else:
            kind = "other"
            j = i + 1
            for p in PUNCTUATORS:
                if "".join(ch[i:i + len(p)]) == p:
                    kind, j = "punct", i + len(p)
                    break
        if kind in ("string", "char"):
            # C++: a name directly after a literal is its suffix, one token with it
            while name_more(j):
                j += 1
        toks.append((kind, spliced[i][1], spliced[j - 1][2]))
        i = j
    return toks


def glued(pieces):
    """`pieces` is the text of one value in order, [(class, bytes)] with class fix, ident, number
    or string. Returns "" when every piece that is not fixed text is exactly one token of its
    class in the whole text, and otherwise what is wrong with the first that is not."""
    text = b"".join(b for _, b in pieces)
    spans = {}
    for kind, a, e in c_tokens(text):
        spans[a] = (kind, e)
    pos = 0
    for kind, b in pieces:
        if kind != "fix":
            got = spans.get(pos)
            if got is None:
                return "%s %r does not begin a token in %r" % (kind, b[:30], text[:120])
            if got[1] != pos + len(b):
                return "%s %r is part of the longer or shorter token %r in %r" % (kind, b[:30], text[pos:got[1]][:40], text[:120])
            if got[0] != kind:
                return "%s %r is read as a %s token in %r" % (kind, b[:30], got[0], text[:120])
        pos += len(b)
    return ""


def cap_literal(b):
    """A Capstan string literal for the bytes b (no braces, no vertical tab or form feed)."""
    esc = {0x0A: "\\n", 0x09: "\\t", 0x0D: "\\r", 0x5C: "\\\\", 0x22: "\\\""}
    return '"' + "".join(esc.get(c, chr(c)) for c in b.decode("latin-1").encode("latin-1")) + '"'


# ---- the rule for fixed text, written again (docs/SPEC.md, "Fixed text of C source") --------
# The checker reads fixed text with a state machine over bytes (c_lex in compiler/checker.cap).
# This model is written from the rule's text, with one regular expression per token kind, and
# decides the same two questions: is this piece whole tokens of the allowed set, and do two
# pieces joined read as the tokens they show apart.
M_HEADERS = set("""capstan_rt.h capstan_gc.h capstan_actors.h dirent.h errno.h fcntl.h limits.h netinet/in.h poll.h pthread.h setjmp.h signal.h stdbool.h
    stddef.h stdint.h stdio.h stdlib.h string.h sys/mman.h sys/socket.h sys/stat.h sys/syscall.h sys/un.h time.h unistd.h""".split())
M_TOKEN = re.compile(rb"""(?P<blank>[ \t]+|/\*.*?\*/|//[^\n]*(?=\n))|(?P<nl>\n)
    |(?P<lit>(?:u8|[LuU])?(?:"(?:[^"\\\n]|\\[^\n])*"|'(?:[^'\\\n]|\\[^\n])+'))
    |(?P<num>\.?[0-9](?:[eEpP][+-]|[A-Za-z0-9_.])*)
    |(?P<id>[A-Za-z_][A-Za-z0-9_]*)
    |(?P<punct><<=|>>=|\.\.\.|->|\+\+|--|<<|>>|<=|>=|==|!=|&&|\|\||[*/%+\-&^|]=|[\[\](){}.&*+\-~!/%<>^|?:;=,])
    |(?P<hash>\#)""", re.S | re.X)
M_REFUSED = re.compile(rb"%:|%>|<:|<%|:>|::|\.\*|->\*|<=>")
M_TABLED = set("INT8_C INT16_C INT32_C INT64_C INTMAX_C UINT8_C UINT16_C UINT32_C UINT64_C UINTMAX_C assert static_assert offsetof va_arg va_start va_end va_copy asm".split())
M_PLAIN = set("__auto_type _Bool _Noreturn __int128 __func__".split())
M_STEER = set("asm __asm __asm__ _Pragma __pragma __attribute__ __attribute __declspec".split())
M_NEVER = set("import module export __has_include __has_include_next __has_embed".split())
M_DIRECTIVES = {"error"}
# The C vocabulary (docs/SPEC.md, "Fixed text of C source"; David, 10 December 2026) is, by its
# definition, the words the emitter writes in fixed text. The model derives it from the emitter's
# source, compiler/codegen.cap, not from the checker's list: every string literal there that is C
# source (not one compared with ==, not one in a function that returns a string or prints, not
# the name argument of c_ident()) is read as C, comments, literals and the directive word left
# out, and its identifiers that are not cv_ or CAPSTAN_ names are the vocabulary. check_vocabulary()
# then fails if the checker's c_vocab_rows() lists a word the emitter never writes, or misses one.
def emitted_words():
    src = re.sub(r"//[^\n]*", "", open(os.path.join(ROOT, "compiler", "codegen.cap")).read())
    fns = [(m.start(), re.sub(r"^export ", "", m.group(1))) for m in re.finditer(r"^([A-Za-z][\w<>?, ]*?) \w+\(", src, re.M)]
    words = set()
    for m in re.finditer(r'"((?:[^"\\\n]|\\.)*)"', src):
        rtype = None
        for at, t in fns:
            if at <= m.start():
                rtype = t
        if rtype in ("string", "List<string>"):
            continue
        before, after = src[max(0, m.start() - 4):m.start()], src[m.end():m.end() + 4]
        if re.search(r"[=!]=\s*$", before) or re.match(r"\s*[=!]=", after):
            continue
        ls = src.rfind("\n", 0, m.start())
        if re.search(r"\bprint(ln)?\(", src[ls:m.start()]):
            continue
        k = src.rfind("c_ident(", ls, m.start())
        if k >= 0 and src[k + 8:m.start()].count("(") >= src[k + 8:m.start()].count(")"):
            continue
        t = bytes(m.group(1), "latin-1").decode("unicode_escape")
        t = re.sub(r"/\*.*?\*/", " ", t)
        t = re.sub(r'"(?:[^"\\\n]|\\.)*"|\'(?:[^\'\\\n]|\\.)*\'', " ", t)
        t = re.sub(r"^\s*#\s*(include|define|undef|line|error)\b", "", t)
        words |= {w for w in re.findall(r"(?<![0-9A-Za-z_])[A-Za-z_]\w*", t) if not w.startswith(("cv_", "CAPSTAN_"))}
    return words


M_VOCAB = emitted_words()


def check_vocabulary():
    """The checker's vocabulary is exactly the words the emitter writes."""
    src = open(os.path.join(ROOT, "compiler", "checker.cap")).read()
    listed = set(re.findall(r'v\.push\("(\w+)"\);', src[src.index("// ---- C vocabulary of CSource"):src.index("// ---- end of the C vocabulary")]))
    if len(M_VOCAB) < 150:
        fail("vocabulary: only %d words derived from compiler/codegen.cap: the derivation is broken" % len(M_VOCAB))
    if listed - M_VOCAB:
        fail("vocabulary: c_vocab_rows() lists words the emitter never writes: %s" % sorted(listed - M_VOCAB))
    if M_VOCAB - listed:
        fail("vocabulary: the emitter writes words c_vocab_rows() does not list: %s" % sorted(M_VOCAB - listed))
    return len(M_VOCAB)


M_NAMESPACE = "cv_"
M_RUNTIME = {"CAPSTAN_RT_H", "CAPSTAN_GC_H", "CAPSTAN_NET_IPV4"}      # the runtime's own CAPSTAN_ names: its empty header guards and the switch it tests


def m_macro(word):
    """A name fixed text may not use: not in the vocabulary, not in the namespace cv_, and not
    a CAPSTAN_ name of the program's own."""
    if word in M_VOCAB or word.startswith(M_NAMESPACE):
        return False
    return not (re.fullmatch(r"CAPSTAN_[A-Z0-9_]+", word) and word not in M_RUNTIME)


def m_special(word):
    return word not in M_PLAIN and (word in M_TABLED or re.match(r"_[_A-Z]", word) is not None)


def model_fixed(b):
    """None when the piece is refused; else its tokens [(start, end)] in order."""
    if re.search(rb"[^\t\n\x20-\x7e]|\?\?|\?\Z|\\[ \t]*(?:\n|\Z)|/\Z", b):
        return None
    toks, words = [], []            # words: (index in toks, text) for identifiers; "(" and ")" too
    code = []                       # the code tokens (text, kind), and ("#", "hash") where a directive stands
    pos, line_start, directive, depth = 0, True, "", 0
    body = []                       # the tokens of a macro's body
    while pos < len(b):
        m = M_TOKEN.match(b, pos)
        if m is None or (b.startswith((b"/*", b"//"), pos) and m.lastgroup != "blank"):
            return None             # nothing the rule knows, or a comment that does not end here
        kind = m.lastgroup
        if kind == "nl":
            if directive == "define" and depth != 0:
                return None         # a macro's body closes the parentheses it opens
            if directive == "define" and [k for _, k in body] not in (["num"], ["lit"]):
                return None         # ... and is one number or one literal
            body = []
            line_start, directive, depth = True, "", 0
        elif kind == "blank":
            if directive and b"\n" in m.group():
                return None
        elif kind == "hash":
            if not line_start or directive:
                return None
            rest = b[m.end():]
            if b"\n" not in rest:
                return None         # "#line " alone is completed by a join: not a piece on its own
            line = rest[:rest.index(b"\n")]
            code.append(("#", "hash"))
            d = re.match(rb"[ \t]*([A-Za-z0-9_]*)[ \t]*", line)
            name, after = d.group(1).decode(), line[d.end():]
            toks.append((pos, pos + 1))
            if name == "include":
                h = re.fullmatch(rb'(?:<([A-Za-z0-9_./]+)>|"([A-Za-z0-9_./]+)")[ \t]*', after)
                if h is None or (h.group(1) or h.group(2)).decode() not in M_HEADERS:
                    return None
                start = m.end() + d.end()
                toks.append((start, start + len(after.rstrip(b" \t"))))
                pos = m.end() + len(line)
                line_start, directive = False, "include"
                continue
            if name in ("define", "undef"):
                mn = re.match(rb"CAPSTAN_[A-Z0-9_]+(?![A-Za-z0-9_])", after)
                if mn is None or (name == "define" and (b"#" in line or after[mn.end():mn.end() + 1] == b"(")):
                    return None
                if mn.group().decode() in M_RUNTIME:
                    return None     # the runtime's headers define it (CAPSTAN_RT_H)
                start = m.end() + d.end()
                toks.append((start, start + mn.end()))
                pos = start + mn.end()
                tail = re.sub(rb"/\*.*?\*/", b" ", after[mn.end():]).strip(b" \t")
                if name == "undef" and tail and not tail.startswith(b"//"):
                    return None     # nothing after the name in #undef
                line_start, directive = False, name
                continue
            if name not in M_DIRECTIVES:
                return None
            pos = m.end() + d.end() - len(re.search(rb"[ \t]*\Z", d.group()).group())
            line_start, directive = False, name
            continue
        else:
            if kind == "punct" and M_REFUSED.match(b, pos):
                return None
            text = m.group().decode()
            if toks and toks[-1][1] == pos and words and words[-1][0] == len(toks) - 1 and words[-1][2] in ("lit", "num", "id"):
                # nothing between this token and a literal, a number or a name before it
                if kind == "lit" or (words[-1][2] == "lit" and re.match(rb"[A-Za-z0-9_]", b[pos:pos + 1])):
                    return None
            if directive == "define" and kind == "punct" and text in ("[", "]", "(", ")"):
                if text in "[]" or (text == ")" and depth == 0):
                    return None     # no bracket in a macro's body, and no ')' it did not open
                depth += 1 if text == "(" else -1
            last = [c for c in code if c[1] != "hash"][-1:]
            if not directive and kind == "punct" and text == "[" and last == [("[", "punct")]:
                return None         # '[[', with nothing but blanks and directives' lines between
            if kind == "id":
                if text in M_NEVER or (directive == "define" and m_special(text)) or m_macro(text):
                    return None
            if directive == "define":
                body.append((text, kind))
            words.append((len(toks), text, kind))
            if not directive:
                code.append((text, kind))
            toks.append((pos, m.end()))
            line_start = False
        pos = m.end()
    if directive:
        return None
    if [c for c in code if c[1] != "hash"][-1:] == [("[", "punct")]:
        return None                 # the token after '[' stands in the same piece
    for k, (text, kind) in enumerate(code):
        if kind != "id" or not m_special(text):
            continue
        if k + 1 >= len(code) or code[k + 1][1] == "hash":
            return None             # its next token is in the piece, and no directive is between
        if code[k + 1] != ("(", "punct"):
            if text in M_STEER:
                return None
            continue
        depth = 0
        for t2, k2 in code[k + 1:]:
            if k2 == "hash":
                return None         # no directive inside its parentheses
            if k2 == "punct" and t2 == "(":
                depth += 1
            if k2 == "punct" and t2 == ")":
                depth -= 1
                if depth == 0:
                    break
        if depth != 0:
            return None
    return toks


def model_join(a, b):
    """Whether fixed text a then b may be joined: both are pieces, and so is the joined text,
    with the same tokens."""
    ta, tb = model_fixed(a), model_fixed(b)
    if ta is None or tb is None:
        return False
    return model_fixed(a + b) == ta + [(x + len(a), y + len(a)) for x, y in tb]


M_FRAGMENTS = [b"x", b"asm", b"__asm__", b"_Pragma", b"assert", b"INT64_C", b"L", b"u8", b"R", b"import", b"__auto_type", b"__x", b"_Bool",
               b"CAPSTAN_A", b"offsetof", b"__attribute__", b"e", b"p", b"0", b"1e", b"0x1p", b".5", b"1.", b"017", b"9",
               b"%", b":", b"<", b">", b"-", b"+", b".", b"*", b"/", b"=", b"#", b"[", b"]", b"(", b")", b"?", b"&", b"|", b"!", b"~", b"^",
               b",", b";", b"{", b"}", b"\"a\"", b"'b'", b"\"", b"'", b"\n", b" ", b" ", b"\t", b"/*", b"*/", b"//", b"\\", b"$", b"@", b"`",
               b"#include <stdio.h>\n", b"#include \"capstan_rt.h\"\n", b"#include <evil.h>\n", b"#define CAPSTAN_X 1\n", b"#define ", b"#undef CAPSTAN_X\n",
               b"#if ", b"#endif\n", b"#else\n", b"#pragma ", b"#line ", b"#error ", b"include", b"define", b"<stdio.h>", b"\"capstan_rt.h\"",
               b"__has_include", b"defined", b"\xc3\xa9", b"\r", b"->", b"...", b"<<=", b"==", b"u", b"U", b"\"\\\"\"", b"'\\''", b"(x)", b"((x))",
               b"#if 0\n", b"#error x\n", b"#define CAPSTAN_L [\n", b"#define CAPSTAN_P (\n", b"#define CAPSTAN_P (x)\n", b"#define CAPSTAN_Q )\n", b"#undef CAPSTAN_X x\n", b"#undef CAPSTAN_X /* c */\n",
               b"CAPSTAN_RT_H", b"NULL", b"__THROW", b"printf", b"CAP_UNLIKELY", b"cv_x", b"system", b"CAPSTAN_GC_H", b"#define CAPSTAN_NET_IPV4 1\n", b"CAPSTAN_NET_IPV4", b"cap_add", b"int64_t", b"Cv_x", b"stdout", b"#define CAPSTAN_E\n", b"#define CAPSTAN_S \"s\"\n"]


def check_fixed_model(capstanc, work, r, count):
    """Random pieces of fixed text and random joins of two: the checker and the model agree on
    which are refused. Returns (cases, accepted)."""
    def piece():
        return b"".join(r.choice(M_FRAGMENTS) for _ in range(r.choice([1, 1, 2, 2, 3, 4, 6])))
    cases = []
    for i in range(count * 4):
        a = piece()
        if i % 2:
            cases.append((cap_literal(a), model_fixed(a) is not None, a))
        else:
            b = piece()
            if a == b"" or b == b"":
                continue
            cases.append((cap_literal(a) + " + " + cap_literal(b), model_join(a, b), a + b" | " + b))
    accepted = 0
    for batch in range(0, len(cases), 400):
        part = cases[batch:batch + 400]
        lines = ["CSource p%d() { return %s; }" % (i, text) for i, (text, _, _) in enumerate(part)]
        lines.append("int main() { return 0; }")
        cap = os.path.join(work, "pieces.cap")
        open(cap, "wb").write(("\n".join(lines) + "\n").encode("latin-1"))
        p = subprocess.run([capstanc, "check", "--privileged-tests", cap], capture_output=True)
        out = p.stdout.decode("latin-1") + p.stderr.decode("latin-1")
        bad = {int(m) for m in re.findall(r":(\d+):\d+: error[\[:]", out)}
        if p.returncode not in (0, 1) or (p.returncode == 1 and not bad):
            fail("fixed text: the checker stopped (exit %d): %s" % (p.returncode, out[-300:]))
            continue
        for i, (text, ok, raw) in enumerate(part):
            if ok:
                accepted += 1
            if ok != (i + 1 not in bad):
                fail("fixed text: the checker %s %r, the model %s it" % ("accepts" if ok is False else "refuses", raw[:90], "accepts" if ok else "refuses"))
    if accepted < len(cases) // 20:
        fail("fixed text: only %d of %d random pieces and joins are accepted: the generator does not exercise the rule" % (accepted, len(cases)))
    return len(cases), accepted


# Fixed fragments. SEPARATED begin and end with a separator byte; ROUGH do not, or hold what
# the rule refuses; the checker decides, the tokeniser judges what it lets through.
SEPARATED = [b" ", b", ", b" = ", b";", b"; ", b"(", b")", b" + ", b" - ", b"\n", b" * ", b"[", b"]", b"{ ", b" }", b" (-", b"->",
             b" /* note */ ", b" ? ", b" : ", b"&", b" == ", b"!", b" <", b"> ", b"/", b"%", b"|", b"^", b"~", b",", b"=", b"\t",
             b") + (", b"; x = ", b" return ", b"( x ) ", b" = (", b" 0x10 + ", b" 1e9 * ", b" 'a' , ", b" \"lit\" , ", b" L\"w\" + "]
WHOLE = [b for b in SEPARATED + [b" /* and */ "] if b'"' in b or b"'" in b or b"/*" in b]
ROUGH = [b"", b"1", b"0", b"e", b"0x", b"x", b"_", b"L", b"u8", b"U", b"R", b".", b"+", b"-", b"1e+", b"0x1p-", b"1e", b"$", b"\\", b"#", b"##",
         b"\"", b"'", b"x ", b" x", b"1 ", b" 1", b"_t", b" cv_a", b"cv_a ", b"._", b" .", b". ", b"e+", b"E-", b" .5", b"0\\\n", b"0\\ \n", b"??/\n",
         b"?", b"??", b" ?", b"\xc3\xa9", b"@", b"`", b"\\u00e9", b" x\\", b"u", b"8", b"u8 ", b" u8", b"0 ", b"e9", b"\r", b"cap_", b"\\ x ",
         b"/*", b"*/", b"//", b" L", b"\" \"", b"1'", b"'"]
IDENTS = [("cv_u_", "x"), ("cv_u_", "e"), ("cv_fn_", "main"), ("cv_St_", "L"), ("cv_x9_", "9"), ("cv_u_", "u8"), ("cv_g_", "E5"), ("cv_u_", "while"), ("cv_v_", "Some_0")]
NUMBERED = ["cv_t", "cv_a_", "cv_test_", "cv_u_n", "cv_L_", "cv_e_", "cv_x9_", "cv_T_"]     # each in the namespace cv_
STRINGS = [b"abc", b"", b"a\"b", b"x\\", b"*/", b"??/", b"9", b"e+5", b"\n", b"L", b"\xc3\xa9"]


class Maker:
    """One random function that returns C source, as Capstan text and as the pieces its result
    holds. Values are lists of (class, bytes). Most functions are written tidily: where two
    operands meet and one of them is not known to show a separator, a separated fragment is put
    between them with probability `tidy`, so that a function is usually refused for one
    untidy place and not for several, and a rule that stopped looking at that kind of place
    would let it through to the tokeniser."""

    def __init__(self, r, rough, tidy):
        self.r, self.rough, self.tidy = r, rough, tidy
        self.lines = []
        self.vars = {}        # name -> (type, value)
        self.count = 0

    def fixed(self):
        return self.r.choice(ROUGH if self.r.random() < self.rough else SEPARATED)

    def token(self):
        r = self.r
        k = r.randrange(5)
        if k == 0:
            n = r.choice([0, 1, 7, 17, 9, 10, 123, 2**63 - 1])
            return "c_digits(%d)" % n, [("number", str(n).encode())]
        if k == 1:
            p, nm = r.choice(IDENTS)
            return 'c_ident("%s", "%s")' % (p, nm), [("ident", (p + nm).encode())]
        if k == 2:
            p, n = r.choice(NUMBERED), r.choice([0, 1, 8, 12, 128])
            return 'c_ident("%s", int_to_str(%d))' % (p, n), [("ident", (p + str(n)).encode())]
        if k == 3:
            t = r.choice(STRINGS)
            return "c_string(%s)" % cap_literal(t), [("string", model_string(t))]
        n = r.choice([0, 17, 5])
        return "one(%d)" % n, [("number", str(n).encode())]

    def operand(self, depth):
        """(text, value, shows a separator on the left, on the right): the last two are this
        generator's guess, used only to decide where to put a fragment."""
        r = self.r
        k = r.random()
        if k < 0.30:
            b = self.fixed()
            ok = b in SEPARATED
            return cap_literal(b), [("fix", b)], ok, ok
        if k < 0.52:
            return self.token() + (False, False)
        if k < 0.58:
            name, b = r.choice([("NOTHING", b""), ("SPACE", b" "), ("ZERO", b"0"), ("COMMA", b", "), ("ZSRC", b"0;"), ("HEAD", b"cv_h;\n"), ("NAME", b"cv_x")])
            return name, [("fix", b)], name in ("SPACE", "COMMA"), name in ("SPACE", "COMMA", "ZSRC", "HEAD")
        names = sorted(self.vars)
        if k < 0.84 and names:
            v = r.choice(names)
            return v, list(self.vars[v][1]), False, self.vars[v][0] == "CChunk"
        if k < 0.89 and depth < 2:
            text, val = self.expr(depth + 1)
            return "same<CSource>(%s)" % text, val, False, False
        if k < 0.93 and depth < 2:
            text, val = self.expr(depth + 1)
            return "paren(%s)" % text, [("fix", b"(")] + val + [("fix", b")")], False, False
        if k < 0.96 and depth < 2:
            text, val = self.expr(depth + 1)
            return "(%s)" % text, val, False, False
        if depth < 2:
            return self.interpolation(depth + 1) + (False, False)
        return self.token() + (False, False)

    def interpolation(self, depth):
        r = self.r
        text, val = ['$"'], []
        shown = True
        for _ in range(r.randint(1, 4)):
            if r.random() < 0.4 or (not shown and r.random() < self.tidy):
                b = r.choice(SEPARATED) if not shown and r.random() < self.tidy else self.fixed()
                if b"{" in b or b"}" in b:
                    continue
                text.append(cap_literal(b)[1:-1])
                val.append(("fix", b))
                shown = b in SEPARATED
            elif r.random() < 0.15:
                text.append("{true}")
                val.append(("fix", b"true"))
                shown = False
            else:
                t, v = self.token() if r.random() < 0.7 or not self.vars else self.operand(2)[:2]
                if '"' in t and "$" in t:
                    continue
                text.append("{" + t + "}")
                val += v
                shown = False
        return "".join(text) + '"', val

    def expr(self, depth=0, left_shown=True):
        """A join of one to five operands. `left_shown` says that whatever this expression is
        appended to shows a separator (or nothing stands before it)."""
        r = self.r
        text, val, shown = "", [], left_shown
        for i in range(r.choice([1, 1, 2, 2, 3, 3, 4, 5])):
            t, v, lsep, rsep = self.operand(depth)
            if not shown and not lsep and r.random() < self.tidy:
                b = r.choice(SEPARATED)
                text += (" + " if text else "") + cap_literal(b)
                val.append(("fix", b))
            text += (" + " if text else "") + t
            val += v
            shown = rsep
        return text, val

    def closed(self, text, val):
        """The expression with a separated fragment at its end, as a CChunk is written."""
        b = self.r.choice(SEPARATED)
        return text + " + " + cap_literal(b), val + [("fix", b)]

    def statement(self):
        r = self.r
        k = r.random()
        names = sorted(self.vars)
        srcs = [n for n in names if self.vars[n][0] in ("CSource", "CChunk")]
        if k < 0.40 or not srcs:
            ty = "CChunk" if r.random() < 0.35 else "CSource"
            self.count += 1
            name = "v%d" % self.count
            text, val = self.expr()
            if ty == "CChunk" and r.random() < self.tidy:
                text, val = self.closed(text, val)
            self.lines.append("    %s %s = %s;" % (ty, name, text))
            self.vars[name] = (ty, val)
        elif k < 0.70:
            name = r.choice(srcs)
            ty = self.vars[name][0]
            text, val = self.expr(0, ty == "CChunk")
            if ty == "CChunk" and r.random() < self.tidy:
                text, val = self.closed(text, val)
            self.lines.append("    %s += %s;" % (name, text))
            self.vars[name] = (ty, self.vars[name][1] + val)
        elif k < 0.78:
            name = r.choice(srcs)
            ty = self.vars[name][0]
            text, val = self.expr()
            if ty == "CChunk" and r.random() < self.tidy:
                text, val = self.closed(text, val)
            self.lines.append("    %s = %s;" % (name, text))
            self.vars[name] = (ty, val)
        elif k < 0.90:
            # a list of up to three elements and its join
            ty = "CChunk" if r.random() < 0.4 else "CSource"
            self.count += 1
            lst, name = "l%d" % self.count, "v%d" % self.count
            self.lines.append("    List<%s> %s = new List<%s>();" % (ty, lst, ty))
            vals = []
            for _ in range(r.randint(0, 3)):
                text, val = self.expr()
                if ty == "CChunk" and r.random() < self.tidy:
                    text, val = self.closed(text, val)
                self.lines.append("    %s.push(%s);" % (lst, text))
                vals.append(val)
            if vals and r.random() < 0.3:
                text, val = self.expr(0, ty == "CChunk")
                if ty == "CChunk" and r.random() < self.tidy:
                    text, val = self.closed(text, val)
                self.lines.append("    %s[0] += %s;" % (lst, text))
                vals[0] = vals[0] + val
            if r.random() < self.tidy * 0.8:
                sep = r.choice([b", ", b"\n", b" ", b";", b" /* and */ "] + ([b""] * 4 if ty == "CChunk" else []))
            else:
                sep = r.choice([b"", b"e", b"0", b", 0", b"x, ", b".", b"e, ", b" x", b"_", b"-", b"+"] + [self.fixed()])
            rty = r.choice(["CSource", ty])
            self.lines.append("    %s %s = join(%s, %s);" % (rty, name, lst, cap_literal(sep)))
            joined = []
            for i, v in enumerate(vals):
                if i:
                    joined.append(("fix", sep))
                joined += v
            self.vars[name] = (rty, joined)
        else:
            # a field, a generic box or an optional, written and read back
            self.count += 1
            name = "v%d" % self.count
            text, val = self.expr()
            how = r.randrange(3)
            if how == 0:
                self.lines.append("    Holder h%d = new Holder{v: %s};" % (self.count, text))
                self.lines.append("    CSource %s = h%d.v;" % (name, self.count))
            elif how == 1:
                self.lines.append("    Box<CSource> h%d = new Box<CSource>{v: %s};" % (self.count, text))
                self.lines.append("    CSource %s = h%d.v;" % (name, self.count))
            else:
                self.lines.append("    CSource? o%d = %s;" % (self.count, text))
                self.lines.append("    CSource %s = \"\";" % name)
                self.lines.append("    if (let u%d = o%d) { %s = u%d; }" % (self.count, self.count, name, self.count))
            self.vars[name] = ("CSource", val)

    def function(self, name):
        for _ in range(self.r.choice([0, 0, 1, 1, 2, 3, 4])):
            self.statement()
        text, val = self.expr()
        # the result holds every variable, each between separators, so that what a statement
        # glued inside a variable is read too
        tail, allv = ["    List<CSource> all = new List<CSource>();"], []
        for v in sorted(self.vars):
            tail.append("    all.push(%s);" % v)
            allv += self.vars[v][1] + [("fix", b" | ")]
        tail.append("    all.push(%s);" % text)
        tail.append("    return join(all, \" | \");")
        body = ["CSource %s() {" % name] + self.lines + tail + ["}"]
        return body, [(k, b) for k, b in allv + val if b != b""]


JOIN_HEAD = """const string NOTHING = "";
const string SPACE = " ";
const string ZERO = "0";
const string PCT = "%";
const string COMMA = ", ";
const CSource ZSRC = "0;";
const CChunk HEAD = "cv_h;\\n";
const CSource NAME = "cv_x";
struct Holder { CSource v; }
struct Box<T> { T v; }
T same<T>(T x) { return x; }
CSource one(int n) { return c_digits(n); }
CSource paren(CSource x) { return "(" + x + ")"; }
"""

# Each must be refused (the body of a function that returns CSource; `s` is a parameter).
MUST_REFUSE = [
    ("a name written across two pieces", "return \"cap_\" + \"add\" + \"(\" + s2 + \")\";"),
    ("a number written across two pieces", "return \"x = \" + ZERO + \"1 + \" + s2;"),
    ("a digit separator", "return \"cv_f(0.'0) + ' ' + 0; int cv_y = ' \" + c_string(s) + \" //'\\n;\";"),
    ("a digit separator across two pieces", "return \"cv_f(0.\" + \"'0' + 1); cv_y = \" + c_string(s) + \";\";"),
    ("a digraph across two pieces", "return \"int cv_a;\\n%\" + \":include \" + c_string(s) + \"\\n\";"),
    ("a digraph through a chunk", "CChunk k = \"int cv_a;\\n%\"; k += \":include \" + c_string(s) + \"\\n\"; return k;"),
    ("a digraph through a list", "List<CChunk> p = new List<CChunk>(); p.push(\"%\"); p.push(\":include \"); return join(p, \"\") + c_string(s) + \"\\n\";"),
    ("a digraph through an empty constant", "return $\"%{NOTHING}:include {c_string(s)}\\n\";"),
    ("a digraph through a constant", "return \"int cv_a;\\n\" + PCT + \":include \" + c_string(s) + \"\\n\";"),
    ("a function-like macro", "return \"#define CAPSTAN_A(x) __asm__(x)\\nCAPSTAN_A(\" + c_string(s) + \");\\n\";"),
    ("a macro named for asm", "return \"#define CAPSTAN_A __asm__\\nCAPSTAN_A(\" + c_string(s) + \");\\n\";"),
    ("a macro a result could name", "return \"#define cv_v_x abort\\n\" + c_ident(\"cv_v_\", s) + \"();\";"),
    ("a result that names a macro", "return \"#define CAPSTAN_X abort\\n\" + c_ident(\"CAPSTAN_\", s) + \"();\";"),
    ("an attribute with data", "return \"int cv_f(const char *) __attribute__((weakref(\" + c_string(s) + \")));\";"),
    ("an attribute across a value", "CSource a = \"int cv_f(const char *) __attribute__\"; return a + \"((weakref(\" + c_string(s) + \")));\";"),
    ("a bracket attribute", "return \"[[deprecated(\" + c_string(s) + \")]] int cv_f(void);\";"),
    ("a bracket attribute across two pieces", "return \"[\" + \"[deprecated(\" + c_string(s) + \")]] int cv_f(void);\";"),
    ("a bracket before a value", "return \"int cv_g(void);\\n[\" + s2;"),
    ("assert across a value", "CSource a = \"assert\"; return a + \"(\" + c_string(s) + \");\";"),
    ("a hash after a result", "return c_digits(1) + \" # x\\n\";"),
    ("a module import", "return \"import \" + c_string(s) + \";\\n\";"),
    ("a suffix after a literal", "return \"x = \" + c_string(s) + \"_x;\";"),
    ("a pragma", "return \"#pragma GCC poison puts\\n\" + s2;"),
    ("an operator before a value", "return \"x *\" + s2;"),
    ("an operator after a value", "return s2 + \"->cv_f\";"),
    ("a line marker flag", "return \"#line \" + c_digits(7) + \" \" + c_string(s) + \" 3\\n\";"),
    ("a helper function", "return one(0) + one(17);"),
    ("a generic identity", "return same<CSource>(c_digits(0)) + same<CSource>(c_digits(17));"),
    ("a generic identity, inferred", "return same(c_digits(0)) + same(c_digits(17));"),
    ("a struct field", "Holder h = new Holder{v: c_digits(0)}; return h.v + c_digits(17);"),
    ("a generic field", "Box<CSource> h = new Box<CSource>{v: c_digits(0)}; return h.v + c_digits(17);"),
    ("a variable", "CSource a = c_digits(0); return a + c_digits(17);"),
    ("two variables", "CSource a = c_digits(0); CSource b = c_digits(17); return a + b;"),
    ("an unwrapped optional", "CSource? o = c_digits(0); if (let v = o) { return v + c_digits(17); } return \"\";"),
    ("+= across statements", "CSource c = \"\"; c += c_digits(0); c += c_digits(17); return c;"),
    ("+= of a token to a token", "CSource c = c_digits(0); c += c_digits(17); return c;"),
    ("join with an empty separator", "List<CSource> p = new List<CSource>(); p.push(c_digits(0)); p.push(c_digits(17)); return join(p, \"\");"),
    ("join with an empty constant", "List<CSource> p = new List<CSource>(); p.push(c_digits(0)); p.push(c_digits(17)); return join(p, NOTHING);"),
    ("join with a letter", "List<CSource> p = new List<CSource>(); p.push(c_digits(1)); p.push(c_digits(9)); return join(p, \"e\");"),
    ("join with a separator that begins with a letter", "List<CSource> p = new List<CSource>(); p.push(c_digits(1)); p.push(c_digits(9)); return join(p, \"e, \");"),
    ("join with a separator that ends with a digit", "List<CSource> p = new List<CSource>(); p.push(c_digits(1)); p.push(c_digits(17)); return join(p, \", 0\");"),
    ("join with a dot", "List<CSource> p = new List<CSource>(); p.push(c_digits(1)); p.push(c_digits(5)); return join(p, \".\");"),
    ("a join result and a token", "List<CSource> p = new List<CSource>(); p.push(c_digits(0)); return join(p, \"\") + c_digits(1);"),
    ("a separated join result and a token", "List<CSource> p = new List<CSource>(); p.push(c_digits(0)); return join(p, \", \") + c_digits(1);"),
    ("an empty named constant", "return c_digits(0) + NOTHING + c_digits(17);"),
    ("an empty literal", "return c_digits(0) + \"\" + c_digits(17);"),
    ("a fixed digit between", "return c_digits(0) + \"1\" + c_digits(7);"),
    ("a fixed e between", "return c_digits(1) + \"e\" + c_digits(9);"),
    ("fixed 0x before", "return \"0x\" + c_digits(10);"),
    ("fixed 0 before", "return \"0\" + c_digits(17);"),
    ("a constant 0 before", "return ZERO + c_digits(17);"),
    ("a CSource constant before", "return NAME + c_digits(17);"),
    ("fixed L before a literal", "return \"L\" + c_string(s);"),
    ("fixed u8 before a literal", "return \"u8\" + c_string(s);"),
    ("fixed U before a literal", "return \"x = U\" + c_string(s);"),
    ("fixed R before a literal", "return \"R\" + c_string(s);"),
    ("two identifiers", "return c_ident(\"cv_u_\", s) + c_ident(\"cv_u_\", s);"),
    ("two literals", "return c_string(s) + c_string(s);"),
    ("a name after a literal", "return c_string(s) + \"x\";"),
    ("a quote after a literal", "return c_string(s) + \"\\\"x\\\"\";"),
    ("a dot between numbers", "return c_digits(1) + \".\" + c_digits(5);"),
    ("a dot before a number", "return \" .\" + c_digits(5);"),
    ("a dot after a number", "return c_digits(1) + \". \";"),
    ("a fraction after a number", "return c_digits(1) + \".5;\";"),
    ("a suffix after a number", "return c_digits(1) + \"u;\";"),
    ("a number after a number", "return c_digits(1) + \"0;\";"),
    ("an exponent sign", "return \"1e+\" + c_digits(5);"),
    ("a sign after a variable", "CSource a = \"1e\"; return a + \"-\" + c_digits(5);"),
    ("a digit separator", "return c_digits(1) + \"'\" + c_digits(0);"),
    ("the tail of a fixed name", "return \"_t\" + c_digits(1);"),
    ("an underscore tail", "return c_ident(\"cv_v_\", s) + \"_\" + c_digits(0);"),
    ("a line splice", "return \"0\\\\\\n\" + c_digits(17);"),
    ("a line splice with blanks", "return \"0\\\\ \\n\" + c_digits(17);"),
    ("a backslash at the end of a variable", "CSource a = \"0\\\\\"; return a + \"\\n\" + c_digits(17);"),
    ("a trigraph splice", "return \"0??/\\n\" + c_digits(17);"),
    ("a trigraph in two pieces", "CSource a = \"0?\"; return a + \"?/\\n\" + c_digits(17);"),
    ("a universal character name", "return c_ident(\"cv_u_\", s) + \"\\\\u00e9\";"),
    ("a byte outside ASCII", "return c_ident(\"cv_u_\", s) + \"\xc3\xa9\";"),
    ("a dollar", "return c_ident(\"cv_u_\", s) + \"$\";"),
    ("an interpolation", "return $\"0{c_digits(17)}\";"),
    ("two holes", "return $\"{c_digits(0)}{c_digits(17)}\";"),
    ("a Boolean hole", "return $\"{c_digits(1)}{true}\";"),
    ("an empty CChunk between", "CChunk k = \"\"; return c_digits(0) + k + c_digits(17);"),
    ("a CChunk after a token", "CChunk k = \"17;\"; return c_digits(0) + k;"),
    ("a CChunk after fixed text", "CChunk k = c_digits(17) + \";\"; return \"0\" + k;"),
    ("a CChunk appended to a token", "CChunk k = c_digits(17) + \";\"; CSource c = c_digits(0); c += k; return c;"),
    ("a CChunk made of a token and an empty CChunk", "CChunk e = \"\"; CChunk k = c_digits(0) + e; return k + c_digits(17);"),
    ("a token as a CChunk", "CChunk k = c_digits(0); return k + c_digits(17);"),
    ("a variable as a CChunk", "CSource a = c_digits(0); CChunk k = a; return k + c_digits(17);"),
    ("a CChunk appended with a token", "CChunk k = \"\"; k += c_digits(0); return k + c_digits(17);"),
    ("a list of CChunk given a token", "List<CChunk> p = new List<CChunk>(); p.push(c_digits(0)); p.push(c_digits(17)); return join(p, \"\");"),
    ("a list of CSource as a list of CChunk", "List<CSource> p = new List<CSource>(); List<CChunk> q = p; return join(q, \"\");"),
    ("a CChunk join with a digit", "List<CChunk> p = new List<CChunk>(); p.push(\"x;\"); p.push(c_digits(7) + \";\"); return join(p, \"0\");"),
    ("a closure result", "fn(int) -> CSource d = |int n| -> CSource { return c_digits(n); }; return d(0) + d(17);"),
    ("a list element", "List<CSource> p = new List<CSource>(); p.push(c_digits(0)); return p[0] + c_digits(17);"),
    ("+= on a list element", "List<CSource> p = new List<CSource>(); p.push(c_digits(0)); p[0] += c_digits(17); return p[0];"),
    ("+= on a field", "Holder h = new Holder{v: c_digits(0)}; h.v += c_digits(17); return h.v;"),
    ("a parameter", "return s2 + s2;"),
    ("a numbered name with a reserved prefix", "return c_ident(\"_Decimal\", int_to_str(32));"),
    ("a numbered name with two underscores", "return c_ident(\"__int\", int_to_str(128));"),
    ("a short prefix with a name", "return c_ident(\"_t\", s);"),
    # review round 4: a comment exists only whole inside one literal; control bytes; a NUL splice
    ("a comment closed in another piece", "return $\"{s2} = {c_digits(1)}; /* {true} */\";"),
    ("a slash at the end of fixed text", "return s2 + \"/\" + s2;"),
    ("a slash before a star in the next piece", "return s2 + \" /\" + \"* \" + s2 + \"; /* x */ \";"),
    ("a line comment left open", "return \"x = 1; // \" + s2;"),
    ("a comment closed only inside a C string", "return \"cv_t = \\\"/*\\\"; cv_y = cv_a */\" + \"*p; /* x */ \";"),
    ("a NUL between a backslash and the line break", "return \"x = 0\\\\\\0\\n\" + c_digits(17);"),
    ("a control byte in fixed text", "return \"x = 1;\\0 \" + s2;"),
    # review round 5: a literal ends in code; no carriage return; directives are whole
    ("a string left open", "return \"cv_puts(\\\"hello \" + c_string(s) + \" \\\");\";"),
    ("a character literal left open", "return \"cv_c = '\" + s2 + \" ';\";"),
    ("a backslash before a carriage return", "return \"cv_d = 1e\\\\\\r-\" + c_digits(5) + \";\";"),
    ("a comment's last slash at the end", "return s2 + \"; /* done */\";"),
    ("an include with a constructed name", "return \"#include \" + c_string(s) + \"\\n\";"),
    ("a line marker", "return \"# \" + c_digits(7) + \" \" + c_string(s) + \" 3\\n\";"),
    ("a pasting macro", "return \"#define CAT(a, b) a##b\\nint x = CAT(\" + c_digits(0) + \", \" + c_digits(17) + \");\\n\";"),
    # round 6: listed headers, macros that join or quote, an underscore in every name
    ("a numbered name without an underscore", "return c_ident(\"i\", int_to_str(386));"),
    ("a header outside the list", "return \"#include <evil.h>\\n\" + s2;"),
    ("a constructor result inside assert()", "return \"assert(\" + s2 + \");\";"),
    ("a string inside INT64_C()", "return \"INT64_C(\" + c_string(s) + \")\";"),
    ("a reserved macro's argument", "return \"__CONCAT(\" + c_digits(0) + \", \" + c_digits(17) + \")\";"),
    # after round 7: what a directive's line or a macro hides from the rules about neighbours
    ("a conditional that hides a bracket", "return \"int cv_b = cv_a[\\n#if 0\\n0]\\n#endif\\n[deprecated(\" + c_string(s) + \")]] 0];\\n\";"),
    ("a conditional that hides asm's ')'", "return \"asm (\\\"nop\\\" : : \\\"r\\\" (0),\\n#if 0\\n)\\n#endif\\n\" + c_string(s) + \" (0));\\n\";"),
    ("a directive between INT64_C and '('", "return \"INT64_C\\n#define CAPSTAN_Z 1\\n(\" + c_ident(\"cv_u_\", s) + \");\\n\";"),
    ("a directive between two brackets", "return \"int cv_b = cv_a[\\n#define CAPSTAN_Z 1\\n[deprecated(\" + c_string(s) + \")]] 0];\\n\";"),
    ("a macro that stands for '['", "return \"#define CAPSTAN_L [\\nCAPSTAN_L CAPSTAN_L deprecated(\" + c_string(s) + \")]] int cv_b;\\n\";"),
    ("a macro that opens a parenthesis", "return \"#define CAPSTAN_O \\\"r\\\" (0), \\\"r\\\" (0 + cv_f (\\nasm (\\\"nop\\\" : : CAPSTAN_O ) ), \" + c_string(s) + \" (0));\\n\";"),
    # review rv13: a macro the checker does not see
    ("an empty macro between two brackets", "return \"#define CAPSTAN_E\\nint cv_u_v [CAPSTAN_E[deprecated(\" + c_string(s) + \")]] = 0;\\n\";"),
    ("a header guard between two brackets", "return \"int cv_u_v [CAPSTAN_RT_H[deprecated(\" + c_string(s) + \")]] = 0;\\n\";"),
    ("a header guard before a join", "CChunk k = \"int cv_u_v [CAPSTAN_RT_H \"; CSource r = \"[deprecated(\" + c_string(s) + \")]] = 0;\\n\"; return k + r;"),
    ("an empty macro after a builtin", "return \"#define CAPSTAN_E\\nint cv_u_x = __builtin_cpu_supports CAPSTAN_E (\" + c_string(s) + \");\\n\";"),
    ("a header macro after __typeof__", "return \"__typeof__ CAPSTAN_GC_H (\" + c_string(s) + \") cv_u_x;\\n\";"),
    ("a result that names CAP_NO_SANITIZE", "return c_ident(\"CAP_\", s) + \" int cv_u_f(void);\\n\";"),
    ("a result that names st_atime", "return \"x.\" + c_ident(\"st_\", s) + \";\";"),
    ("CAP_UNLIKELY in fixed text", "return \"if (CAP_UNLIKELY(\" + c_ident(\"cv_u_\", s) + \")) { }\\n\";"),
    ("a definition of a header guard", "return \"#define CAPSTAN_RT_H 1\\n\" + s2;"),
    ("tokens after #undef", "return \"#undef CAPSTAN_A __asm__ (\\n\" + s2;"),
    # review rv15 and the C vocabulary (David, 10 December 2026): every name is listed, in cv_ or CAPSTAN_
    ("an empty aarch64 macro between two brackets", "return \"int cv_u_v [__ARCH_WANT_RENAMEAT[deprecated(\" + c_string(s) + \")]] = 0;\\n\";"),
    ("an empty C++ macro between two brackets", "return \"int cv_u_v [_GLIBCXX_TXN_SAFE[using gnu : section(\" + c_string(s) + \")]] = 0;\\n\";"),
    ("printf with a constructed format", "return \"printf(\" + c_string(s) + \");\\n\";"),
    ("fprintf with a constructed format", "return \"fprintf(stderr, \" + c_string(s) + \");\\n\";"),
    ("printf with a fixed format", "return \"printf(\\\"%s\\\", \" + c_string(s) + \");\\n\";"),
    ("puts", "return \"puts(\" + c_string(s) + \");\\n\";"),
    ("system with a constructed command", "return \"system(\" + c_string(s) + \");\\n\";"),
    ("popen", "return \"popen(\" + c_string(s) + \", \\\"r\\\");\\n\";"),
    ("an exec function", "return \"execl(\" + c_string(s) + \", \" + c_string(s) + \", (char *)0);\\n\";"),
    ("a reserved name the vocabulary does not list", "return \"__x = \" + c_digits(1) + \";\\n\";"),
    ("a name the vocabulary does not list", "return \"y = \" + c_digits(1) + \";\\n\";"),
    ("a c_ident() prefix outside the namespace: sve_", "return c_ident(\"sve_\", s) + \" = 1;\";"),
    ("a c_ident() prefix outside the namespace: ITIMER_", "return c_ident(\"ITIMER_\", s) + \" = 1;\";"),
    ("a c_ident() prefix outside the namespace: sigcontext_", "return c_ident(\"sigcontext_\", s) + \" = 1;\";"),
    ("a numbered name outside the namespace", "return c_ident(\"u_\", int_to_str(1)) + \" = 1;\";"),
    ("a definition of the runtime's other guard", "return \"#define CAPSTAN_GC_H 1\\n\" + s2;"),
    ("a definition of the runtime's IPv4 switch", "return \"#define CAPSTAN_NET_IPV4 1\\n#include \\\"capstan_rt.h\\\"\\n\" + s2;"),
    ("the runtime's IPv4 switch undefined", "return \"#undef CAPSTAN_NET_IPV4\\n\" + s2;"),
    ("a macro that closes a parenthesis", "return \"#define CAPSTAN_C )\\nint cv_a = (\" + c_digits(1) + \" CAPSTAN_C;\\n\";"),
]
MUST_REFUSE_CONST = "CSource f(const string p) { return p + c_digits(17); }"

# Each must be accepted: the shapes the emitter is written in.
MUST_ACCEPT = [
    "return \"INT64_C(-\" + c_digits(5) + \")\";",
    "return \"CAP_LIT(\" + c_string(s) + \", \" + c_digits(3) + \")\";",
    "return \"(\" + s2 + \")->\" + c_ident(\"cv_f_\", s);",
    "return c_ident(\"cv_t\", int_to_str(3)) + \"->\" + c_ident(\"cv_v_\", s + \"_\" + int_to_str(0)) + \" = \" + s2 + \"; \";",
    "return c_ident(\"cv_St_\", s) + \"*\";",
    "CChunk f = \"cap_add(\"; return f + s2 + \", \" + s2 + \", \" + c_digits(12) + \")\";",
    "List<CChunk> p = new List<CChunk>(); p.push(\"({ \"); p.push(\"__auto_type \" + s2 + \" = \" + s2 + \"; \"); p.push(s2 + \"; })\"); return join(p, \"\");",
    "List<CSource> p = new List<CSource>(); p.push(s2); p.push(c_digits(1)); return \"cv_f(\" + join(p, \", \") + \")\";",
    "CSource c = s2; c += \" && ((\" + s2 + \")->tag != \" + c_digits(1) + \")\"; return c + \")\";",
    "return $\"{s2} = {c_digits(1)}; /* flag */ {true}\";",
    "return \"(\" + s2 + \") / (\" + s2 + \"); /* whole */ \";",
    "return c_string(s) + \" \" + c_string(s);",
    "return \"#line \" + c_digits(12) + \" \" + c_string(s) + \"\\n\";",
    "return \"static void \" + c_ident(\"cv_test_\", int_to_str(0)) + \"(void)\";",
    "return HEAD + s2 + SPACE + c_digits(1) + NOTHING;",
    "return \"cap_add\" + \"(\" + s2 + \", \" + ZERO + \")\";",
    "return c_ident(\"cv_u_\", s) + \"[(\" + c_digits(3) + \")]\" + \" = *\" + c_ident(\"cv_u_\", s) + \".\" + c_ident(\"cv_f_\", s) + \";\";",
    "return \"#line \" + c_digits(12) + \"\\nx = 1;\";",
    "return \"#include <stdio.h>\\n#define CAPSTAN_N 1\\n#undef CAPSTAN_N\\n\" + c_ident(\"cv_u_\", s) + \" = sizeof(x);\\n#error \\\"x\\\"\\n\";",
]


def check_joins(capstanc, work, r, count):
    """The join rule, tried: see the module text. Returns (accepted, token-checked, skipped)."""
    cc = CAPSTAN_LINK
    # the tokeniser check itself notices each kind of gluing
    planted = [
        [("number", b"0"), ("number", b"17")], [("number", b"1"), ("fix", b"e"), ("number", b"9")],
        [("number", b"1"), ("fix", b"."), ("number", b"5")], [("fix", b"x = ."), ("number", b"5")],
        [("fix", b"L"), ("string", b'"x"')], [("fix", b"u8"), ("string", b'"x"')], [("fix", b"R"), ("string", b'"x"')],
        [("ident", b"u_a"), ("ident", b"u_b")], [("string", b'"a"'), ("fix", b"_km")], [("string", b'"a"'), ("ident", b"u_b")],
        [("fix", b"0\\\n"), ("number", b"17")], [("fix", b"0\\ \t\n"), ("number", b"17")], [("fix", b"0??/\n"), ("number", b"17")],
        [("fix", b"1e+"), ("number", b"5")], [("fix", b"0x1p-"), ("number", b"5")], [("fix", b"_t"), ("number", b"5")],
        [("ident", b"u_x"), ("fix", b"\\u00e9")], [("ident", b"u_x"), ("fix", b"\xc3\xa9")], [("ident", b"u_x"), ("fix", b"$")],
        [("number", b"1"), ("fix", b"'"), ("number", b"0")], [("fix", b"0"), ("ident", b"u_x")], [("fix", b"1."), ("ident", b"u_x")],
        [("fix", b"/* "), ("ident", b"u_x"), ("fix", b" */")], [("fix", b'" '), ("number", b"1"), ("fix", b' "')],
    ]
    for p in planted:
        if glued(p) == "":
            fail("joins: negative control: the tokeniser check did not notice %r" % b"".join(b for _, b in p))
    clean = [[("fix", b"x = (-"), ("number", b"5"), ("fix", b") + "), ("ident", b"u_e"), ("fix", b"+"), ("number", b"1"), ("fix", b"; f("), ("string", b'"a\\"b"'), ("fix", b" "), ("string", b'"c"'), ("fix", b");\n")],
             [("ident", b"_t1"), ("fix", b"->"), ("ident", b"f_x"), ("fix", b"["), ("number", b"0"), ("fix", b"] = 1e+5 + L\"w\" + 0x1p-3 + '\\'' ? "), ("ident", b"u_y"), ("fix", b":>")]]
    for p in clean:
        if glued(p) != "":
            fail("joins: the tokeniser check refuses clean text: " + glued(p))

    # the keyword sets hold no numbered name (a letter, or an underscore and a lowercase letter, ... digits)
    numbered = re.compile(r"(?:[A-Za-z]|_[a-z])[A-Za-z0-9_]*[0-9]\Z")
    for kw in sorted(KEYWORDS):
        if numbered.match(kw):
            fail("numbered names: the keyword %s is a prefix the checker accepts followed by digits" % kw)

    def check(path):
        p = subprocess.run([capstanc, "check", "--privileged-tests", path], capture_output=True)
        out = p.stdout.decode("latin-1") + p.stderr.decode("latin-1")
        return p.returncode, {int(m) for m in re.findall(r":(\d+):\d+: error[\[:]", out)}, out

    # ---- the listed attempts are refused, the listed shapes accepted --------------------------
    cap = os.path.join(work, "refuse.cap")
    lines = JOIN_HEAD.rstrip("\n").split("\n")
    where = {}
    for i, (what, body) in enumerate(MUST_REFUSE):
        lines.append("CSource r%d(string s, CSource s2) { %s }" % (i, body))
        where[len(lines)] = what
    lines.append(MUST_REFUSE_CONST)
    where[len(lines)] = "a constant parameter"
    lines.append("int main() { return 0; }")
    open(cap, "wb").write(("\n".join(lines) + "\n").encode("latin-1"))
    code, bad_lines, out = check(cap)
    for ln, what in sorted(where.items()):
        if ln not in bad_lines:
            fail("joins: not refused: %s: %s" % (what, lines[ln - 1][:150]))
    if bad_lines - set(where):
        fail("joins: an error outside the attempts: " + out[:300])
    lines = JOIN_HEAD.rstrip("\n").split("\n")
    for i, body in enumerate(MUST_ACCEPT):
        lines.append("CSource a%d(string s, CSource s2) { %s }" % (i, body))
    lines.append("int main() { return 0; }")
    open(cap, "w").write("\n".join(lines) + "\n")
    code, bad_lines, out = check(cap)
    if code != 0 or bad_lines:
        fail("joins: a legitimate shape is refused: " + out[:400])

    # ---- random functions, a few hundred to a file (the compiler bounds the size of a program) ----
    n_accepted = checked = skipped = 0
    for batch in range(0, count, 250):
        made = []
        lines = JOIN_HEAD.rstrip("\n").split("\n")
        for i in range(batch, min(batch + 250, count)):
            body, val = Maker(r, r.choice([0.0, 0.04, 0.1, 0.3]), r.choice([1.0, 0.97, 0.9, 0.8, 0.5])).function("f%d" % i)
            first = len(lines) + 1
            lines += body
            made.append((first, len(lines), body, val))
        lines.append("int main() { return 0; }")
        cap = os.path.join(work, "joins.cap")
        open(cap, "wb").write(("\n".join(lines) + "\n").encode("latin-1"))
        code, bad_lines, out = check(cap)
        inside = {ln for ln in bad_lines if any(a <= ln <= e for a, e, _, _ in made)}
        if code not in (0, 1) or (code == 1 and not bad_lines) or inside != bad_lines:
            fail("joins: the checker stopped (exit %d), or reported an error outside the random functions: %s" % (code, out[-300:]))
            continue
        accepted = [m for m in made if not any(m[0] <= ln <= m[1] for ln in bad_lines)]
        n_accepted += len(accepted)
        if not accepted:
            continue
        # the accepted ones, run: the text is the model's text
        lines = JOIN_HEAD.rstrip("\n").split("\n")
        for _, _, body, _ in accepted:
            lines += body
        lines.append("int main() {")
        lines.append("    List<Tainted> a = args(1, 4096, 4096);")
        lines.append("    if (a.len() != 1) { return 2; }")
        lines.append("    List<CSource> out = new List<CSource>();")
        for _, _, body, _ in accepted:
            lines.append("    out.push(%s());" % body[0].split()[1].split("(")[0])
        lines.append("    out.push(\"\");")
        lines.append("    if (arg_write_c(0, join(out, \"\\n/*@@*/\\n\")) != 0) { return 4; }")
        lines.append("    return 0;")
        lines.append("}")
        run_cap, run_c, run_exe, run_out = (os.path.join(work, "joinrun" + e) for e in (".cap", ".c", "", "-out.c"))
        open(run_cap, "wb").write(("\n".join(lines) + "\n").encode("latin-1"))
        p = subprocess.run([capstanc, "build", "--privileged-tests", "-o", run_c, run_cap], capture_output=True)
        if p.returncode != 0:
            fail("joins: the accepted functions do not compile together: " + p.stdout.decode("latin-1")[:300])
            continue
        subprocess.run([cc, "-O0", "-std=gnu11", "-w", "-I" + os.path.join(ROOT, "runtime"), run_c, "-o", run_exe], check=True)
        if os.path.exists(run_out):
            os.remove(run_out)
        p = subprocess.run(launched([run_exe]) + [run_out], capture_output=True)
        got = open(run_out, "rb").read().split(b"\n/*@@*/\n")[:-1] if p.returncode == 0 and os.path.exists(run_out) else None
        if got is None or len(got) != len(accepted):
            fail("joins: the accepted functions did not run (exit %d): %s" % (p.returncode, p.stderr.decode("latin-1")[:200]))
            continue
        for (_, _, body, val), text in zip(accepted, got):
            want = b"".join(b for _, b in val)
            if text != want:
                fail("joins: %r returns %r, the model says %r" % (" ".join(body)[:200], text[:80], want[:80]))
                continue
            # no limit is left: fixed text that opens a literal, a comment or a directive is
            # refused, so every accepted function is read token by token
            checked += 1
            why = glued(val)
            if why:
                fail("joins: ACCEPTED BY THE CHECKER, GLUED IN C: %s\n      %s" % (why, "\n      ".join(body)))
    if n_accepted < count // 5 or n_accepted > count - count // 5:
        fail("joins: %d of %d random functions accepted: the generator does not exercise the rule" % (n_accepted, count))
    if checked < count // 8:
        fail("joins: only %d accepted functions were token-checked" % checked)
    return n_accepted, checked, skipped


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    full = "--full" in sys.argv
    native_rt = sys.argv[sys.argv.index("--native") + 1] if "--native" in sys.argv else None
    if native_rt in args:
        args.remove(native_rt)
    capstanc = os.path.abspath(args[0])
    count = int(args[1]) if len(args) > 1 else 3000
    seed = int(args[2]) if len(args) > 2 else 1
    r = random.Random(seed)
    work = tempfile.mkdtemp()
    joined, vocab = (0, 0, 0), 0
    try:
        names = ident_names(r)
        nums = [0, 1, 7, 8, 9, 10, 99, 100, 255, 2**31 - 1, 2**31, 2**32, 2**53, 2**63 - 2, 2**63 - 1]
        nums += [r.randrange(2**63) for _ in range(500)] + [r.randrange(10**k) for k in range(1, 19) for _ in range(10)]
        negative = [-1, -2**63, -2**63 + 1, -10, -2**31] + [-r.randrange(1, 2**63) for _ in range(20)]
        refused, few = bad_names(True), bad_names(False)
        source = driver_source([(k, n.encode()) for k in sorted(PREFIX) for n in names], nums, refused, negative)
        impls = build_impls(capstanc, work, native_rt, source)
        compilers = c_compilers(work)
        if not compilers:
            fail("no C compiler accepts the test flags")

        # ---- c_string -------------------------------------------------------------------
        strings = [bytes([a]) for a in range(256)] + [bytes([a, b]) for a in range(256) for b in range(256)]
        strings += hostile_strings(r)
        strings += [bytes(r.randrange(256) for _ in range(r.randint(3, 60))) for _ in range(count)]
        model = [model_string(s) for s in strings]
        for s, t in zip(strings, model):
            if not one_c_literal(t):
                fail("model token for %r is not one literal" % s[:40])
            if b"*/" in t or b"/*" in t:
                fail("model token for %r holds the end or the start of a comment" % s[:40])
        for im in impls:
            code, err, data = im.run(work, "strings", strings)
            if code != 0 or data is None:
                fail("c_string on %s: the driver stopped (exit %d): %s" % (im.name, code, err.decode("latin-1")[:200]))
                continue
            got = data.split(b"\n")[:-1]
            if got != model:
                bad = [i for i in range(min(len(got), len(model))) if got[i] != model[i]]
                where = "%d tokens for %d inputs" % (len(got), len(model))
                if bad:
                    where = "input %r gives %r, expected %r" % (strings[bad[0]][:40], got[bad[0]][:80], model[bad[0]][:80])
                fail("c_string on %s differs from the model: %s" % (im.name, where))
        c_check_strings(work, compilers, strings, model, "c_string")
        # negative control: one token with a bare question mark pair, which is a trigraph
        k = strings.index(b"??/")
        planted = list(model)
        planted[k] = b'"??/"'
        if compilers and c_check_strings(work, compilers, strings, planted, ""):
            fail("negative control: a literal holding a raw trigraph was not noticed")

        # the same tokens inside comments: none closes its comment, opens one or splices a line
        c_check_comments(work, compilers, model, "c_string in a comment")
        # negative controls: a literal that closes its comment, and one that opens a comment
        if compilers and c_check_comments(work, compilers, [b'"*/ int x; /*"'], ""):
            fail("negative control: a literal that closes its comment was not noticed")
        if compilers and c_check_comments(work, compilers, [b'"/*"'], ""):
            fail("negative control: a literal that opens a comment inside a comment was not noticed")

        # ---- c_ident --------------------------------------------------------------------
        want = [(PREFIX[k] + n).encode() for k in sorted(PREFIX) for n in names]
        shape = re.compile(rb"[A-Za-z][A-Za-z0-9]*_[A-Za-z0-9_]*\Z")
        for t in want:
            if not shape.match(t) or t.decode() in KEYWORDS:
                fail("c_ident result %r is a keyword or not an identifier with an inner underscore" % t[:60])
        for im in impls:
            code, err, data = im.run(work, "names")
            if code != 0 or data is None or data.split(b"\n")[:-1] != want:
                fail("c_ident on %s: exit %d, or tokens differ from prefix + name" % (im.name, code))
        src = os.path.join(work, "ids.c")
        body = "".join("    { int %s = %d; sum += %s; }\n" % (t.decode(), i % 7, t.decode()) for i, t in enumerate(want))
        open(src, "w").write("int main(void) {\n    int sum = 0;\n" + body + "    return sum == %d ? 0 : 1;\n}\n" % sum(i % 7 for i in range(len(want))))
        langs = list(compilers)
        cxx = cxx_compiler(work)
        if cxx:
            langs.append(("C++20", cxx + ["-x", "c++"]))
        for name, argv in langs:
            p = subprocess.run(argv + [src, "-o", os.path.join(work, "ids")], capture_output=True)
            if p.returncode != 0 or subprocess.run([os.path.join(work, "ids")]).returncode != 0:
                fail("c_ident: %s does not take every result as a variable name: %s" % (name, p.stderr.decode("latin-1")[:300]))
        stops = 0
        for im in impls:
            for i, n in enumerate(refused):
                if not full and im.name == "stage0" and n not in few:
                    continue
                code, err, data = im.run(work, "n%d" % i)
                stops += 1
                if code != 101 or b"c_ident() name" not in err or b"CWE-94" not in err or data:
                    fail("c_ident on %s: name %r did not stop the program (exit %d)" % (im.name, n, code))

        # ---- c_digits -------------------------------------------------------------------
        want = [str(n).encode() for n in nums]
        digits = re.compile(rb"(?:0|[1-9][0-9]*)\Z")
        for im in impls:
            code, err, data = im.run(work, "numbers")
            got = data.split(b"\n")[:-1] if data is not None else []
            if code != 0 or got != want or not all(digits.match(t) for t in got):
                fail("c_digits on %s: exit %d, or tokens are not the decimal digits" % (im.name, code))
            for i, n in enumerate(negative):
                code, err, data = im.run(work, "d%d" % i)
                stops += 1
                if code != 101 or b"c_digits() of a negative number" not in err or data:
                    fail("c_digits on %s: %d did not stop the program (exit %d)" % (im.name, n, code))
        src = os.path.join(work, "nums.c")
        open(src, "w").write("#include <stdio.h>\nstatic const long long d[] = {\n" + "".join(w.decode() + ",\n" for w in want)
                             + "};\nint main(void) { for (unsigned long i = 0; i < sizeof(d) / sizeof(d[0]); i++) printf(\"%lld\\n\", d[i]); return 0; }\n")
        for name, argv in compilers:
            p = subprocess.run(argv + [src, "-o", os.path.join(work, "nums")], capture_output=True)
            if p.returncode != 0 or subprocess.run([os.path.join(work, "nums")], capture_output=True).stdout != b"".join(w + b"\n" for w in want):
                fail("c_digits: compiled by %s the constants are not the numbers" % name)

        # ---- the prefixes the checker refuses -----------------------------------------------
        derived = set()
        for kw in KEYWORDS:
            for i in range(1, len(kw)):
                if kw[i] == "_" and kw[0].isalpha():
                    derived.add(kw[: i + 1])
        head = "int w(CSource c) { List<CSource> k = new List<CSource>(); k.push(c); return k.len() - 1; }\nint main() {\n    int n = 0;\n"
        cap = os.path.join(work, "prefix.cap")
        open(cap, "w").write(head + "".join("    n += w(c_ident(\"%s\", \"x\"));\n" % p for p in sorted(derived)) + "    return n;\n}\n")
        out = subprocess.run([capstanc, "check", "--privileged-tests", cap], capture_output=True).stdout.decode("latin-1")
        refused = set(re.findall(r"the prefix of c_ident\(\) '([A-Za-z0-9_]+)' begins a C or C\+\+ keyword", out))
        if refused != derived:
            fail("keyword prefixes: the checker refuses %s; the keyword sets need %s (missing %s)" %
                 (sorted(refused), sorted(derived), sorted(derived - refused)))
        # every way to cut a keyword into a prefix ending in an underscore and a name is refused
        cuts = sorted({kw[: i + 1] for kw in KEYWORDS for i in range(len(kw)) if kw[i] == "_"})
        open(cap, "w").write(head + "".join("    n += w(c_ident(\"%s\", \"x\"));\n" % p for p in cuts) + "    return n;\n}\n")
        out = subprocess.run([capstanc, "check", "--privileged-tests", cap], capture_output=True).stdout.decode("latin-1")
        if len(re.findall(r"error\[CWE-94\]: the prefix of c_ident\(\)", out)) != len(cuts):
            fail("keyword prefixes: not every cut of a keyword at an underscore is refused")
        # every other prefix outside the namespace cv_ is refused for that (David, 10 December 2026):
        # a name made under it could be a macro of some C library or target (review rv15)
        outside = ["u_", "Static_", "statics_", "s_", "typeofs_", "c_", "cons_", "x9_", "CapPolArgs_", "a_b_", "and__",
                   "sve_", "ITIMER_", "sigcontext_", "CAP_", "st_", "S_", "cap_", "Cv_", "cvx_", "c_v_"]
        open(cap, "w").write(head + "".join("    n += w(c_ident(\"%s\", \"x\"));\n" % p for p in outside) + "    return n;\n}\n")
        out = subprocess.run([capstanc, "check", "--privileged-tests", cap], capture_output=True).stdout.decode("latin-1")
        refused = set(re.findall(r"the prefix of c_ident\(\) '([A-Za-z0-9_]+)' does not begin with cv_", out))
        if refused != set(outside):
            fail("namespace: prefixes outside cv_ that are not refused for it: %s" % sorted(set(outside) - refused))
        near = ["cv_u_", "cv_Static_", "cv_static_", "cv_and_", "cv_x9_", "cv_CapPolArgs_", "cv_a_b_", "cv_and__", "cv_"]
        open(cap, "w").write(head + "".join("    n += w(c_ident(\"%s\", \"x\"));\n" % p for p in near) + "    return n;\n}\n")
        if subprocess.run([capstanc, "check", "--privileged-tests", cap], capture_output=True).returncode != 0:
            fail("namespace: a prefix in cv_ is refused")

        vocab = check_vocabulary()
        # ---- joins: what the checker accepts, an independent tokeniser reads token by token ----
        joined = check_joins(capstanc, work, r, max(count, 300))
        # ---- fixed text: the checker's lexer against the model of the rule ----
        lexed = check_fixed_model(capstanc, work, r, max(count, 300))
    finally:
        shutil.rmtree(work, ignore_errors=True)
    print("CSource tokens: %d strings, %d names and %d numbers agree on %s and the model, compile as one token each under %d compiler settings; %d hostile values stop; %d keyword prefixes refused; joins: %d gluing attempts refused, %d of %d random functions accepted, %d of them read token by token; fixed text: %d pieces and joins agree with the model (%d accepted); vocabulary: the %d words the emitter writes, no more%s"
          % (len(strings), len(names) * len(PREFIX), len(nums), ", ".join(im.name for im in impls), len(compilers), stops, len(derived),
             len(MUST_REFUSE) + 1, joined[0], max(count, 300), joined[1], lexed[0], lexed[1], vocab,
             "" if not fails else "; %d FAILURES" % len(fails)))
    sys.exit(1 if fails else 0)


main()
