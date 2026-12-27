#!/usr/bin/env python3
"""Leaves out what a program never uses, so that the shared people fit the native compiler's limit of 250,000 parts to a program.

    python3 -I research/keel-swan/trim.py OUT FILE...        the last FILE has main; prints the names of what it wrote under OUT

Every file is copied to OUT under its own name, without the functions, structs and constants whose names nothing that is used mentions. Names are unique in a
whole program, so a name is enough. A name that is only a variable or a word in the braces of a string counts as a mention: this keeps too much and never too little,
and if it did leave out something needed, the compiler would refuse the program. So are methods that nothing calls. Nothing kept is changed.
The compiler knows the module that writes pictures, and those it stands on, by their text, so what is in lib/ is copied whole. `draft.sh` compiles the files whole.
"""
import re
import sys
from pathlib import Path

PIECE = re.compile(r'//[^\n]*|"(?:\\.|[^"\\\n])*"|[A-Za-z_]\w*|\d\w*|\s+|.', re.S)
NAME = re.compile(r"[A-Za-z_]\w*")


def definitions(text):
    """The top level of a file: (name, words mentioned, source) for each thing defined."""
    found, words, start, depth, at = [], [], 0, 0, 0
    pieces = PIECE.findall(text)
    for piece in pieces:
        at += len(piece)
        if piece.isspace() or piece.startswith("//"):
            continue
        words.append(piece)
        if piece in ("(", "[", "{"):
            depth += 1
        elif piece in (")", "]", "}"):
            depth -= 1
        if depth == 0 and piece in ("}", ";"):
            if words == [";"]:
                words, start = [], at
                continue
            found.append((name_of(words), mentioned(words), text[start:at]))
            words, start = [], at
    if depth or words:
        sys.exit("trim: a file does not end where its last definition does")
    return found


def mentioned(words):
    """Names, and `name(` where one is called. What follows a dot is a field or a method, and nothing of the top level."""
    names = set()
    for before, word, after in zip([""] + words, words, words[1:] + [""]):
        if word[0] == '"':
            for inside in re.findall(r"\{[^}]*", word):
                names.update(NAME.findall(inside))
                names.update(n + "(" for n in NAME.findall(inside))
        elif after == "(" and NAME.fullmatch(before) and before != "return":
            continue                                  # `int name(`: a method of that name, and not a call
        elif before != "." and NAME.fullmatch(word):
            names.add(word + "(" if after == "(" else word)
    return names


def name_of(words):
    """A function's own name ends with a bracket too, so that a variable of the same name is no mention of it."""
    words = [w for w in words if w not in ("export", "opaque")]
    if words[0] in ("struct", "enum"):
        return words[1]
    if words[0] == "const":
        return words[words.index("=") - 1]
    return words[words.index("(") - 1] + "("


def methods(source):
    """The methods of a struct: (name, where it starts, where it ends)."""
    found, depth, at, start, name, before = [], 0, 0, 0, None, ""
    for piece in PIECE.findall(source):
        at += len(piece)
        if piece.isspace() or piece.startswith("//"):
            continue
        if piece in ("(", "[", "{"):
            if piece == "(" and depth == 1 and name is None:
                name = before
            depth += 1
            if depth == 1:
                start = at
        elif piece in (")", "]", "}"):
            depth -= 1
        if depth == 1 and piece in ("}", ";"):
            if piece == "}" and name:
                found.append((name, start, at))
            start, name = at, None
        before = piece
    return found


def without_idle_methods(kept):
    """Leaves out methods that nothing calls, again and again, since what only they called is idle then too."""
    while True:
        called = {n for sources in kept.values() for s in sources for n in re.findall(r"\.\s*([A-Za-z_]\w*)\s*\(", s)}
        idle = 0
        for sources in kept.values():
            for i, s in enumerate(sources):
                if not re.search(r"(?m)^\s*(export\s+)?(opaque\s+)?struct\s", s):
                    continue
                for name, start, end in reversed(methods(s)):
                    if name not in called:
                        s = s[:start] + s[end:]
                        idle += 1
                sources[i] = s
        if not idle:
            return


def main():
    out, files = Path(sys.argv[1]), sys.argv[2:]
    parts = {f: definitions(Path(f).read_text(encoding="utf-8")) for f in files}
    mentions = {}
    for found in parts.values():
        for name, words, _ in found:
            mentions.setdefault(name, set()).update(words)
    texts = {f: Path(f).read_text(encoding="utf-8") for f in files}
    whole = [f for f in files if f.startswith("lib/")]
    theirs = {name for f in whole for name, _, _ in parts[f]}
    for name in theirs:
        mentions[name] &= theirs
    used, waiting = set(), ["main(", *theirs]
    while waiting:
        name = waiting.pop()
        if name in mentions and name not in used:
            used.add(name)
            waiting.extend(mentions[name])
    kept = {f: [source for name, _, source in found if name in used] for f, found in parts.items() if f not in whole}
    called_from_lib = ["".join(texts[f] for f in whole)]
    without_idle_methods({**kept, "lib": called_from_lib})
    for f in files:
        source = texts[f] if f in whole else "".join(kept[f]) + "\n"
        if source.strip():
            to = out / f
            to.parent.mkdir(parents=True, exist_ok=True)
            to.write_text(source, encoding="utf-8")
            print(f)


main()
