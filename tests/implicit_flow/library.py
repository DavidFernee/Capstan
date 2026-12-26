#!/usr/bin/env python3
"""The choice rule sees through the audited libraries (IMPLICIT-FLOW-V0.1 R4), and finishes.

- A container of lib/std/collections.cap hands on the caller's fixed text. The file is an audited
  decoder, which is no reason to forget that the text was fixed: taking a line break out of a queue
  under a choice is refused as writing it there is.
- lib/std/csv.cap makes a record whole, from cells it encodes, so a chosen record is accepted.
- The analysis follows a chain of calls or of variables deeper than its limit of 200 rounds, whichever
  end is declared first.

Usage: library.py <capstanc> <repository root>
"""
import os
import random
import subprocess
import sys
import tempfile

LOOP = """%sint main() {
    %s
    while (true) {
        if (let p = read_line(4)) { %s } else { break; }
    }
    return 0;
}
"""
QUEUE = LOOP % ("", 'LogText out = ""; Queue<LogText>? made = coll_queue_new<LogText>(9);', """
            if (let q = made) {
                if (q.push("\\n") == QueuePush.Full) { return 1; }
                if (p == "n") { if (let x = q.pop()) { out = out + x; } }
                println(out);
            }""")
ROW = LOOP % ("", 'CsvText out = "";', """
            List<Tainted> cells = new List<Tainted>();
            cells.push(p);
            if (p != "") { out = out + csv_row(cells); }
            println(escape_log(out));""")


def chain(names):
    n = len(names)
    last = "int f%d(int v) { return v; }\n" % (n - 1)
    decls = {i: "int f%d(int v) { return f%d(v) + 1; }\n" % (i, i + 1) for i in range(n - 1)}
    decls[n - 1] = last
    return "".join(decls[i] for i in names) + "int main() { while (true) { if (let p = read_line(4)) { if (p == \"a\") { println(int_to_str(f0(1))); } } else { break; } } return 0; }\n"


def nest(depth):
    head, tail = "", ""
    for i in range(depth):
        head += "int i%d = 0; while (true) { i%d += 1; if (i%d > 1 || p == \"a\") { break; } " % (i, i, i)
        tail += "} "
    return "int main() { if (let p = read_line(4)) { " + head + "println(\"in\"); " + tail + "} return 0; }\n"


def copies(n):
    """Each of n variables takes the one before it, in an order that hands on one mark a round."""
    decls = "".join("LogText v%d = \"a\"; " % i for i in range(n))
    moves = "".join("v%d = v%d; " % (i, i - 1) for i in range(n - 1, 0, -1))
    return "int main() { " + decls + "while (true) { if (let p = read_line(4)) { " + moves + "if (p == \"a\") { v0 = \"b,\"; } } else { break; } } println(v%d); return 0; }\n" % (n - 1)


PROGRAMS = [
    ("a queue of fixed text", ["collections"], QUEUE, "a choice that input makes again and again"),
    ("a chosen CSV record", ["csv"], ROW, None),
    ("250 calls, callee last", [], chain(range(250)), None),
    ("250 calls, callee first", [], chain(range(249, -1, -1)), None),
    ("350 calls, in no order", [], chain(random.Random(7).sample(range(350), 350)), None),
    ("100 copies against the order", [], copies(100), None),
    ("1,100 copies against the order", [], copies(1100), "did not settle within 1000 rounds"),
    ("40 loops, one in another", [], nest(40), None),
]


def main():
    compiler, root = sys.argv[1], sys.argv[2]
    errors = []
    with tempfile.TemporaryDirectory() as work:
        for name, modules, source, want in PROGRAMS:
            path = os.path.join(work, "p.cap")
            with open(path, "w", encoding="utf-8") as f:
                f.write("".join('import std "%s";\n' % m for m in modules) + source)
            p = subprocess.run([compiler, "check", "--stdlib", os.path.join(root, "lib", "std"), path],
                               capture_output=True, text=True, errors="replace", timeout=60)
            said = p.stdout + p.stderr
            if want is None and p.returncode != 0:
                errors.append("%s: refused: %s" % (name, said[:400]))
            elif want is not None and (p.returncode == 0 or want not in said):
                errors.append("%s: not refused for the choice: %s" % (name, said[:400]))
    if errors:
        print("\n".join("FAIL " + e for e in errors))
        return 1
    print("implicit flow: a queue of fixed text is refused under a choice and a whole CSV record is not; chains of 250 calls are followed from either end and 350 in no order, a program it cannot follow to the end is refused, and 40 nested loops in good time")
    return 0


if __name__ == "__main__":
    sys.exit(main())
