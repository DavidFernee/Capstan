#!/usr/bin/env python3
"""Leave out of a program what nothing in it uses.

    python3 -I whittle.py OUT FILE...

Writes each FILE under the folder OUT with every top-level function, class and constant that `main`
cannot reach left out, and every method whose name nothing in use says, says some of the rest in fewer parts, and prints the new names, in order. The compiler takes at most 250,000 parts in one program, and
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


def handed(toks, k):
    """How many things stand between the bracket at toks[k] and the one that closes it. None if that cannot be told without knowing the kinds, as in `f(a<b,c>(d))`."""
    depth, n, some, angle = 0, 1, False, False
    for t in toks[k:]:
        if t in ("(", "[", "{"):
            depth += 1
            some = some or depth > 1
        elif t in (")", "]", "}"):
            depth -= 1
            if depth == 0:
                return None if angle and n > 1 else n if some else 0
        else:
            some = True
            n += t == "," and depth == 1
            angle = angle or (t in "<>" and depth == 1)
    return None


def kinds_then_called(toks, k):
    """Whether the `<` at toks[k] opens the kinds a function takes, as in `firsts<int>(l)`, and is not the smaller-than of `gone<last`."""
    depth = 0
    for j in range(k, len(toks)):
        t = toks[j]
        depth += {"<": 1, ">": -1}.get(t, 0)
        if depth == 0:
            return j + 1 < len(toks) and toks[j + 1] == "("
        if t not in "<>,?" and not NAME.fullmatch(t):
            return False
    return False


AGAIN = re.compile(r"(?<=[;{}\s])([a-z_][\w.]*(?:\[\w+\])?)=\1\+([^;=<>&|?:]+);")       # the compiler takes `a[i]+=` and `a[2]+=`, not `a[i*3+k]+=`
LONG = re.compile(r"\bwhole_root_\((\w+)\.x\*\1\.x\+\1\.y\*\1\.y\+\1\.z\*\1\.z\)")
OWN = re.compile(r"\bPER_MM\*\((\w+)\.tall\*1000/1750\)/1000")
CORNER = re.compile(r"\bp3\(([\w.]+)\[([^][,()]+)\],\1\[\2\+1\],\1\[\2\+2\]\)")


TIMES = re.compile(r"(?<![\w.)\]*/%])(\d+)\*(\d+|PER_MM)\b(?!\.)")


def shorter(text, corners):
    """The same said in fewer parts: `a[i]=a[i]+b;` as `a[i]+=b;`, and three things that are said often by their names in lib/clay, if the program has it.
    A product of two plain numbers is worked out here, where nothing before it takes hold first."""
    known = {"PER_MM": 32}                                  # keel-furniture/lib/carved
    text = TIMES.sub(lambda m: str(int(m[1]) * int(known.get(m[2], m[2]))), text)
    text = AGAIN.sub(r"\1+=\2;", text)
    if corners:
        for found, name, by in ((CORNER, "place_at(", r"place_at(\1,\2)"), (LONG, "size_of_way(", r"size_of_way(\1)"), (OWN, "own_mm(", r"own_mm(\1)")):
            text = "\n".join(line if line.startswith("export") and f" {name}" in line else found.sub(by, line) for line in text.split("\n"))
    return text


def said_in(toks):
    """What these words could mean: `name` for a class or constant, `name(` for a function, and `.name 2` for a method that is handed two things.

    How many things it is handed tells apart two methods of one name in different classes; `.name` alone stands for any number of them,
    and `.name #` for one that takes a number that cannot be told.

    After a dot a word is a field or a method and never a function, and only one that is then called can be a method. So `a.thin` does not
    keep a function called `thin`, and neither does a variable of that name: a function is only ever called. What stands inside a string's {} counts as both."""
    found = set()
    for k, t in enumerate(toks):
        if t[0] == '"':                                     # only what stands inside the {} of a $"..." is ever anything but words
            for n in NAME.findall(" ".join(re.findall(r"\{[^}]*", t)) if k and toks[k - 1] == "$" else ""):
                found |= {n, "." + n, n + "("}
        elif NAME.fullmatch(t):
            if k and toks[k - 1] == ".":
                if k + 1 < len(toks) and toks[k + 1] in ("(", "<"):
                    n = handed(toks, k + 1) if toks[k + 1] == "(" else None
                    found |= {"." + t} if n is None else {f".{t} {n}", f".{t} #"}
            else:
                found.add(t)
                if k + 1 < len(toks) and (toks[k + 1] == "(" or toks[k + 1] == "<" and kinds_then_called(toks, k + 1)):
                    found.add(t + "(")
    return found


def words_of(text):
    return [m.group() for m in TOKEN.finditer(text) if not m.group().startswith("//")]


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
        if rest[0] in ("struct", "class", "enum"):
            name = rest[1]
        elif rest[0] not in ("import", "interface"):
            for k, t in enumerate(rest):
                if t in ("(", "=", ";"):
                    k -= 1
                    if rest[k] == ">":                  # `firsts<T>(`: its name is before the kinds it takes
                        depth = 1
                        while depth:
                            k -= 1
                            depth += {">": 1, "<": -1}.get(rest[k], 0)
                        k -= 1
                    name = rest[k] + ("(" if t == "(" else "")
                    break
        found = said_in(words)
        if rest[0] == "interface" or name is None:          # what an interface asks for is called through it
            found |= {"." + n for n in NAME.findall(" ".join(words))}
        yield name, toks[first].start(), toks[i - 1].end(), found


def methods(text, first, last):
    """Each method with a body of the struct in text[first:last], as (its name and how many things it is handed, first character, last character, words)."""
    toks = [m for m in TOKEN.finditer(text, first, last) if not m.group().startswith("//")]
    i = next((k for k, m in enumerate(toks) if m.group() == "{"), len(toks)) + 1
    while i < len(toks) - 1:
        start, depth, name, body = i, 0, None, False
        while i < len(toks) - 1:
            t = toks[i].group()
            i += 1
            if t == "(" and depth == 0 and name is None:
                k = i - 2
                if toks[k].group() == ">":
                    inside = 1
                    while inside:
                        k -= 1
                        inside += {">": 1, "<": -1}.get(toks[k].group(), 0)
                    k -= 1
                n = handed([m.group() for m in toks[i - 1:]], 0)
                name = f".{toks[k].group()} {'#' if n is None else n}"
            if t in "{([":
                body = body or (t == "{" and depth == 0)
                depth += 1
            elif t in "})]":
                depth -= 1
                if depth == 0 and t == "}":
                    break
            elif t == ";" and depth == 0:
                break
        if name and body:
            yield name, toks[start].start(), toks[i - 1].end(), said_in([m.group() for m in toks[start:i]])


def main():
    out, files = sys.argv[1], list(dict.fromkeys(sys.argv[2:]))
    texts = {f: open(f, encoding="utf-8").read() for f in files}
    corners = any(f.endswith("keel-athletes/lib/clay.cap") for f in files)
    texts = {f: t if f.startswith("lib/") else shorter(t, corners) for f, t in texts.items()}
    cut = {f: list(pieces(texts[f])) for f in files}
    uses, theirs, spare = {}, {}, {f: [] for f in files}      # what each name uses; the methods of each struct; and where each method is
    todo = ["main("]
    for f in files:
        for name, a, b, words in cut[f]:
            if name is None or f.startswith("lib/"):
                todo += words
                continue
            head = re.match(r"(?:(?:export|opaque)\s+)*struct\b", texts[f][a:b])
            if head:                                        # a method is kept only if its struct is, and something used says its name
                words, at = set(), a
                for method, c, d, inside in methods(texts[f], a, b):
                    words |= said_in(words_of(texts[f][at:c]))
                    at = d
                    theirs.setdefault(name, []).append((method, inside))
                    spare[f].append((name, method, c, d))
                words |= said_in(words_of(texts[f][at:b]))
            uses.setdefault(name, set()).update(words)
    kept, said, waiting = set(), set(), {}

    def is_said(method):
        return method in said or method.split()[0] in said

    while todo:
        name = todo.pop()
        if name in said:
            continue
        said.add(name)
        todo += [w for inside in waiting.pop(name, []) for w in inside]
        if name in uses and name not in kept:
            kept.add(name)
            todo += uses[name]
            for method, inside in theirs.get(name, []):
                if is_said(method):
                    todo += inside
                else:
                    for call in (method, method.split()[0]):
                        waiting.setdefault(call, []).append(inside)
    made = []
    for f in files:
        if f.startswith("lib/"):
            made.append(f)
            continue
        live = [(a, b) for name, a, b, _ in cut[f] if name is None or name in kept]
        if not live:
            continue
        idle = sorted((c, d) for _, method, c, d in spare[f] if not is_said(method))
        to = os.path.join(out, f)
        os.makedirs(os.path.dirname(to), exist_ok=True)
        with open(to, "w", encoding="utf-8") as h:
            for a, b in live:
                for c, d in idle:
                    if a <= c and d <= b:
                        h.write(texts[f][a:c])
                        a = d
                h.write(texts[f][a:b] + "\n")
        made.append(to)
    print(" ".join(made))


main()
