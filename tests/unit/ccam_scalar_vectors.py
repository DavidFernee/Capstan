#!/usr/bin/env python3
"""The scalar profile's source vectors (interface I01 section 7, matrix G2 section 5).

    ccam_scalar_vectors.py ROOT

The native compiler's direct route (tools/native_driver.cap --direct) takes a small part of Capstan:
int, bool, void functions, calls, if, while and for. This compiles source programs through it, runs
the images and requires the value or the trap the language defines. The same programs go through the
production compiler, which must agree about which of them are Capstan at all:

  1. evaluation order, short circuit, arithmetic at the least int, nested loops, literal forms;
  2. the parser's ceilings, at the limit and one over: 1,000 levels of nesting, 50 syntax errors
     (the 50th ends the parse, so 51 and 200 mistakes are reported as 50);
  3. programs the checker refuses: no image is made;
  4. programs that are Capstan and outside the profile: no image is made, and the message says so;
  5. programs of several functions, made at random from fixed seeds, under budgets that also end
     inside a callee (I03 M03).

What every image of parts 1, 2 and 5 reports is compared whole (kind, value or trap, steps, function,
instruction, name and detail) with the reference machine. That one runs the CCAM document of the
image's binding record, read back by the checked decoder, so the two share the lowering and nothing
after it (I02, execution of several frames). An image started without address randomisation must stop
with status 104 and leave no record (I03 M18), and no record has the reserved kind 3 (M17).

The driver is built once, from the list of sources bin/capstan gives, so a source added there is
used here too.
"""
import importlib.util
import json
import os
import random
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LEAST = -(1 << 63)
MOST = (1 << 63) - 1

# Two functions that trap when called with 1. The profile has no state a call could change, so the
# order of evaluation shows as which trap comes first.
FAIL = "int over(int n) { return 9223372036854775807 + n; }\nint zero(int n) { return n / (n - 1); }\n"

# name -> (source, value or name of the trap). A value outside 0..255 is this route's alone: the others
# make a process status of it, and refuse the literal ones (I01 section 4).
VALUES = {
    "operands, left first": (FAIL + "int main() { return over(1) + zero(1); }", "integer_overflow"),
    "operands, left first, the other way": (FAIL + "int main() { return zero(1) + over(1); }", "division_by_zero"),
    "arguments, first to last": (FAIL + "int two(int a, int b) { return a + b; }\nint main() { return two(zero(1), over(1)); }", "division_by_zero"),
    "arguments before the call": (FAIL + "int no(int a) { return over(a); }\nint main() { return no(zero(1)); }", "division_by_zero"),
    "comparison, left first": (FAIL + "int main() { if (over(1) < zero(1)) { return 1; } return 2; }", "integer_overflow"),
    "compound assignment reads, then evaluates": ("int five() { return 5; }\nint main() { int x = 7; x -= five() - 1; x += x * 10; return x; }", 33),
    "compound assignment, value before the operation": (FAIL + "int main() { int x = 9223372036854775807; x += zero(1); return x; }", "division_by_zero"),
    "a local read before the call beside it": ("int add(int a, int b) { return a * 100 + b; }\nint main() { int x = 1; return add(x, add(x + 1, x + 2)); }", 303),
    "&& skips the division": ("int main() { int d = 0; if (d != 0 && 10 / d > 1) { return 1; } return 2; }", 2),
    "|| skips the division": ("int main() { int d = 0; if (d == 0 || 10 / d > 1) { return 1; } return 2; }", 1),
    "&& does not skip": ("int main() { int d = 0; if (d == 0 && 10 / d > 1) { return 1; } return 2; }", "division_by_zero"),
    "least % -1": ("int main() { int m = 0 - 9223372036854775807 - 1; return m % (0 - 1); }", 0),
    "least / -1": ("int main() { int m = 0 - 9223372036854775807 - 1; return m / (0 - 1); }", "integer_overflow"),
    "-least": ("int main() { int m = 0 - 9223372036854775807 - 1; return -m; }", "integer_overflow"),
    "% 0": ("int main() { int z = 0; return 7 % z; }", "division_by_zero"),
    "remainder takes the dividend's sign": ("int main() { int a = 0 - 7; return a % 3 * 100 + 7 % (0 - 3); }", -99),
    "division rounds to zero": ("int main() { int a = 0 - 7; return a / 2; }", -3),
    "the most": ("int main() { return 9223372036854775807; }", MOST),
    "least, computed": ("int main() { return 0 - 9223372036854775807 - 1; }", LEAST),
    "least, in hexadecimal": ("int main() { return 0x8000000000000000; }", LEAST),
    "255": ("int main() { return 255; }", 255),
    "256": ("int main() { return 256; }", 256),
    "a trap in a callee's callee": (FAIL + "int middle(int n) { return over(n) + 1; }\nint main() { return middle(1); }", "integer_overflow"),
    "a void function": ("void nothing() {}\nint main() { nothing(); nothing(); return 7; }", 7),
    "bool arguments and results": ("bool both(bool a, bool b) { return a && !b; }\nint main() { if (both(true, false) && !both(true, true)) { return 1; } return 2; }", 1),
    "recursion": ("int sum(int n) { if (n <= 0) { return 0; } return n + sum(n - 1); }\nint main() { return sum(10); }", 55),
    "recursion too deep": ("int down(int n) { if (n <= 0) { return 0; } return down(n - 1); }\nint main() { return down(100); }", "call_depth_exceeded"),
    "a loop without end": ("int main() { int n = 0; while (n < 2) { n = 1 - n; } return n; }", "step_limit_exceeded"),
    "nested for, break and continue": (
        "int main() {\n    int sum = 0;\n    for (int i = 0; i < 5; i += 1) {\n        if (i == 1) { continue; }\n"
        "        for (int j = 0; j < 10; j += 1) {\n            if (j == 2) { continue; }\n            if (j > i) { break; }\n"
        "            sum = sum * 3 % 1000003 + i * 10 + j;\n        }\n    }\n    return sum;\n}\n", None),
    "continue in for runs the step": ("int main() { int n = 0; for (int i = 0; i < 4; i += 1) { if (i < 3) { continue; } n = i; } return n; }", 3),
    "break leaves the inner loop only": ("int main() { int n = 0; for (int i = 0; i < 3; i += 1) { while (true) { n += 1; break; } } return n; }", 3),
    "a while in a for, with continue in both": (
        "int main() { int n = 0; for (int i = 0; i < 4; i += 1) { int k = 0; while (k < 4) { k += 1; if (k == i) { continue; } n += k; } if (i == 2) { continue; } n += 100; } return n; }", 334),
}


def model():
    """The nested loops of VALUES, in Python."""
    total = 0
    for i in range(5):
        if i == 1:
            continue
        for j in range(10):
            if j == 2:
                continue
            if j > i:
                break
            total = total * 3 % 1000003 + i * 10 + j
    return total


def parentheses(n):
    return "int main() { return " + "(" * n + "42" + ")" * n + "; }"


def blocks(n):
    return "int main() { int x = 42; " + "if (x > 0) { " * n + "x = 43; " + "} " * n + "return x; }"


def errors(n):
    return "int main() {\n" + "    int a = ;\n" * n + "    return 0;\n}\n"


# name -> (source, what the message must have in it)
REFUSED = {
    "9223372036854775808": ("int main() { return 9223372036854775808; }", "integer literal does not fit in 64 bits [CWE-190]"),
    "-9223372036854775808": ("int main() { return -9223372036854775808; }", "integer literal does not fit in 64 bits [CWE-190]"),
    "a local read before it has a value": ("int main() { int x; return x; }", ""),
    "a missing return": ("int f(int a) { if (a > 0) { return 1; } }\nint main() { return f(1); }", "return"),
    "shadowing": ("int main() { int x = 1; if (x > 0) { int x = 2; return x; } return x; }", "x"),
    "an unknown name": ("int main() { return y; }", "y"),
    "a bool for an int": ("int main() { int x = true; return x; }", ""),
    "main with a parameter": ("int main(int a) { return a; }", "main"),
}

# Capstan, and outside the scalar profile.
OUTSIDE = {
    "string local": 'int main() { string s = "a"; return s.len(); }',
    "list": "int main() { List<int> a = new List<int>(); a.push(1); return a.len(); }",
    "map": 'int main() { Map<int> m = new Map<int>(); m.set("a", 1); return 1; }',
    "struct": "struct P { int x; }\nint main() { P p = new P{x: 1}; return p.x; }",
    "enum": "enum Colour { Red, Green }\nint main() { Colour c = Colour.Red; if (c == Colour.Red) { return 1; } return 2; }",
    "optional": "int? f(int a) { if (a > 0) { return a; } return none; }\nint main() { if (let v = f(1)) { return v; } return 0; }",
    "string parameter": 'int f(string s) { return s.len(); }\nint main() { return f("a"); }',
    "string result": 'string f() { return "a"; }\nint main() { return f().len(); }',
    "tainted text": 'int main() { Tainted t = taint("a"); if (t.len() > 0) { return 1; } return 2; }',
    "bitwise and": "int main() { int a = 6; return a & 3; }",
    "bitwise or": "int main() { int a = 6; return a | 1; }",
    "exclusive or": "int main() { int a = 6; return a ^ 3; }",
    "complement": "int main() { int a = 6; return ~a; }",
    "shift left": "int main() { int a = 6; return a << 1; }",
    "shift right": "int main() { int a = 6; return a >> 1; }",
    "unsigned shift right": "int main() { int a = 6; return a >>> 1; }",
    "conversion to text": "int main() { println(int_to_str(3)); return 0; }",
    "a library call": "int main() { return wrapping_add(1, 2); }",
    "printed text": 'int main() { print("a"); return 0; }',
}

failures = []
RANDOM_PROGRAMS = 60


def random_program(seed):
    """A program of two to four functions, each calling only earlier ones, and its budget."""
    r = random.Random(seed)
    lines = []

    def expression(k, depth):
        pick = r.random()
        if depth == 0 or pick < 0.2:
            return r.choice(["a", "b", str(r.choice([0, 1, 2, 7, 1000003, 3037000500, MOST]))])
        if pick < 0.5 and k > 0:
            return "f%d(%s, %s)" % (r.randrange(k), expression(k, depth - 1), expression(k, 0))
        op = r.choice(["+", "-", "*", "/", "%"])
        right = r.choice(["a", "b"]) if op in "/%" else expression(k, depth - 1)
        return "(%s %s %s)" % (expression(k, depth - 1), op, right)

    count = r.randrange(2, 5)
    for k in range(count):
        shape = r.randrange(3)
        if shape == 0:
            body = "return %s;" % expression(k, 2)
        elif shape == 1:
            body = "if (a %s b) { return %s; } return %s;" % (
                r.choice(["<", ">", "==", "!=", "<=", ">="]), expression(k, 1), expression(k, 1))
        else:
            body = "int x = a; while (x < b) { x += %d; } return x;" % r.randrange(1, 9)
        lines.append("int f%d(int a, int b) { %s }\n" % (k, body))
    lines.append("int main() { return f0(1, 2) + f%d(%d, %d); }\n" % (
        count - 1, r.randrange(-5, 50), r.randrange(-5, 50)))
    return "".join(lines), r.choice([1000000, 1000000, r.randrange(1, 200)])


def main(root):
    root = Path(root).resolve()
    spec = importlib.util.spec_from_file_location("direct", root / "tests/unit/native_direct_elf.py")
    direct = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(direct)
    traps = direct.RECORD_TRAPS
    spec = importlib.util.spec_from_file_location("binding", root / "tools/ccam_binding.py")
    binding = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(binding)
    VALUES["nested for, break and continue"] = (VALUES["nested for, break and continue"][0], model())

    listed = re.search(r'capstanc" build -o "\$tmp/native-driver\.c" ((?:\\\n +"\$ROOT/[\w./]+" ?)+)\n    fi\n', (root / "bin/capstan").read_text())
    sources = [root / name for name in re.findall(r'"\$ROOT/([\w./]+)"', listed.group(1))] if listed else []
    if not sources or sources[-1].name != "native_driver.cap":
        sys.exit("FAIL bin/capstan no longer lists the direct driver's sources where this test looks")

    # The emitter writes three kinds of record, each a constant at its call (I03 M17).
    calls = re.findall(r"^ +ccam_direct_record\(code, \w+, (\w+),", (root / "verification/ccam_direct_elf.cap").read_text(), re.M)
    if sorted(calls) != ["0", "1", "2", "2"]:
        failures.append("ccam_direct_record is called with the kinds %s" % calls)

    with tempfile.TemporaryDirectory(prefix="capstan-scalar-") as work:
        work = Path(work)
        capstanc, driver = root / "build/capstanc", work / "driver"
        cc = os.environ.get("CC", str(root / "tools/capstan-cc"))

        def build(what, exe):
            r = subprocess.run([capstanc, "build", "--stdlib", root / "lib/std", "-o", exe.with_suffix(".c"), *what], capture_output=True, text=True)
            if r.returncode:
                sys.exit("FAIL %s did not build: %s%s" % (exe.name, r.stdout, r.stderr))
            subprocess.run([cc, "-O1", "-std=gnu11", "-w", "-I" + str(root / "runtime"), exe.with_suffix(".c"), "-o", exe], check=True)

        with ThreadPoolExecutor(2) as pool:
            for built in [pool.submit(build, sources, driver),
                          pool.submit(build, [root / "verification/ccam_decode_driver.cap"], work / "decoder")]:
                built.result()

        def reference(at, steps):
            """What the reference machine makes of the image's CCAM document, as decode_record gives it."""
            document = json.loads((at / "binding.json").read_text())["ccam"]
            r = subprocess.run([work / "decoder"], input="".join("%d\n" % n for n in [1, 0, steps] + [-1] * 14)
                               + binding.canonical(document) + "\n", capture_output=True, text=True, timeout=60)
            names = [f["name"] for f in document["functions"]]
            end = re.search(r" halt (-?\d+) steps (\d+)$| trap (\w+) (\d+) steps (\d+) in f(\d+)$", r.stdout.strip())
            if not r.stdout.startswith("accept") or not end:
                return r.stdout[-300:] + r.stderr, len(names)
            if end[1]:
                return (0, 0, int(end[1]), int(end[2]), 0xFFFFFFFF, 0xFFFFFFFF, b"", b""), len(names)
            f = int(end[6])
            return (2, traps[end[3]], 0, int(end[5]), f, int(end[4]), names[f].encode(), b""), len(names)

        def compile_one(item):
            """Status and message of the direct route, whether it left an image, the image's record,
            and the production compiler's status and message."""
            number, (source, steps) = item
            at = work / str(number)
            at.mkdir()
            (at / "main.cap").write_text(source)
            r = subprocess.run([sys.executable, "-I", "-S", root / "bin/capstan-launch", driver, "--root", at, "-o", at / "image",
                                "--direct", "--direct-steps", str(steps), "--direct-record", "--binding", at / "binding.json",
                                "--strict", "main.cap"], capture_output=True, text=True, timeout=120)
            image, record, wanted = at / "image", None, None
            if image.exists() and r.returncode == 0:
                subprocess.run([sys.executable, "-I", "-S", root / "tools/ccam_startup.py", "wrap", image], check=True)
                image.chmod(0o700)
                status, written = direct.run_case(image, at / "record")
                wanted, functions = reference(at, steps)
                record = direct.decode_record(written, status, functions)
            p = subprocess.run([capstanc, "build", "--strict", "-o", at / "main.c", at / "main.cap"], capture_output=True, text=True, timeout=120)
            return r.returncode, r.stdout + r.stderr, image.exists(), record, wanted, p.returncode, p.stdout + p.stderr

        jobs = [("value", name, source, want) for name, (source, want) in VALUES.items()]
        # The function's body, the expression and its innermost operand are levels too: n + 3 in all.
        # An image holds at most 252 instructions, so the deepest blocks are Capstan and outside the profile.
        jobs += [("value", "%d levels of parentheses" % (n + 3), parentheses(n), 42) for n in (1, 996, 997)]
        jobs += [("value", "%d levels of blocks" % (n + 3), blocks(n), 43) for n in (1, 30)]
        jobs += [("outside", "%d levels of blocks" % (n + 3), blocks(n), None) for n in (997,)]
        jobs += [("refused", "%d levels of %s" % (n + 3, make.__name__), make(n), "nesting is too deep (limit 1000)")
                 for make in (parentheses, blocks) for n in (998, 5000)]
        jobs += [("errors", "%d errors" % n, errors(n), min(n, 50)) for n in (1, 49, 50, 51, 200)]
        jobs += [("refused", name, source, want) for name, (source, want) in REFUSED.items()]
        jobs += [("outside", name, source, None) for name, source in OUTSIDE.items()]
        jobs = [(kind, name, source, want, 1000000) for kind, name, source, want in jobs]
        for seed in range(RANDOM_PROGRAMS):
            source, steps = random_program(seed)
            jobs.append(("random", "seed %d, %d steps" % (seed, steps), source, None, steps))
        with ThreadPoolExecutor(os.cpu_count()) as pool:
            results = list(pool.map(compile_one, enumerate((job[2], job[4]) for job in jobs)))

        # A record image that the start-up check refuses (I03 M18). Job 0 is a program that runs.
        sink = work / "refused"
        r = subprocess.run(["setarch", os.uname().machine, "-R", "bash", "-c", 'exec "$1" 3>"$2"', "refused", work / "0" / "image", sink],
                           capture_output=True, timeout=10)
        if r.returncode != 104 or r.stdout or not r.stderr or sink.read_bytes():
            failures.append("an image without address randomisation: %r, record %r" % (r, sink.read_bytes()))

    ends = set()
    for (kind, name, _, want, _), (status, said, image, record, wanted, production, production_said) in zip(jobs, results):
        def bad(why):
            failures.append("%s, %s: %s: status %d, production %d, record %r: %s%s" % (
                kind, name, why, status, production, record, said.strip()[:300], production_said.strip()[:200]))
        if kind in ("value", "random"):
            if status or not image or production and "main returns exit status" not in production_said:
                bad("not compiled")
                continue
            ends.add((kind, record[1], record[6] not in (b"", b"main")))
            if record != wanted:
                bad("the reference machine gives %r" % (wanted,))
            if kind == "value" and record[:3] != ((0, 0, want) if isinstance(want, int) else (2, traps[want], 0)):
                bad("expected %r" % want)
        elif image or status == 0:
            bad("an image was made")
        elif kind == "outside":
            if production or not re.fullmatch(r"capstan native: (lowering failed|direct backend rejected program): \w+\n?", said):
                bad("expected a refusal by the profile alone")
        elif production != 1:
            bad("the production compiler takes it")
        elif kind == "errors":
            for text in (said, production_said):
                if len(re.findall(r"error: expected an expression", text)) != want:
                    bad("expected %d errors" % want)
                    break
        elif want not in said or want not in production_said:
            bad("expected %r in both messages" % want)
    # The random programs must reach every end they can, the budget's in a callee included.
    for end in ((0, False), (1, True), (2, True), (6, True)):
        if ("random", *end) not in ends:
            failures.append("no random program ends with trap %d%s" % (end[0], " in a callee" if end[1] else ""))
    if failures:
        print("\n".join(failures))
        return 1
    count = {kind: sum(job[0] == kind for job in jobs) for kind in ("value", "refused", "errors", "outside", "random")}
    print("scalar profile: %(value)d programs give the value or trap the language defines, %(refused)d and %(errors)d with errors are "
          "refused as the production compiler refuses them, %(outside)d outside the profile leave no image; "
          "%(random)d random programs of several functions end as the decoded CCAM document does in the reference machine" % count)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
