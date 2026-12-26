#!/usr/bin/env python3
"""Leave out of a program what nothing in it uses.

    python3 -I whittle.py OUT FILE...

Writes each FILE under the folder OUT with every top-level function, class and constant that `main`
cannot reach left out, and prints the new names, in order. The compiler takes at most 250,000 parts in one program, and
a person drawn whole is most of that, so a program that also moves, dresses and writes them out goes past it on code it
never calls. Names are unique over a whole program, so a name that appears anywhere in something used counts as used:
this can keep too much, and never too little (a name wrongly left out would be a compiler error, not a quiet fault).
The repository's own library, `lib/`, is passed on where it is: the compiler trusts some of it by its place.
"""
import os
import re
import sys

TOKEN = re.compile(r'//[^\n]*|"(?:\\.|[^"\\\n])*"|\w+|[^\s\w]')
NAME = re.compile(r"[A-Za-z_]\w*")


def pieces(text):
    """Each top-level declaration as (name, first character, last character, words)."""
    toks = [m for m in TOKEN.finditer(text) if not m.group().startswith("//")]
    i = 0
    while i < len(toks):
        first, depth = i, 0
        while i < len(toks):
            t = toks[i].group()
            i += 1
            if t in "{([":
                depth += 1
            elif t in "})]":
                depth -= 1
                if depth == 0 and t == "}":
                    if i < len(toks) and toks[i].group() == ";":
                        i += 1
                    break
            elif t == ";" and depth == 0:
                break
        words = [m.group() for m in toks[first:i]]
        rest = words[:]
        while rest[0] in ("export", "opaque"):
            rest = rest[1:]
        name = None                                     # a declaration this does not know is always kept
        if rest[0] in ("struct", "class"):
            name = rest[1]
        elif rest[0] not in ("import", "enum", "interface"):
            for k, t in enumerate(rest):
                if t in ("(", "=", ";"):
                    k -= 1
                    if rest[k] == ">":                  # `firsts<T>(`: its name is before the kinds it takes
                        depth = 1
                        while depth:
                            k -= 1
                            depth += {">": 1, "<": -1}.get(rest[k], 0)
                        k -= 1
                    name = rest[k]
                    break
        yield name, toks[first].start(), toks[i - 1].end(), set(NAME.findall(" ".join(words)))      # with the names inside a string's {}


def main():
    out, files = sys.argv[1], list(dict.fromkeys(sys.argv[2:]))
    texts = {f: open(f, encoding="utf-8").read() for f in files}
    cut = {f: list(pieces(texts[f])) for f in files}
    uses = {}
    todo = ["main"]
    for f in files:
        for name, _, _, words in cut[f]:
            if name is None or f.startswith("lib/"):
                todo += words
            else:
                uses.setdefault(name, set()).update(words)
    kept = set()
    while todo:
        name = todo.pop()
        if name in uses and name not in kept:
            kept.add(name)
            todo += uses[name]
    made = []
    for f in files:
        if f.startswith("lib/"):
            made.append(f)
            continue
        live = [(a, b) for name, a, b, _ in cut[f] if name is None or name in kept]
        if not live:
            continue
        to = os.path.join(out, f)
        os.makedirs(os.path.dirname(to), exist_ok=True)
        with open(to, "w", encoding="utf-8") as h:
            h.write("\n".join(texts[f][a:b] for a, b in live) + "\n")
        made.append(to)
    print(" ".join(made))


main()
