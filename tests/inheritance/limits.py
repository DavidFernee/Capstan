#!/usr/bin/env python3
"""What inheritance adds counts towards the program size limit, and stage 0 has none of it.

Usage: tests/inheritance/limits.py CAPSTANC

The methods made for a child are paid for as if they had been written, so a short file cannot make the
compiler do more work than a long one: many children times many methods is refused, and soon. The seed
compiler (bootstrap/capstan0.py) does not know the words, so the compiler's own sources cannot use them.
"""

import os
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
METHODS = 100


def family(children):
    """A parent with METHODS methods that give Self, each called, and so made again for each child."""
    ms = " ".join("Self m%d() { return self; }" % i for i in range(METHODS))
    calls = " ".join("a.m%d();" % i for i in range(METHODS))
    kids = "".join("struct C%d extends P { public int k; }\n" % i for i in range(children))
    return ("open struct P { public int n; %s }\n%sint main() { P a = new P{n: 1}; %s return a.n; }\n" % (ms, kids, calls))


def main(argv):
    if len(argv) != 2:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "case.cap")

        def run(command, source):
            with open(path, "w", encoding="utf-8") as f:
                f.write(source)
            began = time.monotonic()
            p = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=300,
                               check=False)
            return p.returncode, p.stdout, time.monotonic() - began

        status, out, _ = run([argv[1], "check", path], family(100))
        if status != 0:
            bad.append("100 children of %d methods should be accepted: %s" % (METHODS, out[:300]))
        status, out, took = run([argv[1], "check", path], family(1000))
        if status != 1 or "syntax nodes with the methods that inheritance adds to it" not in out:
            bad.append("1,000 children of %d methods should be over the size limit: status %d: %s" % (METHODS, status, out[:300]))
        if took > 60:
            bad.append("refusing 1,000 children took %.0f s" % took)
        for source in ("open struct A { public int n; }\n", "struct A { public int n; }\nstruct B extends A { public int m; }\n"):
            status, out, _ = run([sys.executable, os.path.join(ROOT, "bootstrap", "capstan0.py"),
                                  os.path.join(tmp, "out.py"), path], source + "int main() { return 0; }\n")
            if status == 0:
                bad.append("stage 0 accepted: " + source)
    if bad:
        print("\n".join(bad))
        return 1
    print("inheritance: what it adds counts towards the program size limit; stage 0 refuses it")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
