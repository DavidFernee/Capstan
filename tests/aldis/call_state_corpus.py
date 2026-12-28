#!/usr/bin/env python3
"""The step-7 corpus programs for Aldis P8 and P1 are the library's code (docs/architecture/ALDIS-CALL-E2E.md,
ALDIS-CONTACT.md).

tests/native/e2e/aldis_{next,media,connect}.cap each wrap one body of lib/aldis/call_state.cap, and
aldis_contact_{next,may}.cap one of lib/aldis/contact_state.cap, in a
function f with no parameters, declaring the parameters as its first slots. This checks that:

  * each corpus body is, character for character, the body of the library function; and
  * the cap_sem tree tools/e2e_tree.cap makes of f is SEQ (ASSIGN 0 ..) [(SEQ (ASSIGN 1 ..)] T, where
    T is exactly the tree lib/hol/aldis_call.cap proves things about (lib/hol/aldis_call_trees.cap), or lib/hol/aldis_contact.cap does.

So the byte comparison of tests/native/e2e_tv.py covers native.cap's code for the proved body.

usage: call_state_corpus.py ROOT
"""
import os
import re
import subprocess
import sys

CASES = [("aldis_next", "call_state", "call_next", 2), ("aldis_media", "call_state", "call_media_allowed", 1),
         ("aldis_connect", "call_state", "call_connect_allowed", 1),
         ("aldis_contact_next", "contact_state", "contact_next", 2), ("aldis_contact_may", "contact_state", "contact_may_knock", 1)]
TREES = ["aldis_call_trees.cap", "aldis_contact_trees.cap"]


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
    cap = os.path.join(root, "bin", "capstan")
    proved, bad = {}, 0
    for name in TREES:
        r = subprocess.run([cap, "run", os.path.join(root, "lib", "hol", name)], capture_output=True, text=True)
        proved.update(line.split("\t", 1) for line in r.stdout.splitlines() if "\t" in line)
        if r.returncode != 0:
            print("call_state_corpus: %s failed: " % name + (r.stdout + r.stderr)[-300:])
            bad += 1
    for corpus, module, fn, nparams in CASES:
        lib = open(os.path.join(root, "lib", "aldis", module + ".cap")).read()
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
    if len(proved) != len(CASES):
        print("call_state_corpus: %d trees for %d functions" % (len(proved), len(CASES)))
        bad += 1
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
