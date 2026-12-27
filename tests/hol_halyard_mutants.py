#!/usr/bin/env python3
"""Breaks Halyard's decoders on purpose, one small change at a time: tools/hol_halyard_check.py must refuse each.

A reader that found nothing wrong with a decoder that can fail would prove nothing. Every change here
lets some file read or write outside, overflow, divide by zero, unpack more than was agreed or never
finish, or takes away a promise that others lean on. `python3 -I tests/hol_halyard_mutants.py`.
"""
import importlib.util
import multiprocessing
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P, I, N = "lib/halyard/picture.cap", "lib/halyard/inflate.cap", "lib/halyard/png_read.cap"
BREAKS = [
    ("an index one past the end of a list", I, "at >= list.len()", "at > list.len()"),
    ("an index below 0", I, "if (at < 0 || at >= table.len())", "if (at >= table.len())"),
    ("a copy from before the start", I, "if (n < 1 || far < 1 || far > out.len())", "if (n < 1 || far < 1)"),
    ("a copy from what is not written yet", I, "if (n < 1 || far < 1 || far > out.len())", "if (n < 1 || far > out.len())"),
    ("more unpacked than was agreed, by a copy", I, 'if (n > want - out.len()) { return "too_long"; }\n            ByteInt from', "ByteInt from"),
    ("more unpacked than was agreed, by one byte", I, "if (out.len() >= want)", "if (out.len() > want)"),
    ("more unpacked than was agreed, by a stored block", I, 'if (n > want - out.len()) { return "too_long"; }\n    ByteInt from', "ByteInt from"),
    ("a stored block that runs past the data", I, "if (from < 0 || n > b.end - from)", "if (from < 0)"),
    ("reading bits past the end", I, "b.count <= 48 && b.at < b.end", "b.count <= 48"),
    ("more bits held than a number has", I, "b.count <= 48 && b.at < b.end", "b.count <= 60 && b.at < b.end"),
    ("codes that fill more than there is", I, "if (room < 0 || room > 65536)", "if (room > 65536)"),
    ("unpacking that never ends", I, 'if (!halyard_spend(allowance, INFLATE_BLOCK_WORK)) { return inflate_error("too_much_work"); }', ""),
    ("too short a result let through", I, 'if (out.len() != want) { return inflate_error("too_short"); }', ""),
    ("an allowance that goes below 0", P, "if (units < 0 || units > a.work)", "if (units < 0)"),
    ("an allowance that a file can raise", P, "if (units < 0 || units > a.work)", "if (units > a.work)"),
    ("a size multiplied with no limit", P, "width <= PICTURE_MOST_PIXELS / height && ", ""),
    ("a division by a height of 0", P, "width > 0 && height > 0 &&", "width > 0 &&"),
    ("a chunk longer than the file", N, 'if (len > b.len() - at - 12) { return deadeye_no_picture("truncated"); }', ""),
    ("a header with no room for it", N, 'if (len != 13) { return deadeye_no_picture("bad_header"); }', ""),
    ("a palette entry that is not there", N, "if (r >= colours) { return false; }", ""),
    ("a palette entry one past the end", N, "if (r >= colours) { return false; }", "if (r > colours) { return false; }"),
    ("a pixel placed outside the picture", N, "if (to < 0 || to > rgba.len() - 4) { return false; }", ""),
    ("a row above the first", N, "if (y > 0) { b = out.at(begin + x - row); }", "b = out.at(begin + x - row);"),
    ("a pixel before the row", N, "if (x >= back) { a = out.at(begin + x - back); }", "a = out.at(begin + x - back);"),
    ("rows that run past what was unpacked", N, 'if (high * (1 + row) > raw.len() - at) { return deadeye_no_picture("too_short"); }', ""),
    ("a colour above 255", N, "if (near > 255) { return 255; }", ""),
    ("a sample past the end of its row", N, "if (row + n >= px.len()) { return 0; }", ""),
    ("a shift below 0", N, "if (lower < 0 || row", "if (row"),
    ("a depth no picture has", N, "if (!png_depth_allowed(kind, depth) || ", "if ("),
    ("a transparent colour too short to compare", N, "f.clear.len() >= 6", "f.clear.len() >= 2"),
    ("the same chunk for ever", N, "at = data + len + 4;", "at = data - 8;"),
    ("a picture of another size than it says", N, "halyard_zeros(f.width * f.height * 4)", "halyard_zeros(f.width * f.height * 3)"),
    ("a function that calls itself", I, "    return list[at];", "    return inflate_look(list, at);"),
    ("a call out of the decoder", N, "    f.kind = kind;", "    f.kind = kind;\n    println(\"x\");"),
    ("a promise nobody keeps", N, "//! gives 1 <= result, result <= 4\n", "//! gives 2 <= result, result <= 4\n"),
    ("a need nobody meets", I, "to <= 1000, to <= lengths.len()", "to <= 300, to <= lengths.len()"),
]


spec = importlib.util.spec_from_file_location("check", os.path.join(ROOT, "tools/hol_halyard_check.py"))
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
texts = {f: open(os.path.join(ROOT, f), encoding="utf-8").read() for f in check.FILES}


def refuses(which):
    """(is this change refused, what to say of it)"""
    name, path, old, new = BREAKS[which]
    if old not in texts[path]:
        return False, f"FAIL {name}: the text to change is not there"
    try:
        check.follow(list(dict(texts, **{path: texts[path].replace(old, new, 1)}).items()))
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
    print(f"{len(BREAKS) - missed} of {len(BREAKS)} broken decoders refused")
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main())
