#!/usr/bin/env python3
"""No program can forge one of Seachest's results.

    check.py CAPSTANC CC [CFLAGS...]

Seachest's result enums carry the approved-service indicator (SeachestDigest.Ok(digest,
approved), ...). If a caller could construct one, it could forge an approved result:
`SeachestDigest d = SeachestDigest.Ok(new List<int>(), true);`. Every enum Seachest declares may
be constructed only in its declaring file (its public result enums are `opaque enum`; the checker
also treats every other enum of Seachest so), and elsewhere only matched.

For every enum declared in lib/seachest/*.cap, read from the source so that a new enum is
covered without editing this test, and for each of its variants, a program beside api.cap that
constructs that variant (its values taken from parameters, so any payload type can be supplied)
must be refused with error[CAP-PRIVATE] naming the enum. A program that only matches a result,
as every caller does, must still compile, and so must a closure (whose generated enum the checker
gives file 0) with api.cap named first or last.
"""
import os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
SEACHEST = os.path.join(ROOT, "lib/seachest")


def enums():
    found = []
    for n in sorted(os.listdir(SEACHEST)):
        if not n.endswith(".cap"):
            continue
        text = open(os.path.join(SEACHEST, n)).read()
        for m in re.finditer(r"^(?:export\s+)?(opaque\s+)?enum\s+([A-Za-z0-9_]+)\s*\{(.*?)\}\s*$", text, re.M):
            variants = []
            for v in re.finditer(r"([A-Za-z][A-Za-z0-9_]*)\s*(\(([^)]*)\))?", m.group(3)):
                fields = [f.strip() for f in v.group(3).split(",")] if v.group(3) else []
                variants.append((v.group(1), [f.rsplit(" ", 1)[0] for f in fields]))
            found.append((n, m.group(2), bool(m.group(1)), variants))
    return found


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=300)


def main():
    capstanc = sys.argv[1]
    api = os.path.join(SEACHEST, "api.cap")
    found = enums()
    api_enums = [e for e in found if e[0] == "api.cap"]
    if len(api_enums) < 11 or not all(opaque for (_f, _n, opaque, _v) in api_enums):
        print("FAIL every result enum of api.cap must be declared `opaque enum`: %s" % [(n, o) for (_f, n, o, _v) in api_enums])
        return 1
    cases = 0
    with tempfile.TemporaryDirectory() as d:
        for (fname, name, opaque, variants) in found:
            for (vname, types) in variants:
                params = ", ".join("%s p%d" % (t, i) for i, t in enumerate(types))
                value = "%s.%s(%s)" % (name, vname, ", ".join("p%d" % i for i in range(len(types)))) if types else "%s.%s" % (name, vname)
                prog = os.path.join(d, "forge_%s_%s.cap" % (name, vname))
                open(prog, "w").write("void forge(%s) {\n    %s v = %s;\n}\nvoid main() { }\n" % (params, name, value))
                r = run([capstanc, "check", api, prog])
                line = [l for l in r.stdout.splitlines() if os.path.basename(prog) + ":2:" in l and "error[CAP-PRIVATE]" in l and name in l]
                if r.returncode == 0 or not line:
                    print("FAIL %s.%s (lib/seachest/%s) was not refused outside Seachest (exit %d):\n%s" % (name, vname, fname, r.returncode, r.stdout[-800:]))
                    return 1
                cases += 1
        # Matching is how a caller uses a result: still allowed.
        ok = os.path.join(d, "match.cap")
        open(ok, "w").write("void main() { SeachestModule m = seachest_open_known_answer_test(new List<int>(), new List<int>()); "
                            "match (seachest_sha256(m, new List<int>())) { case Ok(dg, a) { println(to_text(dg.len()) + to_text(a)); } "
                            "case Error(why) { println(why); } } }\n")
        r = run([capstanc, "check", api, ok])
        if r.returncode != 0:
            print("FAIL a program matching a Seachest result was refused:\n" + r.stdout[-800:])
            return 1
        # The enums the checker generates for closure types belong to no file of Seachest, even when
        # Seachest's api.cap is the first file named (file 0): a closure stays constructible.
        lam = os.path.join(d, "closure.cap")
        open(lam, "w").write("int main() { fn(int) -> int g = |int x| x + 1; println(to_text(g(1))); return 0; }\n")
        for order in ([api, lam], [lam, api]):
            r = run([capstanc, "check"] + order)
            if r.returncode != 0:
                print("FAIL a closure beside Seachest was refused (files %s):\n%s" % ([os.path.basename(f) for f in order], r.stdout[-800:]))
                return 1
    print("seachest forge: %d variants of %d Seachest enums (%d opaque result enums of api.cap) cannot be constructed "
          "outside their declaring file; matching a result, and a closure beside api.cap in either order, still compile" % (cases, len(found), len(api_enums)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
