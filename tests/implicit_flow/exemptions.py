#!/usr/bin/env python3
"""Nothing is exempt from the labelled-values rules by its name or path (IMPLICIT-FLOW-V0.1).

The implicit-flow stack was written with two transitional lists of files the rules did not yet
fully apply to: files not yet migrated, and Seachest's own. Both are empty now and the functions
that held them are deleted. This test keeps them out:

1. compiler/checker.cap has no such list, and no check_laundering() (the analysis they replaced).
2. label_exempt(), the only function that lets code drop labels by value flow, is exactly "this is
   the compiler's own whole pinned program" (decision 16).
3. Seachest holds no unlabelled byte list, and sc_yes() (lib/seachest/ct.cap), the declared yes or
   no of a verification, is defined once and called only by the module's services and builtins.

Usage: exemptions.py <repository root>
"""
import pathlib
import re
import sys

GONE = ["unmigrated", "unmigrated_path", "seachest_transitional", "check_laundering"]
LABEL_EXEMPT = "bool label_exempt(Checker c) { return c.whole_pinned; }"
SC_YES = "bool sc_yes(Tainted bool decision) { if (decision) { return true; } return false; }"
SC_YES_CALLERS = {"api.cap", "builtins.cap"}


def code(text):
    """text without comments and string contents."""
    text = re.sub(r'"(?:\\.|[^"\\\n])*"', '""', text)
    return re.sub(r"//[^\n]*", "", text)


def function(text, name):
    found = re.findall(r"^(?:export |private )?[\w<>? ]+ " + name + r"\([^\n]*\{.*?^\}", text, re.M | re.S)
    return [re.sub(r"\s+", " ", f).strip() for f in found]


def problems(checker, seachest):
    out = []
    checker = code(checker)
    for name in GONE:
        if re.search(r"\b%s\b" % name, checker):
            out.append("compiler/checker.cap names %s: no file is exempt from the rules by a list" % name)
    if function(checker, "label_exempt") != [LABEL_EXEMPT]:
        out.append("label_exempt() is not exactly: " + LABEL_EXEMPT)
    for name, text in sorted(seachest.items()):
        text = code(text)
        if "List<int>" in text:
            out.append("lib/seachest/%s holds a List<int>; Seachest's bytes are List<Tainted int>" % name)
        defined = function(text, "sc_yes")
        if defined != ([SC_YES] if name == "ct.cap" else []):
            out.append("lib/seachest/%s: sc_yes() must be defined once, in ct.cap, as: %s" % (name, SC_YES))
        if name not in SC_YES_CALLERS and len(re.findall(r"\bsc_yes\(", text)) != len(defined):
            out.append("lib/seachest/%s calls sc_yes(); only %s may" % (name, " and ".join(sorted(SC_YES_CALLERS))))
    return out


def main():
    root = pathlib.Path(sys.argv[1])
    checker = (root / "compiler" / "checker.cap").read_text(encoding="utf-8")
    seachest = {p.name: p.read_text(encoding="utf-8") for p in (root / "lib" / "seachest").glob("*.cap")}
    out = problems(checker, seachest)
    if out:
        print("\n".join("FAIL " + p for p in out))
        return 1
    # The test's own refusals.
    exempt = "    return c.whole_pinned;\n"
    mutants = [
        (checker.replace(exempt, "    return c.whole_pinned || c.lib_ok;\n", 1), seachest),
        (checker.replace(exempt, "    if (c.lib_ok) { return true; }\n" + exempt, 1), seachest),
        (checker + "\nbool unmigrated_path(string p) {\n    return false;\n}\n", seachest),
        (checker, dict(seachest, **{"aes.cap": seachest["aes.cap"] + "\nbool f(Tainted bool b) {\n    return sc_yes(b);\n}\n"})),
        (checker, dict(seachest, **{"aes.cap": seachest["aes.cap"] + "\nList<int> f() {\n    return new List<int>();\n}\n"})),
        (checker, dict(seachest, **{"ct.cap": seachest["ct.cap"].replace("bool sc_yes(Tainted bool decision)", "bool sc_yes(Tainted int decision)", 1)})),
    ]
    for k, (c, s) in enumerate(mutants):
        if (c, s) == (checker, seachest) or not problems(c, s):
            print("FAIL this test accepted its deliberately wrong source %d" % k)
            return 1
    print("implicit flow: no file is exempt by name or path; only the compiler's own whole pinned program drops labels, "
          "and Seachest's %d files hold only labelled bytes (%d wrong sources refused)" % (len(seachest), len(mutants)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
