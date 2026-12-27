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
   subset still lowers as v0.1 traps, M-SUB-01; and recursion depth) must be the build's own check
   for the same failure, after the same output, and their number is pinned; so is main's status
   check (G2-17), whose message the evaluator gives without the line; every failed `check` and
   every exit must match exactly. Before step 2.10 the first allowance was for programs without
   strings only, because nothing that prints was lowered; now most of these programs print, and
   what they printed before the trap must be the build's too. The two programs of OWN_LIMITS are
   about the memory limit of a real run, which the evaluator does not have; that of PASSWORDS takes it too long.
2. Generated programs: every index and slice at and around both ends of a string, and random
   programs (fixed seed, CCAM_M_STRINGS_SEED to change it) with literals with escapes and
   non-ASCII bytes, concatenation, `+=`, `len`, `at`, `slice`, `==`, `!=`, string parameters and
   results, loops (some with a string expression in the condition), a receiver and an argument
   that may both fail, and indices at and past both ends, some split over lines. Both outcomes are
   required: some programs end normally, some fail an index check and some a slice check.
3. Negative controls: five deliberately wrong lowerings (an index check that admits the length,
   a slice check that misses a negative start, a wrong message, a wrong CWE, no index checks at
   all) are built and must each be told apart from the build on the same programs, and the last
   also on tests/runtime/negative_index.cap alone.
4. A builtin that no step has reached is refused with a "gated:" message (status 3), never run.
5. Locations: for a file named with a directory, what each route prints today (the C build its
   basename, the driver and the native build the path as given), recorded, not reconciled.

Run: python3 -I tests/test_ccam_m_strings.py (after make; it needs build/capstanc,
build/ccam_pins.cap and build/ccam_modules.cap).
"""
import concurrent.futures
import glob
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAPSTANC = os.path.join(ROOT, "build", "capstanc")
CAPSTAN = os.path.join(ROOT, "bin", "capstan")
LAUNCH = [sys.executable, "-I", "-S", os.path.join(ROOT, "bin", "capstan-launch")]
CC = os.environ.get("CC", "cc")
FRONT = ["compiler/ast.cap", "compiler/lexer.cap", "compiler/parser.cap", "compiler/checker.cap",
         "compiler/seachest_embed.cap", "lib/seachest/sha256.cap", "compiler/seachest_pin.cap",
         "compiler/privileged_pin.cap", "build/privileged_table.cap"]
LOWERING = "verification/ccam_lowering_m.cap"
REST = ["build/ccam_modules.cap", "build/ccam_pins.cap", "tools/ccam_m_eval.cap"]
GENERATED = 80
MIN_CORPUS_STRINGS = 1
# tests/accept and tests/runtime today: 28 programs stop at a scalar trap the build reports with a
# message the evaluator does not give yet (integer overflow, division by zero, recursion depth), and
# 3 at main's status check, whose message the evaluator gives without the line. (Before step 2.10
# lowered output these were 12 and 2, of the few programs that do not print; and 27 before step 2.12
# lowered policies, with tests/runtime/range_call_from_policy.cap.)
EXPECTED_ALLOWANCES = (28, 3)
# Programs that end where the memory of a real run does (their CAPSTAN_MAX_HEAP): the evaluator counts
# abstract bytes and stops at its own limits (CCAM-V02-MIGRATION-PLAN.md, step 2.4).
OWN_LIMITS = ("tests/runtime/heap_limit.cap", "tests/runtime/list_filled_limit_at.cap")
# hash_password() and verify_password() repeat their work 600,000 times, most of an hour each in the evaluator:
# tests/test_ccam_m_hash.py says what is tested of them.
PASSWORDS = ("tests/accept/fast_hash_unrelated_locals.cap",)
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
    ("no index checks at all",
     '        ccam_lower_m_check_not_lt(l, i, zero, diag);\n        int n = ccam_lower_m_unary(l, "bytes_len", "int", s);\n'
     '        ccam_lower_m_emit_check(l, ccam_lower_m_op(l, "lt_i", "bool", i, n), diag);\n', ''),
]

GATED = [
    ("the clock", 'int main() { if (let c = host_clock()) { return 1; } return 0; }\n', "gated: the builtin host_clock"),
    ("a network address", 'int main() { if (let a = host_arg_address(0)) { if (let n = host_udp(a, 1, 1, "loopback")) { return 1; } } return 0; }\n',
     "gated: the builtin host_arg_address"),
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


def plain(out):
    """What the driver's output says, before escape_log(): the driver writes data with print()."""
    return re.sub(r"\\\\|\\x[0-9a-f]{2}", lambda m: "\\" if m.group(0) == "\\\\" else chr(int(m.group(0)[2:], 16)), out)


def without_files(out):
    """The driver's output without its report of the files a program changed, which follows the program's own output
    (one line, since its line feeds are encoded). tests/test_ccam_m_files.py compares what the report says."""
    lines = out.split(b"\n")
    kept, k = lines[:1], 1
    while k < len(lines):
        if lines[k].startswith(b"@@ccam-file "):
            # After `wrote` comes a line of the file's bytes.
            k += 2 if lines[k].startswith(b"@@ccam-file wrote ") else 1
        else:
            kept.append(lines[k])
            k += 1
    return b"\n".join(kept)


def run_driver(driver, path, args=(), stdin=b"", env=()):
    """env: the program's variables, each "NAME=VALUE"; the driver gives it no others."""
    d, f = os.path.dirname(path), os.path.basename(path)
    given = [x for v in env for x in ("--env", v)] + (["--"] + list(args) if args else [])
    r = subprocess.run(LAUNCH + [driver, f] + given, cwd=d, input=stdin, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False, timeout=600)
    return r.returncode, plain(without_files(r.stdout).decode("latin-1")), r.stderr.decode("latin-1")


def run_build(path, args=(), stdin=b"", env=()):
    """`bin/capstan build`, then the program run as `bin/capstan run` runs it (through the
    launcher, from the file's directory); the compiler's own diagnostics are kept apart from the
    program's output. Status -1 if the program does not compile."""
    d, f = os.path.dirname(path), os.path.basename(path)
    prog = os.path.join(tempfile.mkdtemp(dir=BIN_DIR[0]), "prog")
    r = subprocess.run([CAPSTAN, "build", f, "-o", prog], cwd=d, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, check=False, timeout=600)
    if r.returncode != 0:
        return -1, r.stdout.decode("latin-1"), ""
    r = subprocess.run(LAUNCH + [prog] + list(args), cwd=d, input=stdin, stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, check=False, timeout=600, env=dict(os.environ, **dict(v.split("=", 1) for v in env)))
    shutil.rmtree(os.path.dirname(prog), ignore_errors=True)
    return r.returncode, r.stdout.decode("latin-1"), r.stderr.decode("latin-1")


def outcome_line(text):
    lines = [x for x in text.splitlines() if x.startswith("@@ccam ")]
    return lines[-1] if lines else ""


# The scalar traps the lowering still takes from v0.1, without a source message (review of
# #1214): each is accepted only against the build's own check for the same failure.
MESSAGELESS = {
    "integer_overflow": ("runtime check failed: integer overflow in ", ("CWE-190", "CWE-191")),
    "division_by_zero": ("runtime check failed: division by zero", ("CWE-369",)),
    # Not scalar traps: what stops inside the effect, a line that is too long and an environment that may not be read.
    "effect_failed": (("runtime check failed: read_line() input exceeds explicit byte limit",
                       "runtime check failed: env_get() on a closed Environment",
                       "runtime check failed: env_get() reads a variable this Environment does not grant"),
                      ("CWE-789", "CWE-672", "CWE-862")),
    "call_depth_exceeded": ("runtime check failed: stack overflow, recursion too deep", ("CWE-674",)),
}


def compare(driver_result, build_result, scalar_traps=False):
    """'' if the driver's run ends as the build's; with scalar_traps, 'messageless' for a scalar trap
    that the lowering still takes from v0.1 without a source message, when the build stops at its own
    check for the same failure after the same output; otherwise the difference."""
    ms, mo, _ = driver_result
    bs, bo, be = build_result
    line = outcome_line(mo)
    if not line:
        return "no outcome line (status %d): %r" % (ms, mo[-500:])
    head = mo[:mo.rindex(line)]
    if line.startswith("@@ccam trap ") and line not in ("@@ccam trap check_failed", "@@ccam trap exit_status"):
        known = MESSAGELESS.get(line[len("@@ccam trap "):])
        if (known and scalar_traps and ms == 101 and bs == 101 and head == bo + "\n" and be.count("\n") == 1 and
                any(k in be for k in ((known[0],) if isinstance(known[0], str) else known[0])) and any("[%s prevented]" % c in be for c in known[1])):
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
        elif r < 0.97:
            name = self.pick()
            if rng.random() < 0.5:
                # A string expression in a loop condition.
                self.n += 1
                k = "k%d" % self.n
                self.lines.append("    int %s = 0;" % k)
                self.lines.append("    while (%s < %s.len() && %s.at(%s) != %d) { %s += 1; acc += 1; }"
                                  % (k, name, name, k, rng.choice([0, 32, 97, 10]), k))
            else:
                # Both the receiver and the argument may fail: the receiver is evaluated first.
                other = self.pick()
                n, m = len(self.vars[name]), len(self.vars[other])
                a, b = self.index(n, True), self.index(n, True)
                self.lines.append("    acc = (acc + %s.slice(%s, %s).at(%s.at(%s) %% 2)) %% 100000;"
                                  % (name, int_text(min(a, b)), int_text(max(a, b)), other, int_text(self.index(m, False))))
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
        string_names, string_paths, string_builds = [], [], []
        corpus = sorted(glob.glob(os.path.join(ROOT, "tests", "accept", "*.cap")) +
                        glob.glob(os.path.join(ROOT, "tests", "runtime", "*.cap")))
        for rel in OWN_LIMITS + PASSWORDS:
            corpus.remove(os.path.join(ROOT, rel))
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
            build = run_build(path)
            diff = compare(res, build, scalar_traps=True)
            if diff == "messageless":
                messageless += 1
            elif diff == "statusline":
                statusline += 1
            elif diff:
                fail("%s: %s" % (rel, diff))
            if uses_strings:
                strings += 1
            if uses_strings and "print" not in src:
                string_names.append(rel)
                string_paths.append(path)
                string_builds.append(build)
        if (messageless, statusline) != EXPECTED_ALLOWANCES:
            fail("the corpus allowances changed: %d messageless scalar traps and %d status-check lines, expected %d and %d;"
                 " a program that now ends some other way is checked in full, so update EXPECTED_ALLOWANCES only for a"
                 " corpus change" % ((messageless, statusline) + EXPECTED_ALLOWANCES))
        if strings < MIN_CORPUS_STRINGS:
            fail("only %d programs with strings of tests/accept and tests/runtime ran (at least %d expected)" % (strings, MIN_CORPUS_STRINGS))
        print("pass  v0.2-M strings (step 2.3): %d programs of tests/accept and tests/runtime end as their build does (%d with"
              " strings, and of those these print nothing: %s; %d stop at a scalar trap (integer overflow, division, recursion depth) whose source message the"
              " evaluator does not give yet, the build at its own check for the same failure; %d stop at main's status check, whose message the evaluator gives without its line), %d"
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
            # The corpus's string programs that print nothing (review of #1214).
            ctold = sum(1 for p, b in zip(string_paths, string_builds) if compare(run_driver(mdriver, p), b) != "")
            if name == "no index checks at all" and ctold == 0:
                fail("negative control '%s' is not told apart on the corpus's string programs" % name)
            caught.append("%s (%d generated, %d corpus programs)" % (name, told, ctold))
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

        # 5. Locations of a program named with a directory (review of #1214). The routes do not
        # agree, and this records what each does today rather than choosing one: the C build
        # names the file by its recorded name (its basename here), while the v0.2-M driver and the
        # native x86-64 build name it as given on the command line. A finding for the runtime
        # lane; the plan's step 2.3 note says step 3 must take the compiler's recorded name.
        ldir = os.path.join(top, "loc")
        os.makedirs(os.path.join(ldir, "sub"))
        with open(os.path.join(ldir, "sub", "x.cap"), "w", encoding="utf-8") as f:
            f.write('int main() {\n    string s = "abc";\n    return s.at(3);\n}\n')
        tail = ":3: runtime check failed: string index out of bounds [CWE-125 prevented]\n"
        r = subprocess.run(LAUNCH + [driver, "sub/x.cap"], cwd=ldir, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=False)
        if r.returncode != 101 or plain(r.stdout) != "\nsub/x.cap" + tail + "@@ccam trap check_failed\n":
            fail("location, v0.2-M driver: status %d, %r" % (r.returncode, r.stdout))
        seen = ["v0.2-M driver 'sub/x.cap:3'"]
        for route, cmd, want in [("C build", ["build"], "x.cap"), ("native x86-64 build", ["native", "--x64"], "sub/x.cap")]:
            if route.startswith("native") and not (sys.platform.startswith("linux") and os.uname().machine == "x86_64"):
                continue
            prog = os.path.join(ldir, "prog-" + cmd[0])
            b = subprocess.run([CAPSTAN] + cmd + ["sub/x.cap", "-o", prog], cwd=ldir, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, text=True, check=False)
            if b.returncode != 0:
                fail("location, %s: does not build: %s" % (route, b.stdout[-1000:]))
            r = subprocess.run(LAUNCH + [prog], cwd=ldir, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=False)
            if r.returncode != 101 or r.stderr != want + tail:
                fail("location, %s: status %d, stderr %r (recorded: %r)" % (route, r.returncode, r.stderr, want + tail))
            seen.append("%s '%s:3'" % (route, want))
        print("pass  v0.2-M strings: locations of sub/x.cap as each route gives them today (they differ: a finding for"
              " the runtime lane): " + ", ".join(seen))
    finally:
        shutil.rmtree(top, ignore_errors=True)


if __name__ == "__main__":
    main()
