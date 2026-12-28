#!/usr/bin/env python3
"""Writes lib/anchor/library.cap: what Anchor offers from the standard library.

    python3 -I tools/anchor/library.py            writes it
    python3 -I tools/anchor/library.py --check    says whether it is up to date

Every exported function, constant and type of lib/std/*.cap, and every method of those types, with how
it is written and the first sentence of the comment above it. Run it after changing lib/std.
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "lib/anchor/library.cap"
LONG = 190


def first_sentence(lines):
    text = " ".join(" ".join(lines).split())
    cut = re.search(r"(?<!\.)[.:](?= [A-Z`(]|$)", text)
    if cut:
        text = text[: cut.start()] + "."
    if len(text) > LONG:
        text = text[:LONG].rsplit(" ", 1)[0].rstrip(",;:") + " ..."
    return text.replace("`", "")


def said_in(line):
    """The part of a line that says how a thing is called or what it is."""
    line = re.sub(r"^export ", "", line.strip())
    if line.startswith("const "):
        return line.rstrip(";")
    if "(" in line and not line.startswith(("enum ", "data enum ", "struct ", "opaque ")):
        deep = 0
        for i, c in enumerate(line):
            deep += (c == "(") - (c == ")")
            if c == ")" and deep == 0:
                return line[: i + 1]
        raise SystemExit(f"library.py: brackets that go over lines: {line}")
    return line.split("{")[0].strip()


def known_in(path):
    rows, note, inside, kept = [], [], "", ""
    for line in path.read_text(encoding="utf-8").splitlines():
        bare = line.strip()
        if bare.startswith("//"):
            note.append(bare.lstrip("/").strip())
            continue
        what = first_sentence(note)
        if re.match(r"\S", line):
            inside = ""
        if line.startswith("export "):
            # Several in a row share the comment above the first.
            what = what or kept
            kept = what
            said = said_in(line)
            rows.append(("", said, what))
            m = re.match(r"(?:opaque |data )*(?:struct|interface) (\w+)", said)
            if m:
                inside = m.group(1)
        else:
            kept = ""
            if inside and re.match(r"    (?! |private |policy |return |if |for |while |let )[\w<>?, ]+ \w+\(.*\) \{", line):
                rows.append((inside, said_in(line), what))
        note = []
    return rows


def made():
    q = lambda s: s.replace("\\", "\\\\").replace('"', '\\"')
    out = ["// Made by tools/anchor/library.py from the comments in lib/std. Don't change it by hand.", "",
           "export void library(List<Known> l) {"]
    for path in sorted((ROOT / "lib/std").glob("*.cap")):
        for of, said, what in known_in(path):
            out.append(f'    know(l, "{path.stem}", "{of}", "{q(said)}", "{q(what)}");')
    return "\n".join(out) + "\n}\n"


if __name__ == "__main__":
    if sys.argv[1:] == ["--check"]:
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != made():
            raise SystemExit("lib/anchor/library.cap is out of date: run python3 -I tools/anchor/library.py")
        print("lib/anchor/library.cap says what lib/std has")
    else:
        OUT.write_text(made(), encoding="utf-8")
