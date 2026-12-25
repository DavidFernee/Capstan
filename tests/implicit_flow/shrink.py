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
    "compiler/lexer.cap", "compiler/ast.cap", "compiler/seachest_pin.cap", "compiler/privileged_pin.cap",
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


# Each list function's whole body apart from its literal pushes, comments and whitespace, as it
# stood when the list was introduced: any other change to the function (an added
# `if (base == "evil.cap") { return true; }`, a changed match rule) fails, so the list is the
# only thing that decides which files are listed.
SKELETON = {
    "unmigrated_path": (
        "bool unmigrated_path(string p) { List<string> pending = new List<string>(); "
        "for (int i = 0; i < pending.len(); i += 1) { string q = pending[i]; "
        "if (q.at(0) == '=') { if (p == q.slice(1, q.len())) { return true; } } "
        "else if (q.at(0) == '~') { string base = q.slice(1, q.len()); "
        "if (p == base || (p.len() > base.len() && p.slice(p.len() - base.len() - 1, p.len()) == \"/\" + base)) { return true; } } "
        "else if (q.at(q.len() - 1) == '/') { if (path_in_dir(p, q)) { return true; } } "
        "else if (p == q || (p.len() > q.len() && p.slice(p.len() - q.len() - 1, p.len()) == \"/\" + q)) { return true; } } "
        "return false; }"),
    "seachest_transitional": (
        "bool seachest_transitional(Checker c, int file) { "
        "if (!file_in_seachest(c, file) || file >= c.ctx.files.len()) { return false; } "
        "string p = c.ctx.files[file]; string base = p.slice(dir_end(p), p.len()); "
        "List<string> pending = new List<string>(); "
        "for (int i = 0; i < pending.len(); i += 1) { if (base == pending[i]) { return true; } } "
        "return false; }"),
}


def skeleton(body):
    body = re.sub(r'pending\.push\("[^"\\]*"\);', "", body)
    body = re.sub(r"//[^\n]*", "", body)
    return re.sub(r"\s+", " ", body).strip()


def entries(text, function):
    """The strings a function of checker.cap pushes onto its `pending` list. Every push must
    take one plain string literal: a push of a variable, a call or a join (`pending.push(e)`,
    `pending.push("a" + "b")`) could add entries this test cannot read, so it fails."""
    m = re.search(r"^bool " + function + r"\(.*?^}", text, re.M | re.S)
    if not m:
        raise SystemExit("FAIL: compiler/checker.cap has no function %s" % function)
    if skeleton(m.group(0)) != SKELETON[function]:
        raise SystemExit("FAIL: %s has changed apart from its list; only literal pushes may be removed from it" % function)
    body = re.sub(r"//[^\n]*", "", m.group(0))
    pushes = re.findall(r"\.\s*push\s*\(", body)
    literal = re.findall(r'pending\.push\("([^"\\]*)"\);', body)
    if len(pushes) != len(literal):
        raise SystemExit("FAIL: %s pushes something other than a plain string literal onto its list (%d pushes, %d literals)"
                         % (function, len(pushes), len(literal)))
    # Every other use of the list: only its declaration, the literal pushes, and reading it
    # (pending.len(), pending[i]) are allowed. No other method (insert, set, extend, ...), no
    # index assignment, no reassignment, and no passing it on.
    rest = body.replace("List<string> pending = new List<string>();", "", 1)
    rest = re.sub(r'pending\.push\("[^"\\]*"\);', "", rest)
    for use in re.finditer(r"\bpending\b(\s*\.\s*\w+\s*\(|\s*\[[^\]]*\]\s*=(?!=)|\s*\[|\s*=(?!=)|)", rest):
        tail = use.group(1)
        if re.fullmatch(r"\s*\.\s*len\s*\(", tail) or (tail.strip() == "[" and not re.match(r"\s*\[[^\]]*\]\s*=(?!=)", rest[use.start() + len("pending"):])):
            continue
        raise SystemExit("FAIL: %s uses its list other than by literal push and reading: %r"
                         % (function, rest[use.start():use.start() + 40].split("\n")[0]))
    if rest.count("List<string> pending") or "List<string> pending" not in body:
        raise SystemExit("FAIL: %s must declare its list exactly once, empty" % function)
    return literal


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
    # The test's own refusals: a push that is not one plain literal fails it.
    for mutant in ('pending.push("api.cap"); pending.push(e);', 'pending.push("a" + "pi.cap");', 'pending.push(name());',
                   'pending.push("api.cap"); pending.insert(0, "evil.cap");', 'pending.push("api.cap"); pending.set(0, "evil.cap");',
                   'pending.push("api.cap"); pending[0] = "evil.cap";', 'pending.push("api.cap"); pending = more();',
                   'pending.push("api.cap"); add(pending);', 'pending.push("api.cap"); pending.extend(more());',
                   'pending.push("api.cap"); if (base == "evil.cap") { return true; }'):
        try:
            entries(text.replace('pending.push("api.cap");', mutant, 1), "seachest_transitional")
        except SystemExit:
            continue
        print("FAIL this test accepted a list holding %s" % mutant)
        return 1
    print("implicit-flow transitional lists only shrink: " + "; ".join(report) + "; every entry is a plain literal")
    return 0


if __name__ == "__main__":
    sys.exit(main())
