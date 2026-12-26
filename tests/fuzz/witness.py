#!/usr/bin/env python3
"""
Differential fuzzer for policy witnesses (CWE-863).

Every build is refused unless the compiler has itself evaluated an assert_denied for every
policy and found the request denied (compiler/checker.cap, "witnesses of refusal").
That guarantee is only as good as the agreement between the compiler's evaluation and the
program it builds, so this generates random policies with one denial test each and runs
each test two independent ways:

  1. the compiler's own evaluation: `capstanc check` reports "this assert_denied fails" when
     it finds the request granted, and says nothing when it finds it denied;
  2. the built test program (`capstanc test` -> C -> the C compiler), which prints pass or
     FAIL for the same test. The compiler refuses a program with a policy it has not seen
     refuse, so the test program is built from the same source with its policies rewritten as
     functions (policy_functions.py), which compute the same decisions.

Both must agree. A test the compiler says it did not evaluate is skipped: that is the
fail-closed case and is never a witness. The policies use everything the compiler
evaluates: checked arithmetic, comparisons, `!`, `&&`, `||`, bool and int locals,
assignment, `if`/`else if`, `if (let ...)`, `while` with `break` and `continue`, `for`,
`match`, helper functions and methods, lists, strings, enums and constants, including
constants initialised through functions and one initialised through a function that reads a
later constant with a literal value (review rv23 B1: the compiler and the C backend must give
it the same value).

The static analysis is checked the same way: the denial test of a policy it refuses as
granting every request must fail when run.

usage: witness.py [programs] [seed]      (40 policies a program)
"""
import os, random, re, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from policy_functions import as_functions  # noqa: E402

# Every Capstan program is linked as it ships, by tools/capstan-cc (static-pie against musl on
# Linux, the hardened runtime on macOS): one linked any other way refuses to run. CC, if set,
# names the C compiler under it.
# CAPSTAN_TEST_LINK (tests/coverage.py) names a linker that itself goes through tools/capstan-cc.
CAPSTAN_LINK = os.environ.get("CAPSTAN_TEST_LINK") or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools", "capstan-cc")

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CC = CAPSTAN_LINK
CAPSTANC = os.environ.get("CAPSTANC", os.path.join(ROOT, "build/capstanc"))   # another compiler, e.g. a mutant
POLICIES = 40

HEAD = '''enum Role { A, B, C }
enum Shape { Dot, Circle(int r), Box(int w, int h) }
const int LIM = 3;
int base_level() { return LIM + 1; }
const int FLOOR = base_level();
int early() { return LATE + 1; }
const int EARLY = early();
const int LATE = 5;
const int CEIL = FLOOR + twice(EARLY);
struct User {
    int id;
    int level;
    bool admin;
    Role role;
    string name;
    List<int> xs;
    int count(int below) {
        int c = 0;
        for (int i = 0; i < self.xs.len(); i += 1) {
            if (self.xs[i] < below) { c += 1; }
        }
        return c;
    }
}
struct Doc { int owner; int level; Role role; string name; }
int twice(int x) { return x + x; }
int area(Shape s) {
    match (s) {
        case Dot { return 0; }
        case Circle(r) { return 3 * r * r; }
        case Box(w, h) { return w * h; }
    }
}
'''


class Gen:
    def __init__(self, rng):
        self.r = rng

    def int_expr(self, depth, ints):
        r = self.r.random()
        if depth <= 0 or r < 0.3:
            c = self.r.random()
            if c < 0.45: return self.r.choice(ints)
            if c < 0.5: return "LIM"
            if c < 0.53: return self.r.choice(["FLOOR", "EARLY", "CEIL"])
            if c < 0.55: return "CEIL - EARLY"
            if c < 0.62: return "twice(%s)" % self.r.choice(ints)
            if c < 0.68: return "area(s)"
            if c < 0.74: return "u.count(%s)" % self.r.choice(ints)
            return str(self.r.randint(0, 6))
        if r < 0.38: return "-(%s)" % self.int_expr(depth - 1, ints)
        if self.r.random() < 0.15:
            return "(%s) %s %d" % (self.int_expr(depth - 1, ints), self.r.choice(["/", "%"]), self.r.randint(1, 4))
        return "(%s) %s (%s)" % (self.int_expr(depth - 1, ints), self.r.choice(["+", "-", "*", "+", "-"]), self.int_expr(depth - 1, ints))

    def bool_expr(self, depth, ints, bools):
        r = self.r.random()
        if depth <= 0 or r < 0.35:
            c = self.r.random()
            if bools and c < 0.2: return self.r.choice(bools)
            if c < 0.3: return "u.admin"
            if c < 0.36: return "u.name == d.name"
            if c < 0.42: return "u.role == Role.%s" % self.r.choice("ABC")
            if c < 0.46: return "u.role != d.role"
            return "%s %s %s" % (self.int_expr(2, ints), self.r.choice(["==", "!=", "<", "<=", ">", ">="]), self.int_expr(2, ints))
        if r < 0.5: return "!(%s)" % self.bool_expr(depth - 1, ints, bools)
        return "(%s) %s (%s)" % (self.bool_expr(depth - 1, ints, bools), self.r.choice(["&&", "||"]), self.bool_expr(depth - 1, ints, bools))

    def policy(self, index):
        lines, ints, bools = [], ["u.id", "u.level", "d.owner", "d.level", "extra"], []
        for j in range(self.r.randint(0, 4)):
            r = self.r.random()
            if r < 0.3:
                lines.append("    int v%d = %s;" % (j, self.int_expr(2, ints)))
                ints = ints + ["v%d" % j]
            elif r < 0.55:
                lines.append("    bool b%d = %s;" % (j, self.bool_expr(2, ints, bools)))
                bools = bools + ["b%d" % j]
            elif r < 0.7 and bools:
                lines.append("    if (%s) { %s = %s; }" % (self.bool_expr(1, ints, bools), self.r.choice(bools), self.bool_expr(1, ints, bools)))
            elif r < 0.8:
                lines.append("    if (%s) { return %s; } else if (%s) { return %s; }" % tuple(self.bool_expr(d, ints, bools) for d in (2, 1, 1, 1)))
            elif r < 0.9:
                lines.append(("    int n{j} = %d;\n    int acc{j} = 0;\n    while (n{j} > 0) {{\n        n{j} -= 1;\n        if (n{j} %% 2 == 0) {{ continue; }}\n"
                              "        acc{j} += n{j};\n        if (acc{j} > 7) {{ break; }}\n    }}").format(j=j) % self.r.randint(0, 6))
                ints = ints + ["acc%d" % j]
            else:
                lines.append("    if (let w = lim) {\n        if (%s < w) { return %s; }\n    }" % (self.r.choice(ints), self.bool_expr(1, ints, bools)))
        lines.append("    return %s;" % self.bool_expr(3, ints, bools))
        return "policy P%d(User u, Doc d, int extra, int? lim, Shape s) {\n%s\n}" % (index, "\n".join(lines))

    def test(self, index):
        names = ['"ada"', '"bob"', '"a\\tb"']
        shape = self.r.choice(["Shape.Dot", "Shape.Circle(%d)" % self.r.randint(0, 3), "Shape.Box(%d, %d)" % (self.r.randint(0, 3), self.r.randint(0, 3))])
        pushes = "".join("    xs.push(%d);\n" % self.r.randint(0, 6) for _ in range(self.r.randint(0, 3)))
        return ('test "t%d" {\n    List<int> xs = new List<int>();\n%s'
                "    User u = new User{id: %d, level: %d, admin: %s, role: Role.%s, name: %s, xs: xs};\n"
                "    Doc d = new Doc{owner: %d, level: %d, role: Role.%s, name: %s};\n"
                "    u.level += %d;\n"
                "    assert_denied P%d(u, d, %d, %s, %s);\n}" % (
                    index, pushes, self.r.randint(0, 4), self.r.randint(0, 4), self.r.choice(["true", "false"]), self.r.choice("ABC"), self.r.choice(names),
                    self.r.randint(0, 4), self.r.randint(0, 4), self.r.choice("ABC"), self.r.choice(names), self.r.randint(0, 2),
                    index, self.r.randint(-3, 5), self.r.choice(["none", str(self.r.randint(0, 5))]), shape))

    def program(self):
        parts = [HEAD]
        for i in range(POLICIES):
            parts.append(self.policy(i))
            parts.append(self.test(i))
        parts.append("int main() { return 0; }\n")
        return "\n".join(parts)


def run(argv):
    return subprocess.run(argv, capture_output=True, text=True, timeout=120)


def numbers(pattern, text):
    return set(int(m) for m in re.findall(pattern, text))


def check_program(src, d, tally):
    """Compare the compiler's verdicts on src with the built tests. Returns a message on disagreement."""
    cap = os.path.join(d, "p.cap")
    with open(cap, "w") as fh:
        fh.write(src)
    r = run([CAPSTANC, "check", cap])
    text = r.stdout + r.stderr
    cannot_refuse = numbers(r"policy 'P(\d+)' grants every request", text)
    granted = numbers(r"this assert_denied fails: policy 'P(\d+)' grants", text)
    unshown = (numbers(r"policy 'P(\d+)' is not shown to refuse", text) | numbers(r"policy 'P(\d+)' is too complex", text)) - granted
    known = re.compile(r"error\[CWE-863\]: (this assert_denied fails|policy 'P\d+' (grants every request|is not shown to refuse|is too complex))")
    other = [l for l in text.splitlines() if re.search(r"\berror\b", l) and not known.search(l) and not re.match(r"^\d+ error\(s\)", l)]
    if other:
        return "the generated program does not check: " + "; ".join(other)[:400], src
    if r.returncode != (1 if (cannot_refuse | granted | unshown) else 0):
        return "capstanc check exited %d with %d policies refused" % (r.returncode, len(cannot_refuse | granted | unshown)), src
    fcap = os.path.join(d, "f.cap")
    with open(fcap, "w") as fh:
        fh.write(as_functions(src))
    built = run([CAPSTANC, "test", "-o", os.path.join(d, "t.c"), fcap])
    if built.returncode != 0:
        return "capstanc test failed on the program with its policies as functions: " + (built.stdout + built.stderr)[:400], src
    if run([CC, "-std=gnu11", "-O0", "-w", "-I" + os.path.join(ROOT, "runtime"), os.path.join(d, "t.c"), "-o", os.path.join(d, "t")]).returncode != 0:
        return "the C compiler failed on the test program", src
    out = run([os.path.join(d, "t")])
    result = dict((int(n), verdict) for verdict, n in re.findall(r"^\s*(pass|FAIL)\s+t(\d+)", out.stdout, re.M))
    if len(result) != POLICIES:
        return "the test program reported %d of %d tests (exit %d)" % (len(result), POLICIES, out.returncode), src
    for i in sorted(cannot_refuse):
        if result[i] != "FAIL":
            return "the static analysis says P%d cannot refuse, but its denial test passes when run" % i, src
        tally["cannot refuse"] += 1
    for i in range(POLICIES):
        # A policy refused as granting every request has no "not shown" message; its own denial
        # test may still not have been evaluated (checked against the run above).
        if i in unshown or (i in cannot_refuse and i not in granted):
            tally["not evaluated"] += 1
            continue
        said = "FAIL" if i in granted else "pass"
        if said != result[i]:
            verdict = "granted" if i in granted else "denied"
            return "the compiler evaluated assert_denied P%d as %s, but the built test says %s" % (i, verdict, result[i]), src
        tally["granted" if i in granted else "denied"] += 1
    return None, src


def main():
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    gen = Gen(random.Random(seed))
    tally = {"denied": 0, "granted": 0, "not evaluated": 0, "cannot refuse": 0}
    for n in range(count):
        with tempfile.TemporaryDirectory() as d:
            problem, src = check_program(gen.program(), d, tally)
            if problem:
                keep = os.environ.get("FUZZ_FAILURES", os.path.join(ROOT, "tests/fuzz/failures"))
                os.makedirs(keep, exist_ok=True)
                path = os.path.join(keep, "witness-%d-%d.cap" % (seed, n))
                with open(path, "w") as fh:
                    fh.write(src)
                sys.exit("witness fuzz (seed %d, program %d): %s; program kept as %s" % (seed, n, problem, path))
    if tally["denied"] == 0 or tally["granted"] == 0:
        sys.exit("witness fuzz (seed %d): the campaign compared no denied or no granted assertion: %s" % (seed, tally))
    print("witness fuzz (seed %d): %d programs; the compiler's evaluation agrees with the built tests on %d denied and %d granted "
          "assertions (%d not evaluated, so not witnesses); %d policies refused as always granting fail their denial tests"
          % (seed, count, tally["denied"], tally["granted"], tally["not evaluated"], tally["cannot refuse"]))


if __name__ == "__main__":
    main()
