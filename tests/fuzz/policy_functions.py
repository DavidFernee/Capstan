#!/usr/bin/env python3
"""Rewrite a program's policies as ordinary functions, so that a test program can be built from it
whatever the compiler concludes about its policies.

The compiler refuses, in every build, a program with a policy it has not seen refuse a request
(CWE-863). The suite compares the compiler's evaluation of `assert_denied` with generated code, so
it needs to build test programs from files the compiler refuses. This rewrite keeps every
decision's computation and changes only how it is asked for:

    policy P(params) { body }              ->  bool P__decision(params) { body }
    assert_denied P(args);                 ->  assert(!P__decision(args));
    assert_granted P(args);                ->  assert(P__decision(args));
    if (let g = authorize P(args)) {       ->  if (P__decision(args)) {

A test whose `assert_denied` the compiler evaluated as granted must then FAIL when run, and one it
evaluated as denied must pass. Usage: policy_functions.py IN.cap OUT.cap
"""
import re
import sys


def as_functions(src):
    src = re.sub(r"^(\s*)(?:public\s+)?policy\s+(\w+)\(", r"\1bool \2__decision(", src, flags=re.M)
    src = re.sub(r"\bassert_denied\s+(\w+)\((.*)\);", r"assert(!\1__decision(\2));", src)
    src = re.sub(r"\bassert_granted\s+(\w+)\((.*)\);", r"assert(\1__decision(\2));", src)
    src = re.sub(r"\(let\s+\w+\s*=\s*authorize\s+(\w+)\((.*?)\)\)\s*\{", r"(\1__decision(\2)) {", src)
    if re.search(r"\b(authorize|protected|Grant<)", src):
        raise ValueError("a policy is used in a way this rewrite does not handle")
    return src


def main():
    with open(sys.argv[1]) as fh:
        src = fh.read()
    with open(sys.argv[2], "w") as fh:
        fh.write(as_functions(src))


if __name__ == "__main__":
    main()
