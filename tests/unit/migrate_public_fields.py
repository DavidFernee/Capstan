#!/usr/bin/env python3
"""tools/migrate/public_fields.py marks the fields other files use, and nothing else.

  python3 -I tests/unit/migrate_public_fields.py CAPSTANC
"""
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TOOL = os.path.join(ROOT, "tools", "migrate", "public_fields.py")

LIB = """// struct Fake { int read; }  a comment is not a declaration
export struct Inner { int deep; int unused; }
export struct Outer { int read; int kept; Inner inner; }  // read; kept;
export struct Two<A> { int count; A first; }
export struct Hidden { private int own; int shown; }
export opaque struct Sealed { int s; }
export struct Built { int a; List<int> b;
    int c() { int read; return 1; } int d; }
export Outer outer() { return new Outer{read: 1, kept: 2, inner: new Inner{deep: 3, unused: 4}}; }
export Two<int> two() { return new Two<int>{count: 1, first: 2}; }
export Hidden hidden() { return new Hidden{own: 1, shown: 2}; }
export Sealed sealed() { return new Sealed{s: 1}; }
""".replace("{ int read; return 1; }", "{ return 1; }")
ONE = """import "lib.cap";
struct Mine { int here; }
struct Sent { int n; string t; }
actor struct A { int n; new() { self.n = 0; } behaviour go(Sent s) { self.n = s.n; } }
int main() {
    Mine m = new Mine{here: 1};
    Outer o = outer();
    return o.inner.deep + o.read + m.here - 5;
}
"""
TWO = """import "lib.cap";
int main() {
    Built b = new Built{a: 1, b: new List<int>(), d: 2};
    return two().first + hidden().shown + b.a + b.b.len() + b.d - 7;
}
"""
WANT = LIB
for old, new in (("{ int deep;", "{ public int deep;"), ("Outer { int read;", "Outer { public int read;"), (" Inner inner; }", " public Inner inner; }"),
                 ("; A first;", "; public A first;"), ("; int shown;", "; public int shown;"),
                 ("Built { int a; List<int> b;", "Built { public int a; public List<int> b;"), ("} int d; }", "} public int d; }")):
    assert WANT.count(old) == 1, old
    WANT = WANT.replace(old, new)


def main():
    compiler = os.path.abspath(sys.argv[1])
    problems = []

    def expect(what, got, want):
        if got != want:
            problems.append("%s: expected %r, got %r" % (what, want, got))

    with tempfile.TemporaryDirectory() as d:
        def write(name, text):
            with open(os.path.join(d, name), "w", encoding="utf-8") as fh:
                fh.write(text)

        def read(name):
            with open(os.path.join(d, name), encoding="utf-8") as fh:
                return fh.read()

        def tool(*args):
            r = subprocess.run([sys.executable, "-I", TOOL, "--compiler", compiler, *args], cwd=d, capture_output=True, text=True)
            return r.returncode, r.stdout + r.stderr

        write("lib.cap", LIB)
        write("one.cap", ONE)
        write("two.cap", TWO)
        expect("--check before", tool("--check", "one.cap", "two.cap")[0], 1)
        expect("--check changes nothing", read("lib.cap"), LIB)
        code, said = tool("one.cap", "two.cap")
        expect("the run's status (" + said + ")", code, 0)
        expect("the library", read("lib.cap"), WANT)
        expect("the program that sends a struct", read("one.cap"), ONE.replace("{ int n; string t; }", "{ public int n; public string t; }"))
        expect("the other program", read("two.cap"), TWO)
        expect("--check after", tool("--check", "one.cap", "two.cap")[0], 0)
        tool("one.cap", "two.cap")
        expect("a second run", read("lib.cap"), WANT)
        # One program at a time gives the same marks, in either order.
        write("lib.cap", LIB)
        tool("two.cap")
        tool("one.cap")
        expect("one program at a time", read("lib.cap"), WANT)
        # What no mark may answer: a field written `private`, an opaque struct's, a file to be kept.
        write("bad.cap", 'import "lib.cap";\nint main() { return hidden().own + sealed().s; }\n')
        code, said = tool("bad.cap")
        expect("a field written `private` is left (" + said + ")", (code, read("lib.cap")), (1, WANT))
        write("lib.cap", LIB)
        expect("--keep", (tool("--keep", "lib.cap", "two.cap")[0], read("lib.cap")), (1, LIB))
    if problems:
        print("\n".join(problems))
        return 1
    print("tools/migrate/public_fields.py: marks the fields other files use and those a sent struct needs, adds nothing on a second run, and leaves `private`, opaque and kept ones")
    return 0


if __name__ == "__main__":
    sys.exit(main())
