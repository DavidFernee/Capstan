#!/usr/bin/env python3
"""The scalar cross-check of the one lowering (CCAM migration plan step 2.3, review of #1214).

verification/ccam_lowering_m.cap lowers source to v0.2-M directly; for the scalar subset it must
emit exactly what the v0.1 lowering (verification/ccam_lowering.cap) emits, renamed as
verification/ccam_m_v01.cap renames it. The parity driver verification/ccam_lowering_m_parity.cap
lowers a program both ways and compares the documents instruction for instruction
(ccam_lower_m_compare). This test runs it over:

1. every program of the v0.1 lowering's own tests (the taint("...") sources of
   verification/ccam_lowering.cap): each must be identical, refused by both lowerings, or lowered
   by the v0.2-M lowering only (strings, step 2.3; output of computed text, step 2.10). A program
   that prints is not the same document in both: v0.1 prints a literal with an instruction of its
   own, v0.2-M with an effect that takes a capability (G1-11). So the ones that both lower are only
   counted here, and tests/test_ccam_m_eval_driver.py runs each under both drivers: it must print the
   same and end the same;
2. generated scalar programs (fixed seed, CCAM_M_PARITY_SEED to change it): int and bool locals,
   checked arithmetic, comparisons, short-circuit operators, if/else, for and while loops with
   break and continue at any depth, int, bool and void functions and their calls, compound
   assignment; no output. Each must be identical (or refused by the front end, counted).

Negative controls: deliberately wrong lowerings (a `continue` in a `for` that jumps to the
condition instead of the step, `>` without its operands swapped, `&&` with its branch targets
swapped) must each be told apart on these programs.

Run: python3 -I tests/test_ccam_m_scalar_parity.py (after make).
"""
import concurrent.futures
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAPSTANC = os.path.join(ROOT, "build", "capstanc")
LAUNCH = [sys.executable, "-I", "-S", os.path.join(ROOT, "bin", "capstan-launch")]
CC = os.environ.get("CC", "cc")
FRONT = ["compiler/ast.cap", "compiler/lexer.cap", "compiler/parser.cap", "compiler/checker.cap",
         "compiler/seachest_embed.cap", "lib/seachest/sha256.cap", "compiler/seachest_pin.cap"]
REST = ["build/ccam_modules.cap", "build/ccam_pins.cap", "verification/ccam_lowering_m_parity.cap"]
LOWER = os.path.join(ROOT, "verification", "ccam_lowering_m.cap")
GENERATED = 300
MIN_IDENTICAL_GENERATED = 250
MIN_IDENTICAL_INFILE = 15

MUTANTS = [
    ("a continue in a for that jumps to the condition, not the step",
     "ccam_lower_m_finish_loop(l, exit_pc, step_pc);", "ccam_lower_m_finish_loop(l, exit_pc, condition_pc);"),
    ("> without its operands swapped",
     '} else if (e.s == ">") {\n            op = "lt_i";\n            lhs = right;\n            rhs = left;',
     '} else if (e.s == ">") {\n            op = "lt_i";'),
    ("&& with its branch targets swapped",
     "ccam_lower_m_patch_branch(l, branch_pc, right_pc, short_pc);",
     "ccam_lower_m_patch_branch(l, branch_pc, short_pc, right_pc);"),
]

ESC = {"n": "\n", "t": "\t", "r": "\r", "0": "\0", "\\": "\\", '"': '"', "'": "'"}


def fail(msg):
    print("FAIL " + msg)
    sys.exit(1)


def build(out, lowering):
    files = [os.path.join(ROOT, f) for f in FRONT] + [lowering] + [os.path.join(ROOT, f) for f in REST]
    r = subprocess.run([CAPSTANC, "build", "-o", out + ".c", "--stdlib", os.path.join(ROOT, "lib", "std")] + files,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, check=False)
    if r.returncode != 0:
        return "capstanc: " + r.stdout[-3000:]
    r = subprocess.run([CC, "-O0", "-std=gnu11", "-w", "-I" + os.path.join(ROOT, "runtime"), out + ".c", "-o", out],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, check=False)
    return "" if r.returncode == 0 else "cc: " + r.stdout[-3000:]


def compare(tool, path):
    r = subprocess.run(LAUNCH + [tool, os.path.basename(path)], cwd=os.path.dirname(path), stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True, check=False, timeout=600)
    if r.returncode != 0:
        return "tool status %d: %s" % (r.returncode, r.stdout[-500:])
    return r.stdout.strip().splitlines()[-1] if r.stdout.strip() else "no output"


def decode(lit):
    out, i = [], 0
    while i < len(lit):
        if lit[i] == "\\":
            out.append(ESC[lit[i + 1]])
            i += 2
        else:
            out.append(lit[i])
            i += 1
    return "".join(out)


def infile_programs():
    text = open(os.path.join(ROOT, "verification", "ccam_lowering.cap"), encoding="utf-8").read()
    pat = re.compile(r'taint\(\s*((?:"(?:[^"\\]|\\.)*"\s*(?:\+\s*)?)+)\)')
    progs = []
    for m in pat.finditer(text):
        progs.append("".join(decode(x) for x in re.findall(r'"((?:[^"\\]|\\.)*)"', m.group(1))))
    if len(progs) != text.count("taint("):
        fail("not every taint(...) source of verification/ccam_lowering.cap was read")
    return progs


# ---- Generated scalar programs (no output) ----

EDGE = [0, 1, -1, 2, -2, 3, 7, -7, 63, 64, 255, 256, 65535, 2**31 - 1, -(2**31), 2**62, 2**63 - 1, -(2**63)]


def lit(r):
    v = r.choice(EDGE) if r.random() < 0.5 else r.randint(-1000, 1000)
    if v == -(2**63):
        return "(-9223372036854775807 - 1)"
    return str(v) if v >= 0 else "(%d)" % v


class Gen:
    def __init__(self, r):
        self.r = r
        self.n = 0

    def fresh(self, p):
        self.n += 1
        return "%s%d" % (p, self.n)

    def int_expr(self, env, d):
        r = self.r
        ints = env["int"]
        if d <= 0 or r.random() < 0.25:
            return r.choice(ints) if ints and r.random() < 0.7 else lit(r)
        k = r.random()
        if k < 0.5:
            return "(%s %s %s)" % (self.int_expr(env, d - 1), r.choice("+-*/%+-*"), self.int_expr(env, d - 1))
        if k < 0.6:
            return "(-%s)" % self.int_expr(env, d - 1)
        if k < 0.8 and env["ifn"]:
            return "%s(%s, %s)" % (r.choice(env["ifn"]), self.int_expr(env, d - 1), self.bool_expr(env, d - 1))
        return r.choice(ints) if ints else lit(r)

    def bool_expr(self, env, d):
        r = self.r
        k = r.random()
        if d <= 0 or k < 0.4:
            return "(%s %s %s)" % (self.int_expr(env, d - 1), r.choice(["<", "<=", ">", ">=", "==", "!="]),
                                   self.int_expr(env, d - 1))
        if k < 0.65:
            return "(%s %s %s)" % (self.bool_expr(env, d - 1), r.choice(["&&", "||"]), self.bool_expr(env, d - 1))
        if k < 0.75:
            return "(%s %s %s)" % (self.bool_expr(env, d - 1), r.choice(["==", "!="]), self.bool_expr(env, d - 1))
        if k < 0.82:
            return "(!%s)" % self.bool_expr(env, d - 1)
        if k < 0.9 and env["bool"]:
            return r.choice(env["bool"])
        if k < 0.95 and env["bfn"]:
            return "%s(%s)" % (r.choice(env["bfn"]), self.int_expr(env, d - 1))
        return r.choice(["true", "false"])

    def block(self, env, d, pad, loop):
        r = self.r
        out = []
        env = {k: list(v) for k, v in env.items()}
        for _ in range(r.randint(1, 4)):
            k = r.random()
            if k < 0.18:
                n = self.fresh("v")
                out.append("%sint %s = %s;" % (pad, n, self.int_expr(env, 3)))
                env["int"].append(n)
                env["mut"].append(n)
            elif k < 0.25:
                n = self.fresh("b")
                out.append("%sbool %s = %s;" % (pad, n, self.bool_expr(env, 2)))
                env["bool"].append(n)
            elif k < 0.38 and env["mut"]:
                out.append("%s%s %s %s;" % (pad, r.choice(env["mut"]), r.choice(["=", "+=", "-="]), self.int_expr(env, 2)))
            elif k < 0.5 and d > 0:
                out.append("%sif (%s) {" % (pad, self.bool_expr(env, 2)))
                out += self.block(env, d - 1, pad + "    ", loop)
                if r.random() < 0.6:
                    out.append("%s} else {" % pad)
                    out += self.block(env, d - 1, pad + "    ", loop)
                out.append("%s}" % pad)
            elif k < 0.6 and d > 0:
                i = self.fresh("i")
                step = r.choice(["%s += 1" % i, "%s++" % i, "%s = %s + 2" % (i, i)])
                out.append("%sfor (int %s = 0; %s < %d; %s) {" % (pad, i, i, r.randint(0, 6), step))
                inner = dict(env)
                inner["int"] = env["int"] + [i]
                out += self.block(inner, d - 1, pad + "    ", True)
                out.append("%s}" % pad)
            elif k < 0.68 and d > 0:
                w = self.fresh("w")
                out.append("%sint %s = 0;" % (pad, w))
                out.append("%swhile (%s < %d && %s) {" % (pad, w, r.randint(0, 5), self.bool_expr(env, 1)))
                out.append("%s    %s += 1;" % (pad, w))
                inner = dict(env)
                inner["int"] = env["int"] + [w]
                out += self.block(inner, d - 1, pad + "    ", True)
                out.append("%s}" % pad)
            elif k < 0.8 and loop:
                out.append("%sif (%s) { %s }" % (pad, self.bool_expr(env, 1), r.choice(["break;", "continue;"])))
            elif k < 0.86 and loop:
                out.append("%s%s" % (pad, r.choice(["break;", "continue;"])))
                break
            elif k < 0.93 and env["vfn"]:
                out.append("%s%s(%s);" % (pad, r.choice(env["vfn"]), self.int_expr(env, 2)))
            elif env["mut"]:
                out.append("%s%s = %s;" % (pad, r.choice(env["mut"]), self.int_expr(env, 2)))
        return out

    def program(self):
        r = self.r
        env = {"int": [], "bool": [], "mut": [], "ifn": [], "bfn": [], "vfn": []}
        lines = []
        for f in range(r.randint(0, 4)):
            kind = r.choice(["int", "bool", "void"])
            name = self.fresh("f")
            fenv = {"int": ["a"], "bool": ["c"], "mut": [], "ifn": list(env["ifn"]), "bfn": list(env["bfn"]),
                    "vfn": list(env["vfn"])}
            if kind == "int":
                lines.append("int %s(int a, bool c) {" % name)
            elif kind == "bool":
                lines.append("bool %s(int a) {" % name)
                fenv["bool"] = []
            else:
                lines.append("void %s(int a) {" % name)
                fenv["bool"] = []
            lines += self.block(fenv, 2, "    ", False)
            if kind == "int":
                lines.append("    return %s;" % self.int_expr(fenv, 3))
                env["ifn"].append(name)
            elif kind == "bool":
                lines.append("    return %s;" % self.bool_expr(fenv, 2))
                env["bfn"].append(name)
            else:
                if r.random() < 0.5:
                    lines.append("    if (%s) { return; }" % self.bool_expr(fenv, 1))
                env["vfn"].append(name)
            lines.append("}")
        lines.append("int main() {")
        lines += self.block(env, 3, "    ", False)
        lines.append("    int result = %s;" % self.int_expr(env, 3))
        lines.append("    return (result % 256 + 256) % 256;")
        lines.append("}")
        return "\n".join(lines) + "\n"


def main():
    seed = int(os.environ.get("CCAM_M_PARITY_SEED", "20261223"))
    top = tempfile.mkdtemp(prefix="ccam-m-parity-")
    try:
        text = open(LOWER, encoding="utf-8").read()
        builds = [("m", LOWER)]
        for k, (name, old, new) in enumerate(MUTANTS):
            if text.count(old) != 1:
                fail("negative control '%s': its text is not in the lowering exactly once" % name)
            vdir = os.path.join(top, "mutant%d" % k, "verification")
            shutil.copytree(os.path.join(ROOT, "verification"), vdir)
            with open(os.path.join(vdir, "ccam_lowering_m.cap"), "w", encoding="utf-8") as f:
                f.write(text.replace(old, new))
            builds.append(("mutant%d" % k, os.path.join(vdir, "ccam_lowering_m.cap")))
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
            errors = list(ex.map(lambda b: build(os.path.join(top, b[0] + "-parity"), b[1]), builds))
        for (name, _), err in zip(builds, errors):
            if err:
                fail("building the %s parity driver: %s" % (name, err))

        progs = []
        for k, p in enumerate(infile_programs()):
            progs.append(("infile", "in%02d.cap" % k, p))
        rng = random.Random(seed)
        for k in range(GENERATED):
            progs.append(("generated", "g%03d.cap" % k, Gen(rng).program()))
        pdir = os.path.join(top, "programs")
        os.makedirs(pdir)
        paths = []
        for _, name, p in progs:
            path = os.path.join(pdir, name)
            with open(path, "w", encoding="utf-8") as f:
                f.write(p)
            paths.append(path)

        def run_all(tool):
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
                return list(ex.map(lambda p: compare(tool, p), paths))

        results = run_all(os.path.join(top, "m-parity"))
        counts = {"infile": [0, 0, 0, 0, 0], "generated": [0, 0, 0, 0, 0]}  # identical, refused both, both print, checker, v0.2-M only
        for (kind, name, prog), res in zip(progs, results):
            c = counts[kind]
            if res == "identical":
                c[0] += 1
            elif res.startswith("different: ") and kind == "infile" and "print" in prog:
                c[2] += 1
            elif res == "checker":
                c[3] += 1
            elif res.startswith("refused: "):
                v01 = res[len("refused: v01="):res.index(" m=")]
                m = res[res.index(" m=") + 3:]
                if v01 != "" and m != "" and kind == "infile":
                    c[1] += 1
                elif v01 != "" and m == "" and kind == "infile" and ("string " in prog or "print" in prog):
                    # Outside v0.1 and inside steps 2.3 or 2.10 (tests/test_ccam_m_strings.py).
                    c[4] += 1
                else:
                    fail("%s program %s: %s\n%s" % (kind, name, res, prog))
            else:
                fail("%s program %s: %s\n%s" % (kind, name, res, prog))
        if counts["infile"][0] < MIN_IDENTICAL_INFILE or counts["generated"][0] < MIN_IDENTICAL_GENERATED:
            fail("too few programs lowered both ways: %r" % counts)
        i, g = counts["infile"], counts["generated"]
        print("pass  v0.2-M scalar parity (step 2.3): the one lowering emits the v0.1 lowering's instructions, renamed, on"
              " %d of the v0.1 lowering's test programs (%d refused by both, %d with output, compared under both drivers by"
              " tests/test_ccam_m_eval_driver.py, %d with strings or output, lowered by v0.2-M only, %d refused by the checker) and %d of %d generated scalar programs (%d refused by the checker; seed %d)"
              % (i[0], i[1], i[2], i[4], i[3], g[0], GENERATED, g[3], seed))

        caught = []
        for k, (name, _, _) in enumerate(MUTANTS):
            told = sum(1 for r in run_all(os.path.join(top, "mutant%d-parity" % k)) if r.startswith("different"))
            if told == 0:
                fail("negative control '%s' is not told apart on any program" % name)
            caught.append("%s (%d programs)" % (name, told))
        print("pass  v0.2-M scalar parity: the comparison tells apart " + ", ".join(caught))
    finally:
        shutil.rmtree(top, ignore_errors=True)


if __name__ == "__main__":
    main()
