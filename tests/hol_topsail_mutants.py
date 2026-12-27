#!/usr/bin/env python3
"""Breaks Topsail's request reader, its answers and the matching of routes on purpose, one small change at a time: tools/hol_topsail_check.py must refuse each.

Every change here lets a request or an answer read or write outside, overflow, take more memory than was
agreed, or never finish. `python3 -I tests/hol_topsail_mutants.py`.
"""
import importlib.util
import multiprocessing
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = "lib/topsail/request.cap"
A = "lib/topsail/answer.cap"
W = "lib/topsail/route.cap"
BREAKS = [
    ("a line with no limit", R, "if (t.line.len() >= TOPSAIL_LINE || t.head >= TOPSAIL_HEAD)", "if (t.head >= TOPSAIL_HEAD)"),
    ("a head with no limit", R, "if (t.line.len() >= TOPSAIL_LINE || t.head >= TOPSAIL_HEAD)", "if (t.line.len() >= TOPSAIL_LINE)"),
    ("a longest body that is not one", R, "if (most < 0 || most > TOPSAIL_BODY_MOST || ", "if (most < 0 || "),
    ("a longest body below nothing", R, "if (most < 0 || most > TOPSAIL_BODY_MOST || ", "if (most > TOPSAIL_BODY_MOST || "),
    ("a body longer than was allowed", R, 'if (t.length > t.most - t.body.len()) { topsail_refuse(t, 413, "too long a body"); return; }', ""),
    ("a body below nothing", R, 'if (t.length < 0) { topsail_refuse(t, 411, "a body with no length"); return; }', ""),
    ("more of a body than was said", R, "            if (take > t.left) { take = t.left; }\n", ""),
    ("a body that never ends", R, 'if (take < 1) { topsail_refuse(t, 400, "more after the end"); return; }', ""),
    ("a body whose rest does not go down", R, "            t.left -= take;\n", ""),
    ("a line that never moves on", R, "            at += 1;\n            if (t.line", "            at += 0;\n            if (t.line"),
    ("a line with no end", R, 'if (all.len() < 2) { topsail_refuse(t, 400, "a line that ends wrong"); return; }', ""),
    ("a first line with no spaces", R, "if (spaces != 2 || one < 1 || two <= one + 1)", "if (two <= one + 1)"),
    ("a first line with nothing to ask for", R, "if (spaces != 2 || one < 1 || two <= one + 1)", "if (spaces != 2 || one < 1)"),
    ("a path of nothing", R, "    if (p.len() < 1) { return false; }\n", ""),
    ("a look past the end of a path", R, "        if (i < p.len()) { ends = p.at(i) == 47; }", "        ends = p.at(i) == 47;"),
    ("a look past the end of the fields", R, "        if (i < q.len()) {\n", "        if (i <= q.len()) {\n"),
    ("a field that ends before its name", R, "if (equals <= from || equals >= i || ", "if (equals >= i || "),
    ("a field whose value starts after its end", R, "if (equals <= from || equals >= i || ", "if (equals <= from || "),
    ("a digit that is not one", R, "            if (digit < 0) { return no; }\n", ""),
    ("a byte that does not fit", R, "ByteInt said = high * 16 + digit;", "ByteInt said = high * 17 + digit;"),
    ("a header's value that starts after its end", R, "        if (from < to) {\n            if (b.at(to - 1)", "        if (from <= to) {\n            if (b.at(to - 1)"),
    ("a length of any size", R, "        if (n > 16777217) { n = 16777217; }\n", ""),
    ("an answer that is not a refusal", R, 'topsail_refuse(t, 421, "another site")', 'topsail_refuse(t, 200, "another site")'),
    ("a part of the path that is not there", R, "if (place < 0 || place >= r.parts.len())", "if (place < 0 || place > r.parts.len())"),
    ("a page with no limit", A, "    if (body.len() > ANSWER_BODY) { return topsail_bare(500); }\n", ""),
    ("a place to go with no limit", A, "        if (out.len() + 3 * name.len() + 1 > ANSWER_PLACE) { return topsail_bare(500); }\n", ""),
    ("a place to go that is longer than was counted", A, "out.len() + 3 * name.len() + 1 > ANSWER_PLACE", "out.len() + name.len() + 1 > ANSWER_PLACE"),
    ("a refusal with any number", A, "    if (code < 400 || code > 505) { return topsail_bare(500); }\n", ""),
    ("a hex digit that is not one", A, "topsail_put_digit(out, c & 15);", "topsail_put_digit(out, c);"),
    ("a number divided by nothing", A, "if (unit > 0) { left = left % unit; }", "left = left % unit;"),
    ("a digit that is not a byte", A, "        if (digit > 9) { digit = 9; }\n", ""),
    ("a look past the end of a pattern", W, "        if (i < pattern.len()) { ends =", "        if (i <= pattern.len()) { ends ="),
    ("a name of a pattern that ends before it starts", W, "if (ends && from < i) {", "if (ends) {"),
]


spec = importlib.util.spec_from_file_location("topsail_check", os.path.join(ROOT, "tools/hol_topsail_check.py"))
topsail = importlib.util.module_from_spec(spec)
spec.loader.exec_module(topsail)
check = topsail.reader
texts = {f: open(os.path.join(ROOT, f), encoding="utf-8").read() for f in check.FILES}


def refuses(which):
    """(is this change refused, what to say of it)"""
    name, path, old, new = BREAKS[which]
    if old not in texts[path]:
        return False, f"FAIL {name}: the text to change is not there"
    try:
        # The function that was changed first: it is nearly always there that it shows.
        heads = [(m.start(), m.group(1)) for m in re.finditer(r"^(?:export )?(?:Tainted )?[\w<>]+\??\s(\w+)\(", texts[path], re.M)]
        at = texts[path].index(old)
        inside = [n for where, n in heads if where <= at][-1:]
        check.follow(list(dict(texts, **{path: texts[path].replace(old, new, 1)}).items()), inside)
    except check.Refused as e:
        return True, f"refused: {name}: {str(e).splitlines()[0]}"
    return False, f"FAIL {name}: accepted"


def main():
    sys.setrecursionlimit(20000)
    check.follow(list(texts.items()))       # whole, it is accepted
    missed = 0
    with multiprocessing.get_context("fork").Pool(min(4, os.cpu_count() or 1)) as pool:
        said = pool.map(refuses, range(len(BREAKS)))
    for good, text in said:
        missed += not good
        if not good or "-v" in sys.argv:
            print(text)
    print(f"{len(BREAKS) - missed} of {len(BREAKS)} broken readers, answers and routes refused")
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main())
