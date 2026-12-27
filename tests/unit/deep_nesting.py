#!/usr/bin/env python3
"""
What the compiler accepts, the C compilers accept: programs nested as deeply as the parser allows
(MAX_NESTING in compiler/parser.cap), in each way source nests, are built from generated C as every
Capstan program is (tools/capstan-cc) with each C compiler here, run, and their output checked.

Clang refuses C nested more than 256 brackets deep by default and can exhaust an 8 MiB stack on
deeper C; tools/capstan-cc raises both limits. Without that, the nightly's mutation fuzzer found
accepted programs that Clang refused.

Nested loops must also be checked in reasonable time: the check that results are not ignored used
to take twice as long for each level (CWE-407). Nested `for` loops are checked for that but not built
at the limit, because Clang's own optimiser takes half a minute over 900 of them.

usage: deep_nesting.py ROOT CAPSTANC WORKDIR
"""
import concurrent.futures, os, re, shutil, subprocess, sys

ROOT, CAPSTANC, WORK = (os.path.abspath(a) for a in sys.argv[1:4])
CLANG_DEFAULT = 256     # -fbracket-depth's default before Clang 21
PRELUDE = """int id(int a) { return a; }
int two(int a, int b) { return a + b; }
bool yes(int a) { return a > 0; }
"""


def around(a, middle, b, n):
    return a * n + middle + b * n


# name: (source of main's body for n levels, expected output for n levels)
SHAPES = {
    "blocks": (lambda n: "int x = id(1); " + around("{ ", "println(int_to_str(x));", " }", n), lambda n: "1"),
    "if": (lambda n: "int x = id(1); " + around("if (x > 0) { ", "println(int_to_str(x));", " }", n), lambda n: "1"),
    "else if": (lambda n: "int x = id(1); if (x == 0) { println(\"0\"); }"
                + "".join(f" else if (x == {i + 2}) {{ println(\"a\"); }}" for i in range(n))
                + " else { println(\"z\"); }", lambda n: "z"),
    "if let": (lambda n: "int? x = id(1); " + "".join(f"if (let _y{i} = x) {{ " for i in range(n))
               + "println(\"in\");" + " }" * n, lambda n: "in"),
    "while": (lambda n: "int x = id(1); " + around("while (x > 0) { ", "x = 0;", " }", n) + " println(int_to_str(x));",
              lambda n: "0"),
    "||": (lambda n: "int x = id(1); if (" + around("x == 2 || (", "x == 1", ")", n) + ") { println(\"yes\"); }",
           lambda n: "yes"),
    "|| after a call": (lambda n: "int x = id(1); if (" + around("two(x, 1) == 3 || (", "x == 1", ")", n)
                        + ") { println(\"yes\"); }", lambda n: "yes"),
    "+": (lambda n: "int x = id(1); println(int_to_str(" + around("1 + (", "x", ")", n) + "));", lambda n: str(n + 1)),
    "+ after a call": (lambda n: "int x = id(1); println(int_to_str(" + around("id(x) + (", "x", ")", n) + "));",
                       lambda n: str(n + 1)),
    "text join": (lambda n: "string x = int_to_str(id(1)); println(" + around("int_to_str(id(1)) + (", "x", ")", n)
                  + ");", lambda n: "1" * (n + 1)),
    "calls": (lambda n: "int x = id(1); println(int_to_str(" + around("id(", "x", ")", n) + "));", lambda n: "1"),
    "second arguments": (lambda n: "int x = id(1); println(int_to_str(" + around("two(id(1), ", "x", ")", n) + "));",
                         lambda n: str(n + 1)),
    "==": (lambda n: "bool x = yes(1); if (" + around("yes(1) == (", "x", ")", n) + ") { println(\"yes\"); }",
           lambda n: "yes"),
    "!": (lambda n: "bool x = yes(1); if (" + "!" * n + "x) { println(\"yes\"); } else { println(\"no\"); }",
          lambda n: "no" if n % 2 else "yes"),
    "~": (lambda n: "int x = id(1); println(int_to_str(" + "~" * n + "x));", lambda n: "-2" if n % 2 else "1"),
    "-": (lambda n: "int x = id(1); println(int_to_str(" + "- " * n + "x));", lambda n: "-1" if n % 2 else "1"),
}


class Failed(Exception):
    pass


RESULTS = """enum Saved { Yes, No(int code) }
Saved save(int a) { if (a > 0) { return Saved.Yes; } return Saved.No(a); }
int look(Saved s) { match (s) { case Yes { return 1; } case No(c) { return c; } } }
"""
LOOP_LEVELS = 60        # enough that a check whose time doubles with each level would never end


def loops(head):
    """LOOP_LEVELS nested loops, each opened by head(level)."""
    return "".join(head(i) for i in range(LOOP_LEVELS)), " }" * LOOP_LEVELS


def loop_programs():
    """Nested loops with nothing to follow, and with results that are held, moved and left by a break."""
    plain, end = loops(lambda i: f"while (x > {i}) {{ ")
    counted, _ = loops(lambda i: f"for (int i{i} = 0; i{i} < x; i{i} += 1) {{ ")
    carried, _ = loops(lambda i: f"while (x > {i}) {{ x += look(t); t = save(x); ")
    left, _ = loops(lambda i: f"while (x > {i}) {{ if (x == {i + 5}) {{ break; }} if (x == 3) {{ continue; }} ")
    lists, _ = loops(lambda i: f"for (int i{i} = 0; i{i} < xs.len(); i{i} += 1) {{ x += look(xs[i{i}]); ")
    return {
        "while": plain + "x -= 1;" + end,
        "for": counted + "x -= 1;" + end,
        "a result in the innermost loop": plain + "Saved s = save(x); x += look(s);" + end,
        "a result carried round": "Saved t = save(1); " + carried + "x -= 1;" + end + " x += look(t);",
        "a result across break and continue": "Saved t = save(1); " + left + "x -= look(t); t = save(x);" + end
                                              + " x += look(t);",
        "a list of results": "List<Saved> xs = new List<Saved>(); xs.push(save(1)); " + lists + end,
    }


def check_loops():
    for k, (name, body) in enumerate(loop_programs().items()):
        path = os.path.join(WORK, f"loops{k}.cap")
        with open(path, "w") as f:
            f.write(RESULTS + "int main() { int x = 3; " + body + " return 0; }\n")
        try:
            p = subprocess.run([CAPSTANC, "check", path], capture_output=True, text=True, timeout=60)
        except subprocess.TimeoutExpired:
            fail(f"nested loops, {name}: {LOOP_LEVELS} levels are not checked within a minute")
        if p.returncode != 0:
            fail(f"nested loops, {name}: refused: {(p.stderr + p.stdout)[:400]}")
    return k + 1


def fail(why):
    raise Failed(why)


def compilers():
    if sys.platform == "darwin":
        return [("cc", {"CAPSTAN_CC": "cc"})]
    out = [("gcc", {"CAPSTAN_MUSL_CC": "musl-gcc"})]
    if shutil.which("clang"):
        out.append(("clang", {"CAPSTAN_MUSL_CC": os.path.join(ROOT, "tools", "musl-clang")}))
    return out


def brackets(c):
    """How deeply c nests brackets, outside its string literals."""
    depth = most = 0
    for ch in re.sub(r'"(?:[^"\\]|\\.)*"', "", c):
        if ch in "([{":
            depth += 1
            most = max(most, depth)
        elif ch in ")]}":
            depth -= 1
    return most


def deepest(name, body, base):
    """Build the deepest program of this shape that the compiler accepts; its number of levels."""
    def accepted(n):
        with open(base + ".cap", "w") as f:
            f.write(PRELUDE + "int main() {\n    " + body(n) + "\n    return 0;\n}\n")
        p = subprocess.run([CAPSTANC, "build", "-o", base + ".c", base + ".cap"], capture_output=True, text=True, timeout=60)
        if p.returncode != 0 and "nesting is too deep" not in p.stderr + p.stdout:
            fail(f"{name}, {n} levels: refused, but not for its nesting: {(p.stderr + p.stdout)[:400]}")
        return p.returncode == 0

    low, high = 1, 1001
    if accepted(high) or not accepted(low):
        fail(f"{name}: the nesting limit is not between {low} and {high} levels")
    while high - low > 1:
        middle = (low + high) // 2
        if accepted(middle):
            low = middle
        else:
            high = middle
    if not accepted(low):
        fail(f"{name}: {low} levels accepted, then refused")
    return low


def check(item):
    k, (name, (body, expected)) = item
    base = os.path.join(WORK, f"nest{k}")
    n = deepest(name, body, base)
    with open(base + ".c") as f:
        depth = brackets(f.read())
    if depth <= CLANG_DEFAULT:
        fail(f"{name}: {n} levels make C only {depth} brackets deep, which tests nothing")
    for label, env in compilers():
        # -O2 as programs ship, and as the sanitizer runs build them; -fsyntax-only as the fuzzer does.
        for how in (["-O2"], ["-O1", "-g", "-fsanitize=undefined", "-fsanitize-trap=undefined"], ["-fsyntax-only"]):
            exe = f"{base}.{label}"
            link = [] if how == ["-fsyntax-only"] else ["-o", exe]
            p = subprocess.run([os.path.join(ROOT, "tools", "capstan-cc"), *how, "-std=gnu11", "-w",
                                "-I" + os.path.join(ROOT, "runtime"), base + ".c", *link],
                               capture_output=True, text=True, env={**os.environ, **env}, timeout=300)
            if p.returncode != 0:
                fail(f"{name}, {n} levels ({depth} brackets): {label} {' '.join(how)} refused the C: {p.stderr[-600:]}")
            if link:
                r = subprocess.run([exe], capture_output=True, text=True, timeout=60)
                if r.returncode != 0 or r.stdout != expected(n) + "\n":
                    fail(f"{name}, {n} levels, {label} {' '.join(how)}: status {r.returncode}, printed "
                         f"{r.stdout[:80]!r}, not {expected(n)[:80]!r}; {r.stderr[-300:]}")
    return depth


def main():
    os.makedirs(WORK, exist_ok=True)
    jobs = min(4, os.cpu_count() or 1)
    with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        try:
            nests = check_loops()
            depths = list(pool.map(check, enumerate(SHAPES.items())))
        except Failed as e:
            pool.shutdown(cancel_futures=True)
            print(e)
            sys.exit(1)
    print(f"{len(SHAPES)} kinds of nesting at the parser's limit (C up to {max(depths)} brackets deep) build and run "
          f"with {' and '.join(label for label, _ in compilers())}; "
          f"{nests} kinds of loops nested {LOOP_LEVELS} deep are checked without delay")


if __name__ == "__main__":
    main()
