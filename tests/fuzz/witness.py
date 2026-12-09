#!/usr/bin/env python3
"""
Differential fuzzer for policy witnesses (CWE-863).

A release build is refused unless the compiler has itself evaluated an assert_denied for
every policy and found the request denied (compiler/checker.cap, "witnesses of refusal").
That guarantee is only as good as the agreement between the compiler's evaluation and the
program it builds, so this generates random policies with one denial test each and runs
each test two independent ways:

  1. the compiler's own evaluation: `capstanc check` warns "this assert_denied fails" when
     it finds the request granted, and says nothing when it finds it denied;
  2. the built test program (`capstanc test` -> C -> the C compiler), which prints pass or
     FAIL for the same test.

Both must agree. A test the compiler says it did not evaluate is skipped: that is the
fail-closed case and is never a witness. The policies use everything the compiler
evaluates: checked arithmetic, comparisons, `!`, `&&`, `||`, bool and int locals,
assignment, `if`/`else if`, `if (let ...)`, `while` with `break` and `continue`, `for`,
`match`, helper functions and methods, lists, strings, enums and constants.

The static analysis is checked the same way: a policy it refuses as granting every request
is made `public`, and its denial test must then fail when run.

usage: witness.py [programs] [seed]      (40 policies a program)
"""
import os, random, re, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CC = os.environ.get("CC", "cc")
CAPSTANC = os.environ.get("CAPSTANC", os.path.join(ROOT, "build/capstanc"))   # another compiler, e.g. a mutant
POLICIES = 40

HEAD = '''enum Role { A, B, C }
enum Shape { Dot, Circle(int r), Box(int w, int h) }
const int LIM = 3;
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
            if c < 0.55: return "LIM"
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
    # Policies the static analysis refuses outright, or cannot decide within its budget and
    # that have no witness, are made public so that the program builds. The second kind is
    # reported only once the first is out of the way, hence the loop.
    cannot_refuse, public = set(), set()
    while True:
        r = run([CAPSTANC, "check", cap])
        text = r.stdout + r.stderr
        found = numbers(r"policy 'P(\d+)' grants every request", text)
        more = (found | numbers(r"policy 'P(\d+)' is too complex", text)) - public
        if not more:
            break
        cannot_refuse |= found
        public |= more
        for i in more:
            src = src.replace("policy P%d(" % i, "public policy P%d(" % i)
        with open(cap, "w") as fh:
            fh.write(src)
    if r.returncode != 0:
        return "the generated program does not check: " + "; ".join(l for l in text.splitlines() if "error" in l)[:400], src
    granted = numbers(r"this assert_denied fails: policy 'P(\d+)' grants", text)
    unshown = numbers(r"policy 'P(\d+)' is not shown to refuse", text) - granted
    if run([CAPSTANC, "test", "-o", os.path.join(d, "t.c"), cap]).returncode != 0:
        return "capstanc test failed", src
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
        # A public policy gets no "not shown to refuse" warning, so only a grant can be compared.
        if i in unshown or (i in public and i not in granted):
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
