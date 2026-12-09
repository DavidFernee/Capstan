#!/usr/bin/env python3
"""The CSource constructors, attacked: c_string(), c_ident() and c_digits() on the C backend,
on stage 0 and (with --native) on the native backend must give the same bytes, the bytes an
independent model gives, and bytes that a C compiler reads as exactly one token holding the data.

    csource_tokens.py CAPSTANC [COUNT] [SEED] [--native RT] [--full]

A small Capstan driver (DRIVER below) reads records and writes one token a line with
write_c_file(). For each implementation:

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
             after each of five prefixes give prefix + name, which is no keyword of C11, C17,
             C23 or C++ and compiles as a variable name in each C dialect (and as C++ where a
             C++ compiler is found). A name that is empty or holds any other byte stops the
             program (exit 101, CWE-94) on every implementation: all 193 such bytes, at the
             start, the middle and the end of a name (stage 0: a sample, all of them with --full).
  c_digits   0, the edges of int64 and random values give their decimal digits, never a sign,
             never a leading zero; every negative value stops the program.
  prefixes   the prefixes the checker must refuse are derived here from the keyword sets (every
             prefix of a keyword that ends in an underscore), not copied from the checker, and
             `capstanc check` must refuse each of them and accept near misses.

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

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

DRIVER = r'''
int hexv(int c) { if (c >= 'a') { return c - 'a' + 10; } return c - '0'; }
int main() {
    List<string> a = args(2, 4096, 8192);
    if (a.len() != 2) { return 2; }
    List<CSource> out = new List<CSource>();
    if (let data = read_file(a[0], 268435456)) {
        int n = data.len();
        int i = 0;
        while (i < n) {
            int kind = data.at(i);
            int e = i + 1;
            while (e < n && data.at(e) != 10) { e += 1; }
            if (kind == 'd') {
                bool neg = data.at(i + 1) == '-';
                int v = 0;
                int j = i + 1;
                if (neg) { j += 1; }
                while (j < e) { v = v * 10 - (data.at(j) - '0'); j += 1; }
                if (!neg) { v = 0 - v; }
                out.push(c_digits(v));
            } else if (kind == 's') {
                List<Tainted> bs = new List<Tainted>();
                for (int j = i + 1; j + 1 < e; j += 2) { bs.push(taint_char(hexv(data.at(j)) * 16 + hexv(data.at(j + 1)))); }
                out.push(c_string(join(bs, "")));
            } else {
                List<Tainted> ns = new List<Tainted>();
                for (int j = i + 1; j + 1 < e; j += 2) { ns.push(taint_char(hexv(data.at(j)) * 16 + hexv(data.at(j + 1)))); }
                string name = trust(join(ns, ""), "test driver: c_ident() is given hostile names on purpose");
                if (kind == 'i') { out.push(c_ident("u_", name)); }
                if (kind == 'j') { out.push(c_ident("fn_", name)); }
                if (kind == 'k') { out.push(c_ident("S_", name)); }
                if (kind == 'l') { out.push(c_ident("x9_", name)); }
                if (kind == 'm') { out.push(c_ident("CapPolArgs_", name)); }
            }
            i = e + 1;
        }
    } else { return 3; }
    out.push("");
    if (!write_c_file(a[1], join(out, "\n"))) { return 4; }
    return 0;
}
'''
PREFIX = {"i": "u_", "j": "fn_", "k": "S_", "l": "x9_", "m": "CapPolArgs_"}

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
        elif 32 <= c < 127 and not (c == 0x2F and prev == 0x2A) and not (c == 0x2A and prev == 0x2F):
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

    def run(self, work, records):
        inp, outp = os.path.join(work, "in.txt"), os.path.join(work, "out." + self.name)
        open(inp, "wb").write(b"".join(k.encode() + p + b"\n" for k, p in records))
        if os.path.exists(outp):
            os.remove(outp)
        p = subprocess.run(self.argv + [inp, outp], capture_output=True)
        data = open(outp, "rb").read() if os.path.exists(outp) else None
        return p.returncode, p.stderr, data


def build_impls(capstanc, work, native_rt):
    cap = os.path.join(work, "driver.cap")
    open(cap, "w").write(DRIVER)
    cc = os.environ.get("CC", "cc")
    c, exe = os.path.join(work, "driver.c"), os.path.join(work, "driver")
    subprocess.run([capstanc, "build", "-o", c, cap], check=True, stdout=subprocess.DEVNULL)
    subprocess.run([cc, "-O1", "-std=gnu11", "-w", "-I" + os.path.join(ROOT, "runtime"), c, "-o", exe], check=True)
    py = os.path.join(work, "driver.py")
    subprocess.run([sys.executable, os.path.join(ROOT, "bootstrap/capstan0.py"), py, cap], check=True, stdout=subprocess.DEVNULL)
    impls = [Impl("C", [exe]), Impl("stage0", [sys.executable, py])]
    if native_rt:
        nexe = os.path.join(work, "driver.n")
        subprocess.run([capstanc, "native", "-o", nexe, "--rt", native_rt, cap], check=True, stdout=subprocess.DEVNULL)
        os.chmod(nexe, 0o755)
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
    try:
        impls = build_impls(capstanc, work, native_rt)
        compilers = c_compilers(work)
        if not compilers:
            fail("no C compiler accepts the test flags")

        # ---- c_string -------------------------------------------------------------------
        strings = [bytes([a]) for a in range(256)] + [bytes([a, b]) for a in range(256) for b in range(256)]
        strings += hostile_strings(r)
        strings += [bytes(r.randrange(256) for _ in range(r.randint(3, 60))) for _ in range(count)]
        model = [model_string(s) for s in strings]
        token = re.compile(rb'"(?:[ !#->@-\[\]-~]|\\["\\?]|\\[0-3][0-7][0-7])*"\Z')
        for s, t in zip(strings, model):
            if not token.match(t):
                fail("model token for %r is not one literal" % s[:40])
            if b"*/" in t or b"/*" in t:
                fail("model token for %r holds the end or the start of a comment" % s[:40])
        records = [("s", s.hex().encode()) for s in strings]
        for im in impls:
            code, err, data = im.run(work, records)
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
        names = ident_names(r)
        records = [(k, n.encode().hex().encode()) for k in sorted(PREFIX) for n in names]
        want = [(PREFIX[k] + n).encode() for k in sorted(PREFIX) for n in names]
        shape = re.compile(rb"[A-Za-z][A-Za-z0-9]*_[A-Za-z0-9_]*\Z")
        for t in want:
            if not shape.match(t) or t.decode() in KEYWORDS:
                fail("c_ident result %r is a keyword or not an identifier with an inner underscore" % t[:60])
        for im in impls:
            code, err, data = im.run(work, records)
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
            for n in bad_names(full or im.name != "stage0"):
                code, err, data = im.run(work, [("i", n.hex().encode())])
                stops += 1
                if code != 101 or b"c_ident() name" not in err or b"CWE-94" not in err or data:
                    fail("c_ident on %s: name %r did not stop the program (exit %d)" % (im.name, n, code))

        # ---- c_digits -------------------------------------------------------------------
        nums = [0, 1, 7, 8, 9, 10, 99, 100, 255, 2**31 - 1, 2**31, 2**32, 2**53, 2**63 - 2, 2**63 - 1]
        nums += [r.randrange(2**63) for _ in range(500)] + [r.randrange(10**k) for k in range(1, 19) for _ in range(10)]
        want = [str(n).encode() for n in nums]
        digits = re.compile(rb"(?:0|[1-9][0-9]*)\Z")
        for im in impls:
            code, err, data = im.run(work, [("d", w) for w in want])
            got = data.split(b"\n")[:-1] if data is not None else []
            if code != 0 or got != want or not all(digits.match(t) for t in got):
                fail("c_digits on %s: exit %d, or tokens are not the decimal digits" % (im.name, code))
            for n in [-1, -2**63, -2**63 + 1, -10, -2**31] + [-r.randrange(1, 2**63) for _ in range(20)]:
                code, err, data = im.run(work, [("d", str(n).encode())])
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
        head = "int w(CSource c) { if (!write_c_file(\"/dev/null\", c)) { return 1; } return 0; }\nint main() {\n    int n = 0;\n"
        cap = os.path.join(work, "prefix.cap")
        open(cap, "w").write(head + "".join("    n += w(c_ident(\"%s\", \"x\"));\n" % p for p in sorted(derived)) + "    return n;\n}\n")
        out = subprocess.run([capstanc, "check", cap], capture_output=True).stdout.decode("latin-1")
        refused = set(re.findall(r"the prefix of c_ident\(\) '([A-Za-z0-9_]+)' begins a C or C\+\+ keyword", out))
        if refused != derived:
            fail("keyword prefixes: the checker refuses %s; the keyword sets need %s (missing %s)" %
                 (sorted(refused), sorted(derived), sorted(derived - refused)))
        # every way to cut a keyword into a prefix ending in an underscore and a name is refused
        cuts = sorted({kw[: i + 1] for kw in KEYWORDS for i in range(len(kw)) if kw[i] == "_"})
        open(cap, "w").write(head + "".join("    n += w(c_ident(\"%s\", \"x\"));\n" % p for p in cuts) + "    return n;\n}\n")
        out = subprocess.run([capstanc, "check", cap], capture_output=True).stdout.decode("latin-1")
        if len(re.findall(r"error\[CWE-94\]: the prefix of c_ident\(\)", out)) != len(cuts):
            fail("keyword prefixes: not every cut of a keyword at an underscore is refused")
        near = ["u_", "Static_", "statics_", "s_", "typeofs_", "c_", "cons_", "x9_", "CapPolArgs_", "a_b_", "and__"]
        open(cap, "w").write(head + "".join("    n += w(c_ident(\"%s\", \"x\"));\n" % p for p in near) + "    return n;\n}\n")
        if subprocess.run([capstanc, "check", cap], capture_output=True).returncode != 0:
            fail("keyword prefixes: a prefix that begins no keyword is refused")
    finally:
        shutil.rmtree(work, ignore_errors=True)
    print("CSource tokens: %d strings, %d names and %d numbers agree on %s and the model, compile as one token each under %d compiler settings; %d hostile values stop; %d keyword prefixes refused%s"
          % (len(strings), len(names) * len(PREFIX), len(nums), ", ".join(im.name for im in impls), len(compilers), stops, len(derived),
             "" if not fails else "; %d FAILURES" % len(fails)))
    sys.exit(1 if fails else 0)


main()
