#!/usr/bin/env python3
"""Mark `public` the struct fields that other files really use.

A struct field is private to the file that declares it unless it is marked `public`
(docs/SPEC.md, "Field visibility"). This tool moves older programs over. It checks each
program with the compiler, reads which private fields the compiler refused and where they are
declared, writes `public` before exactly those, and checks again until nothing is refused.
A struct sent between actors needs every field public, so all of its fields are marked.

It only ever adds the word `public`: it never removes one, never changes a field written
`private`, and changes nothing else. So running it twice changes nothing, and marks made for
different programs add up. Give it every program that uses a library, in one run or several:
a field only a program you left out uses stays private.

  python3 -I tools/migrate/public_fields.py [options] PROGRAM...

  PROGRAM           a .cap file; or several joined with '+', compiled together
  --programs FILE   more programs, one a line, the files of each separated by spaces
  --compiler PATH   the compiler (default: build/capstanc beside this tool)
  --flag FLAG       an option for `capstanc check`, such as --flag=--seachest-tests
  --keep PATH       never change this file, or anything under this directory
  --jobs N          programs checked at once (default: the number of cores)
  --check           change nothing; exit 1 if a mark is missing
  --quiet           print only the totals

A mark moves the text after it: run `bin/capstan fmt` on the changed files that were formatted, and
re-pin what is pinned by content (tools/seachest/embed.py, scripts/decoder-pins.py --update).

Exit status: 0 when no needed mark is missing, 1 when one is (or could not be made), 2 for a
wrong command. A program refused for another reason is listed, and does not fail the run: the
compiler may then not have looked at all of it, so mend it and run the tool again.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# The compiler's two reports (compiler/checker.cap: private_field_help, send_visit). The place is
# the last thing in brackets, "file:line".
USED = re.compile(r"private field '(\w+)' of .*mark it `public` \((.+):(\d+)\)")
SENT = re.compile(r"with the private field (\w+); a struct is sent only if every field is marked `public` \((.+?):(\d+)\)")
ERROR = re.compile(r": error[\[:]")


def blank(src: str) -> str:
    """src with comments, strings and character literals blanked, at the same length."""
    out, i, n = [], 0, len(src)
    while i < n:
        c = src[i]
        if src.startswith("//", i):
            j = src.find("\n", i)
            j = n if j < 0 else j
        elif src.startswith("/*", i):
            j = src.find("*/", i + 2)
            j = n if j < 0 else j + 2
        elif c in "\"'":
            j = i + 1
            while j < n and src[j] != c:
                j += 2 if src[j] == "\\" else 1
            j = min(j + 1, n)
        else:
            out.append(c)
            i += 1
            continue
        out.append("".join("\n" if ch == "\n" else " " for ch in src[i:j]))
        i = j
    return "".join(out)


def line_start(src: str, line: int) -> int:
    at = 0
    for _ in range(line - 1):
        at = src.find("\n", at) + 1
        if at == 0:
            return len(src)
    return at


def declaration(code: str, end: int) -> int:
    """Where the field declaration whose ';' is at `end` starts."""
    at = max(code.rfind(ch, 0, end) for ch in ";{}") + 1
    while code[at].isspace():
        at += 1
    return at


def field_at(code: str, line: int, name: str) -> int | None:
    """Where field `name` is declared, looking from the start of `line`; None if it is not there."""
    m = re.compile(r"(?<![A-Za-z0-9_])" + name + r"\s*;").search(code, line_start(code, line))
    return declaration(code, m.end() - 1) if m else None


def fields_around(code: str, at: int) -> list[int]:
    """Where every field of the struct whose body holds `at` is declared."""
    depth, open_at = 0, at - 1
    while open_at >= 0 and not (code[open_at] == "{" and depth == 0):
        depth += {"}": 1, "{": -1}.get(code[open_at], 0)
        open_at -= 1
    found, depth, i = [], 0, open_at + 1
    while i < len(code) and depth >= 0:
        if code[i] == ";" and depth == 0:
            found.append(declaration(code, i))
        depth += {"{": 1, "}": -1}.get(code[i], 0)
        i += 1
    return found


def first_word(code: str, at: int) -> str:
    return re.compile(r"\w*").match(code, at).group()


class Run:
    def __init__(self, opts):
        self.opts = opts
        self.compiler = os.path.abspath(opts.compiler)
        self.keep = [os.path.realpath(k) for k in opts.keep]

    def kept(self, path: str) -> bool:
        real = os.path.realpath(path)
        return any(real == k or real.startswith(k + os.sep) for k in self.keep)

    def report(self, program: tuple[str, ...]) -> str:
        done = subprocess.run([self.compiler, "check", *self.opts.flag, *program], stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        text = done.stdout.decode("utf-8", "replace")
        if done.returncode != 0 and not ERROR.search(text):
            sys.exit("public_fields.py: the compiler failed on %s:\n%s" % ("+".join(program), text[-2000:]))
        return text


def main() -> int:
    ap = argparse.ArgumentParser(usage=__doc__)
    ap.add_argument("program", nargs="*")
    ap.add_argument("--programs", action="append", default=[])
    ap.add_argument("--compiler", default=os.path.join(ROOT, "build", "capstanc"))
    ap.add_argument("--flag", action="append", default=[])
    ap.add_argument("--keep", action="append", default=[])
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    opts = ap.parse_args()
    programs = [tuple(p.split("+")) for p in opts.program]
    for listing in opts.programs:
        with open(listing, encoding="utf-8") as fh:
            programs += [tuple(line.split()) for line in fh if line.strip() and not line.startswith("#")]
    if not programs:
        ap.error("name at least one program")
    run = Run(opts)
    marks: dict[str, set[str]] = {}     # file -> "struct line:field" marks, for the totals
    stuck: set[str] = set()             # reports no mark can answer
    refused: dict[tuple[str, ...], str] = {}
    waiting = programs
    with ThreadPoolExecutor(max(1, opts.jobs)) as pool:
        while waiting:
            wanted: dict[str, set[tuple[int, str, bool]]] = {}   # real path -> (line, field, sent)
            again = []
            for program, text in zip(waiting, pool.map(run.report, waiting)):
                found = [(m, False) for m in USED.finditer(text)] + [(m, True) for m in SENT.finditer(text)]
                refused.pop(program, None)
                for m, sent in found:
                    path = os.path.realpath(m.group(2))
                    wanted.setdefault(path, set()).add((int(m.group(3)), m.group(1), sent))
                if found:
                    again.append(program)
                elif ERROR.search(text):
                    refused[program] = next(ln for ln in text.splitlines() if ERROR.search(ln))
            changed = False
            for path, uses in sorted(wanted.items()):
                shown = os.path.relpath(path)
                if run.kept(path) or not os.path.isfile(path):
                    stuck |= {"%s:%d: field '%s' needs `public`, but this file is not to be changed" % (shown, ln, f) for ln, f, _ in uses}
                    continue
                with open(path, encoding="utf-8", newline="") as fh:
                    src = fh.read()
                code = blank(src)
                places: set[int] = set()
                for ln, field, sent in uses:
                    at = field_at(code, ln, field)
                    if at is None:
                        stuck.add("%s:%d: field '%s' was not found" % (shown, ln, field))
                        continue
                    for place in (fields_around(code, at) if sent else [at]):
                        word = first_word(code, place)
                        if word == "private":
                            stuck.add("%s:%d: a field another file uses is written `private`; decide which is meant" % (shown, code.count("\n", 0, place) + 1))
                        elif word != "public":
                            places.add(place)
                if not places:
                    continue
                changed = True
                for place in places:
                    end = code.index(";", place)
                    marks.setdefault(shown, set()).add(code[place:end].split()[-1] + "@" + str(code.count("\n", 0, place) + 1))
                if not opts.check:
                    for place in sorted(places, reverse=True):
                        src = src[:place] + "public " + src[place:]
                    with open(path, "w", encoding="utf-8", newline="") as fh:
                        fh.write(src)
            if opts.check or not changed:
                break
            waiting = again
    total = sum(len(v) for v in marks.values())
    if not opts.quiet:
        for shown in sorted(marks):
            print("%s: %d field(s) %s" % (shown, len(marks[shown]), "need `public`" if opts.check else "marked"))
        for program, why in sorted(refused.items()):
            print("refused for another reason: %s: %s" % ("+".join(program), why))
    for line in sorted(stuck):
        print(line)
    print("%d program(s): %d field(s) in %d file(s) %s; %d refused for another reason" %
          (len(programs), total, len(marks), "need `public`" if opts.check else "marked `public`", len(refused)))
    return 1 if stuck or (opts.check and total) else 0


if __name__ == "__main__":
    sys.exit(main())
