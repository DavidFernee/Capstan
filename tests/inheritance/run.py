#!/usr/bin/env python3
"""Inheritance is only a way of writing a held parent. Usage: tests/inheritance/run.py CAPSTANC

Each tests/accept/extends*.cap has a twin in twins/, the same program with every parent held in an
ordinary field, `held`, and the methods that inheritance makes written out at its end. Both backends must
give the same program for the two: the same C apart from the generated names and the line numbers of
the methods made, and the same executable. So nothing after the checker can treat them differently.
"""

import glob
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
RUNTIME = os.path.join(ROOT, "lib", "native", "rt.cap")


def build(capstanc, args, where, path):
    p = subprocess.run([capstanc, *args, path], cwd=where, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       text=True, timeout=300, check=False)
    return "" if p.returncode == 0 else "%s: status %d: %s" % (path, p.returncode, p.stdout[:400])


def by_name(source):
    """The C of a twin, with its names as the compiler spells the generated ones."""
    source = re.sub(r"\bcv_f_held\b", "cv_f_0parent_S", source)
    return re.sub(r"\bcv_fn_made_(\w+?)__(\w+)", lambda m: "cv_fn_0_Sself_S%s____%s" % (m[1], m[2]), source)


def lines(source):
    return [x for x in source.splitlines() if not x.startswith("#line ")]


def main(argv):
    if len(argv) != 2:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    capstanc = os.path.abspath(argv[1])
    native = sys.platform == "linux" and os.uname().machine == "x86_64"
    programs = sorted(glob.glob(os.path.join(ROOT, "tests", "accept", "extends*.cap")))
    bad = [] if programs else ["no programs"]
    with tempfile.TemporaryDirectory() as tmp:
        for path in programs:
            name = os.path.basename(path)
            made = {}
            for kind, where in (("as written", os.path.dirname(path)), ("by hand", os.path.join(HERE, "twins"))):
                out = os.path.join(tmp, kind.replace(" ", "_"))
                wrong = build(capstanc, ["build", "-o", out + ".c"], where, name)
                if not wrong and native:
                    wrong = build(capstanc, ["native", "-o", out + ".n", "--rt", RUNTIME], where, name)
                if wrong:
                    bad.append("%s, %s" % (kind, wrong))
                    break
                with open(out + ".c", encoding="utf-8") as f:
                    made[kind] = [lines(by_name(f.read()))]
                if native:
                    with open(out + ".n", "rb") as f:
                        made[kind].append(f.read())
            if len(made) < 2:
                continue
            for what, a, b in zip(("C", "native program"), made["as written"], made["by hand"]):
                if a != b:
                    at = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
                    bad.append("%s: the %s differs from its twin's at %d: %r and %r" % (name, what, at, a[at:at + 1], b[at:at + 1]))
    if bad:
        print("\n".join(bad))
        return 1
    print("inheritance: %d programs give the same C%s as their twins with the parent held by hand"
          % (len(programs), " and the same executable" if native else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
