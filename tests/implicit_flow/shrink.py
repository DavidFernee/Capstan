#!/usr/bin/env python3
"""The implicit-flow stack's two transitional lists only shrink.

compiler/checker.cap keeps two lists of files the labelled-bytes rules do not yet fully
apply to (IMPLICIT-FLOW-V0.1 step 3b):

- unmigrated_path(): files and directories not yet migrated to labelled bytes (decision 19);
- seachest_transitional(): Seachest's files that may still drop and re-add labels internally
  (decision 1 of 14 December 2026).

Each list here is frozen as it stood when it was introduced. The checker's list must be a
subset of it: a pull request may remove entries (and then removes them here too), never add
one. Each removal must also be made here, so this file records every list as it shrinks.

Usage: shrink.py <repository root>
"""
import re
import sys

UNMIGRATED = {
    "compiler/lexer.cap", "compiler/ast.cap", "compiler/seachest_pin.cap",
    "tests/seachest/acvp/", "lib/shackle/", "tests/shackle/", "lib/shroud/", "tests/shroud/",
    "lib/net/", "tests/net/", "tools/", "verification/",
    "~a11y-utf8-budget.cap",
    "=aggregate-source.cap", "=assurance-source.cap", "=boolean-call-lowering.cap", "=boolean-comparison.cap",
    "=call-lowering.cap", "=compound-lowering.cap", "=dynamic-print-lowering.cap", "=for-lowering.cap",
    "=grammar-fixture.cap", "=input.cap", "=invalid-entry-lowering.cap", "=invalid-expression-lowering.cap",
    "=literal-print-lowering.cap", "=local-binding-lowering.cap", "=loop-control-lowering.cap",
    "=native-backend-test.cap", "=native-calls.cap", "=native-entry.cap", "=native-process.cap", "=native-x64.cap",
    "=order-lowering.cap", "=overflow-lowering.cap", "=recursive-lowering.cap", "=reduce-fixture.cap",
    "=scalar-lowering.cap", "=shadowing-lowering.cap", "=short-circuit-lowering.cap", "=unsupported-lowering.cap",
    "=void-call-lowering.cap", "=void-call-value-lowering.cap", "=while-lowering.cap", "=fixture.cap",
}

SEACHEST = {
    "aes.cap", "api.cap", "bignum.cap", "builtins.cap", "cast_data.cap", "cmac.cap", "core_kat.cap", "ct.cap",
    "drbg.cap", "ecdh.cap", "ecdsa.cap", "ecfield.cap", "ecpoint.cap", "entropy.cap", "gcm.cap", "hmac.cap",
    "jitter.cap", "kda.cap", "kdf.cap", "keccak.cap", "kw.cap", "mldsa.cap", "mlkem.cap", "rsa.cap",
    "selftest.cap", "sha256.cap", "sha512.cap",
}


def entries(text, function):
    """The strings a function of checker.cap pushes onto its `pending` list."""
    m = re.search(r"^bool " + function + r"\(.*?^}", text, re.M | re.S)
    if not m:
        raise SystemExit("FAIL: compiler/checker.cap has no function %s" % function)
    return re.findall(r'pending\.push\("([^"]*)"\)', m.group(0))


def main():
    root = sys.argv[1]
    with open(root + "/compiler/checker.cap", encoding="utf-8") as f:
        text = f.read()
    report = []
    for name, function, frozen in (("unmigrated", "unmigrated_path", UNMIGRATED), ("Seachest transitional", "seachest_transitional", SEACHEST)):
        got = entries(text, function)
        if len(got) != len(set(got)):
            print("FAIL %s list: an entry is listed twice" % name)
            return 1
        added = sorted(set(got) - frozen)
        if added:
            print("FAIL %s list grew: %s (the list only shrinks; migrate the file instead)" % (name, ", ".join(added)))
            return 1
        report.append("%s %d of %d" % (name, len(got), len(frozen)))
    print("implicit-flow transitional lists only shrink: " + "; ".join(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
