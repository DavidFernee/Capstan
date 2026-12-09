#!/usr/bin/env python3
"""One-off migration for CSV fields and rows (docs/proposals/SINK-TYPES-CSV-V0.1.md, decision 5).

Before the CSV types, a record was written as text:

    escape_csv(a) + "," + escape_csv(b) + "\\n"

That no longer compiles: `+` is not defined on a CsvField, and fixed text is not CSV. This tool
rewrites exactly that shape, and nothing else, to

    csv_row(escape_csv(a), escape_csv(b))

The shape is: one or more escape_csv(...) calls, the literal "," between each two, and the literal
"\\n" or "\\r\\n" after the last, joined by `+`, with no other operand of `+` before or after. The
line break becomes CRLF, which csv_row() writes (decision 3). Every other use of `+` beside an
escape_csv() call is left as it is and listed, with its line, to be rewritten by hand; the
compiler's diagnostic says how. Comments and string literals are not touched.

  python3 -I tools/migrate/csv_rows.py [--check] file.cap ...
  python3 -I tools/migrate/csv_rows.py --self-test

--check writes nothing and exits 1 if a file would change or holds a join left for the hand.
"""
from __future__ import annotations
import sys
from pathlib import Path

IDENT_BYTES = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_"


def skip_string(src: str, i: int) -> int:
    """The index after the string or char literal that starts at i."""
    quote = src[i]
    j = i + 1
    while j < len(src) and src[j] != quote and src[j] != "\n":
        j += 2 if src[j] == "\\" else 1
    return min(j + 1, len(src))


def skip_space(src: str, i: int) -> int:
    """The index of the next byte of code at or after i: white space and comments passed over."""
    while i < len(src):
        if src[i] in " \t\r\n":
            i += 1
        elif src.startswith("//", i):
            j = src.find("\n", i)
            i = len(src) if j < 0 else j
        elif src.startswith("/*", i):
            j = src.find("*/", i + 2)
            i = len(src) if j < 0 else j + 2
        else:
            break
    return i


def call_end(src: str, i: int) -> int:
    """src[i] is the '(' of a call: the index after its ')', or -1."""
    depth = 0
    while i < len(src):
        c = src[i]
        if c in "\"'":
            i = skip_string(src, i)
            continue
        if src.startswith("//", i) or src.startswith("/*", i):
            j = skip_space(src, i)
            if j == i:
                return -1
            i = j
            continue
        if c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    return -1


def literal_at(src: str, i: int):
    """(text between the quotes, index after) of the plain string literal at i, or None."""
    if i >= len(src) or src[i] != '"' or (i > 0 and src[i - 1] == "$"):
        return None
    j = skip_string(src, i)
    if j <= i + 1 or src[j - 1] != '"':
        return None
    return src[i + 1:j - 1], j


def plus_at(src: str, i: int) -> int:
    """The index after a binary '+' at i (not '+=' or '++'), or -1."""
    if i < len(src) and src[i] == "+" and src[i + 1:i + 2] not in ("=", "+"):
        return i + 1
    return -1


def code_before(src: str, start: int) -> str:
    """The last byte of code before `start` on its statement, '' if none (comments not read)."""
    i = start - 1
    while i >= 0 and src[i] in " \t\r\n":
        i -= 1
    return src[i] if i >= 0 else ""


def migrate(src: str):
    """(new source, records rewritten, [lines that hold a join left for the hand])."""
    out = []
    left = []
    done = 0
    i = 0
    n = len(src)
    while i < n:
        c = src[i]
        if c in "\"'":
            j = skip_string(src, i)
            out.append(src[i:j]); i = j
            continue
        if src.startswith("//", i) or src.startswith("/*", i):
            j = skip_space(src, i)
            j = max(j, i + 2)
            # skip_space also passes white space after the comment; keep it all
            out.append(src[i:j]); i = j
            continue
        if src.startswith("escape_csv", i) and (i == 0 or src[i - 1] not in IDENT_BYTES + ".") and \
                src[i + 10:i + 11] not in IDENT_BYTES:
            k = skip_space(src, i + 10)
            end = call_end(src, k) if k < n and src[k] == "(" else -1
            if end < 0:
                out.append(src[i:i + 10]); i += 10
                continue
            # One call is read. Try the whole shape from here.
            calls = [src[i:end]]
            pos = end
            ok = False
            while True:
                p = plus_at(src, skip_space(src, pos))
                if p < 0:
                    break
                lit = literal_at(src, skip_space(src, p))
                if lit is None:
                    break
                text, after = lit
                if text in ("\\n", "\\r\\n"):
                    pos = after
                    ok = True
                    break
                if text != ",":
                    break
                p2 = plus_at(src, skip_space(src, after))
                if p2 < 0:
                    break
                s = skip_space(src, p2)
                if not (src.startswith("escape_csv", s) and src[s + 10:s + 11] not in IDENT_BYTES):
                    break
                k2 = skip_space(src, s + 10)
                e2 = call_end(src, k2) if k2 < n and src[k2] == "(" else -1
                if e2 < 0:
                    break
                calls.append(src[s:e2])
                pos = e2
            before = code_before(src, i)
            follows = skip_space(src, pos)
            joined_on = before == "+" or plus_at(src, follows) >= 0
            if ok and not joined_on:
                out.append("csv_row(" + ", ".join(calls) + ")")
                done += 1
                i = pos
                continue
            # Not the shape: say so if this call is an operand of '+' or '+='.
            after_call = skip_space(src, end)
            if before == "+" or (after_call < n and src[after_call] == "+" and src[after_call + 1:after_call + 2] != "+"):
                left.append(src.count("\n", 0, i) + 1)
            out.append(src[i:end]); i = end
            continue
        out.append(c); i += 1
    return "".join(out), done, sorted(set(left))


SELF_TEST = [
    # (before, after or None for unchanged, records rewritten, lines with a join left)
    ('CsvText r = escape_csv(a) + "," + escape_csv(b) + "\\n";',
     'CsvText r = csv_row(escape_csv(a), escape_csv(b));', 1, 0),
    ('r += escape_csv(taint("x,\\"y")) + "\\r\\n";', 'r += csv_row(escape_csv(taint("x,\\"y")));', 1, 0),
    ('return escape_csv(f(a, g(b)))\n    + ","   // the separator\n    + escape_csv(c) + "," + escape_csv(d[0]) + "\\n";',
     'return csv_row(escape_csv(f(a, g(b))), escape_csv(c), escape_csv(d[0]));', 1, 0),
    # Not the shape: no line break, another operand before or after, another separator.
    ('CsvText r = escape_csv(a) + "," + escape_csv(b);', None, 0, 1),
    ('CsvText r = head + escape_csv(a) + "," + escape_csv(b) + "\\n";', None, 0, 1),
    ('CsvText r = escape_csv(a) + "," + escape_csv(b) + "\\n" + tail;', None, 0, 1),
    ('CsvText r = escape_csv(a) + ";" + escape_csv(b) + "\\n";', None, 0, 1),
    ('CsvText r = escape_csv(a) + escape_csv(b) + "\\n";', None, 0, 1),
    ('CsvText r = escape_csv(a) + "," + int_to_str(n) + "\\n";', None, 0, 1),
    ('row += escape_csv(a);', None, 0, 0),
    # Comments, strings and other names are not read as code.
    ('// escape_csv(a) + "," + escape_csv(b) + "\\n"\nstring s = "escape_csv(a) + \\",\\" + x";', None, 0, 0),
    ('CsvField f = my_escape_csv(a) + "\\n";', None, 0, 0),
    ('CsvField f = escape_csv(a);', None, 0, 0),
]


def self_test() -> int:
    bad = 0
    for before, want, n_done, n_left in SELF_TEST:
        got, done, left = migrate(before)
        want = before if want is None else want
        if got != want or done != n_done or len(left) != n_left:
            bad += 1
            print("FAIL: %r\n  gave %r (%d rewritten, %d left)\n  want %r (%d rewritten, %d left)" %
                  (before, got, done, len(left), want, n_done, n_left))
        again, done2, _ = migrate(got)
        if again != got or done2 != 0:
            bad += 1
            print("FAIL: not idempotent on %r" % got)
    if bad:
        return 1
    print("csv_rows migration: %d shapes rewritten or left alone as expected, each result stable" % len(SELF_TEST))
    return 0


def main(argv) -> int:
    if argv == ["--self-test"]:
        return self_test()
    check = "--check" in argv
    files = [a for a in argv if a != "--check"]
    if not files or any(a.startswith("--") for a in files):
        print("usage: csv_rows.py [--check] file.cap ... | --self-test", file=sys.stderr)
        return 2
    status = 0
    for name in files:
        path = Path(name)
        try:
            src = path.read_bytes().decode("latin-1")
        except OSError as e:
            print("%s: cannot read: %s" % (name, e.strerror), file=sys.stderr)
            status = 2
            continue
        new, done, left = migrate(src)
        if done:
            print("%s: %d record(s) %s csv_row()" % (name, done, "would become" if check else "rewritten to"))
            if check:
                status = max(status, 1)
            else:
                path.write_bytes(new.encode("latin-1"))
        for line in left:
            print("%s:%d: a join beside escape_csv() is left as it is: rewrite it by hand (csv_row(), csv_int(), csv_row_of())" % (name, line))
            if check:
                status = max(status, 1)
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
