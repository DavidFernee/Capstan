#!/usr/bin/env python3
"""The step-7 corpus programs for Aldis P8 are the library's code (docs/architecture/ALDIS-CALL-E2E.md).

tests/native/e2e/aldis_{next,media,connect}.cap each wrap one body of lib/aldis/call_state.cap in a
function f with no parameters, declaring the parameters as its first slots. This checks that:

  * each corpus body is, character for character, the body of the library function; and
  * the cap_sem tree tools/e2e_tree.cap makes of f is SEQ (ASSIGN 0 ..) [(SEQ (ASSIGN 1 ..)] T, where
    T is exactly the tree lib/hol/aldis_call.cap proves things about (lib/hol/aldis_call_trees.cap).

So the byte comparison of tests/native/e2e_tv.py covers native.cap's code for the proved body.

usage: call_state_corpus.py ROOT
"""
import os
import re
import subprocess
import sys

CASES = [("aldis_next", "call_next", 2), ("aldis_media", "call_media_allowed", 1), ("aldis_connect", "call_connect_allowed", 1)]


def body(src, name):
    i = src.index("int " + name + "(")
    j = src.index("{", i)
    depth = 0
    for k in range(j, len(src)):
        if src[k] == "{":
            depth += 1
        elif src[k] == "}":
            depth -= 1
            if depth == 0:
                return src[j + 1:k].strip("\n")
    raise ValueError("unbalanced " + name)


def main():
    root = sys.argv[1]
    lib = open(os.path.join(root, "lib", "aldis", "call_state.cap")).read()
    cap = os.path.join(root, "bin", "capstan")
    r = subprocess.run([cap, "run", os.path.join(root, "lib", "hol", "aldis_call_trees.cap")], capture_output=True, text=True)
    proved = dict(line.split("\t", 1) for line in r.stdout.splitlines() if "\t" in line)
    bad = 0
    for corpus, fn, nparams in CASES:
        path = os.path.join(root, "tests", "native", "e2e", corpus + ".cap")
        lines = body(open(path).read(), "f").split("\n")
        decls, rest = lines[:nparams], "\n".join(lines[nparams:])
        if not all(re.fullmatch(r"    int \w+ = \d+;", d) for d in decls):
            print("call_state_corpus: %s: the first %d lines of f are not the parameter declarations" % (corpus, nparams))
            bad += 1
        if rest != body(lib, fn):
            print("call_state_corpus: %s: f's body after the declarations is not %s's body" % (corpus, fn))
            bad += 1
            continue
        conv = [cap, "run"] + [os.path.join(root, "compiler", m + ".cap") for m in ("ast", "lexer", "parser")]
        conv += [os.path.join(root, "tools", "e2e_tree.cap"), "--", path, "f"]
        t = subprocess.run(conv, capture_output=True, text=True).stdout.strip().splitlines()[-1]
        nv, tree = t.split("\t", 1)
        pre = r"\(SEQ \(ASSIGN 0 \(LIT \(n2w \d+\)\)\) "
        if nparams == 2:
            pre += r"\(SEQ \(ASSIGN 1 \(LIT \(n2w \d+\)\)\) "
        m = re.fullmatch(pre + r"(.*)" + r"\)" * nparams, tree)
        if nv != str(nparams) or not m or m.group(1) != proved.get(corpus):
            print("call_state_corpus: %s: e2e_tree's tree is not the declarations then the proved tree" % corpus)
            bad += 1
            continue
        print("call_state_corpus: %s: the body of %s, and its tree is the proved one" % (corpus, fn))
    if r.returncode != 0 or len(proved) != len(CASES):
        print("call_state_corpus: aldis_call_trees.cap failed: " + (r.stdout + r.stderr)[-300:])
        bad += 1
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
