#!/usr/bin/env python3
"""
What the compiler accepts, the C compilers accept: programs nested as deeply as the parser allows
(MAX_NESTING in compiler/parser.cap), in each way source nests, are built from generated C as every
Capstan program is (tools/capstan-cc) with each C compiler here, run, and their output checked.

Clang refuses C nested more than 256 brackets deep by default and can exhaust an 8 MiB stack on
deeper C; tools/capstan-cc raises both limits. Without that, the nightly's mutation fuzzer found
accepted programs that Clang refused.

Nested loops are left out: the time the compiler takes to check them doubles with each level.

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
            depths = list(pool.map(check, enumerate(SHAPES.items())))
        except Failed as e:
            pool.shutdown(cancel_futures=True)
            print(e)
            sys.exit(1)
    print(f"{len(SHAPES)} kinds of nesting at the parser's limit (C up to {max(depths)} brackets deep) build and run "
          f"with {' and '.join(label for label, _ in compilers())}")


if __name__ == "__main__":
    main()
