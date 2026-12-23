#!/usr/bin/env python3
"""Strings and their run-time checks in the CCAM v0.2-M lowering (migration plan step 2.3).

The lowering (verification/ccam_lowering_m.cap) is run through the v0.2-M driver
tools/ccam_m_eval.cap and compared with a build of the same program (`bin/capstan run`, the C
backend and its runtime): the same status, the same standard output, and the same run-time check
message on standard error, byte for byte (file, line, message and CWE). Nothing is compared with a
value written here: every expected outcome is the build's.

1. tests/accept and tests/runtime: every program the driver runs (the others are refused as
   outside the lowering, status 3, or by the front end, status 1) ends as its build does. A trap
   the driver reports without a source message (integer overflow and division, which the scalar
   subset still lowers as v0.1 traps, M-SUB-01) must be a failed run-time check of the build
   (status 101), and is counted; so is main's status check (G2-17), whose message the evaluator
   gives without the line; every failed `check` and every exit must match exactly.
2. Generated programs: every index and slice at and around both ends of a string, and random
   programs (fixed seed, CCAM_M_STRINGS_SEED to change it) with literals with escapes and
   non-ASCII bytes, concatenation, `+=`, `len`, `at`, `slice`, `==`, `!=`, string parameters and
   results, loops, and indices at and past both ends, some split over lines. Both outcomes are
   required: some programs end normally, some fail an index check and some a slice check.
3. Negative controls: four deliberately wrong lowerings (an index check that admits the length,
   a slice check that misses a negative start, a wrong message, a wrong CWE) are built and must
   each be told apart from the build on the same programs.
4. Gated constructs (char_str, int_to_str, interpolation, output) are refused with a "gated:"
   message (status 3), never run.

Run: python3 -I tests/test_ccam_m_strings.py (after make; it needs build/capstanc,
build/ccam_pins.cap and build/ccam_modules.cap).
"""
import concurrent.futures
import glob
import os
import random
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAPSTANC = os.path.join(ROOT, "build", "capstanc")
CAPSTAN = os.path.join(ROOT, "bin", "capstan")
LAUNCH = [sys.executable, "-I", "-S", os.path.join(ROOT, "bin", "capstan-launch")]
CC = os.environ.get("CC", "cc")
FRONT = ["compiler/ast.cap", "compiler/lexer.cap", "compiler/parser.cap", "compiler/checker.cap"]
LOWERING = "verification/ccam_lowering_m.cap"
REST = ["build/ccam_modules.cap", "build/ccam_pins.cap", "tools/ccam_m_eval.cap"]
GENERATED = 80
MIN_CORPUS_STRINGS = 1
LOWER = os.path.join(ROOT, LOWERING)
BIN_DIR = [None]

# Deliberately wrong lowerings: (name, text in the lowering, replacement).
MUTANTS = [
    ("an index check that admits the length",
     'ccam_lower_m_emit_check(l, ccam_lower_m_op(l, "lt_i", "bool", i, n), diag);',
     'ccam_lower_m_check_not_lt(l, n, i, diag);'),
    ("a slice check that misses a negative start",
     'ccam_lower_m_check_not_lt(l, a, zero, diag);\n        ccam_lower_m_check_not_lt(l, b, a, diag);',
     'ccam_lower_m_check_not_lt(l, b, a, diag);'),
    ("a wrong message", '"string slice out of bounds"', '"string slice out of range"'),
    ("a wrong CWE", 'CCAM_LOWER_M_CWE_STR_BOUNDS = 125;', 'CCAM_LOWER_M_CWE_STR_BOUNDS = 126;'),
]

GATED = [
    ("int_to_str", 'int main() { string s = int_to_str(42); return s.len(); }\n', "gated: int_to_str (step 2.14)"),
    ("char_str", 'int main() { string s = char_str(65); return s.len(); }\n', "gated: char_str (step 2.14)"),
    ("interpolation", 'int main() { string x = "a"; string s = $"<{x}>"; return s.len(); }\n',
     "gated: interpolation (step 2.14)"),
    ("output", 'int main() { string s = "hi"; println(s); return 0; }\n', "gated: output (step 2.10)"),
]


def fail(msg):
    print("FAIL " + msg)
    sys.exit(1)


def build_driver(out, lowering):
    files = [os.path.join(ROOT, f) for f in FRONT] + [lowering] + [os.path.join(ROOT, f) for f in REST]
    r = subprocess.run([CAPSTANC, "build", "-o", out + ".c", "--stdlib", os.path.join(ROOT, "lib", "std")] + files,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, check=False)
    if r.returncode != 0:
        return "capstanc: " + r.stdout[-3000:]
    r = subprocess.run([CC, "-O0", "-std=gnu11", "-w", "-I" + os.path.join(ROOT, "runtime"), out + ".c", "-o", out],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, check=False)
    if r.returncode != 0:
        return "cc: " + r.stdout[-3000:]
    return ""


def run_driver(driver, path):
    d, f = os.path.dirname(path), os.path.basename(path)
    r = subprocess.run(LAUNCH + [driver, f], cwd=d, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False, timeout=600)
    return r.returncode, r.stdout.decode("latin-1"), r.stderr.decode("latin-1")


def run_build(path):
    """`bin/capstan build`, then the program run as `bin/capstan run` runs it (through the
    launcher, from the file's directory); the compiler's own diagnostics are kept apart from the
    program's output. Status -1 if the program does not compile."""
    d, f = os.path.dirname(path), os.path.basename(path)
    prog = os.path.join(tempfile.mkdtemp(dir=BIN_DIR[0]), "prog")
    r = subprocess.run([CAPSTAN, "build", f, "-o", prog], cwd=d, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, check=False, timeout=600)
    if r.returncode != 0:
        return -1, r.stdout.decode("latin-1"), ""
    r = subprocess.run(LAUNCH + [prog], cwd=d, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, check=False, timeout=600)
    shutil.rmtree(os.path.dirname(prog), ignore_errors=True)
    return r.returncode, r.stdout.decode("latin-1"), r.stderr.decode("latin-1")


def outcome_line(text):
    lines = [x for x in text.splitlines() if x.startswith("@@ccam ")]
    return lines[-1] if lines else ""


def compare(driver_result, build_result):
    """'' if the driver's run ends as the build's; 'messageless' for a trap without a source
    message that the build also stops with a failed check; otherwise the difference."""
    ms, mo, _ = driver_result
    bs, bo, be = build_result
    line = outcome_line(mo)
    if not line:
        return "no outcome line (status %d): %r" % (ms, mo[-500:])
    head = mo[:mo.rindex(line)]
    if line.startswith("@@ccam trap ") and line not in ("@@ccam trap check_failed", "@@ccam trap exit_status"):
        if ms == 101 and bs == 101 and "runtime check failed:" in be and head == bo + "\n":
            return "messageless"
        return "trap %s (status %d) against the build's status %d, stderr %r" % (line, ms, bs, be)
    if line == "@@ccam trap exit_status":
        # The evaluator's status check (G2-17) gives the message without the line of the
        # return; the rest must be the build's.
        msg = head[len(bo) + 1:] if head.startswith(bo + "\n") else None
        if ms == bs == 101 and msg and be.endswith(": " + msg) and "\n" not in be[:-1]:
            return "statusline"
        return "exit status check %r (status %d) against the build's status %d, stderr %r" % (head, ms, bs, be)
    if ms != bs:
        return "status %d against the build's %d (driver %r, build stderr %r)" % (ms, bs, mo[-300:], be)
    if head != bo + "\n" + be:
        return "output %r against the build's stdout %r and stderr %r" % (head, bo, be)
    return ""


# ---- Generated programs ----

PALETTE = [chr(c) for c in range(32, 127) if chr(c) not in '"\\{}$'] + ["\n", "\t", "\r", "\0", "\\", '"', "'", "é", "{", "}"]
ESCAPES = {"\n": "\\n", "\t": "\\t", "\r": "\\r", "\0": "\\0", "\\": "\\\\", '"': '\\"', "'": "\\'"}


def literal(rng):
    chars = [rng.choice(PALETTE) for _ in range(rng.randint(0, 9))]
    text = "".join(ESCAPES.get(c, c) for c in chars)
    return '"' + text + '"', "".join(chars).encode("utf-8")


def int_text(value):
    if value == -9223372036854775807 - 1:
        return "(-9223372036854775807 - 1)"
    return str(value) if value >= 0 else "(%d)" % value


class Gen:
    def __init__(self, rng):
        self.rng = rng
        self.lines = []
        self.vars = {}  # name -> bytes, to choose indices near the ends
        self.n = 0

    def fresh(self):
        self.n += 1
        return "s%d" % self.n

    def pick(self):
        return self.rng.choice(sorted(self.vars))

    def index(self, length, upper):
        """An index: mostly in range, sometimes at or past an end."""
        r = self.rng.random()
        if r < 0.07:
            return self.rng.choice([-1, -2, length + (1 if upper else 0), length + 1, length + 5, -9223372036854775807 - 1])
        if upper:
            return self.rng.randint(0, length)
        return self.rng.randint(0, length - 1) if length > 0 else self.rng.choice([0, -1])

    def int_expr(self, value, name):
        """value written as one of several equivalent expressions."""
        k = self.rng.random()
        if -1000 < value < 1000 and k >= 0.5:
            n = len(self.vars[name])
            if k < 0.75:
                return "%s.len() - %d" % (name, n - value) if n >= value else "%s.len() + %d" % (name, value - n)
            if value + 2 >= 0:
                return "two(%d) - 2" % (value + 2)
        return int_text(value)

    def statement(self):
        rng = self.rng
        r = rng.random()
        if r < 0.22 or not self.vars:
            name = self.fresh()
            lit, b = literal(rng)
            if self.vars and rng.random() < 0.5:
                other = self.pick()
                if rng.random() < 0.5:
                    self.lines.append("    string %s = %s + %s;" % (name, lit, other))
                    b = b + self.vars[other]
                else:
                    self.lines.append("    string %s = glue(%s, %s);" % (name, other, lit))
                    b = self.vars[other] + b
            else:
                self.lines.append("    string %s = %s;" % (name, lit))
            self.vars[name] = b
        elif r < 0.34:
            name = self.pick()
            lit, b = literal(rng)
            self.lines.append("    %s += %s;" % (name, lit))
            self.vars[name] += b
        elif r < 0.52:
            name = self.pick()
            n = len(self.vars[name])
            i = self.index(n, False)
            sep = "\n        " if rng.random() < 0.2 else ""
            self.lines.append("    acc = (acc + %s.at(%s%s)) %% 100000;" % (name, sep, self.int_expr(i, name)))
        elif r < 0.70:
            name = self.pick()
            n = len(self.vars[name])
            a = self.index(n, True)
            b = self.index(n, True)
            if a > b and rng.random() < 0.8:
                a, b = b, a
            new = self.fresh()
            sep = "\n        " if rng.random() < 0.2 else ""
            how = rng.random()
            if how < 0.7:
                self.lines.append("    string %s = %s.slice(%s,%s %s);" % (new, name, self.int_expr(a, name), sep, self.int_expr(b, name)))
            else:
                self.lines.append("    string %s = cut(%s, %s, %s);" % (new, name, int_text(a), int_text(b)))
            if 0 <= a <= b <= n:
                self.vars[new] = self.vars[name][a:b]
            else:
                self.vars[new] = b""  # out of bounds: the program stops here (in both)
        elif r < 0.80:
            x, y = self.pick(), self.pick()
            op = rng.choice(["==", "!="])
            self.lines.append("    if (%s %s %s) { acc += %d; }" % (x, op, y, rng.randint(1, 9)))
        elif r < 0.88:
            name = self.pick()
            self.lines.append("    acc = (acc + bytesum(%s)) %% 100000;" % name)
        elif r < 0.94:
            name = self.pick()
            k = rng.randint(0, 4)
            lit, b = literal(rng)
            self.lines.append("    for (int i = 0; i < %d; i += 1) { %s = %s + %s; }" % (k, name, name, lit))
            self.vars[name] = self.vars[name] + b * k
        else:
            name = self.pick()
            self.lines.append('    if (%s.len() > 3 && %s.slice(0, 1) == "a") { acc += 7; } else { acc += %s.len(); }' % (name, name, name))

    def program(self):
        for _ in range(self.rng.randint(4, 14)):
            self.statement()
        head = [
            "string glue(string a, string b) { return a + b; }",
            "string cut(string s, int a, int b) { return s.slice(a, b); }",
            "int two(int x) { return x; }",
            "int bytesum(string s) { int t = 0; int i = 0; while (i < s.len()) { t += s.at(i); i += 1; } return t; }",
            "int main() {",
            "    int acc = 0;",
        ]
        return "\n".join(head + self.lines + ["    return acc % 256;", "}", ""])


def generate(seed, count):
    rng = random.Random(seed)
    return [Gen(rng).program() for _ in range(count)]


def boundaries():
    """Every index and slice at and around both ends of a three-byte string (one byte an
    escape), whatever the seed: the bounds checks are each met at the edge."""
    out = []
    edges = ["(-9223372036854775807 - 1)", "(-1)", "0", "2", "3", "4"]
    for i in edges:
        out.append('int main() {\n    string s = "a\\n" + "\\"";\n    return s.at(%s) %% 256;\n}\n' % i)
    for a in edges[1:]:
        for b in edges[1:]:
            out.append('int main() {\n    string s = "a\\n" + "\\"";\n    string t = s.slice(%s, %s);\n'
                       '    return t.len() * 10 + s.len();\n}\n' % (a, b))
    return out


def main():
    seed = int(os.environ.get("CCAM_M_STRINGS_SEED", "20261223"))
    top = tempfile.mkdtemp(prefix="ccam-m-strings-")
    BIN_DIR[0] = top
    try:
        # The driver, and the four wrong ones (each from a copy of verification/ with one change).
        builds = [("m", LOWER)]
        text = open(LOWER, encoding="utf-8").read()
        for k, (name, old, new) in enumerate(MUTANTS):
            if text.count(old) != 1:
                fail("negative control '%s': its text is not in the lowering exactly once" % name)
            vdir = os.path.join(top, "mutant%d" % k, "verification")
            shutil.copytree(os.path.join(ROOT, "verification"), vdir)
            with open(os.path.join(vdir, "ccam_lowering_m.cap"), "w", encoding="utf-8") as f:
                f.write(text.replace(old, new))
            builds.append(("mutant%d" % k, os.path.join(vdir, "ccam_lowering_m.cap")))
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
            errors = list(ex.map(lambda b: build_driver(os.path.join(top, b[0] + "-driver"), b[1]), builds))
        for (name, _), err in zip(builds, errors):
            if err:
                fail("building the %s driver: %s" % (name, err))
        driver = os.path.join(top, "m-driver")

        # 1. The corpus.
        ran, strings, messageless, statusline, refused = 0, 0, 0, 0, 0
        string_names = []
        corpus = sorted(glob.glob(os.path.join(ROOT, "tests", "accept", "*.cap")) +
                        glob.glob(os.path.join(ROOT, "tests", "runtime", "*.cap")))
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
            results = list(ex.map(lambda p: run_driver(driver, p), corpus))
        for path, res in zip(corpus, results):
            rel = os.path.relpath(path, ROOT)
            if not outcome_line(res[1]):
                if res[0] in (1, 3):
                    refused += 1
                    continue
                fail("%s: neither run nor refused: status %d\n%s" % (rel, res[0], res[1][-2000:]))
            ran += 1
            src = open(path, encoding="utf-8", errors="replace").read()
            uses_strings = '"' in src or "string" in src
            diff = compare(res, run_build(path))
            if diff == "messageless":
                messageless += 1
            elif diff == "statusline":
                statusline += 1
            elif diff:
                fail("%s: %s" % (rel, diff))
            if uses_strings:
                strings += 1
                string_names.append(rel)
        if strings < MIN_CORPUS_STRINGS:
            fail("only %d programs with strings of tests/accept and tests/runtime ran (at least %d expected)" % (strings, MIN_CORPUS_STRINGS))
        print("pass  v0.2-M strings (step 2.3): %d programs of tests/accept and tests/runtime end as their build does (%d with"
              " strings: %s; %d stop with an integer trap whose source message the scalar subset does not carry yet, the build"
              " a failed check too; %d stop at main's status check, whose message the evaluator gives without its line), %d"
              " refused as outside the lowering or by the front end" % (ran, strings, ", ".join(string_names), messageless, statusline, refused))

        # 2. Generated programs.
        gdir = os.path.join(top, "gen")
        os.makedirs(gdir)
        paths = []
        for k, prog in enumerate(boundaries() + generate(seed, GENERATED)):
            p = os.path.join(gdir, "g%03d.cap" % k)
            with open(p, "w", encoding="utf-8") as f:
                f.write(prog)
            paths.append(p)
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
            built = list(ex.map(run_build, paths))
        kinds = {"exit": 0, "index": 0, "slice": 0}
        for p, b in zip(paths, built):
            if b[0] < 0:
                fail("generated %s does not compile: %s %s\n%s" % (os.path.basename(p), b[1][-1000:], b[2][-1000:], open(p).read()))
            if "string index out of bounds" in b[2]:
                kinds["index"] += 1
            elif "string slice out of bounds" in b[2]:
                kinds["slice"] += 1
            elif b[2] == "":
                kinds["exit"] += 1
            else:
                fail("generated %s ends in neither way: status %d, stderr %r" % (os.path.basename(p), b[0], b[2]))
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
            ran_m = list(ex.map(lambda p: run_driver(driver, p), paths))
        for p, m, b in zip(paths, ran_m, built):
            diff = compare(m, b)
            if diff:
                fail("generated %s (seed %d): %s\n%s" % (os.path.basename(p), seed, diff, open(p).read()))
        if min(kinds.values()) < 3:
            fail("the generated programs do not cover every outcome: %r (seed %d)" % (kinds, seed))
        print("pass  v0.2-M strings: %d generated programs (indices and slices at both ends; literals with escapes and non-ASCII bytes, concatenation, len, at,"
              " slice, ==, !=, string parameters and results, loops) end as their build does: %d normally, %d at an index"
              " check, %d at a slice check, with the build's message, file, line and CWE (seed %d)"
              % (len(paths), kinds["exit"], kinds["index"], kinds["slice"], seed))

        # 3. Negative controls.
        caught = []
        for k, (name, _, _) in enumerate(MUTANTS):
            mdriver = os.path.join(top, "mutant%d-driver" % k)
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
                mr = list(ex.map(lambda p: run_driver(mdriver, p), paths))
            told = sum(1 for m, b in zip(mr, built) if compare(m, b) != "")
            if told == 0:
                fail("negative control '%s' is not told apart from the build on any generated program" % name)
            caught.append("%s (%d programs)" % (name, told))
        print("pass  v0.2-M strings: the differential tells apart " + ", ".join(caught))

        # 4. Gated constructs.
        wdir = os.path.join(top, "gated")
        os.makedirs(wdir)
        for name, prog, message in GATED:
            p = os.path.join(wdir, name + ".cap")
            with open(p, "w", encoding="utf-8") as f:
                f.write(prog)
            s, o, _ = run_driver(driver, p)
            if s != 3 or ("ccam: unsupported: " + message) not in o:
                fail("gated %s: status %d, output %r" % (name, s, o[-500:]))
        print("pass  v0.2-M strings: " + ", ".join(g[0] for g in GATED) + " refused as gated (status 3), never run")
    finally:
        shutil.rmtree(top, ignore_errors=True)


if __name__ == "__main__":
    main()
