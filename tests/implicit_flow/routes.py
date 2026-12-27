#!/usr/bin/env python3
"""No route takes a byte of input to a sink without its label (the reproducers of #991).

#991 found nine ways to carry a byte of untrusted text past the analysis that used to track it: a
struct literal, an alias, a callee that writes, a returned struct, a list alias, a list filled by a
callee, a returned list, an enum payload and an optional. Three more came with later features: a
closure, a generic struct and a generic function. The label is part of the type now, so for each
route this test compiles these programs:

- the route declared with plain `int`: refused where the labelled number is stored;
- the route declared with `Tainted int`, its text given to each sink: refused at the sink;
- the same with escape_log() before println(): refused for another reason alone, that a byte's number is derived
  (decision 14b), so the label was dealt with;
- the same, only compared: accepted, which shows that the route is written right.

Usage: routes.py <capstanc> <repository root>
"""
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

# How a derived value is refused (decision 14b).
DERIVED = "what is derived from input"
# route -> (declarations, statements that leave the byte in `out`); N is the number's type.
ROUTES = {
    "struct literal": ("struct Box { N value; }", "Box s = new Box{value: b}; N out = s.value;"),
    "alias": ("struct Box { N value; }", "Box s = new Box{value: 0}; Box s2 = s; s2.value = b; N out = s.value;"),
    "written by a callee": ("struct Box { N value; }\nvoid setv(Box s, N v) { s.value = v; }",
                            "Box s = new Box{value: 0}; setv(s, b); N out = s.value;"),
    "returned struct": ("struct Box { N value; }\nBox mk(N v) { return new Box{value: v}; }", "Box s = mk(b); N out = s.value;"),
    "list alias": ("", "List<N> l = new List<N>(); List<N> l2 = l; l2.push(b); N out = l[0];"),
    "list filled by a callee": ("void fill(List<N> l, N v) { l.push(v); }", "List<N> l = new List<N>(); fill(l, b); N out = l[0];"),
    "returned list": ("List<N> wrapl(N v) { List<N> l = new List<N>(); l.push(v); return l; }", "List<N> l = wrapl(b); N out = l[0];"),
    "enum payload": ("enum E { Some(N v), Nothing }", "N out = 0; E e = E.Some(b); match (e) { case Some(v) { out = v; } case Nothing { } }"),
    "optional": ("", "N out = 0; N? o = b; if (let v = o) { out = v; }"),
    "closure": ("", "fn() -> N c = || b; N out = c();"),
    "generic struct": ("struct Cell<T> { T value; }", "Cell<N> s = new Cell<N>{value: b}; N out = s.value;"),
    "generic function": ("T same<T>(T v) { return v; }", "N out = same<N>(b);"),
}
# sink -> (its call, what its refusal says about the label)
SINKS = {
    "println": ("println(char_str(out));", "untrusted input passed to println()"),
    "stdout_write": ("if (let o = host_stdout()) { println(int_to_str(stdout_write(o, char_str(out)))); }", "untrusted input (Tainted)"),
    "run": ('run("ls", char_str(out));', "untrusted input cannot be an argument of run()"),
    "Html": ('Html h = "<p>" + char_str(out) + "</p>"; println(escape_log(h));', "untrusted input must pass through the matching context escaper"),
    "dir_write": ('if (let d = host_start_directory("write,create")) { println(int_to_str(dir_write(d, "a.txt", char_str(out)))); }', "untrusted input written to a file unchanged"),
    "exit status": ("return out;", "expected int, found Tainted int"),
}
PROGRAM = """%s
int main() {
    if (let t = read_line(16)) {
        Tainted int b = text_byte(t, 0);
        %s
        %s
    }
    return 0;
}
"""


def main():
    compiler, root = sys.argv[1], sys.argv[2]
    text = os.path.join(root, "lib", "std", "text.cap")
    jobs = []
    for route, (decls, body) in ROUTES.items():
        def program(number, sink):
            typed = lambda s: re.sub(r"\bN\b", number, s)
            return PROGRAM % (typed(decls), typed(body), sink)
        jobs.append((route, "plain int", program("int", "println(int_to_str(out));"), "found Tainted int"))
        for sink, (call, refusal) in SINKS.items():
            jobs.append((route, sink, program("Tainted int", call), refusal))
        jobs.append((route, "escaped", program("Tainted int", "println(escape_log(char_str(out)));"), DERIVED))
        jobs.append((route, "compared", program("Tainted int", 'if (out == 65) { println("A"); }'), None))
    errors = []
    with tempfile.TemporaryDirectory() as work:
        def check(job):
            i, (_, _, source, _) = job
            path = os.path.join(work, "r%d.cap" % i)
            with open(path, "w", encoding="utf-8") as f:
                f.write(source)
            p = subprocess.run([compiler, "check", text, path], capture_output=True, text=True, errors="replace")
            return p.returncode, "\n".join(l for l in (p.stdout + p.stderr).splitlines() if "/r%d.cap:" % i in l)
        with ThreadPoolExecutor(4) as pool:
            results = list(pool.map(check, enumerate(jobs)))
    for (route, what, _, want), (code, said) in zip(jobs, results):
        if want is None and code != 0:
            errors.append("%s: refused though only compared: %s" % (route, said[:300]))
        elif want is not None and code == 0:
            errors.append("%s, %s: a byte of input passes without its label" % (route, what))
        elif want is not None and want not in said:
            errors.append("%s, %s: refused, but not for the label: %s" % (route, what, said[:300]))
    if errors:
        print("\n".join("FAIL " + e for e in errors))
        return 1
    print("implicit flow: %d routes for a byte of input (the nine of #991 and three more) are refused as plain numbers and at each of %d sinks, refused escaped as a derived value, and accepted compared" % (len(ROUTES), len(SINKS)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
